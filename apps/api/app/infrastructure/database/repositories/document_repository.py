"""
Document repositories — FileObject and DocumentRecord.

These repositories never contain business logic.  They provide:
  - CRUD operations for FileObject and DocumentRecord
  - Org-scoped list queries with optional filters
  - Soft-delete helpers for FileObject

Tenant isolation is enforced by always filtering on organization_id
in list/get operations for customer-accessible documents.
IDS internal users pass organization_id=None to skip the filter.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.models.file_object import DocumentRecord, FileObject
from app.infrastructure.database.repositories.base import BaseRepository


class FileObjectRepository(BaseRepository[FileObject]):
    model_class = FileObject

    async def create_file_object(
        self,
        bucket: str,
        storage_key: str,
        original_filename: str,
        mime_type: str,
        size_bytes: int,
        uploaded_by: uuid.UUID | None = None,
        organization_id: uuid.UUID | None = None,
        checksum_sha256: str | None = None,
    ) -> FileObject:
        """Create and persist a FileObject record."""
        return await self.create(
            bucket=bucket,
            storage_key=storage_key,
            original_filename=original_filename,
            mime_type=mime_type,
            size_bytes=size_bytes,
            uploaded_by=uploaded_by,
            organization_id=organization_id,
            checksum_sha256=checksum_sha256,
            is_deleted=False,
        )

    async def soft_delete(
        self,
        file_object: FileObject,
        deleted_by: uuid.UUID | None = None,
    ) -> FileObject:
        """Mark the FileObject as deleted (physical removal handled by Celery)."""
        file_object.is_deleted = True
        file_object.deleted_at = datetime.now(tz=timezone.utc)
        file_object.deleted_by = deleted_by
        return await self.save(file_object)

    async def get_active_by_key(self, storage_key: str) -> FileObject | None:
        """Fetch an active (not deleted) FileObject by its storage key."""
        result = await self.session.execute(
            select(FileObject).where(
                FileObject.storage_key == storage_key,
                FileObject.is_deleted.is_(False),
            )
        )
        return result.scalar_one_or_none()

    async def list_for_org(
        self,
        organization_id: uuid.UUID | None,
        *,
        limit: int = 50,
        offset: int = 0,
        include_deleted: bool = False,
    ) -> list[FileObject]:
        """
        List FileObjects.

        If organization_id is supplied, filters to that org only.
        If None, returns all (IDS internal view).
        """
        filters: list[Any] = []
        if organization_id is not None:
            filters.append(FileObject.organization_id == organization_id)
        if not include_deleted:
            filters.append(FileObject.is_deleted.is_(False))

        stmt = select(FileObject)
        if filters:
            stmt = stmt.where(and_(*filters))
        stmt = stmt.order_by(FileObject.created_at.desc()).offset(offset).limit(limit)

        result = await self.session.execute(stmt)
        return list(result.scalars().all())


class DocumentRecordRepository(BaseRepository[DocumentRecord]):
    model_class = DocumentRecord

    async def create_record(
        self,
        file_object_id: uuid.UUID,
        document_type: str,
        title: str,
        *,
        organization_id: uuid.UUID | None = None,
        language: str = "fr",
        version: str | None = None,
        reference_number: str | None = None,
        issuing_body: str | None = None,
        certification_standard: str | None = None,
        notes: str | None = None,
        issued_date: str | None = None,
        expiry_date: str | None = None,
        is_internal: bool = False,
        product_id: uuid.UUID | None = None,
        site_id: uuid.UUID | None = None,
        rfq_id: uuid.UUID | None = None,
        quote_id: uuid.UUID | None = None,
        order_id: uuid.UUID | None = None,
    ) -> DocumentRecord:
        """Create and persist a DocumentRecord."""
        return await self.create(
            file_object_id=file_object_id,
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
            status="active",
        )

    async def list_for_product(
        self,
        product_id: uuid.UUID,
        *,
        include_internal: bool = False,
        limit: int = 50,
        offset: int = 0,
    ) -> list[DocumentRecord]:
        """List documents for a product. Optionally hide internal-only docs."""
        filters: list[Any] = [
            DocumentRecord.product_id == product_id,
            DocumentRecord.status == "active",
        ]
        if not include_internal:
            filters.append(DocumentRecord.is_internal.is_(False))

        result = await self.session.execute(
            select(DocumentRecord)
            .where(and_(*filters))
            .order_by(DocumentRecord.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def list_for_org(
        self,
        organization_id: uuid.UUID,
        *,
        document_type: str | None = None,
        include_internal: bool = False,
        status: str | None = "active",
        limit: int = 50,
        offset: int = 0,
    ) -> list[DocumentRecord]:
        """
        List documents scoped to a customer organisation.

        Used for compliance document libraries and customer portal views.
        """
        filters: list[Any] = [DocumentRecord.organization_id == organization_id]
        if document_type:
            filters.append(DocumentRecord.document_type == document_type)
        if not include_internal:
            filters.append(DocumentRecord.is_internal.is_(False))
        if status:
            filters.append(DocumentRecord.status == status)

        result = await self.session.execute(
            select(DocumentRecord)
            .where(and_(*filters))
            .order_by(DocumentRecord.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def list_all_internal(
        self,
        *,
        document_type: str | None = None,
        product_id: uuid.UUID | None = None,
        organization_id: uuid.UUID | None = None,
        status: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[DocumentRecord]:
        """IDS internal view — no visibility filter applied."""
        filters: list[Any] = []
        if document_type:
            filters.append(DocumentRecord.document_type == document_type)
        if product_id:
            filters.append(DocumentRecord.product_id == product_id)
        if organization_id:
            filters.append(DocumentRecord.organization_id == organization_id)
        if status:
            filters.append(DocumentRecord.status == status)

        stmt = select(DocumentRecord)
        if filters:
            stmt = stmt.where(and_(*filters))
        stmt = stmt.order_by(DocumentRecord.created_at.desc()).offset(offset).limit(limit)

        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def archive(
        self,
        record: DocumentRecord,
        archived_by: uuid.UUID | None = None,
    ) -> DocumentRecord:
        """Set status to 'archived'."""
        record.status = "archived"
        record.archived_by = archived_by
        return await self.save(record)

    async def count_for_product(self, product_id: uuid.UUID) -> int:
        """Count active documents for a product (used in catalogue service)."""
        from sqlalchemy import func
        result = await self.session.execute(
            select(func.count())
            .select_from(DocumentRecord)
            .where(
                DocumentRecord.product_id == product_id,
                DocumentRecord.status == "active",
            )
        )
        return result.scalar_one()
