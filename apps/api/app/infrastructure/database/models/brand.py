"""
Brand model — product brand/manufacturer reference data.

Brands are global (IDS-owned) and not tenant-scoped.
The ``brands`` table was identified in DATABASE.md as migration 0002
(separating ``products.brand`` VARCHAR into a normalised FK).

Why normalise brands?
  - Enables brand-level filtering and display pages
  - Prevents string duplication (e.g. "3M" vs "3m" vs "3M Corp")
  - Supports future brand-level supplier agreements
  - Required for the catalogue search facets (brand dropdown)
"""
from __future__ import annotations

from sqlalchemy import Boolean, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.database.base import (
    Base,
    TimestampMixin,
    UserTrackingMixin,
    UUIDPrimaryKeyMixin,
)


class Brand(Base, UUIDPrimaryKeyMixin, TimestampMixin, UserTrackingMixin):
    """
    Product brand or manufacturer.

    Used by: products.brand_id → brands.id

    Visibility: IDS-managed, readable by all authenticated users.
    No tenant scoping — brands are global to the IDS catalogue.
    """

    __tablename__ = "brands"

    name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        index=True,
        comment="Display name e.g. '3M', 'Honeywell', 'Petzl'",
    )
    slug: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        unique=True,
        index=True,
        comment="URL-safe unique identifier e.g. '3m', 'honeywell'",
    )
    logo_url: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
        comment="Object storage URL for the brand logo",
    )
    website: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )
    country_of_origin: Mapped[str | None] = mapped_column(
        String(3),
        nullable=True,
        comment="ISO 3166-1 alpha-2 country code e.g. 'US', 'FR', 'DE'",
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        index=True,
    )

    # ---- Relationships ----
    # products: back_populates added in product.py once brand_id FK is wired

    __table_args__ = (
        Index("ix_brands_name", "name"),
        Index("ix_brands_is_active", "is_active"),
    )
