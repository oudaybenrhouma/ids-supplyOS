"""
Documents router — file upload, download, list, archive.

All endpoints require authentication.
No business logic here — delegates entirely to DocumentService.

Endpoint summary:
  POST   /documents/upload                   — upload a file (multipart)
  GET    /documents/{id}                     — get document metadata
  GET    /documents/{id}/download-url        — get pre-signed download URL
  GET    /documents/product/{product_id}     — list product documents
  GET    /documents/org/{org_id}             — list org/compliance documents
  GET    /documents/                         — IDS internal: list all
  POST   /documents/{id}/archive             — archive a document (IDS only)
  DELETE /documents/files/{file_id}          — purge file from storage (IDS only)

Security:
  - All endpoints require DOCUMENTS_READ (at minimum)
  - Upload requires DOCUMENTS_WRITE
  - Archive/purge requires DOCUMENTS_MANAGE
  - Raw storage bucket/key NEVER returned to any caller
  - Pre-signed URLs expire in 15 minutes (configurable)
  - Tenant isolation enforced in DocumentService via verify_org_access()
"""
from __future__ import annotations

import uuid
from typing import Annotated

import structlog
from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status

from app.application.services.document_service import DocumentService, PRESIGNED_URL_TTL
from app.application.services.file_validation import MIME_ALL_ALLOWED, MAX_FILE_SIZE_BYTES
from app.core.config import get_settings
from app.core.dependencies import AuthUser, DbSession, require_permission
from app.core.permissions import Permission
from app.infrastructure.database.repositories.audit_repository import AuditRepository
from app.infrastructure.database.repositories.document_repository import (
    DocumentRecordRepository,
    FileObjectRepository,
)
from app.infrastructure.storage.s3 import S3StorageAdapter
from app.interfaces.schemas.documents import (
    ArchiveDocumentResponse,
    DocumentRecordSchema,
    DownloadURLResponse,
    UploadDocumentResponse,
)

log = structlog.get_logger(__name__)

router = APIRouter(prefix="/documents", tags=["Documents"])


# ------------------------------------------------------------------ #
# Dependency factory
# ------------------------------------------------------------------ #

def _get_document_service(session: DbSession) -> DocumentService:
    """Wire up the DocumentService with its dependencies."""
    settings = get_settings()
    storage = S3StorageAdapter(
        endpoint=settings.storage_endpoint,
        access_key=settings.storage_access_key,
        secret_key=settings.storage_secret_key,
        region=settings.storage_region,
        use_ssl=settings.storage_use_ssl,
    )
    return DocumentService(
        file_repo=FileObjectRepository(session),
        doc_repo=DocumentRecordRepository(session),
        audit_repo=AuditRepository(session),
        storage=storage,
        products_bucket=settings.storage_bucket_products,
        documents_bucket=settings.storage_bucket_documents,
    )


DocServiceDep = Annotated[DocumentService, Depends(_get_document_service)]


# ------------------------------------------------------------------ #
# Upload
# ------------------------------------------------------------------ #

