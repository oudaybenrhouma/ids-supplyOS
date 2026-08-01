"""
Product catalogue models: categories, products, product specs.

Internal cost/margin/supplier fields on Product are marked 🔴 INTERNAL ONLY
and must NEVER appear in customer-facing API responses or logs.

Migration history:
  0001 — initial product_categories, products, product_documents tables
  0002 — brands table added
  0003 — product_specs added; products gains brand_id FK + is_ai_indexable +
          min_order_quantity + lead_time_days; keeps legacy brand VARCHAR
          (deprecated, kept for backward compat, ignored by new code)
"""
from __future__ import annotations

import uuid
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    DECIMAL,
    Boolean,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.domain.enums import ProductStatus, ProductVisibility
from app.infrastructure.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.infrastructure.database.models.brand import Brand


class ProductCategory(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Hierarchical product categories (e.g. Sécurité > EPI > Casques).
    Up to 3 levels deep (root → sub → leaf). Self-referential via parent_id.
    Not tenant-scoped — categories are global to the IDS catalogue.
    """
    __tablename__ = "product_categories"

    parent_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("product_categories.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    slug: Mapped[str] = mapped_column(String(200), nullable=False, unique=True, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False, index=True)

    # Self-referential
    parent: Mapped["ProductCategory | None"] = relationship(
        "ProductCategory", remote_side="ProductCategory.id", back_populates="children"
    )
    children: Mapped[list["ProductCategory"]] = relationship(
        "ProductCategory", back_populates="parent", lazy="select"
    )
    products: Mapped[list["Product"]] = relationship(
        "Product", back_populates="category", lazy="select"
    )


class Product(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Core product in the IDS catalogue.

    Visibility rules (enforced at API layer):
      - INTERNAL_ONLY  → only IDS internal users
      - CUSTOMER_VISIBLE → authenticated customers + IDS users
      - PUBLIC → all (future; not enforced in MVP)

    🔴 Fields marked INTERNAL ONLY must never appear in customer responses:
      cost_price, supplier_id, supplier_sku, lead_time_days, internal_notes
    """
    __tablename__ = "products"

    # ---- Identity ----
    sku: Mapped[str] = mapped_column(String(100), nullable=False, unique=True, index=True)
    name: Mapped[str] = mapped_column(String(500), nullable=False, index=True)
    slug: Mapped[str] = mapped_column(String(500), nullable=False, unique=True, index=True)
    short_description: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # ---- Classification ----
    category_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("product_categories.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    # brand_id added in migration 0003 — normalised FK to brands table
    brand_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("brands.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    # Deprecated: kept for backward compat with migration 0001 data.
    # New code reads from brand_id / Brand relationship.
    brand: Mapped[str | None] = mapped_column(String(200), nullable=True)

    manufacturer_part_number: Mapped[str | None] = mapped_column(String(200), nullable=True)
    tags: Mapped[list[str] | None] = mapped_column(ARRAY(String), nullable=True)

    # ---- Status & Visibility ----
    status: Mapped[str] = mapped_column(
        String(30), default=ProductStatus.DRAFT, nullable=False, index=True
    )
    visibility: Mapped[str] = mapped_column(
        String(30), default=ProductVisibility.INTERNAL_ONLY, nullable=False, index=True
    )

    # ---- Pricing ----
    list_price: Mapped[Decimal | None] = mapped_column(
        DECIMAL(precision=18, scale=4), nullable=True
    )
    currency: Mapped[str] = mapped_column(String(3), default="TND", nullable=False)
    is_quote_based: Mapped[bool] = mapped_column(default=True, nullable=False)

    # ---- Internal: cost & sourcing (🔴 NEVER in customer responses) ----
    cost_price: Mapped[Decimal | None] = mapped_column(
        DECIMAL(precision=18, scale=4), nullable=True
    )
    supplier_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    supplier_sku: Mapped[str | None] = mapped_column(String(200), nullable=True)
    lead_time_days: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # ---- Physical ----
    unit_of_measure: Mapped[str] = mapped_column(String(30), default="pcs", nullable=False)
    min_order_quantity: Mapped[Decimal | None] = mapped_column(
        DECIMAL(precision=18, scale=4), nullable=True
    )
    weight_kg: Mapped[Decimal | None] = mapped_column(
        DECIMAL(precision=10, scale=4), nullable=True
    )

    # ---- Media ----
    primary_image_url: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # ---- Metadata ----
    attributes: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    is_ai_indexable: Mapped[bool] = mapped_column(default=False, nullable=False)
    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    updated_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)

    # ---- Relationships ----
    category: Mapped["ProductCategory | None"] = relationship(
        "ProductCategory", back_populates="products", lazy="select"
    )
    brand_rel: Mapped["Brand | None"] = relationship(
        "Brand", foreign_keys=[brand_id], lazy="select"
    )
    specs: Mapped[list["ProductSpec"]] = relationship(
        "ProductSpec", back_populates="product", cascade="all, delete-orphan", lazy="select"
    )
    documents: Mapped[list["ProductDocument"]] = relationship(
        "ProductDocument", back_populates="product", lazy="select"
    )

    __table_args__ = (
        Index("ix_products_status_visibility", "status", "visibility"),
        Index("ix_products_brand_id", "brand_id"),
        Index("ix_products_category_status", "category_id", "status"),
    )


class ProductSpec(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Structured technical specification key-value pairs for a product.

    Examples:
      spec_name="Classe de protection", spec_value="IP67"
      spec_name="Taille", spec_value="XL", spec_unit=None
      spec_name="Poids", spec_value="0.35", spec_unit="kg"

    Enables faceted catalogue search (filter by spec_name + spec_value).
    Supplements `products.attributes` JSONB for indexable dimensions.
    """
    __tablename__ = "product_specs"

    product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    spec_name: Mapped[str] = mapped_column(String(200), nullable=False)
    spec_value: Mapped[str] = mapped_column(String(500), nullable=False)
    spec_unit: Mapped[str | None] = mapped_column(String(50), nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # ---- Relationships ----
    product: Mapped["Product"] = relationship("Product", back_populates="specs")

    __table_args__ = (
        Index("ix_product_specs_product_id", "product_id"),
        Index("ix_product_specs_name", "spec_name"),
    )


class ProductDocument(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Files attached to a product (datasheets, SDS, certificates, manuals).
    File content is stored in object storage; only metadata here.
    Document upload/download logic lives in the document module (future).
    """
    __tablename__ = "product_documents"

    product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    document_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    language: Mapped[str] = mapped_column(String(5), default="fr", nullable=False)
    file_key: Mapped[str] = mapped_column(String(500), nullable=False)
    file_name: Mapped[str] = mapped_column(String(500), nullable=False)
    file_size_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    mime_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    version: Mapped[str | None] = mapped_column(String(50), nullable=True)
    is_public: Mapped[bool] = mapped_column(default=False, nullable=False)
    uploaded_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)

    # ---- Relationships ----
    product: Mapped["Product"] = relationship("Product", back_populates="documents")
