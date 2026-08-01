"""
Product catalogue request/response schemas.

Security rules:
  - ProductPublicSchema  → customer-safe (no cost/margin/supplier fields)
  - ProductInternalSchema → IDS internal (adds 🔴 fields)
  - Schema variants are selected in the router based on caller role
"""
from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field, field_validator, model_validator


# ------------------------------------------------------------------ #
# Brand schemas
# ------------------------------------------------------------------ #

class BrandSchema(BaseModel):
    id: uuid.UUID
    name: str
    slug: str
    logo_url: str | None = None
    website: str | None = None
    country_of_origin: str | None = None
    is_active: bool
    created_at: datetime
    updated_at: datetime
    model_config = {"from_attributes": True}


class CreateBrandRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    logo_url: str | None = Field(None, max_length=500)
    website: str | None = Field(None, max_length=255)
    country_of_origin: str | None = Field(None, min_length=2, max_length=3)


class UpdateBrandRequest(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=200)
    logo_url: str | None = None
    website: str | None = Field(None, max_length=255)
    country_of_origin: str | None = Field(None, min_length=2, max_length=3)
    is_active: bool | None = None

    def to_update_dict(self) -> dict:
        return {k: v for k, v in self.model_dump().items() if v is not None}


# ------------------------------------------------------------------ #
# Category schemas
# ------------------------------------------------------------------ #

class CategorySchema(BaseModel):
    id: uuid.UUID
    name: str
    slug: str
    description: str | None = None
    parent_id: uuid.UUID | None = None
    sort_order: int
    is_active: bool
    created_at: datetime
    model_config = {"from_attributes": True}


class CategoryTreeSchema(CategorySchema):
    """Category with children — used for the full hierarchy endpoint."""
    children: list["CategoryTreeSchema"] = []
    model_config = {"from_attributes": True}


CategoryTreeSchema.model_rebuild()


class CreateCategoryRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=200)
    parent_id: uuid.UUID | None = None
    description: str | None = None
    sort_order: int = Field(default=0, ge=0)


class UpdateCategoryRequest(BaseModel):
    name: str | None = Field(None, min_length=2, max_length=200)
    description: str | None = None
    sort_order: int | None = Field(None, ge=0)
    is_active: bool | None = None

    def to_update_dict(self) -> dict:
        return {k: v for k, v in self.model_dump().items() if v is not None}


# ------------------------------------------------------------------ #
# Product spec schemas
# ------------------------------------------------------------------ #

class ProductSpecSchema(BaseModel):
    id: uuid.UUID
    product_id: uuid.UUID
    spec_name: str
    spec_value: str
    spec_unit: str | None = None
    sort_order: int
    model_config = {"from_attributes": True}


class ProductSpecInput(BaseModel):
    """Single spec in a set-specs request."""
    spec_name: str = Field(..., min_length=1, max_length=200)
    spec_value: str = Field(..., min_length=1, max_length=500)
    spec_unit: str | None = Field(None, max_length=50)
    sort_order: int = Field(default=0, ge=0)


class SetProductSpecsRequest(BaseModel):
    """Replace all specs for a product."""
    specs: list[ProductSpecInput] = Field(default_factory=list)


# ------------------------------------------------------------------ #
# Product schemas
# ------------------------------------------------------------------ #

class ProductPublicSchema(BaseModel):
    """
    Customer-safe product view.
    🔴 Fields NEVER included: cost_price, supplier_id, supplier_sku,
       lead_time_days, created_by, updated_by
    """
    id: uuid.UUID
    sku: str
    name: str
    slug: str
    short_description: str | None = None
    description: str | None = None
    category_id: uuid.UUID | None = None
    brand_id: uuid.UUID | None = None
    brand_name: str | None = None      # denormalised for convenience
    manufacturer_part_number: str | None = None
    tags: list[str] | None = None
    status: str
    visibility: str
    list_price: Decimal | None = None
    currency: str
    is_quote_based: bool
    unit_of_measure: str
    min_order_quantity: Decimal | None = None
    weight_kg: Decimal | None = None
    primary_image_url: str | None = None
    attributes: dict | None = None
    is_ai_indexable: bool = False
    specs: list[ProductSpecSchema] = []
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}

    @model_validator(mode="after")
    def populate_brand_name(self) -> "ProductPublicSchema":
        """Populate brand_name from ORM relationship if not already set."""
        # brand_name is set explicitly by the router from brand_rel
        return self


class ProductInternalSchema(ProductPublicSchema):
    """
    IDS internal product view — adds cost/margin/supplier fields.
    🔴 Never return this schema to customer callers.
    """
    cost_price: Decimal | None = None       # 🔴 INTERNAL ONLY
    supplier_id: str | None = None          # 🔴 INTERNAL ONLY
    supplier_sku: str | None = None         # 🔴 INTERNAL ONLY
    lead_time_days: int | None = None       # 🔴 INTERNAL ONLY
    created_by: uuid.UUID | None = None
    updated_by: uuid.UUID | None = None


class CreateProductRequest(BaseModel):
    sku: str = Field(..., min_length=1, max_length=100)
    name: str = Field(..., min_length=1, max_length=500)
    short_description: str | None = Field(None, max_length=1000)
    description: str | None = None
    category_id: uuid.UUID | None = None
    brand_id: uuid.UUID | None = None
    manufacturer_part_number: str | None = Field(None, max_length=200)
    tags: list[str] | None = None
    status: str = Field(default="draft")
    visibility: str = Field(default="internal_only")
    list_price: Decimal | None = Field(None, ge=0)
    currency: str = Field(default="TND", max_length=3)
    is_quote_based: bool = True
    unit_of_measure: str = Field(default="pcs", max_length=30)
    min_order_quantity: Decimal | None = Field(None, ge=0)
    weight_kg: Decimal | None = Field(None, ge=0)
    primary_image_url: str | None = Field(None, max_length=500)
    attributes: dict | None = None
    # 🔴 IDS internal only
    cost_price: Decimal | None = Field(None, ge=0)
    supplier_id: str | None = Field(None, max_length=100)
    supplier_sku: str | None = Field(None, max_length=200)
    lead_time_days: int | None = Field(None, ge=0)


class UpdateProductRequest(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=500)
    short_description: str | None = Field(None, max_length=1000)
    description: str | None = None
    category_id: uuid.UUID | None = None
    brand_id: uuid.UUID | None = None
    manufacturer_part_number: str | None = Field(None, max_length=200)
    tags: list[str] | None = None
    status: str | None = None
    visibility: str | None = None
    list_price: Decimal | None = Field(None, ge=0)
    currency: str | None = Field(None, max_length=3)
    is_quote_based: bool | None = None
    unit_of_measure: str | None = Field(None, max_length=30)
    min_order_quantity: Decimal | None = Field(None, ge=0)
    weight_kg: Decimal | None = Field(None, ge=0)
    primary_image_url: str | None = Field(None, max_length=500)
    attributes: dict | None = None
    is_ai_indexable: bool | None = None
    # 🔴 IDS internal only
    cost_price: Decimal | None = Field(None, ge=0)
    supplier_id: str | None = Field(None, max_length=100)
    supplier_sku: str | None = Field(None, max_length=200)
    lead_time_days: int | None = Field(None, ge=0)

    def to_update_dict(self) -> dict:
        return {k: v for k, v in self.model_dump().items() if v is not None}
