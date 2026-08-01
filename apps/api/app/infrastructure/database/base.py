"""
SQLAlchemy declarative base and shared model mixins.

All ORM models must inherit from ``Base``.
Every business table must include ``UUIDPrimaryKeyMixin`` and ``TimestampMixin``.
Tables that track who created or last modified a record should also include
``UserTrackingMixin``.

Mixin usage guide
─────────────────
  class MyModel(Base, UUIDPrimaryKeyMixin, TimestampMixin):
      ...

  class MyAuditedModel(Base, UUIDPrimaryKeyMixin, TimestampMixin, UserTrackingMixin):
      ...

  class MyDeletableModel(Base, UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin):
      ...
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import DateTime, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def utcnow() -> datetime:
    """Return the current UTC datetime. Use as a Python-side default."""
    return datetime.now(timezone.utc)


# ------------------------------------------------------------------ #
# Declarative Base
# ------------------------------------------------------------------ #

class Base(DeclarativeBase):
    """
    Shared declarative base for all IDS SupplyOS ORM models.

    Configures the type annotation map so that:
      - ``uuid.UUID`` columns use PostgreSQL's native UUID type
      - ``datetime`` columns use timezone-aware TIMESTAMPTZ

    All models must inherit from this base.
    """

    type_annotation_map: dict[Any, Any] = {
        uuid.UUID: UUID(as_uuid=True),
        datetime: DateTime(timezone=True),
    }

    def __repr__(self) -> str:
        """Human-readable representation for debugging. Never used in logic."""
        cols = ", ".join(
            f"{c.name}={getattr(self, c.name)!r}"
            for c in self.__table__.columns
            if c.name in ("id", "name", "status", "email", "slug")
        )
        return f"<{self.__class__.__name__}({cols})>"


# ------------------------------------------------------------------ #
# Mixins
# ------------------------------------------------------------------ #

class UUIDPrimaryKeyMixin:
    """
    Adds a UUID ``id`` primary key column generated server-side via
    ``gen_random_uuid()`` (PostgreSQL pgcrypto extension).

    Application-side default ``uuid.uuid4`` is set so that the model
    has an ``id`` value before the INSERT is flushed, enabling
    pre-flush operations (e.g. adding child objects before commit).
    """

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=func.gen_random_uuid(),
    )


class TimestampMixin:
    """
    Adds ``created_at`` and ``updated_at`` TIMESTAMPTZ columns.

    ``created_at`` — set once at INSERT; never updated.
    ``updated_at`` — set at INSERT and updated on every UPDATE via onupdate.

    Both use PostgreSQL server defaults (``now()``) so they are always
    set even for bulk INSERTs that bypass the ORM.

    ``created_at`` is indexed for efficient time-range queries.
    """

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class UserTrackingMixin:
    """
    Adds ``created_by`` and ``updated_by`` UUID columns for audit trails.

    Both columns are nullable because:
      - System-generated records (seeds, background jobs) have no actor.
      - The audit_logs table captures the full history independently.

    Unlike ``audit_logs`` (which tracks every change), these columns
    provide a quick "who last touched this?" lookup on the record itself.

    No FK constraint is added intentionally — the referenced user may be
    deleted/anonymised while the business record must be retained.
    """

    created_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
        index=True,
    )
    updated_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
    )


class SoftDeleteMixin:
    """
    Adds an ``is_deleted`` boolean flag for soft deletion.

    Use this mixin when hard-deleting a record would break historical
    audit trails or FK references. Queries must explicitly filter
    ``is_deleted == False`` — this is NOT a global filter.

    Prefer ``status`` fields for business records (RFQs, quotes, orders)
    and reserve ``is_deleted`` for reference data that might be removed
    from the UI but must be retained for history (e.g. CRM activities,
    archived compliance documents).
    """

    is_deleted: Mapped[bool] = mapped_column(
        default=False,
        nullable=False,
        index=True,
    )
