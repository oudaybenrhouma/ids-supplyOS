"""
Compliance module request/response schemas.

All fields are customer-safe — no internal IDS notes here.
The ComplianceItem model itself doesn't have an internal_notes field.
"""
from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, Field, field_validator, model_validator


# ------------------------------------------------------------------ #
# Customer Asset schemas
# ------------------------------------------------------------------ #

class CustomerAssetSchema(BaseModel):
    id: uuid.UUID
    organization_id: uuid.UUID
    site_id: uuid.UUID | None = None
    product_id: uuid.UUID | None = None
    name: str
    asset_code: str | None = None
    asset_type: str
    description: str | None = None
    manufacturer: str | None = None
    model_number: str | None = None
    serial_number: str | None = None
    location_detail: str | None = None
    is_active: bool
    commissioned_date: date | None = None
    decommissioned_date: date | None = None
    notes: str | None = None
    created_by: uuid.UUID | None = None
    created_at: datetime
    updated_at: datetime
    model_config = {"from_attributes": True}


class CreateAssetRequest(BaseModel):
    organization_id: uuid.UUID
    name: str = Field(..., min_length=1, max_length=300)
    asset_type: str = Field(..., min_length=1, max_length=100)
    site_id: uuid.UUID | None = None
    product_id: uuid.UUID | None = None
    asset_code: str | None = Field(None, max_length=100)
    description: str | None = Field(None, max_length=2000)
    manufacturer: str | None = Field(None, max_length=200)
    model_number: str | None = Field(None, max_length=200)
    serial_number: str | None = Field(None, max_length=200)
    location_detail: str | None = Field(None, max_length=500)
    commissioned_date: date | None = None
    notes: str | None = Field(None, max_length=5000)


class UpdateAssetRequest(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=300)
    asset_type: str | None = Field(None, min_length=1, max_length=100)
    site_id: uuid.UUID | None = None
    asset_code: str | None = Field(None, max_length=100)
    description: str | None = Field(None, max_length=2000)
    manufacturer: str | None = Field(None, max_length=200)
    model_number: str | None = Field(None, max_length=200)
    serial_number: str | None = Field(None, max_length=200)
    location_detail: str | None = Field(None, max_length=500)
    commissioned_date: date | None = None
    decommissioned_date: date | None = None
    is_active: bool | None = None
    notes: str | None = Field(None, max_length=5000)


# ------------------------------------------------------------------ #
# Compliance Item schemas
# ------------------------------------------------------------------ #

class ComplianceItemSchema(BaseModel):
    id: uuid.UUID
    organization_id: uuid.UUID
    asset_id: uuid.UUID | None = None
    site_id: uuid.UUID | None = None
    product_id: uuid.UUID | None = None
    order_id: uuid.UUID | None = None
    requirement_type: str
    category: str | None = None
    title: str
    reference_number: str | None = None
    issuing_body: str | None = None
    standard: str | None = None
    description: str | None = None
    status: str
    issued_date: date | None = None
    expiry_date: date | None = None
    renewal_frequency_days: int | None = None
    renewal_reminder_days: int
    # Document link
    has_document: bool = False
    document_file_name: str | None = None
    document_mime_type: str | None = None
    document_file_size_bytes: int | None = None
    # Computed
    days_until_expiry: int | None = None
    notes: str | None = None
    created_by: uuid.UUID | None = None
    reviewed_by: uuid.UUID | None = None
    reviewed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    model_config = {"from_attributes": True}

    @classmethod
    def from_orm_with_computed(cls, item: Any) -> "ComplianceItemSchema":
        from app.application.services.compliance_service import compute_days_until_expiry
        return cls(
            id=item.id,
            organization_id=item.organization_id,
            asset_id=item.asset_id,
            site_id=item.site_id,
            product_id=item.product_id,
            order_id=item.order_id,
            requirement_type=item.requirement_type,
            category=item.category,
            title=item.title,
            reference_number=item.reference_number,
            issuing_body=item.issuing_body,
            standard=item.standard,
            description=item.description,
            status=item.status,
            issued_date=item.issued_date,
            expiry_date=item.expiry_date,
            renewal_frequency_days=item.renewal_frequency_days,
            renewal_reminder_days=item.renewal_reminder_days,
            has_document=item.document_file_key is not None,
            document_file_name=item.document_file_name,
            document_mime_type=item.document_mime_type,
            document_file_size_bytes=item.document_file_size_bytes,
            days_until_expiry=compute_days_until_expiry(item.expiry_date),
            notes=item.notes,
            created_by=item.created_by,
            reviewed_by=item.reviewed_by,
            reviewed_at=item.reviewed_at,
            created_at=item.created_at,
            updated_at=item.updated_at,
        )