@router.post(
    "/upload",
    status_code=status.HTTP_201_CREATED,
    response_model=UploadDocumentResponse,
    summary="Upload a document",
    description=(
        "Upload a file (multipart/form-data) along with document metadata. "
        "Allowed types: PDF, JPEG, PNG, WEBP, TIFF, DOCX, XLSX. Max size: 25 MB. "
        "The file is stored in object storage; only metadata is returned."
    ),
)
async def upload_document(
    actor: AuthUser,
    svc: DocServiceDep,
    _: None = require_permission(Permission.DOCUMENTS_WRITE),
    # File part
    file: UploadFile = File(..., description="The file to upload (max 25 MB)"),
    # Metadata form fields
    document_type: str = Form(...),
    title: str = Form(...),
    language: str = Form("fr"),
    version: str | None = Form(None),
    reference_number: str | None = Form(None),
    issuing_body: str | None = Form(None),
    certification_standard: str | None = Form(None),
    notes: str | None = Form(None),
    issued_date: str | None = Form(None),
    expiry_date: str | None = Form(None),
    is_internal: bool = Form(False),
    organization_id: uuid.UUID | None = Form(None),
    product_id: uuid.UUID | None = Form(None),
    site_id: uuid.UUID | None = Form(None),
    rfq_id: uuid.UUID | None = Form(None),
    quote_id: uuid.UUID | None = Form(None),
    order_id: uuid.UUID | None = Form(None),
) -> UploadDocumentResponse:
    data = await file.read()
    content_type = file.content_type or "application/octet-stream"
    filename = file.filename or "upload"

    result = await svc.upload_document(
        actor=actor,
        data=data,
        filename=filename,
        content_type=content_type,
        document_type=document_type,
        title=title,
        language=language,
        version=version,
        reference_number=reference_number,
        issuing_body=issuing_body,
        certification_standard=certification_standard,
        notes=notes,
        issued_date=issued_date,
        expiry_date=expiry_date,
        is_internal=is_internal,
        organization_id=organization_id,
        product_id=product_id,
        site_id=site_id,
        rfq_id=rfq_id,
        quote_id=quote_id,
        order_id=order_id,
    )

    doc_schema = DocumentRecordSchema.from_record_and_file(
        record=result.document_record,
        file_obj=result.file_object,
    )

    log.info(
        "document_upload_endpoint",
        document_id=str(result.document_record.id),
        actor_id=actor.user_id,
        document_type=document_type,
    )

    return UploadDocumentResponse(document=doc_schema)


# ------------------------------------------------------------------ #
# List — product documents
# ------------------------------------------------------------------ #

