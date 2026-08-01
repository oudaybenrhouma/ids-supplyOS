"""
Compliance models — customer assets, compliance items, and events.

Three model families:
  1. ComplianceDocument  — existing (migration 0001); file-centric legacy record
  2. CustomerAsset       — physical equipment/vessels at customer sites (migration 0006)
  3. ComplianceItem      — a single compliance requirement with expiry tracking (migration 0006)
  4. ComplianceEvent     — immutable activity log on a ComplianceItem (migration 0006)

Design rationale:
  - ComplianceItem is the primary entity for expiry tracking.
    It links to CustomerAsset / Site / Product / Order and optionally
    references a document file stored in object storage.
  - ComplianceEvent is append-only — never update or delete rows.
  - CustomerAsset enables HSE managers to track physical equipment compliance
    across a site independently of IDS product catalogue.
  - All three are tenant-scoped by organization_id.

Security:
  - CUSTOMER_HSE has COMPLIANCE_READ + COMPLIANCE_WRITE (create/update items)
  - IDS_ENGINEER has COMPLIANCE_READ + COMPLIANCE_WRITE + COMPLIANCE_MANAGE
  - internal compliance notes accessible to IDS only if they existed
    (this module doesn't add internal_notes — all fields are customer-visible)
"""
from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.domain.enums import DocumentStatus, DocumentType
from app.infrastructure.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.infrastructure.database.models.organization import Organization, OrganizationSite
    from app.infrastructure.database.models.product import Product


# ------------------------------------------------------------------ #
# Legacy model (migration 0001) — kept for backward compatibility
# ------------------------------------------------------------------ #

class ComplianceDocument(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Legacy compliance document record (migration 0001).
    File-centric: one record per uploaded certificate/report.
    Newer code should use ComplianceItem + document_file_key.
    Kept for backward compatibility.
    """
    __tablename__ = "compliance_documents"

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
        index=True,
    )
    product_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("products.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    order_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("orders.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    document_type: Mapped[str] = mapped_column(
        String(50), default=DocumentType.CERTIFICATE, nullable=False, index=True
    )
    status: Mapped[str] = mapped_column(
        String(30), default=DocumentStatus.ACTIVE, nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(500), nullable=False, index=True)
    reference_number: Mapped[str | None] = mapped_column(String(200), nullable=True)
    issuing_body: Mapped[str | None] = mapped_column(String(300), nullable=True)
    standard: Mapped[str | None] = mapped_column(String(200), nullable=True)
    language: Mapped[str] = mapped_column(String(5), default="fr", nullable=False)
    file_key: Mapped[str] = mapped_column(String(500), nullable=False)
    file_name: Mapped[str] = mapped_column(String(500), nullable=False)
    file_size_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    mime_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    issued_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    expiry_date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    renewal_reminder_days: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    last_reminder_sent_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    uploaded_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        Index("ix_compliance_org_status", "organization_id", "status"),
        Index("ix_compliance_expiry", "expiry_date", "status"),
        Index("ix_compliance_type", "document_type"),
    )


# ------------------------------------------------------------------ #
# CustomerAsset (migration 0006)
# ------------------------------------------------------------------ #

class CustomerAsset(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    A physical asset at a customer site: pump, vessel, compressor, fire panel, etc.
    Assets are the primary entity to which compliance requirements are attached.
    Not tenant-scoped to IDS product catalogue — customer creates and manages assets.
    """
    __tablename__ = "customer_assets"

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
        index=True,
    )
    product_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("products.id", ondelete="SET NULL"),
        nullable=True,
    )

    name: Mapped[str] = mapped_column(String(300), nullable=False)
    asset_code: Mapped[str | None] = mapped_column(String(100), nullable=True)
    asset_type: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    manufacturer: Mapped[str | None] = mapped_column(String(200), nullable=True)
    model_number: Mapped[str | None] = mapped_column(String(200), nullable=True)
    serial_number: Mapped[str | None] = mapped_column(String(200), nullable=True)
    location_detail: Mapped[str | None] = mapped_column(String(500), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    commissioned_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    decommissioned_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)

    # ---- Relationships ----
    compliance_items: Mapped[list["ComplianceItem"]] = relationship(
        "ComplianceItem",
        back_populates="asset",
        cascade="all, delete-orphan",
        lazy="select",
    )

    __table_args__ = (
        Index("ix_assets_org", "organization_id"),
        Index("ix_assets_site", "site_id"),
        Index("ix_assets_org_active", "organization_id", "is_active"),
        Index("ix_assets_type", "asset_type"),
    )


