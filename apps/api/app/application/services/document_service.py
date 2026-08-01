"""
DocumentService — orchestrates file upload, storage, metadata, and access.

Responsibilities:
  - Validate uploaded bytes (MIME, size, filename)
  - Build storage keys and call StorageAdapter
  - Persist FileObject + DocumentRecord in a single transaction
  - Enforce tenant isolation via verify_org_access()
  - Generate pre-signed download URLs (never expose raw bucket URLs)
  - Audit log every upload, download (URL generation), and delete
  - Provide archive (soft-delete of record) and purge (hard-delete of file)

Architecture compliance:
  - No FastAPI imports — service is framework-agnostic
  - No raw SQL — delegates to repositories
  - Storage side-effects happen AFTER the DB write succeeds
    (DB is the source of truth; orphaned storage objects are cleaned by Celery)

Security rules (see docs/SECURITY.md):
  - IDS internal roles can access all documents
  - Customer roles can only access documents in their organization
  - is_internal=True documents are NEVER served to customer roles
  - Pre-signed URLs expire in 15 minutes by default
"""
from __future__ import annotations

import hashlib
import uuid
from dataclasses import dataclass
from typing import Any

import structlog

from app.application.services.file_validation import (
    MIME_ALL_ALLOWED,
    MIME_DOCUMENTS,
    validate_file,
    build_storage_key,
    ValidatedFile,
)
from app.core.dependencies import CurrentUser, verify_org_access
from app.core.errors import NotFoundError, PermissionDeniedError
from app.domain.enums import DocumentType, DocumentStatus
from app.infrastructure.database.models.file_object import DocumentRecord, FileObject
from app.infrastructure.database.repositories.audit_repository import AuditRepository
from app.infrastructure.database.repositories.document_repository import (
    DocumentRecordRepository,
    FileObjectRepository,
)
from app.infrastructure.storage.protocols import StorageAdapter

log = structlog.get_logger(__name__)

# Pre-signed URL TTL (seconds) — 15 minutes
PRESIGNED_URL_TTL: int = 900


@dataclass
class UploadResult:
    """Return value from upload_document()."""
    file_object: FileObject
    document_record: DocumentRecord
    storage_key: str


