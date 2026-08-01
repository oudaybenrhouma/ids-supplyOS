"""
CRMRepository — append-friendly activity log.

CRM activities are IDS-internal only: customer roles must never
reach these records. That enforcement happens at the router level
via require_permission(Permission.CRM_READ), but this repository
is also always scoped to an organization_id so a DB-level leak
is impossible.
"""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.models.crm import CRMActivity
from app.infrastructure.database.repositories.base import BaseRepository


class CRMRepository(BaseRepository[CRMActivity]):
    model_class = CRMActivity

    async def list_for_org(
        self,
        organization_id: uuid.UUID,
        *,
        activity_type: str | None = None,
        created_by: uuid.UUID | None = None,
        from_date: datetime | None = None,
        to_date: datetime | None = None,
        overdue_follow_ups_only: bool = False,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[list[CRMActivity], int]:
        """
        List CRM activities for an organisation with optional filters.
        Always tenant-scoped — never leaks other org data.
        """
        from sqlalchemy import func as sa_func

        base_filter = CRMActivity.organization_id == organization_id
        q = select(CRMActivity).where(base_filter)
        cq = select(sa_func.count()).select_from(CRMActivity).where(base_filter)

        if activity_type:
            q = q.where(CRMActivity.activity_type == activity_type)
            cq = cq.where(CRMActivity.activity_type == activity_type)
        if created_by:
            q = q.where(CRMActivity.created_by == created_by)
            cq = cq.where(CRMActivity.created_by == created_by)
        if from_date:
            q = q.where(CRMActivity.activity_date >= from_date)
            cq = cq.where(CRMActivity.activity_date >= from_date)
        if to_date:
            q = q.where(CRMActivity.activity_date <= to_date)
            cq = cq.where(CRMActivity.activity_date <= to_date)
        if overdue_follow_ups_only:
            now = datetime.utcnow()
            q = q.where(
                CRMActivity.follow_up_date < now,
                CRMActivity.follow_up_date.is_not(None),
            )
            cq = cq.where(
                CRMActivity.follow_up_date < now,
                CRMActivity.follow_up_date.is_not(None),
            )

        total = (await self.session.execute(cq)).scalar_one()
        items = list(
            (
                await self.session.execute(
                    q.order_by(CRMActivity.activity_date.desc())
                    .offset(offset)
                    .limit(limit)
                )
            )
            .scalars()
            .all()
        )
        return items, total

    async def get_by_id_for_org(
        self, activity_id: uuid.UUID, organization_id: uuid.UUID
    ) -> CRMActivity:
        """Fetch a single activity, verified to belong to the org."""
        from app.core.errors import NotFoundError

        result = await self.session.execute(
            select(CRMActivity).where(
                CRMActivity.id == activity_id,
                CRMActivity.organization_id == organization_id,
            )
        )
        activity = result.scalar_one_or_none()
        if activity is None:
            raise NotFoundError(f"CRM activity {activity_id} not found")
        return activity
