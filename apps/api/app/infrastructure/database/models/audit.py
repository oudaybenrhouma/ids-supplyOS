"""
AuditLog model — immutable record of business events.
Never update or delete audit log rows.
"""
from __future__ import annotations

import uuid

from sqlalchemy import Index, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class AuditLog(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Immutable audit trail for all significant business events.
    Query by: entity_type + entity_id, actor_user_id, or organization_id.
    """
    __tablename__ = "audit_logs"

    # Who performed the action
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True, index=True
    )
    actor_role: Mapped[str | None] = mapped_column(String(50), nullable=True)

    # Tenant scoping
    organization_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True, index=True
    )

    # What was affected
    entity_type: Mapped[str] = mapped_column(
        String(100), nullable=False, index=True
    )  # e.g. "rfq", "quote", "user"
    entity_id: Mapped[str | None] = mapped_column(
        String(100), nullable=True, index=True
    )  # UUID of the affected record

    # What happened
    action: Mapped[str] = mapped_column(
        String(100), nullable=False, index=True
    )  # e.g. "created", "status_changed", "accepted"
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Context
    before_state: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    after_state: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    metadata_: Mapped[dict | None] = mapped_column(
        JSONB, nullable=True, name="metadata"
    )

    # Request tracing
    request_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)

    __table_args__ = (
        Index("ix_audit_entity", "entity_type", "entity_id"),
        Index("ix_audit_actor_org", "actor_user_id", "organization_id"),
        Index("ix_audit_action_time", "action", "created_at"),
    )
