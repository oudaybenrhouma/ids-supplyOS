"""
CRMService — sales activity tracking for IDS internal users.

All CRM data is IDS-internal: no customer role may read or write it.
That gate is enforced at the router (Permission.CRM_READ / CRM_WRITE)
before this service is ever reached.

Valid activity types (from DATABASE.md):
  call | email | visit | demo | follow_up | note | other

No FastAPI imports.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

import structlog

from app.core.errors import BusinessRuleError
from app.infrastructure.database.models.crm import CRMActivity
from app.infrastructure.database.repositories.audit_repository import AuditRepository
from app.infrastructure.database.repositories.crm_repository import CRMRepository

log = structlog.get_logger(__name__)

VALID_ACTIVITY_TYPES = frozenset(
    {"call", "email", "visit", "demo", "follow_up", "note", "other"}
)


class CRMService:
    def __init__(
        self,
        crm_repo: CRMRepository,
        audit_repo: AuditRepository,
    ) -> None:
        self._crm = crm_repo
        self._audit = audit_repo

    async def create_activity(
        self,
        *,
        organization_id: uuid.UUID,
        actor_id: uuid.UUID,
        actor_role: str,
        activity_type: str,
        subject: str,
        activity_date: datetime,
        description: str | None = None,
        outcome: str | None = None,
        follow_up_date: datetime | None = None,
        contact_user_id: uuid.UUID | None = None,
        rfq_id: uuid.UUID | None = None,
        quote_id: uuid.UUID | None = None,
        order_id: uuid.UUID | None = None,
    ) -> CRMActivity:
        if activity_type not in VALID_ACTIVITY_TYPES:
            raise BusinessRuleError(
                f"Invalid activity type '{activity_type}'. "
                f"Valid types: {sorted(VALID_ACTIVITY_TYPES)}"
            )

        activity = await self._crm.create(
            organization_id=organization_id,
            created_by=actor_id,
            activity_type=activity_type,
            subject=subject,
            description=description,
            outcome=outcome,
            activity_date=activity_date,
            follow_up_date=follow_up_date,
            contact_user_id=contact_user_id,
            rfq_id=rfq_id,
            quote_id=quote_id,
            order_id=order_id,
        )
        await self._audit.log(
            action="crm_activity_created",
            entity_type="crm_activity",
            entity_id=str(activity.id),
            actor_user_id=actor_id,
            actor_role=actor_role,
            organization_id=organization_id,
            after_state={"type": activity_type, "subject": subject},
        )
        log.info(
            "crm_activity_created",
            activity_id=str(activity.id),
            org_id=str(organization_id),
            activity_type=activity_type,
        )
        return activity

    async def update_activity(
        self,
        activity_id: uuid.UUID,
        organization_id: uuid.UUID,
        actor_id: uuid.UUID,
        actor_role: str,
        updates: dict[str, Any],
    ) -> CRMActivity:
        activity = await self._crm.get_by_id_for_org(activity_id, organization_id)

        if "activity_type" in updates:
            if updates["activity_type"] not in VALID_ACTIVITY_TYPES:
                raise BusinessRuleError(
                    f"Invalid activity type '{updates['activity_type']}'"
                )

        for field, value in updates.items():
            setattr(activity, field, value)

        activity = await self._crm.save(activity)
        await self._audit.log(
            action="crm_activity_updated",
            entity_type="crm_activity",
            entity_id=str(activity.id),
            actor_user_id=actor_id,
            actor_role=actor_role,
            organization_id=organization_id,
            after_state=updates,
        )
        return activity

    async def mark_follow_up_complete(
        self,
        activity_id: uuid.UUID,
        organization_id: uuid.UUID,
        actor_id: uuid.UUID,
        actor_role: str,
        outcome: str | None = None,
    ) -> CRMActivity:
        activity = await self._crm.get_by_id_for_org(activity_id, organization_id)
        if not activity.follow_up_date:
            raise BusinessRuleError("This activity has no follow-up date to complete")

        if outcome:
            activity.outcome = outcome
        # Mark as complete by clearing the follow_up_date
        activity.follow_up_date = None

        activity = await self._crm.save(activity)
        await self._audit.log(
            action="crm_follow_up_completed",
            entity_type="crm_activity",
            entity_id=str(activity.id),
            actor_user_id=actor_id,
            actor_role=actor_role,
            organization_id=organization_id,
        )
        return activity
