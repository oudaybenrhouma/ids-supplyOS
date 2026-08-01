"""
RFQ request/response schemas.

Security rules:
  - internal_notes NEVER included in customer-facing schemas
  - ai_extraction_data NEVER included in customer-facing schemas
  - RFQPublicSchema omits internal fields
  - RFQInternalSchema adds internal_notes + ai_extraction_data (IDS only)
  - RFQ reference_number is always included (customers track by ref)
"""
from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field, field_validator, model_validator


# ------------------------------------------------------------------ #
# Item schemas
# ------------------------------------------------------------------ #

class RFQItemSchema(BaseModel):
    id: uuid.UUID
    rfq_id: uuid.UUID
    product_id: uuid.UUID | None = None
    product_description: str
    manufacturer_part_number: str | None = None
    quantity: Decimal
    unit_of_measure: str
    target_price: Decimal | None = None
    notes: str | None = None
    sort_order: int
    # AI fields — placeholder for future AI confidence score
    ai_match_confidence: Decimal | None = None
    created_at: datetime
    updated_at: datetime
    model_config = {"from_attributes": True}


# ------------------------------------------------------------------ #
# Document attachment schemas (lightweight — not the full DocumentRecord)
# ------------------------------------------------------------------ #

class RFQDocumentSchema(BaseModel):
    id: uuid.UUID
    rfq_id: uuid.UUID
    document_type: str
    title: str
    file_name: str
    file_size_bytes: int | None = None
    mime_type: str | None = None
    uploaded_by: uuid.UUID | None = None
    created_at: datetime
    model_config = {"from_attributes": True}


# ------------------------------------------------------------------ #
# RFQ schemas (public — customer-safe)
# ------------------------------------------------------------------ #

class RFQPublicSchema(BaseModel):
    """Customer-facing RFQ schema. Never includes internal_notes or AI data."""
    id: uuid.UUID
    organization_id: uuid.UUID
    site_id: uuid.UUID | None = None
    created_by: uuid.UUID
    assigned_to: uuid.UUID | None = None
    reference_number: str
    customer_reference: str | None = None
    status: str
    subject: str
    description: str | None = None
    required_delivery_date: datetime | None = None
    delivery_address: str | None = None
    special_requirements: str | None = None
    submitted_at: datetime | None = None
    reviewed_at: datetime | None = None
    quoted_at: datetime | None = None
    closed_at: datetime | None = None
    ai_extracted: bool
    items: list[RFQItemSchema] = []
    documents: list[RFQDocumentSchema] = []
    created_at: datetime
    updated_at: datetime
    model_config = {"from_attributes": True}


class RFQInternalSchema(RFQPublicSchema):
    """
    IDS-internal RFQ schema. Extends public with:
      - internal_notes    (🔴 never expose to customer)
      - ai_extraction_data (🔴 never expose to customer)
    """
    internal_notes: str | None = None          # 🔴 IDS only
    ai_extraction_data: dict | None = None     # 🔴 IDS only


class RFQListItemSchema(BaseModel):
    """Compact RFQ representation for list endpoints (no items/documents)."""
    id: uuid.UUID
    organization_id: uuid.UUID
    reference_number: str
    customer_reference: str | None = None
    status: str
    subject: str
    site_id: uuid.UUID | None = None
    created_by: uuid.UUID
    assigned_to: uuid.UUID | None = None
    submitted_at: datetime | None = None
    required_delivery_date: datetime | None = None
    created_at: datetime
    updated_at: datetime
    model_config = {"from_attributes": True}


# ------------------------------------------------------------------ #
# Request schemas — create
# ------------------------------------------------------------------ #