class CreateComplianceItemRequest(BaseModel):
    organization_id: uuid.UUID
    requirement_type: str = Field(..., min_length=1, max_length=100)
    title: str = Field(..., min_length=2, max_length=500)
    asset_id: uuid.UUID | None = None
    site_id: uuid.UUID | None = None
    product_id: uuid.UUID | None = None
    order_id: uuid.UUID | None = None
    category: str | None = Field(None, max_length=100)
    reference_number: str | None = Field(None, max_length=200)
    issuing_body: str | None = Field(None, max_length=300)
    standard: str | None = Field(None, max_length=200)
    description: str | None = Field(None, max_length=5000)
    issued_date: date | None = None
    expiry_date: date | None = None
    renewal_frequency_days: int | None = Field(None, ge=1)
    renewal_reminder_days: int = Field(30, ge=1, le=365)
    notes: str | None = Field(None, max_length=5000)

    @field_validator("expiry_date")
    @classmethod
    def expiry_not_in_past_on_create(cls, v: date | None) -> date | None:
        # Allow past dates — items can be created for historical records
        return v


class UpdateComplianceItemRequest(BaseModel):
    title: str | None = Field(None, min_length=2, max_length=500)
    requirement_type: str | None = Field(None, min_length=1, max_length=100)
    category: str | None = Field(None, max_length=100)
    reference_number: str | None = Field(None, max_length=200)
    issuing_body: str | None = Field(None, max_length=300)
    standard: str | None = Field(None, max_length=200)
    description: str | None = Field(None, max_length=5000)
    issued_date: date | None = None
    expiry_date: date | None = None
    renewal_frequency_days: int | None = Field(None, ge=1)
    renewal_reminder_days: int | None = Field(None, ge=1, le=365)
    status: str | None = None
    notes: str | None = Field(None, max_length=5000)

    @field_validator("status")
    @classmethod
    def status_valid(cls, v: str | None) -> str | None:
        if v is None:
            return v
        from app.domain.enums import DocumentStatus
        valid = {s.value for s in DocumentStatus}
        if v not in valid:
            raise ValueError(f"Invalid status {v!r}. Valid: {sorted(valid)}")
        return v


# ------------------------------------------------------------------ #
# Link document request
# ------------------------------------------------------------------ #

class LinkDocumentRequest(BaseModel):
    document_file_key: str = Field(..., min_length=1, max_length=500)
    document_file_name: str = Field(..., min_length=1, max_length=500)
    document_mime_type: str | None = Field(None, max_length=100)
    document_file_size_bytes: int | None = Field(None, ge=0)


# ------------------------------------------------------------------ #
# Compliance Event schemas
# ------------------------------------------------------------------ #

class ComplianceEventSchema(BaseModel):
    id: uuid.UUID
    compliance_item_id: uuid.UUID
    event_type: str
    description: str | None = None
    actor_user_id: uuid.UUID | None = None
    is_completed: bool
    completed_at: datetime | None = None
    completed_by: uuid.UUID | None = None
    due_date: date | None = None
    created_at: datetime
    model_config = {"from_attributes": True}


class CreateEventRequest(BaseModel):
    event_type: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="e.g. reminder_created, renewal_submitted, reviewed",
    )
    description: str | None = Field(None, max_length=2000)
    due_date: date | None = None
    metadata: dict | None = None


# ------------------------------------------------------------------ #
# Expiry dashboard schemas
# ------------------------------------------------------------------ #

class ExpirySummarySchema(BaseModel):
    organization_id: uuid.UUID
    as_of_date: date
    expired_count: int
    expiring_30_count: int
    expiring_60_count: int
    expiring_90_count: int
    total_at_risk: int
    expired: list[ComplianceItemSchema] = []
    expiring_30: list[ComplianceItemSchema] = []
    expiring_60: list[ComplianceItemSchema] = []
    expiring_90: list[ComplianceItemSchema] = []


# ------------------------------------------------------------------ #
# Audit-pack schema
# ------------------------------------------------------------------ #

class AuditPackEntrySchema(BaseModel):
    compliance_item_id: uuid.UUID
    title: str
    requirement_type: str
    standard: str | None = None
    status: str
    expiry_date: date | None = None
    days_until_expiry: int | None = None
    has_document: bool
    document_file_name: str | None = None
    asset_id: uuid.UUID | None = None
    site_id: uuid.UUID | None = None


class AuditPackResponse(BaseModel):
    organization_id: uuid.UUID
    generated_at: datetime
    entry_count: int
    entries: list[AuditPackEntrySchema] = []
