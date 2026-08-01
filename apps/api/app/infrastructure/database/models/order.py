"""
Order, OrderItem, OrderEvent, and OrderDocument models.
Orders are created from accepted quotes.

ERP integration fields (erp_order_id, erp_synced_at, erp_sync_status) are
nullable placeholders for future Odoo/SAP synchronization — not required for MVP.

Security: internal_notes NEVER exposed to customer API responses.
Migration history:
  0001 — initial orders, order_items, order_events tables
  0005 — erp_order_id, erp_synced_at, erp_sync_status; order_documents table
"""
from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DECIMAL, Boolean, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.domain.enums import OrderStatus
from app.infrastructure.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Order(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Customer order — always originates from an accepted quote."""
    __tablename__ = "orders"

    # Tenant scoping
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    site_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organization_sites.id", ondelete="SET NULL"),
        nullable=True,
    )
    quote_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("quotes.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    # IDS team ownership
    created_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    managed_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    # References
    reference_number: Mapped[str] = mapped_column(
        String(100), nullable=False, unique=True, index=True
    )
    customer_po_number: Mapped[str | None] = mapped_column(String(200), nullable=True)

    # Status
    status: Mapped[str] = mapped_column(
        String(30),
        default=OrderStatus.PENDING,
        nullable=False,
        index=True,
    )

    # Commercial (copied from quote at creation)
    currency: Mapped[str] = mapped_column(String(3), default="TND", nullable=False)
    subtotal: Mapped[Decimal] = mapped_column(DECIMAL(precision=18, scale=4), nullable=False)
    tax_amount: Mapped[Decimal] = mapped_column(DECIMAL(precision=18, scale=4), nullable=False)
    total: Mapped[Decimal] = mapped_column(DECIMAL(precision=18, scale=4), nullable=False)

    # Delivery
    delivery_address: Mapped[str | None] = mapped_column(Text, nullable=True)
    requested_delivery_date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    confirmed_delivery_date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    actual_delivery_date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Shipping tracking
    tracking_number: Mapped[str | None] = mapped_column(String(200), nullable=True)
    carrier: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # Status timestamps
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    shipped_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Notes
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    internal_notes: Mapped[str | None] = mapped_column(Text, nullable=True)  # 🔴 IDS only

    # ---- ERP integration (added migration 0005) ---- #
    # Nullable — not required for MVP. Set by Celery when Odoo/SAP confirms.
    erp_order_id: Mapped[str | None] = mapped_column(
        String(100), nullable=True, index=True
    )
    erp_synced_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    erp_sync_status: Mapped[str | None] = mapped_column(
        String(30), nullable=True, index=True
    )  # pending | synced | failed

    # ---- Relationships ----
    items: Mapped[list["OrderItem"]] = relationship(
        "OrderItem", back_populates="order", cascade="all, delete-orphan",
        order_by="OrderItem.sort_order",
    )
    events: Mapped[list["OrderEvent"]] = relationship(
        "OrderEvent", back_populates="order", cascade="all, delete-orphan",
        order_by="OrderEvent.created_at",
    )
    documents: Mapped[list["OrderDocument"]] = relationship(
        "OrderDocument", back_populates="order", cascade="all, delete-orphan",
        order_by="OrderDocument.created_at",
    )

    __table_args__ = (
        Index("ix_orders_org_status", "organization_id", "status"),
        Index("ix_orders_quote", "quote_id"),
    )


class OrderItem(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Line item within an order — copied from quote items at order creation."""
    __tablename__ = "order_items"

    order_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    product_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("products.id", ondelete="SET NULL"),
        nullable=True,
    )
    quote_item_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("quote_items.id", ondelete="SET NULL"),
        nullable=True,
    )
    product_description: Mapped[str] = mapped_column(String(1000), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(DECIMAL(precision=18, scale=4), nullable=False)
    quantity_shipped: Mapped[Decimal] = mapped_column(
        DECIMAL(precision=18, scale=4), default=Decimal("0"), nullable=False
    )
    unit_of_measure: Mapped[str] = mapped_column(String(30), default="pcs", nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(DECIMAL(precision=18, scale=4), nullable=False)
    line_total: Mapped[Decimal] = mapped_column(DECIMAL(precision=18, scale=4), nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # ---- Relationships ----
    order: Mapped["Order"] = relationship("Order", back_populates="items")


class OrderEvent(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Immutable event log for order status history.
    Customer-visible timeline: filter is_customer_visible=True for portal.
    Internal events (is_customer_visible=False) are IDS-only operational notes.
    """
    __tablename__ = "order_events"

    order_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    event_type: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    is_customer_visible: Mapped[bool] = mapped_column(default=True, nullable=False)
    metadata_: Mapped[dict | None] = mapped_column(JSONB, nullable=True, name="metadata")

    # ---- Relationships ----
    order: Mapped["Order"] = relationship("Order", back_populates="events")


class OrderDocument(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Documents attached to an order: delivery notes, invoices, packing lists.
    is_customer_visible=False keeps internal IDS documents hidden from portal.
    """
    __tablename__ = "order_documents"

    order_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    document_type: Mapped[str] = mapped_column(String(50), nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    file_key: Mapped[str] = mapped_column(String(500), nullable=False)
    file_name: Mapped[str] = mapped_column(String(500), nullable=False)
    file_size_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    mime_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    uploaded_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    is_customer_visible: Mapped[bool] = mapped_column(default=True, nullable=False)

    # ---- Relationships ----
    order: Mapped["Order"] = relationship("Order", back_populates="documents")
