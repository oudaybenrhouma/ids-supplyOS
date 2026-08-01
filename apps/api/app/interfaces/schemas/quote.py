"""
Quote request/response schemas.

CRITICAL SECURITY RULES:
  - QuotePublicSchema  → customer-safe: NO cost/margin/internal fields
  - QuoteInternalSchema → IDS internal only: adds 🔴 fields
  - Fields NEVER in public schema: unit_cost, line_margin, total_cost,
    gross_margin, internal_notes, ai_draft_data
  - Schema selection is done in the router based on actor.is_ids_internal
"""
from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator, model_validator


# ------------------------------------------------------------------ #
# Quote document (attachment) schema
# ------------------------------------------------------------------ #

class QuoteDocumentSchema(BaseModel):
    id: uuid.UUID
    quote_id: uuid.UUID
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
# Quote item schemas
# ------------------------------------------------------------------ #

class QuoteItemPublicSchema(BaseModel):
    """Customer-safe line item — no cost/margin fields."""
    id: uuid.UUID
    quote_id: uuid.UUID
    rfq_item_id: uuid.UUID | None = None
    product_id: uuid.UUID | None = None
    product_description: str
    quantity: Decimal
    unit_of_measure: str
    unit_price: Decimal
    discount_pct: Decimal
    line_total: Decimal
    sort_order: int
    notes: str | None = None
    created_at: datetime
    model_config = {"from_attributes": True}


class QuoteItemInternalSchema(QuoteItemPublicSchema):
    """IDS-internal line item — adds cost and margin. 🔴 Never send to customers."""
    unit_cost: Decimal | None = None      # 🔴 internal only
    line_margin: Decimal | None = None    # 🔴 internal only


# ------------------------------------------------------------------ #
# Quote schemas (public — customer-safe)
# ------------------------------------------------------------------ #

class QuotePublicSchema(BaseModel):
    """
    Customer-facing quote schema.
    🔴 NEVER includes: total_cost, gross_margin, internal_notes, ai_draft_data.
    """
    id: uuid.UUID
    organization_id: uuid.UUID
    rfq_id: uuid.UUID | None = None
    created_by: uuid.UUID
    approved_by: uuid.UUID | None = None
    reference_number: str
    customer_reference: str | None = None
    status: str
    # Commercial terms
    currency: str
    subtotal: Decimal
    tax_rate: Decimal
    tax_amount: Decimal
    total: Decimal
    payment_terms: str | None = None
    delivery_terms: str | None = None
    delivery_days: int | None = None
    validity_days: int
    notes_to_customer: str | None = None
    # Timestamps
    approved_at: datetime | None = None
    sent_at: datetime | None = None
    expires_at: datetime | None = None
    accepted_at: datetime | None = None
    rejected_at: datetime | None = None
    rejection_reason: str | None = None
    # Relations (customer-filtered)
    items: list[QuoteItemPublicSchema] = []
    documents: list[QuoteDocumentSchema] = []
    ai_draft: bool = False
    created_at: datetime
    updated_at: datetime
    model_config = {"from_attributes": True}


class QuoteInternalSchema(QuotePublicSchema):
    """
    IDS-internal quote schema. Extends public with 🔴 fields.
    """
    total_cost: Decimal | None = None      # 🔴 IDS only
    gross_margin: Decimal | None = None    # 🔴 IDS only
    internal_notes: str | None = None      # 🔴 IDS only
    ai_draft_data: dict | None = None      # 🔴 IDS only
    items: list[QuoteItemInternalSchema] = []  # 🔴 overrides items with internal version
    # Customer acceptance audit
    accepted_by: uuid.UUID | None = None
    acceptance_ip: str | None = None       # 🔴 IDS only