# ------------------------------------------------------------------ #
# ComplianceItem (migration 0006)
# ------------------------------------------------------------------ #

class ComplianceItem(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    A single compliance requirement with expiry tracking.

    Examples:
      - Annual safety inspection of boiler B-101
      - CE certificate for pressure vessel PV-302
      - ATEX certification renewal for pump P-045
      - ISO 9001 audit due 2026-11-01
      - Fire extinguisher service due 2026-08-15

    Status lifecycle:
      active → expired (auto when expiry_date < today)
      active → pending_review (when renewal is in progress)
      any → archived (when decommissioned or superseded)
    """
    __tablename__ = "compliance_items"

    # Tenant scope
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    # Entity links (all optional — at least one recommended)
    asset_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("customer_assets.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    site_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organization_sites.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    product_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("products.id", ondelete="SET NULL"),
        nullable=True,
    )
    order_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("orders.id", ondelete="SET NULL"),
        nullable=True,
    )

    # Classification
    requirement_type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    category: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # Identity
    title: Mapped[str] = mapped_column(String(500), nullable=False, index=True)
    reference_number: Mapped[str | None] = mapped_column(String(200), nullable=True)
    issuing_body: Mapped[str | None] = mapped_column(String(300), nullable=True)
    standard: Mapped[str | None] = mapped_column(String(200), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Status
    status: Mapped[str] = mapped_column(
        String(30), default=DocumentStatus.ACTIVE, nullable=False, index=True
    )

    # Validity
    issued_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    expiry_date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    renewal_frequency_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    renewal_reminder_days: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    last_reminder_sent_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Document link (optional)
    document_file_key: Mapped[str | None] = mapped_column(String(500), nullable=True)
    document_file_name: Mapped[str | None] = mapped_column(String(500), nullable=True)
    document_mime_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    document_file_size_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # Audit
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # ---- Relationships ----
    asset: Mapped["CustomerAsset | None"] = relationship(
        "CustomerAsset", back_populates="compliance_items", lazy="select"
    )
    events: Mapped[list["ComplianceEvent"]] = relationship(
        "ComplianceEvent",
        back_populates="compliance_item",
        cascade="all, delete-orphan",
        order_by="ComplianceEvent.created_at",
        lazy="select",
    )

    __table_args__ = (
        Index("ix_compliance_items_org", "organization_id"),
        Index("ix_compliance_items_asset", "asset_id"),
        Index("ix_compliance_items_site", "site_id"),
        Index("ix_compliance_items_org_status", "organization_id", "status"),
        Index("ix_compliance_items_expiry", "expiry_date", "status"),
        Index("ix_compliance_items_type", "requirement_type"),
    )


# ------------------------------------------------------------------ #
# ComplianceEvent (migration 0006)
# ------------------------------------------------------------------ #

class ComplianceEvent(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Immutable event/activity record on a ComplianceItem.

    Event types:
      - reminder_sent      — Celery sent expiry reminder email
      - document_attached  — certificate / report uploaded
      - reviewed           — HSE manager reviewed the item
      - status_changed     — status updated (active → expired, etc.)
      - renewal_submitted  — renewal application submitted
      - completed          — the compliance requirement was fulfilled
      - overridden         — manually marked compliant with justification

    Never update or delete rows — append only.
    """
    __tablename__ = "compliance_events"

    compliance_item_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("compliance_items.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    event_type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)

    # Completion tracking
    is_completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)

    # Optional due date
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)

    metadata_: Mapped[dict | None] = mapped_column(JSONB, nullable=True, name="metadata")

    # ---- Relationships ----
    compliance_item: Mapped["ComplianceItem"] = relationship(
        "ComplianceItem", back_populates="events"
    )

    __table_args__ = (
        Index("ix_compliance_events_item", "compliance_item_id"),
        Index("ix_compliance_events_type", "event_type"),
        Index("ix_compliance_events_due", "due_date", "is_completed"),
    )
