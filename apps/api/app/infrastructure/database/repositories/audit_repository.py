"""
Audit log repository — append-only.
"""
from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.models.audit import AuditLog
from app.infrastructure.database.repositories.base import BaseRepository


class AuditRepository(BaseRepository[AuditLog]):
    model_class = AuditLog

    async def log(
        self,
        action: str,
        entity_type: str,
        entity_id: str | None = None,
        actor_user_id: uuid.UUID | None = None,
        actor_role: str | None = None,
        organization_id: uuid.UUID | None = None,
        description: str | None = None,
        before_state: dict[str, Any] | None = None,
        after_state: dict[str, Any] | None = None,
        metadata: dict[str, Any] | None = None,
        request_id: str | None = None,
        ip_address: str | None = None,
    ) -> AuditLog:
        """Append an audit log entry. Never update or delete these."""
        return await self.create(
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            actor_user_id=actor_user_id,
            actor_role=actor_role,
            organization_id=organization_id,
            description=description,
            before_state=before_state,
            after_state=after_state,
            metadata_=metadata,
            request_id=request_id,
            ip_address=ip_address,
        )

    async def list_for_entity(
        self,
        entity_type: str,
        entity_id: str,
        limit: int = 50,
    ) -> list[AuditLog]:
        result = await self.session.execute(
            select(AuditLog)
            .where(
                AuditLog.entity_type == entity_type,
                AuditLog.entity_id == entity_id,
            )
            .order_by(AuditLog.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())
