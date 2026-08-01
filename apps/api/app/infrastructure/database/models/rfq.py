"""
RFQ (Request for Quote) models.
RFQ → RFQItem (line items), RFQDocument (attachments).
"""
from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DECIMAL, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.domain.enums import RFQStatus
from app.infrastructure.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class RFQ(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Request for Quote — submitted by customer users, reviewed by IDS."""
    __tablename__ = "rfqs"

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

    # Ownership
    created_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    assigned_to: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )  # IDS sales rep

    # Reference
    reference_number: Mapped[str] = mapped_column(
        String(100), nullable=False, unique=True, index=True
    )
    customer_reference: Mapped[str | None] = mapped_column(String(200), nullable=True)

    # Status lifecycle
    status: Mapped[str] = mapped_column(
        String(30),
        default=RFQStatus.DRAFT,
        nullable=False,
        index=True,
    )

    # Content
    subject: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    required_delivery_date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    delivery_address: Mapped[str | None] = mapped_column(Text, nullable=True)
    special_requirements: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Timestamps
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    quoted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # AI extraction metadata
    ai_extracted: Mapped[bool] = mapped_column(default=False, nullable=False)
    ai_extraction_data: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    # Internal notes (IDS only — never expose to customer)
    internal_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # ---- Relationships ----
    organization = relationship("Organization", back_populates="rfqs")
    items: Mapped[list["RFQItem"]] = relationship(
        "RFQItem", back_populates="rfq", cascade="all, delete-orphan"
    )
    documents: Mapped[list["RFQDocument"]] = relationship(
        "RFQDocument", back_populates="rfq", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("ix_rfqs_org_status", "organization_id", "status"),
        Index("ix_rfqs_created_by", "created_by"),
        Index("ix_rfqs_assigned", "assigned_to"),
    )


class RFQItem(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Single line item within an RFQ."""
    __tablename__ = "rfq_items"

    rfq_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("rfqs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    product_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("products.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )  # Nullable: customer may request a product not yet in catalogue

    # Customer-provided description (free text, especially for unmatched products)
    product_description: Mapped[str] = mapped_column(String(1000), nullable=False)
    manufacturer_part_number: Mapped[str | None] = mapped_column(String(200), nullable=True)
    quantity: Mapped[Decimal] = mapped_column(DECIMAL(precision=18, scale=4), nullable=False)
    unit_of_measure: Mapped[str] = mapped_column(String(30), default="pcs", nullable=False)
    target_price: Mapped[Decimal | None] = mapped_column(
        DECIMAL(precision=18, scale=4), nullable=True
    )  # Customer's budget/target — optional
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # AI-matched product confidence
    ai_match_confidence: Mapped[Decimal | None] = mapped_column(
        DECIMAL(precision=5, scale=4), nullable=True
    )

    # ---- Relationships ----
    rfq: Mapped["RFQ"] = relationship("RFQ", back_populates="items")
    product = relationship("Product")

    __table_args__ = (
        Index("ix_rfq_items_rfq", "rfq_id"),
    )


class RFQDocument(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """File attachments on an RFQ (drawings, specs, photos, etc.)."""
    __tablename__ = "rfq_documents"

    rfq_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("rfqs.id", ondelete="CASCADE"),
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

    # ---- Relationships ----
    rfq: Mapped["RFQ"] = relationship("RFQ", back_populates="documents")