class DocumentService:
    """
    Core document management service.

    Dependencies (injected):
      file_repo      — FileObjectRepository
      doc_repo       — DocumentRecordRepository
      audit_repo     — AuditRepository
      storage        — StorageAdapter (S3StorageAdapter or MemoryStorageAdapter)
      products_bucket — name of the bucket for product files (from Settings)
      documents_bucket — name of the bucket for customer/compliance files
    """

    def __init__(
        self,
        file_repo: FileObjectRepository,
        doc_repo: DocumentRecordRepository,
        audit_repo: AuditRepository,
        storage: StorageAdapter,
        products_bucket: str,
        documents_bucket: str,
    ) -> None:
        self._file_repo = file_repo
        self._doc_repo = doc_repo
        self._audit = audit_repo
        self._storage = storage
        self._products_bucket = products_bucket
        self._documents_bucket = documents_bucket

    # ------------------------------------------------------------------ #
    # Upload
    # ------------------------------------------------------------------ #

    async def upload_document(
        self,
        *,
        actor: CurrentUser,
        data: bytes,
        filename: str,
        content_type: str,
        document_type: str,
        title: str,
        # Optional metadata
        language: str = "fr",
        version: str | None = None,
        reference_number: str | None = None,
        issuing_body: str | None = None,
        certification_standard: str | None = None,
        notes: str | None = None,
        issued_date: str | None = None,
        expiry_date: str | None = None,
        is_internal: bool = False,
        # Entity links (all optional)
        organization_id: uuid.UUID | None = None,
        product_id: uuid.UUID | None = None,
        site_id: uuid.UUID | None = None,
        rfq_id: uuid.UUID | None = None,
        quote_id: uuid.UUID | None = None,
        order_id: uuid.UUID | None = None,
        # Storage overrides (for testing / advanced usage)
        allowed_mime_types: frozenset[str] | None = None,
        max_size_bytes: int | None = None,
    ) -> UploadResult:
        """
        Validate, store, and register a document upload.

        Flow:
          1. Enforce permission: actor must have DOCUMENTS_WRITE
          2. Tenant check: customer actors can only upload to their own org
          3. Validate bytes (MIME, size, filename)
          4. Compute SHA-256 checksum
          5. Build storage key
          6. Persist FileObject in DB
          7. Persist DocumentRecord in DB
          8. Upload bytes to object storage
          9. Audit log

        The DB writes (steps 6–7) happen before the storage write (step 8)
        so the metadata is always the source of truth. Orphaned storage
        objects (if step 8 fails) are cleaned by a Celery task.
        """
        from app.core.permissions import Permission
        actor.require(Permission.DOCUMENTS_WRITE)

        # Tenant isolation: customers can only upload to their own org
        if organization_id is not None:
            verify_org_access(actor, organization_id)
        elif actor.is_customer:
            # Customers must always scope their uploads to an org
            organization_id = actor.organization_uuid

        # Customers cannot mark documents as internal
        if actor.is_customer and is_internal:
            is_internal = False

        # File validation
        kwargs: dict[str, Any] = {}
        if allowed_mime_types is not None:
            kwargs["allowed_mime_types"] = allowed_mime_types
        if max_size_bytes is not None:
            kwargs["max_size_bytes"] = max_size_bytes

        validated: ValidatedFile = validate_file(
            data, filename, content_type, **kwargs
        )

        # Compute checksum
        checksum = hashlib.sha256(data).hexdigest()

        # Determine bucket
        bucket = self._products_bucket if product_id else self._documents_bucket

        # Build storage key
        entity_type = "products" if product_id else "documents"
        entity_id = str(product_id) if product_id else str(
            organization_id or "global"
        )
        file_uuid = str(uuid.uuid4())
        storage_key = build_storage_key(
            entity_type=entity_type,
            entity_id=entity_id,
            file_uuid=file_uuid,
            safe_filename=validated.safe_filename,
            org_id=str(organization_id) if organization_id else None,
        )

        # Persist FileObject
        file_obj = await self._file_repo.create_file_object(
            bucket=bucket,
            storage_key=storage_key,
            original_filename=validated.safe_filename,
            mime_type=validated.mime_type,
            size_bytes=validated.size_bytes,
            uploaded_by=actor.user_uuid,
            organization_id=organization_id,
            checksum_sha256=checksum,
        )

        # Persist DocumentRecord
        doc_record = await self._doc_repo.create_record(
            file_object_id=file_obj.id,
            document_type=document_type,
            title=title,
            organization_id=organization_id,
            language=language,
            version=version,
            reference_number=reference_number,
            issuing_body=issuing_body,
            certification_standard=certification_standard,
            notes=notes,
            issued_date=issued_date,
            expiry_date=expiry_date,
            is_internal=is_internal,
            product_id=product_id,
            site_id=site_id,
            rfq_id=rfq_id,
            quote_id=quote_id,
            order_id=order_id,
        )

        # Upload bytes to object storage
        await self._storage.upload(
            bucket=bucket,
            key=storage_key,
            data=data,
            content_type=validated.mime_type,
            metadata={
                "document_id": str(doc_record.id),
                "uploaded_by": str(actor.user_uuid),
                "original_filename": validated.safe_filename,
            },
        )

        # Audit log
        await self._audit.log(
            action="document.upload",
            entity_type="document_record",
            entity_id=str(doc_record.id),
            actor_user_id=actor.user_uuid,
            actor_role=str(actor.role),
            organization_id=organization_id,
            description=(
                f"Uploaded {document_type!r} document: {title!r} "
                f"({validated.mime_type}, {validated.size_bytes:,} bytes)"
            ),
            after_state={
                "document_id": str(doc_record.id),
                "file_object_id": str(file_obj.id),
                "storage_key": storage_key,
                "document_type": document_type,
                "title": title,
                "mime_type": validated.mime_type,
                "size_bytes": validated.size_bytes,
            },
        )

        log.info(
            "document_uploaded",
            document_id=str(doc_record.id),
            file_object_id=str(file_obj.id),
            document_type=document_type,
            mime_type=validated.mime_type,
            size_bytes=validated.size_bytes,
            actor_id=actor.user_id,
        )

        return UploadResult(
            file_object=file_obj,
            document_record=doc_record,
            storage_key=storage_key,
        )

    # ------------------------------------------------------------------ #
    # Download URL
    # ------------------------------------------------------------------ #

    async def get_download_url(
        self,
        *,
        actor: CurrentUser,
        document_id: uuid.UUID,
        expiry_seconds: int = PRESIGNED_URL_TTL,
    ) -> str:
        """
        Generate a pre-signed download URL for a document.

        Permission checks:
          - Actor must have DOCUMENTS_READ
          - Customer actors can only access documents in their own org
          - is_internal=True documents require IDS internal role

        Returns a pre-signed URL valid for `expiry_seconds`.
        """
        from app.core.permissions import Permission
        actor.require(Permission.DOCUMENTS_READ)

        doc_record = await self._doc_repo.get_by_id(document_id)
        file_obj = await self._file_repo.get_by_id(doc_record.file_object_id)

        # Reject archived / deleted
        if doc_record.status != "active":
            raise NotFoundError(f"Document {document_id} is not active")
        if file_obj.is_deleted:
            raise NotFoundError(f"File for document {document_id} has been deleted")

        # Internal doc check
        if doc_record.is_internal and actor.is_customer:
            raise PermissionDeniedError(
                "This document is restricted to IDS internal users"
            )

        # Tenant check for customer-scoped documents
        if doc_record.organization_id is not None and actor.is_customer:
            verify_org_access(actor, doc_record.organization_id)

        url = await self._storage.get_presigned_url(
            bucket=file_obj.bucket,
            key=file_obj.storage_key,
            expiry_seconds=expiry_seconds,
            filename=file_obj.original_filename,
        )

        await self._audit.log(
            action="document.download_url_generated",
            entity_type="document_record",
            entity_id=str(document_id),
            actor_user_id=actor.user_uuid,
            actor_role=str(actor.role),
            organization_id=doc_record.organization_id,
            description=f"Pre-signed download URL generated for document {document_id}",
        )

        log.info(
            "document_download_url_generated",
            document_id=str(document_id),
            actor_id=actor.user_id,
            expiry_seconds=expiry_seconds,
        )

        return url

    # ------------------------------------------------------------------ #
    # List / Get
    # ------------------------------------------------------------------ #

    async def list_product_documents(
        self,
        *,
        actor: CurrentUser,
        product_id: uuid.UUID,
        limit: int = 50,
        offset: int = 0,
    ) -> list[DocumentRecord]:
        """
        List documents attached to a product.

        Customer actors see only non-internal documents.
        IDS internal actors see all documents including internal-only.
        """
        from app.core.permissions import Permission
        actor.require(Permission.DOCUMENTS_READ)

        return await self._doc_repo.list_for_product(
            product_id=product_id,
            include_internal=actor.is_ids_internal,
            limit=limit,
            offset=offset,
        )

    async def list_org_documents(
        self,
        *,
        actor: CurrentUser,
        organization_id: uuid.UUID,
        document_type: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[DocumentRecord]:
        """
        List documents scoped to an organisation (customer compliance library).

        Customer actors can only list their own org's non-internal documents.
        IDS internal actors can access any org.
        """
        from app.core.permissions import Permission
        actor.require(Permission.DOCUMENTS_READ)

        if actor.is_customer:
            verify_org_access(actor, organization_id)

        return await self._doc_repo.list_for_org(
            organization_id=organization_id,
            document_type=document_type,
            include_internal=actor.is_ids_internal,
            limit=limit,
            offset=offset,
        )

    async def list_all_documents_internal(
        self,
        *,
        actor: CurrentUser,
        document_type: str | None = None,
        product_id: uuid.UUID | None = None,
        organization_id: uuid.UUID | None = None,
        status: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[DocumentRecord]:
        """IDS internal: list all documents with optional filters."""
        from app.core.permissions import Permission
        actor.require(Permission.DOCUMENTS_MANAGE)

        return await self._doc_repo.list_all_internal(
            document_type=document_type,
            product_id=product_id,
            organization_id=organization_id,
            status=status,
            limit=limit,
            offset=offset,
        )

    async def get_document(
        self,
        *,
        actor: CurrentUser,
        document_id: uuid.UUID,
    ) -> tuple[DocumentRecord, FileObject]:
        """
        Fetch a DocumentRecord + its FileObject, enforcing access rules.

        Returns (DocumentRecord, FileObject).
        Raises NotFoundError or PermissionDeniedError as appropriate.
        """
        from app.core.permissions import Permission
        actor.require(Permission.DOCUMENTS_READ)

        doc_record = await self._doc_repo.get_by_id(document_id)
        file_obj = await self._file_repo.get_by_id(doc_record.file_object_id)

        if doc_record.is_internal and actor.is_customer:
            raise PermissionDeniedError(
                "This document is restricted to IDS internal users"
            )
        if doc_record.organization_id is not None and actor.is_customer:
            verify_org_access(actor, doc_record.organization_id)

        return doc_record, file_obj

    # ------------------------------------------------------------------ #
    # Archive (soft-delete of DocumentRecord)
    # ------------------------------------------------------------------ #

    async def archive_document(
        self,
        *,
        actor: CurrentUser,
        document_id: uuid.UUID,
    ) -> DocumentRecord:
        """
        Archive a document (set status → archived).

        The FileObject and storage bytes are NOT deleted — they are preserved
        for audit purposes.  Use purge_file() for permanent storage removal.

        Permissions:
          - DOCUMENTS_MANAGE required
          - Customers cannot archive
        """
        from app.core.permissions import Permission
        actor.require(Permission.DOCUMENTS_MANAGE)

        doc_record = await self._doc_repo.get_by_id(document_id)

        if doc_record.status == "archived":
            return doc_record  # idempotent

        if actor.is_customer:
            raise PermissionDeniedError("Customers cannot archive documents")

        before_state = {"status": doc_record.status}
        doc_record = await self._doc_repo.archive(doc_record, archived_by=actor.user_uuid)

        await self._audit.log(
            action="document.archive",
            entity_type="document_record",
            entity_id=str(document_id),
            actor_user_id=actor.user_uuid,
            actor_role=str(actor.role),
            organization_id=doc_record.organization_id,
            description=f"Document {document_id} archived",
            before_state=before_state,
            after_state={"status": "archived"},
        )

        log.info(
            "document_archived",
            document_id=str(document_id),
            actor_id=actor.user_id,
        )
        return doc_record

    # ------------------------------------------------------------------ #
    # Purge (hard-delete of FileObject from storage)
    # ------------------------------------------------------------------ #

    async def purge_file(
        self,
        *,
        actor: CurrentUser,
        file_object_id: uuid.UUID,
    ) -> None:
        """
        Permanently delete a file from object storage.

        Steps:
          1. Require DOCUMENTS_MANAGE
          2. Soft-delete the FileObject row
          3. Remove bytes from object storage
          4. Audit log

        The FileObject row is soft-deleted first so that if storage deletion
        fails, the row is marked deleted and a Celery retry can clean it up.
        """
        from app.core.permissions import Permission
        actor.require(Permission.DOCUMENTS_MANAGE)

        file_obj = await self._file_repo.get_by_id(file_object_id)

        if file_obj.is_deleted:
            log.warning(
                "purge_already_deleted",
                file_object_id=str(file_object_id),
                actor_id=actor.user_id,
            )
            return

        # Soft-delete DB row first
        await self._file_repo.soft_delete(file_obj, deleted_by=actor.user_uuid)

        # Remove from storage
        try:
            await self._storage.delete(bucket=file_obj.bucket, key=file_obj.storage_key)
        except Exception as exc:  # noqa: BLE001
            log.error(
                "storage_delete_failed_after_soft_delete",
                file_object_id=str(file_object_id),
                bucket=file_obj.bucket,
                key=file_obj.storage_key,
                error=str(exc),
            )
            # Do not re-raise — the soft-delete is committed. Celery will retry.

        await self._audit.log(
            action="document.purge",
            entity_type="file_object",
            entity_id=str(file_object_id),
            actor_user_id=actor.user_uuid,
            actor_role=str(actor.role),
            organization_id=file_obj.organization_id,
            description=f"File object {file_object_id} purged from storage",
            before_state={"is_deleted": False, "storage_key": file_obj.storage_key},
            after_state={"is_deleted": True},
        )

        log.info(
            "file_object_purged",
            file_object_id=str(file_object_id),
            actor_id=actor.user_id,
        )
