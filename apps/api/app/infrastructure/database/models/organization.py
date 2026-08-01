"""
Organization and OrganizationSite models.
Tenant anchor: all customer data scopes to an Organization.
"""
from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.infrastructure.database.models.user import User
    from app.infrastructure.database.models.rfq import RFQ


class Organization(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Represents a customer company (factory, industrial site owner, etc.).
    Also used for IDS itself (is_ids_tenant=True).
    """
    __tablename__ = "organizations"

    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    slug: Mapped[str] = mapped_column(String(120), nullable=False, unique=True, index=True)
    tax_id: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)
    industry: Mapped[str | None] = mapped_column(String(100), nullable=True)
    country: Mapped[str] = mapped_column(String(3), nullable=False, default="TN")
    city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    postal_code: Mapped[str | None] = mapped_column(String(20), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(30), nullable=True)
    website: Mapped[str | None] = mapped_column(String(255), nullable=True)
    logo_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    # IDS tenant flag: set to True for IDS's own org record
    is_ids_tenant: Mapped[bool] = mapped_column(default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False, index=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # ---- Relationships ----
    sites: Mapped[list["OrganizationSite"]] = relationship(
        "OrganizationSite", back_populates="organization", lazy="select"
    )
    users: Mapped[list["User"]] = relationship(
        "User", back_populates="organization", lazy="select"
    )
    rfqs: Mapped[list["RFQ"]] = relationship(
        "RFQ", back_populates="organization", lazy="select"
    )

    __table_args__ = (
        Index("ix_orgs_active", "is_active"),
    )


class OrganizationSite(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    A physical factory/site belonging to an organization.
    Customer users can be scoped to specific sites.
    """
    __tablename__ = "organization_sites"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    site_code: Mapped[str | None] = mapped_column(String(50), nullable=True)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    postal_code: Mapped[str | None] = mapped_column(String(20), nullable=True)
    contact_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    contact_email: Mapped[str | None] = mapped_column(String(254), nullable=True)
    contact_phone: Mapped[str | None] = mapped_column(String(30), nullable=True)
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False, index=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # ---- Relationships ----
    organization: Mapped["Organization"] = relationship(
        "Organization", back_populates="sites"
    )

    __table_args__ = (
        Index("ix_sites_org", "organization_id", "is_active"),
    )
