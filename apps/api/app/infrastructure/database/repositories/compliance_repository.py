"""
Compliance repositories — CustomerAsset, ComplianceItem, ComplianceEvent.

All customer-facing queries are tenant-scoped by organization_id.
Expiry window calculations (30/60/90 days) are done in Python for
database-agnosticism and testability.

No business logic here — only query construction and persistence.
"""
from __future__ import annotations

import uuid
from datetime import date, timedelta
from typing import Any

from sqlalchemy import and_, func, or_, select

from app.core.errors import NotFoundError
from app.domain.enums import DocumentStatus
from app.infrastructure.database.models.compliance import (
    ComplianceEvent,
    ComplianceItem,
    CustomerAsset,
)
from app.infrastructure.database.repositories.base import BaseRepository


class CustomerAssetRepository(BaseRepository[CustomerAsset]):
    model_class = CustomerAsset

    async def get_for_org(
        self, asset_id: uuid.UUID, organization_id: uuid.UUID
    ) -> CustomerAsset:
        result = await self.session.execute(
            select(CustomerAsset).where(
                CustomerAsset.id == asset_id,
                CustomerAsset.organization_id == organization_id,
            )
        )
        asset = result.scalar_one_or_none()
        if asset is None:
            raise NotFoundError(f"Asset {asset_id} not found")
        return asset

    async def list_for_org(
        self,
        organization_id: uuid.UUID,
        *,
        site_id: uuid.UUID | None = None,
        asset_type: str | None = None,
        active_only: bool = True,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[CustomerAsset], int]:
        filters: list[Any] = [CustomerAsset.organization_id == organization_id]
        if site_id:
            filters.append(CustomerAsset.site_id == site_id)
        if asset_type:
            filters.append(CustomerAsset.asset_type == asset_type)
        if active_only:
            filters.append(CustomerAsset.is_active.is_(True))

        count_result = await self.session.execute(
            select(func.count()).select_from(CustomerAsset).where(and_(*filters))
        )
        total = count_result.scalar_one()

        result = await self.session.execute(
            select(CustomerAsset)
            .where(and_(*filters))
            .order_by(CustomerAsset.name.asc())
            .offset(offset)
            .limit(limit)
        )
        return list(result.scalars().all()), total