class QuoteListItemSchema(BaseModel):
    """Compact quote for list endpoints (no items/documents)."""
    id: uuid.UUID
    organization_id: uuid.UUID
    rfq_id: uuid.UUID | None = None
    reference_number: str
    customer_reference: str | None = None
    status: str
    currency: str
    subtotal: Decimal
    total: Decimal
    validity_days: int
    created_by: uuid.UUID
    approved_by: uuid.UUID | None = None
    sent_at: datetime | None = None
    expires_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    model_config = {"from_attributes": True}


# ------------------------------------------------------------------ #
# Order schema (placeholder — for accept response)
# ------------------------------------------------------------------ #

class OrderCreatedSchema(BaseModel):
    id: uuid.UUID
    reference_number: str
    status: str
    organization_id: uuid.UUID
    quote_id: uuid.UUID | None = None
    currency: str
    subtotal: Decimal
    total: Decimal
    created_at: datetime
    model_config = {"from_attributes": True}


# ------------------------------------------------------------------ #
# Request schemas — create quote
# ------------------------------------------------------------------ #

class QuoteLineCreateRequest(BaseModel):
    product_description: str = Field(..., min_length=1, max_length=1000)
    quantity: Decimal = Field(..., gt=0)
    unit_price: Decimal = Field(..., ge=0)
    unit_of_measure: str = Field("pcs", max_length=30)
    product_id: uuid.UUID | None = None
    rfq_item_id: uuid.UUID | None = None
    discount_pct: Decimal = Field(Decimal("0"), ge=0, le=1)
    notes: str | None = Field(None, max_length=2000)
    sort_order: int = Field(0, ge=0)
    # Internal-only (IDS users only — ignored when submitted by customer roles)
    unit_cost: Decimal | None = Field(None, ge=0, description="🔴 IDS internal only")
    line_margin: Decimal | None = Field(None, ge=0, le=1, description="🔴 IDS internal only")


class CreateQuoteRequest(BaseModel):
    organization_id: uuid.UUID
    rfq_id: uuid.UUID | None = None
    customer_reference: str | None = Field(None, max_length=200)
    currency: str = Field("TND", max_length=3)
    tax_rate: Decimal = Field(Decimal("0.19"), ge=0, le=1)
    payment_terms: str | None = Field(None, max_length=500)
    delivery_terms: str | None = Field(None, max_length=500)
    delivery_days: int | None = Field(None, ge=0)
    validity_days: int = Field(30, ge=1, le=365)
    notes_to_customer: str | None = Field(None, max_length=5000)
    internal_notes: str | None = Field(None, max_length=5000, description="🔴 IDS internal only")
    lines: list[QuoteLineCreateRequest] | None = None


# ------------------------------------------------------------------ #
# Request schemas — update quote
# ------------------------------------------------------------------ #

class UpdateQuoteRequest(BaseModel):
    customer_reference: str | None = Field(None, max_length=200)
    currency: str | None = Field(None, max_length=3)
    tax_rate: Decimal | None = Field(None, ge=0, le=1)
    payment_terms: str | None = Field(None, max_length=500)
    delivery_terms: str | None = Field(None, max_length=500)
    delivery_days: int | None = Field(None, ge=0)
    validity_days: int | None = Field(None, ge=1, le=365)
    notes_to_customer: str | None = Field(None, max_length=5000)
    internal_notes: str | None = Field(None, max_length=5000)


# ------------------------------------------------------------------ #
# Request schemas — set lines
# ------------------------------------------------------------------ #

class SetQuoteLinesRequest(BaseModel):
    lines: list[QuoteLineCreateRequest] = Field(..., min_length=1)


# ------------------------------------------------------------------ #
# Request schemas — customer actions
# ------------------------------------------------------------------ #

class RejectQuoteRequest(BaseModel):
    reason: str | None = Field(None, max_length=1000)


class CancelQuoteRequest(BaseModel):
    reason: str | None = Field(None, max_length=1000)


# ------------------------------------------------------------------ #
# Response — accept
# ------------------------------------------------------------------ #

class AcceptQuoteResponse(BaseModel):
    quote: QuotePublicSchema
    order: OrderCreatedSchema
    message: str = "Quote accepted. Order created."
