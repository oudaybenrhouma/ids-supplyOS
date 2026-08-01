"""
Order request/response schemas.

Security rules:
  - OrderPublicSchema  → customer-safe: NO internal_notes, NO erp fields
  - OrderInternalSchema → IDS internal only: adds 🔴 fields
  - OrderEvent.is_customer_visible=False events filtered in router for customers
  - OrderDocument.is_customer_visible=False docs filtered in router for customers
"""
from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator


# ------------------------------------------------------------------ #
# Order item schema (same for public/internal — no cost fields here)
# ------------------------------------------------------------------ #

class OrderItemSchema(BaseModel):
    id: uuid.UUID
    order_id: uuid.UUID
    product_id: uuid.UUID | None = None
    quote_item_id: uuid.UUID | None = None
    product_description: str
    quantity: Decimal
    quantity_shipped: Decimal
    unit_of_measure: str
    unit_price: Decimal
    line_total: Decimal
    sort_order: int
    created_at: datetime
    model_config = {"from_attributes": True}


# ------------------------------------------------------------------ #
# Order event schema
# ------------------------------------------------------------------ #

class OrderEventSchema(BaseModel):
    id: uuid.UUID
    order_id: uuid.UUID
    event_type: str
    description: str | None = None
    actor_user_id: uuid.UUID | None = None
    is_customer_visible: bool
    created_at: datetime
    model_config = {"from_attributes": True}


# ------------------------------------------------------------------ #
# Order document schema
# ------------------------------------------------------------------ #

class OrderDocumentSchema(BaseModel):
    id: uuid.UUID
    order_id: uuid.UUID
    document_type: str
    title: str
    file_name: str
    file_size_bytes: int | None = None
    mime_type: str | None = None
    is_customer_visible: bool
    uploaded_by: uuid.UUID | None = None
    created_at: datetime
    model_config = {"from_attributes": True}


# ------------------------------------------------------------------ #
# Order — public (customer-safe)
# ------------------------------------------------------------------ #

class OrderPublicSchema(BaseModel):
    """
    Customer-facing order schema.
    🔴 NEVER includes: internal_notes, erp_order_id, erp_synced_at,
       erp_sync_status, managed_by.
    Events and documents are pre-filtered to is_customer_visible=True
    before this schema is populated.
    """
    id: uuid.UUID
    organization_id: uuid.UUID
    quote_id: uuid.UUID | None = None
    created_by: uuid.UUID
    reference_number: str
    customer_po_number: str | None = None
    status: str
    currency: str
    subtotal: Decimal
    tax_amount: Decimal
    total: Decimal
    delivery_address: str | None = None
    requested_delivery_date: datetime | None = None
    confirmed_delivery_date: datetime | None = None
    actual_delivery_date: datetime | None = None
    tracking_number: str | None = None
    carrier: str | None = None
    notes: str | None = None
    confirmed_at: datetime | None = None
    shipped_at: datetime | None = None
    delivered_at: datetime | None = None
    cancelled_at: datetime | None = None
    # Relations (pre-filtered for customers)
    items: list[OrderItemSchema] = []
    events: list[OrderEventSchema] = []
    documents: list[OrderDocumentSchema] = []
    created_at: datetime
    updated_at: datetime
    model_config = {"from_attributes": True}


class OrderInternalSchema(OrderPublicSchema):
    """IDS-internal order schema. Extends public with 🔴 fields."""
    internal_notes: str | None = None     # 🔴 IDS only
    managed_by: uuid.UUID | None = None   # 🔴 IDS only
    erp_order_id: str | None = None       # 🔴 IDS only
    erp_synced_at: datetime | None = None # 🔴 IDS only
    erp_sync_status: str | None = None    # 🔴 IDS only


class OrderListItemSchema(BaseModel):
    """Compact order for list endpoints (no items/events/documents)."""
    id: uuid.UUID
    organization_id: uuid.UUID
    reference_number: str
    customer_po_number: str | None = None
    quote_id: uuid.UUID | None = None
    status: str
    currency: str
    total: Decimal
    tracking_number: str | None = None
    carrier: str | None = None
    confirmed_at: datetime | None = None
    shipped_at: datetime | None = None
    delivered_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    model_config = {"from_attributes": True}


# ------------------------------------------------------------------ #
# Request schemas — create order
# ------------------------------------------------------------------ #

class CreateOrderFromQuoteRequest(BaseModel):
    quote_id: uuid.UUID
    customer_po_number: str | None = Field(None, max_length=200)
    delivery_address: str | None = Field(None, max_length=1000)
    requested_delivery_date: datetime | None = None


# ------------------------------------------------------------------ #
# Request schemas — update status
# ------------------------------------------------------------------ #

class UpdateOrderStatusRequest(BaseModel):
    status: str = Field(
        ...,
        description=(
            "Target status. Allowed transitions: "
            "pending→confirmed, confirmed→processing, "
            "processing→partially_shipped|shipped, "
            "partially_shipped→shipped|delivered, shipped→delivered. "
            "Any non-terminal can go to cancelled."
        ),
    )
    internal_notes: str | None = Field(None, max_length=5000)
    confirmed_delivery_date: datetime | None = None
    tracking_number: str | None = Field(None, max_length=200)
    carrier: str | None = Field(None, max_length=100)
    event_description: str | None = Field(None, max_length=1000)
    is_event_customer_visible: bool = Field(True)

    @field_validator("status")
    @classmethod
    def status_valid(cls, v: str) -> str:
        from app.domain.enums import OrderStatus
        valid = {s.value for s in OrderStatus}
        if v not in valid:
            raise ValueError(f"Invalid status {v!r}. Valid: {sorted(valid)}")
        return v


# ------------------------------------------------------------------ #
# Request schemas — set ERP reference
# ------------------------------------------------------------------ #

class SetERPReferenceRequest(BaseModel):
    erp_order_id: str = Field(..., min_length=1, max_length=100)
    erp_sync_status: str = Field("synced", max_length=30)

    @field_validator("erp_sync_status")
    @classmethod
    def status_valid(cls, v: str) -> str:
        valid = {"pending", "synced", "failed"}
        if v not in valid:
            raise ValueError(f"erp_sync_status must be one of: {sorted(valid)}")
        return v


# ------------------------------------------------------------------ #
# Request schemas — attach document
# ------------------------------------------------------------------ #

class AttachOrderDocumentRequest(BaseModel):
    document_type: str = Field(..., max_length=50)
    title: str = Field(..., min_length=1, max_length=500)
    file_key: str = Field(..., max_length=500)
    file_name: str = Field(..., max_length=500)
    file_size_bytes: int | None = Field(None, ge=0)
    mime_type: str | None = Field(None, max_length=100)
    is_customer_visible: bool = Field(True)

    @field_validator("document_type")
    @classmethod
    def doc_type_valid(cls, v: str) -> str:
        from app.domain.enums import DocumentType
        valid = {e.value for e in DocumentType}
        if v not in valid:
            raise ValueError(f"Invalid document_type {v!r}. Valid: {sorted(valid)}")
        return v
