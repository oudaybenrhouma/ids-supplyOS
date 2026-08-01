"""
Managed Inventory models.

Four models:
  InventoryLocation  — a named stock cabinet/shelf/cage at a customer site
  InventoryItem      — one product tracked at one location with min/max/current qty
  ConsumptionEvent   — immutable log of consumption/adjustment (append-only)
  ReplenishmentOrder — IDS-generated restock recommendation (draft, not a real order)

Design principles:
  - All tenant-scoped by organization_id.
  - No negative quantities — enforced in service layer, not at DB level.
  - ConsumptionEvent rows are never updated or deleted — full audit trail.
  - ReplenishmentOrder surfaces low-stock items to IDS sales reps.
    It is a recommendation, not an actual purchase order or RFQ.
    IDS converts it to an RFQ when ready.
  - No IoT/vending machine integration. Manual stock counts only in MVP.

Permission model:
  - INVENTORY_READ   → view locations, items, events, recommendations
  - INVENTORY_MANAGE → create/update locations and items, record consumption,
                       generate replenishment orders

Who has INVENTORY_MANAGE:
  IDS_ADMIN, IDS_MANAGER, IDS_WAREHOUSE — for IDS-side management
  CUSTOMER_MAINTENANCE — for on-site stock updates and consumption recording
"""
from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DECIMAL, Boolean, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.domain.enums import ManagedInventoryStatus
from app.infrastructure.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class InventoryLocation(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    A named stock location within a customer site.

    Examples:
      - "Safety PPE cabinet Hall A"
      - "Workshop consumables shelf 3"
      - "Maintenance room bin rack"

    One site can have multiple locations.
    Each location tracks its own set of products.
    """
    __tablename__ = "managed_inventory_locations"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    site_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organization_sites.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    name: Mapped[str] = mapped_column(String(300), nullable=False)
    location_code: Mapped[str | None] = mapped_column(String(50), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    location_type: Mapped[str | None] = mapped_column(String(100), nullable=True)

    status: Mapped[str] = mapped_column(
        String(30), default=ManagedInventoryStatus.ACTIVE, nullable=False
    )
    managed_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)

    # ---- Relationships ----
    items: Mapped[list["InventoryItem"]] = relationship(
        "InventoryItem",
        back_populates="location",
        cascade="all, delete-orphan",
        lazy="select",
    )

    __table_args__ = (
        Index("ix_inv_loc_org", "organization_id"),
        Index("ix_inv_loc_site", "site_id"),
        Index("ix_inv_loc_org_status", "organization_id", "status"),
    )


class InventoryItem(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Tracks one product at one inventory location.

    Invariants enforced by service:
      - current_quantity >= 0
      - min_quantity >= 0
      - max_quantity >= min_quantity
      - reorder_point <= max_quantity (if set)

    Low-stock condition: current_quantity <= reorder_point (or min_quantity if no reorder_point)
    """
    __tablename__ = "managed_inventory_items"

    location_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("managed_inventory_locations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("products.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    current_quantity: Mapped[Decimal] = mapped_column(
        DECIMAL(precision=18, scale=4), default=Decimal("0"), nullable=False
    )
    min_quantity: Mapped[Decimal] = mapped_column(
        DECIMAL(precision=18, scale=4), default=Decimal("0"), nullable=False
    )
    max_quantity: Mapped[Decimal] = mapped_column(
        DECIMAL(precision=18, scale=4), default=Decimal("0"), nullable=False
    )
    unit_of_measure: Mapped[str] = mapped_column(String(30), default="pcs", nullable=False)

    # Reorder fields
    reorder_point: Mapped[Decimal | None] = mapped_column(
        DECIMAL(precision=18, scale=4), nullable=True
    )
    reorder_quantity: Mapped[Decimal | None] = mapped_column(
        DECIMAL(precision=18, scale=4), nullable=True
    )

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_count_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_count_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # ---- Relationships ----
    location: Mapped["InventoryLocation"] = relationship(
        "InventoryLocation", back_populates="items"
    )
    consumption_events: Mapped[list["ConsumptionEvent"]] = relationship(
        "ConsumptionEvent",
        back_populates="inventory_item",
        cascade="all, delete-orphan",
        order_by="ConsumptionEvent.consumed_at",
        lazy="select",
    )

    __table_args__ = (
        Index("ix_inv_items_location", "location_id"),
        Index("ix_inv_items_org", "organization_id"),
        Index("ix_inv_items_product", "product_id"),
        Index("ix_inv_items_org_product", "organization_id", "product_id"),
    )

    @property
    def is_low_stock(self) -> bool:
        """True when current_quantity is at or below the reorder point (or min_quantity)."""
        threshold = self.reorder_point if self.reorder_point is not None else self.min_quantity
        return self.current_quantity <= threshold

    @property
    def quantity_to_reorder(self) -> Decimal:
        """How much to order to reach max_quantity."""
        if self.reorder_quantity is not None:
            return self.reorder_quantity
        deficit = self.max_quantity - self.current_quantity
        return deficit if deficit > Decimal("0") else Decimal("0")


class ConsumptionEvent(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Immutable record of stock movement at an inventory location.

    Event types:
      consumption       — product used/consumed by maintenance/operations
      adjustment        — manual correction by IDS or customer
      count_correction  — physical count reveals discrepancy
      return            — product returned to location (negative consumption)
    """
    __tablename__ = "consumption_events"

    inventory_item_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("managed_inventory_items.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    quantity_consumed: Mapped[Decimal] = mapped_column(
        DECIMAL(precision=18, scale=4), nullable=False
    )
    quantity_before: Mapped[Decimal] = mapped_column(
        DECIMAL(precision=18, scale=4), nullable=False
    )
    quantity_after: Mapped[Decimal] = mapped_column(
        DECIMAL(precision=18, scale=4), nullable=False
    )

    event_type: Mapped[str] = mapped_column(
        String(50), default="consumption", nullable=False
    )
    recorded_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Optional context link
    reference_id: Mapped[str | None] = mapped_column(String(200), nullable=True)
    reference_type: Mapped[str | None] = mapped_column(String(50), nullable=True)

    consumed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    # ---- Relationships ----
    inventory_item: Mapped["InventoryItem"] = relationship(
        "InventoryItem", back_populates="consumption_events"
    )

    __table_args__ = (
        Index("ix_consumption_item", "inventory_item_id"),
        Index("ix_consumption_org", "organization_id"),
        Index("ix_consumption_at", "consumed_at"),
    )


class ReplenishmentOrder(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    IDS-generated replenishment recommendation for a location.

    This is NOT a purchase order or RFQ — it is a snapshot of low-stock items
    at a location at a point in time. IDS sales reps review it and convert
    it to an RFQ when ready.

    Lifecycle:
      draft → submitted (IDS sends to sales) → fulfilled / cancelled
    """
    __tablename__ = "replenishment_orders"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    location_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("managed_inventory_locations.id", ondelete="SET NULL"),
        nullable=True,
    )
    rfq_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("rfqs.id", ondelete="SET NULL"),
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(30), default="draft", nullable=False, index=True
    )
    item_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    generated_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    generated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    fulfilled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        Index("ix_replenishment_org", "organization_id"),
        Index("ix_replenishment_status", "status"),
        Index("ix_replenishment_location", "location_id"),
    )