class RFQItemCreateRequest(BaseModel):
    product_description: str = Field(..., min_length=1, max_length=1000)
    quantity: Decimal = Field(..., gt=0, decimal_places=4)
    unit_of_measure: str = Field("pcs", max_length=30)
    product_id: uuid.UUID | None = None
    manufacturer_part_number: str | None = Field(None, max_length=200)
    target_price: Decimal | None = Field(None, ge=0, decimal_places=4)
    notes: str | None = Field(None, max_length=2000)
    sort_order: int = Field(0, ge=0)

    @field_validator("quantity")
    @classmethod
    def quantity_positive(cls, v: Decimal) -> Decimal:
        if v <= Decimal("0"):
            raise ValueError("Quantity must be greater than 0")
        return v


class CreateRFQRequest(BaseModel):
    subject: str = Field(..., min_length=3, max_length=500)
    organization_id: uuid.UUID
    site_id: uuid.UUID | None = None
    customer_reference: str | None = Field(None, max_length=200)
    description: str | None = Field(None, max_length=5000)
    required_delivery_date: datetime | None = None
    delivery_address: str | None = Field(None, max_length=1000)
    special_requirements: str | None = Field(None, max_length=2000)
    items: list[RFQItemCreateRequest] | None = None

    @field_validator("items")
    @classmethod
    def items_not_empty_if_provided(
        cls, v: list[RFQItemCreateRequest] | None
    ) -> list[RFQItemCreateRequest] | None:
        if v is not None and len(v) == 0:
            raise ValueError("If items is provided it must contain at least one entry")
        return v


# ------------------------------------------------------------------ #
# Request schemas — update draft
# ------------------------------------------------------------------ #

class UpdateRFQRequest(BaseModel):
    subject: str | None = Field(None, min_length=3, max_length=500)
    site_id: uuid.UUID | None = None
    customer_reference: str | None = Field(None, max_length=200)
    description: str | None = Field(None, max_length=5000)
    required_delivery_date: datetime | None = None
    delivery_address: str | None = Field(None, max_length=1000)
    special_requirements: str | None = Field(None, max_length=2000)

    def has_updates(self) -> bool:
        return any(v is not None for v in self.model_dump().values())


# ------------------------------------------------------------------ #
# Request schemas — set items
# ------------------------------------------------------------------ #

class SetRFQItemsRequest(BaseModel):
    items: list[RFQItemCreateRequest] = Field(..., min_length=1)


# ------------------------------------------------------------------ #
# Request schemas — status / assign
# ------------------------------------------------------------------ #

class UpdateRFQStatusRequest(BaseModel):
    status: str = Field(
        ...,
        description="Target status. Allowed: submitted, in_review, quoted, converted, cancelled",
    )
    internal_notes: str | None = Field(None, max_length=5000)

    @field_validator("status")
    @classmethod
    def status_valid(cls, v: str) -> str:
        from app.domain.enums import RFQStatus
        valid = {s.value for s in RFQStatus}
        if v not in valid:
            raise ValueError(f"Invalid status {v!r}. Valid values: {sorted(valid)}")
        return v


class AssignRFQRequest(BaseModel):
    assignee_id: uuid.UUID | None = Field(
        None,
        description="UUID of the IDS user to assign. Pass null to unassign.",
    )


class CancelRFQRequest(BaseModel):
    reason: str | None = Field(None, max_length=1000)


# ------------------------------------------------------------------ #
# Request schemas — attach document
# ------------------------------------------------------------------ #

class AttachRFQDocumentRequest(BaseModel):
    document_type: str = Field(..., max_length=50)
    title: str = Field(..., min_length=1, max_length=500)
    file_key: str = Field(..., max_length=500)
    file_name: str = Field(..., max_length=500)
    file_size_bytes: int | None = Field(None, ge=0)
    mime_type: str | None = Field(None, max_length=100)

    @field_validator("document_type")
    @classmethod
    def validate_doc_type(cls, v: str) -> str:
        from app.domain.enums import DocumentType
        valid = {e.value for e in DocumentType}
        if v not in valid:
            raise ValueError(f"Invalid document_type {v!r}. Valid: {sorted(valid)}")
        return v
