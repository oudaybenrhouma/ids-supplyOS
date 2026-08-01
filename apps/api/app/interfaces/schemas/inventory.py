"""
Managed Inventory request/response schemas.
All fields are customer-safe — no IDS internal cost/margin here.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator


# ------------------------------------------------------------------ #
# Location schemas
# ------------------------------------------------------------------ #

class InventoryLocationSchema(BaseModel):
    id: uuid.UUID
    organization_id: uuid.UUID
    site_id: uuid.UUID
    name: str
    location_code: str | None = None
    description: str | None = None
    location_type: str | None = None
    status: str
    managed_by_user_id: uuid.UUID | None = None
    notes: str | None = None
    created_by: uuid.UUID | None = None
    created_at: datetime
    updated_at: datetime
    model_config = {"from_attributes": True}


class CreateLocationRequest(BaseModel):
    organization_id: uuid.UUID
    site_id: uuid.UUID
    name: str = Field(..., min_length=1, max_length=300)
    location_code: str | None = Field(None, max_length=50)
    description: str | None = Field(None, max_length=2000)
    location_type: str | None = Field(None, max_length=100)
    managed_by_user_id: uuid.UUID | None = None
    notes: str | None = Field(None, max_length=2000)


class UpdateLocationRequest(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=300)
    location_code: str | None = Field(None, max_length=50)
    description: str | None = Field(None, max_length=2000)
    location_type: str | None = Field(None, max_length=100)
    status: str | None = None
    managed_by_user_id: uuid.UUID | None = None
    notes: str | None = Field(None, max_length=2000)

    @field_validator("status")
    @classmethod
    def status_valid(cls, v: str | None) -> str | None:
        if v is None:
            return v
        from app.domain.enums import ManagedInventoryStatus
        valid = {s.value for s in ManagedInventoryStatus}
        if v not in valid:
            raise ValueError(f"Invalid status {v!r}. Valid: {sorted(valid)}")
        return v


# ------------------------------------------------------------------ #
# Item schemas
# ------------------------------------------------------------------ #

class InventoryItemSchema(BaseModel):
    id: uuid.UUID
    location_id: uuid.UUID
    organization_id: uuid.UUID
    product_id: uuid.UUID
    current_quantity: Decimal
    min_quantity: Decimal
    max_quantity: Decimal
    unit_of_measure: str
    reorder_point: Decimal | None = None
    reorder_quantity: Decimal | None = None
    is_active: bool
    is_low_stock: bool = False
    quantity_to_reorder: Decimal = Decimal("0")
    last_count_at: datetime | None = None
    last_count_by: uuid.UUID | None = None
    notes: str | None = None
    created_at: datetime
    updated_at: datetime
    model_config = {"from_attributes": True}

    @classmethod
    def from_orm_computed(cls, item: object) -> "InventoryItemSchema":
        from app.infrastructure.database.models.inventory import InventoryItem
        assert isinstance(item, InventoryItem)
        return cls(
            id=item.id,
            location_id=item.location_id,
            organization_id=item.organization_id,
            product_id=item.product_id,
            current_quantity=item.current_quantity,
            min_quantity=item.min_quantity,
            max_quantity=item.max_quantity,
            unit_of_measure=item.unit_of_measure,
            reorder_point=item.reorder_point,
            reorder_quantity=item.reorder_quantity,
            is_active=item.is_active,
            is_low_stock=item.is_low_stock,
            quantity_to_reorder=item.quantity_to_reorder,
            last_count_at=item.last_count_at,
            last_count_by=item.last_count_by,
            notes=item.notes,
            created_at=item.created_at,
            updated_at=item.updated_at,
        )


class AddItemRequest(BaseModel):
    location_id: uuid.UUID
    organization_id: uuid.UUID
    product_id: uuid.UUID
    min_quantity: Decimal = Field(..., ge=0)
    max_quantity: Decimal = Field(..., ge=0)
    unit_of_measure: str = Field("pcs", max_length=30)
    current_quantity: Decimal = Field(Decimal("0"), ge=0)
    reorder_point: Decimal | None = Field(None, ge=0)
    reorder_quantity: Decimal | None = Field(None, ge=0)
    notes: str | None = Field(None, max_length=2000)

    @field_validator("max_quantity")
    @classmethod
    def max_gte_min(cls, v: Decimal, info: object) -> Decimal:
        # Cross-field validation is done in the service for simplicity
        return v


class UpdateItemRequest(BaseModel):
    min_quantity: Decimal | None = Field(None, ge=0)
    max_quantity: Decimal | None = Field(None, ge=0)
    reorder_point: Decimal | None = Field(None, ge=0)
    reorder_quantity: Decimal | None = Field(None, ge=0)
    unit_of_measure: str | None = Field(None, max_length=30)
    is_active: bool | None = None
    notes: str | None = Field(None, max_length=2000)


class StockCountRequest(BaseModel):
    new_quantity: Decimal = Field(..., ge=0, description="Physical count result — must be >= 0")
    notes: str | None = Field(None, max_length=1000)


# ------------------------------------------------------------------ #
# Consumption event schemas
# ------------------------------------------------------------------ #

class ConsumptionEventSchema(BaseModel):
    id: uuid.UUID
    inventory_item_id: uuid.UUID
    organization_id: uuid.UUID
    quantity_consumed: Decimal
    quantity_before: Decimal
    quantity_after: Decimal
    event_type: str
    recorded_by: uuid.UUID | None = None
    notes: str | None = None
    reference_id: str | None = None
    reference_type: str | None = None
    consumed_at: datetime
    created_at: datetime
    model_config = {"from_attributes": True}


class RecordConsumptionRequest(BaseModel):
    quantity: Decimal = Field(
        ..., gt=0, description="Always positive. Use event_type=return to add back to stock."
    )
    event_type: str = Field(
        "consumption",
        description="One of: consumption, adjustment, count_correction, return",
    )
    notes: str | None = Field(None, max_length=1000)
    reference_id: str | None = Field(None, max_length=200)
    reference_type: str | None = Field(None, max_length=50)

    @field_validator("event_type")
    @classmethod
    def event_type_valid(cls, v: str) -> str:
        valid = {"consumption", "adjustment", "count_correction", "return"}
        if v not in valid:
            raise ValueError(f"Invalid event_type {v!r}. Valid: {sorted(valid)}")
        return v


# ------------------------------------------------------------------ #
# Replenishment schemas
# ------------------------------------------------------------------ #

class ReplenishmentLineItemSchema(BaseModel):
    inventory_item_id: uuid.UUID
    product_id: uuid.UUID
    location_id: uuid.UUID
    current_quantity: Decimal
    min_quantity: Decimal
    max_quantity: Decimal
    reorder_quantity: Decimal
    unit_of_measure: str


class ReplenishmentOrderSchema(BaseModel):
    id: uuid.UUID
    organization_id: uuid.UUID
    location_id: uuid.UUID | None = None
    rfq_id: uuid.UUID | None = None
    status: str
    item_count: int
    notes: str | None = None
    generated_by: uuid.UUID | None = None
    generated_at: datetime | None = None
    submitted_at: datetime | None = None
    fulfilled_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    model_config = {"from_attributes": True}


class GenerateReplenishmentResponse(BaseModel):
    order: ReplenishmentOrderSchema
    lines: list[ReplenishmentLineItemSchema]
    message: str = "Replenishment recommendation generated"


# ------------------------------------------------------------------ #
# Stock count response
# ------------------------------------------------------------------ #

class StockCountResponse(BaseModel):
    item: InventoryItemSchema
    event: ConsumptionEventSchema
    message: str = "Stock count recorded"


class RecordConsumptionResponse(BaseModel):
    item: InventoryItemSchema
    event: ConsumptionEventSchema
    low_stock_alert: bool = False
    message: str = "Consumption recorded"
