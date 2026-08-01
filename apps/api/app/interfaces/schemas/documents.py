"""
Document and file request/response schemas.

Security rules:
  - DownloadURLResponse only contains the pre-signed URL and its TTL —
    never the raw bucket name or storage key.
  - FileObjectSchema is returned to IDS internal users only.
  - DocumentRecordSchema is customer-safe (no bucket/key fields).
  - is_internal field is only meaningful to IDS internal users (customers
    will never receive is_internal=True documents anyway, so the field
    is included for transparency in internal views).
"""
from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field, field_validator


# ------------------------------------------------------------------ #
# File object schema (IDS internal only)
# ------------------------------------------------------------------ #

class FileObjectSchema(BaseModel):
    """Returned to IDS internal users — contains storage coordinates."""
    id: uuid.UUID
    organization_id: uuid.UUID | None = None
    bucket: str
    storage_key: str
    original_filename: str
    mime_type: str
    size_bytes: int
    is_deleted: bool
    deleted_at: datetime | None = None
    uploaded_by: uuid.UUID | None = None
    checksum_sha256: str | None = None
    created_at: datetime
    updated_at: datetime
    model_config = {"from_attributes": True}


# ------------------------------------------------------------------ #
# Document record schema (customer-safe)
# ------------------------------------------------------------------ #

class DocumentRecordSchema(BaseModel):
    """
    Customer-safe document metadata.

    Does NOT include bucket, storage_key, or checksum.
    Use DownloadURLResponse to get a time-limited download URL.
    """
    id: uuid.UUID
    organization_id: uuid.UUID | None = None
    document_type: str
    title: str
    language: str
    version: str | None = None
    reference_number: str | None = None
    issuing_body: str | None = None
    certification_standard: str | None = None
    notes: str | None = None
    issued_date: str | None = None
    expiry_date: str | None = None
    is_internal: bool
    status: str
    # Entity links
    product_id: uuid.UUID | None = None
    site_id: uuid.UUID | None = None
    rfq_id: uuid.UUID | None = None
    quote_id: uuid.UUID | None = None
    order_id: uuid.UUID | None = None
    # File metadata (size and MIME — not storage path)
    file_id: uuid.UUID
    mime_type: str = ""
    size_bytes: int = 0
    original_filename: str = ""

    created_at: datetime
    updated_at: datetime
    model_config = {"from_attributes": True}

    @classmethod
    def from_record_and_file(
        cls,
        record: object,
        file_obj: object,
    ) -> "DocumentRecordSchema":
        """Construct from a DocumentRecord + FileObject ORM pair (duck-typed)."""
        return cls(
            id=record.id,
            organization_id=record.organization_id,
            document_type=record.document_type,
            title=record.title,
            language=record.language,
            version=record.version,
            reference_number=record.reference_number,
            issuing_body=record.issuing_body,
            certification_standard=record.certification_standard,
            notes=record.notes,
            issued_date=record.issued_date,
            expiry_date=record.expiry_date,
            is_internal=record.is_internal,
            status=record.status,
            product_id=record.product_id,
            site_id=record.site_id,
            rfq_id=record.rfq_id,
            quote_id=record.quote_id,
            order_id=record.order_id,
            file_id=file_obj.id,
            mime_type=file_obj.mime_type,
            size_bytes=file_obj.size_bytes,
            original_filename=file_obj.original_filename,
            created_at=record.created_at,
            updated_at=record.updated_at,
        )


# ------------------------------------------------------------------ #
# Upload request (multipart form)
# ------------------------------------------------------------------ #

class UploadDocumentRequest(BaseModel):
    """
    Metadata fields that accompany a multipart file upload.
    Submitted as form fields alongside the file binary.
    """
    document_type: str = Field(
        ...,
        description=(
            "Document type. One of: datasheet, certificate, safety_data_sheet, "
            "manual, compliance_report, test_report, declaration_of_conformity, "
            "calibration_certificate, invoice, delivery_note, quote_document, "
            "rfq_document, other"
        ),
    )
    title: str = Field(..., min_length=2, max_length=500)
    language: str = Field("fr", min_length=2, max_length=5)
    version: str | None = Field(None, max_length=50)
    reference_number: str | None = Field(None, max_length=200)
    issuing_body: str | None = Field(None, max_length=300)
    certification_standard: str | None = Field(None, max_length=200)
    notes: str | None = Field(None, max_length=2000)
    issued_date: str | None = Field(None, description="ISO date YYYY-MM-DD")
    expiry_date: str | None = Field(None, description="ISO date YYYY-MM-DD")
    is_internal: bool = Field(
        False,
        description="True = IDS internal only (ignored if caller is a customer)",
    )
    # Entity links
    product_id: uuid.UUID | None = None
    site_id: uuid.UUID | None = None
    rfq_id: uuid.UUID | None = None
    quote_id: uuid.UUID | None = None
    order_id: uuid.UUID | None = None

    @field_validator("document_type")
    @classmethod
    def validate_document_type(cls, v: str) -> str:
        from app.domain.enums import DocumentType
        valid = {e.value for e in DocumentType}
        if v not in valid:
            raise ValueError(f"Invalid document_type {v!r}. Valid: {sorted(valid)}")
        return v

    @field_validator("issued_date", "expiry_date", mode="before")
    @classmethod
    def validate_date(cls, v: str | None) -> str | None:
        if v is None:
            return v
        import re
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", v):
            raise ValueError("Date must be in YYYY-MM-DD format")
        return v


# ------------------------------------------------------------------ #
# Download URL response
# ------------------------------------------------------------------ #

class DownloadURLResponse(BaseModel):
    """Pre-signed download URL — never expose raw storage bucket URL."""
    document_id: uuid.UUID
    download_url: str
    expires_in_seconds: int
    filename: str


# ------------------------------------------------------------------ #
# Archive response
# ------------------------------------------------------------------ #

class ArchiveDocumentResponse(BaseModel):
    id: uuid.UUID
    status: str
    archived: bool
    model_config = {"from_attributes": True}


# ------------------------------------------------------------------ #
# Upload response
# ------------------------------------------------------------------ #

class UploadDocumentResponse(BaseModel):
    document: DocumentRecordSchema
    message: str = "Document uploaded successfully"
