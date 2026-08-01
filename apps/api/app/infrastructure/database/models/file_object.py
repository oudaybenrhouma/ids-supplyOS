"""
FileObject — central registry of all uploaded files in object storage.

Every file uploaded through IDS SupplyOS is recorded here with:
  - tenant scoping via organization_id (nullable for global/IDS-internal files)
  - storage coordinates (bucket + key)
  - validated metadata (MIME type, size, safe filename)
  - optional links to product, compliance document, RFQ, quote, or order
  - soft-delete via is_deleted flag (hard delete happens async via Celery)

Security model:
  - Files are NEVER served from public bucket URLs.
  - Downloads always go through the API which checks permissions first.
  - presigned URLs are generated on demand with short TTL (15 min default).
  - organization_id on the file must match the requesting user's org
    (IDS internal users can access all files).

Migration: 0004_add_file_objects.py
"""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class FileObject(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Central registry entry for a file stored in object storage.

    One FileObject per uploaded file.  Documents (ProductDocument,
    ComplianceDocument) reference file_object_id to avoid duplicating
    storage metadata across multiple document tables.
    """

    __tablename__ = "file_objects"

    # ---- Tenant scope ------------------------------------------------ #
    # NULL means the file is IDS-global (e.g. product datasheet visible
    # to all customers). Non-null scopes the file to a single customer org.
    organization_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    # ---- Storage coordinates ----------------------------------------- #
    bucket: Mapped[str] = mapped_column(String(200), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(1000), nullable=False, unique=True)

    # ---- File identity ----------------------------------------------- #
    # original_filename: the sanitized original name supplied by the uploader.
    # NEVER trust uploaded filenames directly — this field stores the
    # server-sanitized version only.
    original_filename: Mapped[str] = mapped_column(String(500), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)

    # ---- Soft delete -------------------------------------------------- #
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deleted_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)

    # ---- Uploader ----------------------------------------------------- #
    uploaded_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True, index=True
    )

    # ---- Checksum ----------------------------------------------------- #
    # SHA-256 hex digest of the raw bytes — used for de-duplication and integrity checks.
    checksum_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)

    # ---- Indexes ------------------------------------------------------ #
    __table_args__ = (
        Index("ix_file_objects_org_deleted", "organization_id", "is_deleted"),
        Index("ix_file_objects_uploaded_by", "uploaded_by"),
        Index("ix_file_objects_mime_type", "mime_type"),
    )


class DocumentRecord(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Enriched document metadata that links a FileObject to a business entity.

    Whereas FileObject tracks *where* the bytes live, DocumentRecord tracks
    *what* the file means in the domain:
      - document_type   — datasheet, certificate, SDS, manual, invoice, …
      - title           — human-readable name
      - language        — ISO-639 language code (fr, en, ar)
      - expiry_date     — mandatory for certificates / calibration records
      - certification_standard — e.g. "ISO 9001", "CE", "ATEX"
      - issuing_body    — e.g. "Bureau Veritas", "TÜV", "SGS"
      - entity links    — product_id, compliance_doc_id, rfq_id, quote_id, order_id

    Visibility:
      is_internal = True  → only IDS internal roles can download
      is_internal = False → customers whose org matches can download

    A DocumentRecord is created alongside the FileObject in a single
    atomic transaction by DocumentService.upload_document().
    """

    __tablename__ = "document_records"

    # ---- Core link to storage ---------------------------------------- #
    file_object_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("file_objects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # ---- Tenant scope ------------------------------------------------ #
    organization_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )

    # ---- Classification --------------------------------------------- #
    document_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)

    # ---- Identity ---------------------------------------------------- #
    title: Mapped[str] = mapped_column(String(500), nullable=False, index=True)
    language: Mapped[str] = mapped_column(String(5), default="fr", nullable=False)
    version: Mapped[str | None] = mapped_column(String(50), nullable=True)
    reference_number: Mapped[str | None] = mapped_column(String(200), nullable=True)
    issuing_body: Mapped[str | None] = mapped_column(String(300), nullable=True)
    certification_standard: Mapped[str | None] = mapped_column(String(200), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # ---- Dates ------------------------------------------------------- #
    issued_date: Mapped[str | None] = mapped_column(String(20), nullable=True)   # ISO date string
    expiry_date: Mapped[str | None] = mapped_column(String(20), nullable=True, index=True)

    # ---- Visibility -------------------------------------------------- #
    # True  → only IDS internal roles can see/download
    # False → customers who pass org scope check can see/download
    is_internal: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)

    # ---- Entity links (all optional; at least one recommended) ------- #
    product_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("products.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    site_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organization_sites.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    rfq_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("rfqs.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    quote_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("quotes.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    order_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("orders.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    # ---- Lifecycle --------------------------------------------------- #
    status: Mapped[str] = mapped_column(
        String(30), default="active", nullable=False, index=True
    )
    archived_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)

    # ---- Relationships ---------------------------------------------- #
    file_object: Mapped["FileObject"] = relationship(
        "FileObject", lazy="select", foreign_keys=[file_object_id]
    )

    # ---- Indexes ----------------------------------------------------- #
    __table_args__ = (
        Index("ix_doc_records_org_type", "organization_id", "document_type"),
        Index("ix_doc_records_product", "product_id"),
        Index("ix_doc_records_expiry", "expiry_date", "status"),
        Index("ix_doc_records_org_status", "organization_id", "status"),
    )