class ComplianceItemRepository(BaseRepository[ComplianceItem]):
    model_class = ComplianceItem

    async def get_for_org(
        self, item_id: uuid.UUID, organization_id: uuid.UUID
    ) -> ComplianceItem:
        result = await self.session.execute(
            select(ComplianceItem).where(
                ComplianceItem.id == item_id,
                ComplianceItem.organization_id == organization_id,
            )
        )
        item = result.scalar_one_or_none()
        if item is None:
            raise NotFoundError(f"ComplianceItem {item_id} not found")
        return item

    async def list_for_org(
        self,
        organization_id: uuid.UUID,
        *,
        status: str | None = None,
        asset_id: uuid.UUID | None = None,
        site_id: uuid.UUID | None = None,
        requirement_type: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[ComplianceItem], int]:
        filters: list[Any] = [ComplianceItem.organization_id == organization_id]
        if status:
            filters.append(ComplianceItem.status == status)
        if asset_id:
            filters.append(ComplianceItem.asset_id == asset_id)
        if site_id:
            filters.append(ComplianceItem.site_id == site_id)
        if requirement_type:
            filters.append(ComplianceItem.requirement_type == requirement_type)

        count_result = await self.session.execute(
            select(func.count()).select_from(ComplianceItem).where(and_(*filters))
        )
        total = count_result.scalar_one()

        result = await self.session.execute(
            select(ComplianceItem)
            .where(and_(*filters))
            .order_by(ComplianceItem.expiry_date.asc().nulls_last())
            .offset(offset)
            .limit(limit)
        )
        return list(result.scalars().all()), total

    async def list_all_internal(
        self,
        *,
        organization_id: uuid.UUID | None = None,
        status: str | None = None,
        requirement_type: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[list[ComplianceItem], int]:
        """IDS internal view — may cross org boundaries."""
        filters: list[Any] = []
        if organization_id:
            filters.append(ComplianceItem.organization_id == organization_id)
        if status:
            filters.append(ComplianceItem.status == status)
        if requirement_type:
            filters.append(ComplianceItem.requirement_type == requirement_type)

        stmt = select(ComplianceItem)
        count_stmt = select(func.count()).select_from(ComplianceItem)
        if filters:
            stmt = stmt.where(and_(*filters))
            count_stmt = count_stmt.where(and_(*filters))

        count_result = await self.session.execute(count_stmt)
        total = count_result.scalar_one()

        result = await self.session.execute(
            stmt
            .order_by(ComplianceItem.expiry_date.asc().nulls_last())
            .offset(offset)
            .limit(limit)
        )
        return list(result.scalars().all()), total

    async def list_expiring_for_org(
        self,
        organization_id: uuid.UUID,
        *,
        within_days: int,
        include_expired: bool = False,
    ) -> list[ComplianceItem]:
        """
        Return active compliance items expiring within `within_days` days.

        Expiry windows are computed in Python (not SQL) for testability.
        If include_expired=True, also returns items with expiry_date < today.
        """
        today = date.today()
        cutoff = today + timedelta(days=within_days)

        filters: list[Any] = [
            ComplianceItem.organization_id == organization_id,
            ComplianceItem.expiry_date.is_not(None),
        ]

        if include_expired:
            filters.append(ComplianceItem.expiry_date <= cutoff)
            filters.append(
                ComplianceItem.status.in_([
                    DocumentStatus.ACTIVE,
                    DocumentStatus.EXPIRED,
                    DocumentStatus.PENDING_REVIEW,
                ])
            )
        else:
            filters.extend([
                ComplianceItem.expiry_date >= today,
                ComplianceItem.expiry_date <= cutoff,
                ComplianceItem.status == DocumentStatus.ACTIVE,
            ])

        result = await self.session.execute(
            select(ComplianceItem)
            .where(and_(*filters))
            .order_by(ComplianceItem.expiry_date.asc())
        )
        return list(result.scalars().all())

    async def list_expired_for_org(
        self,
        organization_id: uuid.UUID,
    ) -> list[ComplianceItem]:
        """Return items with expiry_date < today and status = active."""
        today = date.today()
        result = await self.session.execute(
            select(ComplianceItem)
            .where(
                ComplianceItem.organization_id == organization_id,
                ComplianceItem.expiry_date < today,
                ComplianceItem.status == DocumentStatus.ACTIVE,
            )
            .order_by(ComplianceItem.expiry_date.asc())
        )
        return list(result.scalars().all())

    async def mark_expired(self, item: ComplianceItem) -> ComplianceItem:
        item.status = DocumentStatus.EXPIRED
        return await self.save(item)

    async def count_for_org(
        self,
        organization_id: uuid.UUID,
        status: str | None = None,
    ) -> int:
        filters: list[Any] = [ComplianceItem.organization_id == organization_id]
        if status:
            filters.append(ComplianceItem.status == status)
        result = await self.session.execute(
            select(func.count())
            .select_from(ComplianceItem)
            .where(and_(*filters))
        )
        return result.scalar_one()


class ComplianceEventRepository(BaseRepository[ComplianceEvent]):
    model_class = ComplianceEvent

    async def list_for_item(
        self,
        compliance_item_id: uuid.UUID,
        *,
        limit: int = 50,
    ) -> list[ComplianceEvent]:
        result = await self.session.execute(
            select(ComplianceEvent)
            .where(ComplianceEvent.compliance_item_id == compliance_item_id)
            .order_by(ComplianceEvent.created_at.asc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def list_pending_reminders(
        self, organization_id: uuid.UUID | None = None
    ) -> list[ComplianceEvent]:
        """Return uncompleted events with a due_date <= today."""
        today = date.today()
        filters: list[Any] = [
            ComplianceEvent.is_completed.is_(False),
            ComplianceEvent.due_date.is_not(None),
            ComplianceEvent.due_date <= today,
        ]
        result = await self.session.execute(
            select(ComplianceEvent)
            .where(and_(*filters))
            .order_by(ComplianceEvent.due_date.asc())
        )
        return list(result.scalars().all())

    async def append_event(
        self,
        compliance_item_id: uuid.UUID,
        event_type: str,
        description: str | None = None,
        actor_user_id: uuid.UUID | None = None,
        is_completed: bool = False,
        due_date: date | None = None,
        metadata: dict | None = None,
    ) -> ComplianceEvent:
        return await self.create(
            compliance_item_id=compliance_item_id,
            event_type=event_type,
            description=description,
            actor_user_id=actor_user_id,
            is_completed=is_completed,
            due_date=due_date,
            metadata_=metadata,
        )

    async def complete_event(
        self,
        event: ComplianceEvent,
        completed_by: uuid.UUID | None = None,
    ) -> ComplianceEvent:
        from datetime import datetime, timezone
        event.is_completed = True
        event.completed_at = datetime.now(tz=timezone.utc)
        event.completed_by = completed_by
        return await self.save(event)