@router.get(
    "/product/{product_id}",
    response_model=list[DocumentRecordSchema],
    summary="List documents for a product",
)
async def list_product_documents(
    product_id: uuid.UUID,
    actor: AuthUser,
    svc: DocServiceDep,
    _: None = require_permission(Permission.DOCUMENTS_READ),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> list[DocumentRecordSchema]:
    records = await svc.list_product_documents(
        actor=actor,
        product_id=product_id,
        limit=limit,
        offset=offset,
    )
    result = []
    for rec in records:
        # Load related file object (already eager via relationship or separate fetch)
        file_obj = await svc._file_repo.get_by_id(rec.file_object_id)
        result.append(DocumentRecordSchema.from_record_and_file(rec, file_obj))
    return result


# ------------------------------------------------------------------ #
# List — org/compliance documents
# ------------------------------------------------------------------ #

@router.get(
    "/org/{org_id}",
    response_model=list[DocumentRecordSchema],
    summary="List documents for an organisation",
)
async def list_org_documents(
    org_id: uuid.UUID,
    actor: AuthUser,
    svc: DocServiceDep,
    _: None = require_permission(Permission.DOCUMENTS_READ),
    document_type: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> list[DocumentRecordSchema]:
    records = await svc.list_org_documents(
        actor=actor,
        organization_id=org_id,
        document_type=document_type,
        limit=limit,
        offset=offset,
    )
    result = []
    for rec in records:
        file_obj = await svc._file_repo.get_by_id(rec.file_object_id)
        result.append(DocumentRecordSchema.from_record_and_file(rec, file_obj))
    return result


# ------------------------------------------------------------------ #
# List — IDS internal (all documents)
# ------------------------------------------------------------------ #

@router.get(
    "/",
    response_model=list[DocumentRecordSchema],
    summary="List all documents (IDS internal only)",
)
async def list_all_documents(
    actor: AuthUser,
    svc: DocServiceDep,
    _: None = require_permission(Permission.DOCUMENTS_MANAGE),
    document_type: str | None = Query(None),
    product_id: uuid.UUID | None = Query(None),
    organization_id: uuid.UUID | None = Query(None),
    status_filter: str | None = Query(None, alias="status"),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
) -> list[DocumentRecordSchema]:
    records = await svc.list_all_documents_internal(
        actor=actor,
        document_type=document_type,
        product_id=product_id,
        organization_id=organization_id,
        status=status_filter,
        limit=limit,
        offset=offset,
    )
    result = []
    for rec in records:
        file_obj = await svc._file_repo.get_by_id(rec.file_object_id)
        result.append(DocumentRecordSchema.from_record_and_file(rec, file_obj))
    return result


# ------------------------------------------------------------------ #
# Get single document
# ------------------------------------------------------------------ #

@router.get(
    "/{document_id}",
    response_model=DocumentRecordSchema,
    summary="Get document metadata",
)
async def get_document(
    document_id: uuid.UUID,
    actor: AuthUser,
    svc: DocServiceDep,
    _: None = require_permission(Permission.DOCUMENTS_READ),
) -> DocumentRecordSchema:
    doc_record, file_obj = await svc.get_document(
        actor=actor,
        document_id=document_id,
    )
    return DocumentRecordSchema.from_record_and_file(doc_record, file_obj)


# ------------------------------------------------------------------ #
# Download URL
# ------------------------------------------------------------------ #

@router.get(
    "/{document_id}/download-url",
    response_model=DownloadURLResponse,
    summary="Get a pre-signed download URL (15 min TTL)",
    description=(
        "Returns a time-limited pre-signed URL. "
        "Never exposes raw storage bucket or key. "
        "TTL is 15 minutes by default."
    ),
)
async def get_download_url(
    document_id: uuid.UUID,
    actor: AuthUser,
    svc: DocServiceDep,
    _: None = require_permission(Permission.DOCUMENTS_READ),
    expiry_seconds: int = Query(
        PRESIGNED_URL_TTL,
        ge=60,
        le=3600,
        description="URL validity in seconds (60–3600)",
    ),
) -> DownloadURLResponse:
    # Need file metadata for the filename
    doc_record, file_obj = await svc.get_document(
        actor=actor,
        document_id=document_id,
    )

    url = await svc.get_download_url(
        actor=actor,
        document_id=document_id,
        expiry_seconds=expiry_seconds,
    )

    return DownloadURLResponse(
        document_id=document_id,
        download_url=url,
        expires_in_seconds=expiry_seconds,
        filename=file_obj.original_filename,
    )


# ------------------------------------------------------------------ #
# Archive (soft-delete of record)
# ------------------------------------------------------------------ #

@router.post(
    "/{document_id}/archive",
    response_model=ArchiveDocumentResponse,
    summary="Archive a document (IDS internal only)",
    description=(
        "Sets the document status to 'archived'. "
        "The file bytes remain in storage for audit purposes. "
        "Requires DOCUMENTS_MANAGE permission."
    ),
)
async def archive_document(
    document_id: uuid.UUID,
    actor: AuthUser,
    svc: DocServiceDep,
    _: None = require_permission(Permission.DOCUMENTS_MANAGE),
) -> ArchiveDocumentResponse:
    doc_record = await svc.archive_document(
        actor=actor,
        document_id=document_id,
    )
    return ArchiveDocumentResponse(
        id=doc_record.id,
        status=doc_record.status,
        archived=doc_record.status == "archived",
    )


# ------------------------------------------------------------------ #
# Purge (hard delete from storage)
# ------------------------------------------------------------------ #

@router.delete(
    "/files/{file_object_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Permanently delete a file from storage (IDS internal only)",
    description=(
        "Soft-deletes the FileObject DB record and removes bytes from "
        "object storage. Irreversible. Requires DOCUMENTS_MANAGE permission."
    ),
)
async def purge_file(
    file_object_id: uuid.UUID,
    actor: AuthUser,
    svc: DocServiceDep,
    _: None = require_permission(Permission.DOCUMENTS_MANAGE),
) -> None:
    await svc.purge_file(
        actor=actor,
        file_object_id=file_object_id,
    )
