"""
Inventory repositories — InventoryLocation, InventoryItem, ConsumptionEvent,
ReplenishmentOrder.

All customer queries are tenant-scoped. Low-stock detection is done in Python
(not SQL) for testability and database-agnosticism.
"""
from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import and_, func, select
from sqlalchemy.orm import selectinload

from app.core.errors import NotFoundError
from app.domain.enums import ManagedInventoryStatus
from app.infrastructure.database.models.inventory import (
    ConsumptionEvent,
    InventoryItem,
    InventoryLocation,
    ReplenishmentOrder,
)
from app.infrastructure.database.repositories.base import BaseRepository


class InventoryLocationRepository(BaseRepository[InventoryLocation]):
    model_class = InventoryLocation

    async def get_for_org(
        self, location_id: uuid.UUID, organization_id: uuid.UUID
    ) -> InventoryLocation:
        result = await self.session.execute(
            select(InventoryLocation).where(
                InventoryLocation.id == location_id,
                InventoryLocation.organization_id == organization_id,
            )
        )
        loc = result.scalar_one_or_none()
        if loc is None:
            raise NotFoundError(f"Inventory location {location_id} not found")
        return loc

    async def list_for_org(
        self,
        organization_id: uuid.UUID,
        *,
        site_id: uuid.UUID | None = None,
        status: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[InventoryLocation], int]:
        filters: list[Any] = [InventoryLocation.organization_id == organization_id]
        if site_id:
            filters.append(InventoryLocation.site_id == site_id)
        if status:
            filters.append(InventoryLocation.status == status)

        count_result = await self.session.execute(
            select(func.count()).select_from(InventoryLocation).where(and_(*filters))
        )
        total = count_result.scalar_one()

        result = await self.session.execute(
            select(InventoryLocation)
            .where(and_(*filters))
            .order_by(InventoryLocation.name.asc())
            .offset(offset)
            .limit(limit)
        )
        return list(result.scalars().all()), total


class InventoryItemRepository(BaseRepository[InventoryItem]):
    model_class = InventoryItem

    async def get_for_org(
        self, item_id: uuid.UUID, organization_id: uuid.UUID
    ) -> InventoryItem:
        result = await self.session.execute(
            select(InventoryItem).where(
                InventoryItem.id == item_id,
                InventoryItem.organization_id == organization_id,
            )
        )
        item = result.scalar_one_or_none()
        if item is None:
            raise NotFoundError(f"Inventory item {item_id} not found")
        return item

    async def get_by_location_and_product(
        self, location_id: uuid.UUID, product_id: uuid.UUID
    ) -> InventoryItem | None:
        result = await self.session.execute(
            select(InventoryItem).where(
                InventoryItem.location_id == location_id,
                InventoryItem.product_id == product_id,
            )
        )
        return result.scalar_one_or_none()

    async def list_for_location(
        self,
        location_id: uuid.UUID,
        *,
        active_only: bool = True,
        limit: int = 100,
        offset: int = 0,
    ) -> list[InventoryItem]:
        filters: list[Any] = [InventoryItem.location_id == location_id]
        if active_only:
            filters.append(InventoryItem.is_active.is_(True))
        result = await self.session.execute(
            select(InventoryItem)
            .where(and_(*filters))
            .offset(offset)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def list_for_org(
        self,
        organization_id: uuid.UUID,
        *,
        location_id: uuid.UUID | None = None,
        active_only: bool = True,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[list[InventoryItem], int]:
        filters: list[Any] = [InventoryItem.organization_id == organization_id]
        if location_id:
            filters.append(InventoryItem.location_id == location_id)
        if active_only:
            filters.append(InventoryItem.is_active.is_(True))

        count_result = await self.session.execute(
            select(func.count()).select_from(InventoryItem).where(and_(*filters))
        )
        total = count_result.scalar_one()

        result = await self.session.execute(
            select(InventoryItem)
            .where(and_(*filters))
            .order_by(InventoryItem.current_quantity.asc())
            .offset(offset)
            .limit(limit)
        )
        return list(result.scalars().all()), total

    async def list_low_stock_for_org(
        self, organization_id: uuid.UUID
    ) -> list[InventoryItem]:
        """
        Return all active items where current_quantity <= reorder_point
        (falling back to min_quantity when reorder_point is NULL).
        Fetched in Python to avoid complex COALESCE SQL.
        """
        items_raw, _ = await self.list_for_org(
            organization_id, active_only=True, limit=1000, offset=0
        )
        return [i for i in items_raw if i.is_low_stock]


class ConsumptionEventRepository(BaseRepository[ConsumptionEvent]):
    model_class = ConsumptionEvent

    async def list_for_item(
        self,
        inventory_item_id: uuid.UUID,
        *,
        limit: int = 50,
        offset: int = 0,
    ) -> list[ConsumptionEvent]:
        result = await self.session.execute(
            select(ConsumptionEvent)
            .where(ConsumptionEvent.inventory_item_id == inventory_item_id)
            .order_by(ConsumptionEvent.consumed_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def list_for_org(
        self,
        organization_id: uuid.UUID,
        *,
        limit: int = 50,
        offset: int = 0,
    ) -> list[ConsumptionEvent]:
        result = await self.session.execute(
            select(ConsumptionEvent)
            .where(ConsumptionEvent.organization_id == organization_id)
            .order_by(ConsumptionEvent.consumed_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(result.scalars().all())


class ReplenishmentOrderRepository(BaseRepository[ReplenishmentOrder]):
    model_class = ReplenishmentOrder

    async def list_for_org(
        self,
        organization_id: uuid.UUID,
        *,
        status: str | None = None,
        limit: int = 25,
        offset: int = 0,
    ) -> tuple[list[ReplenishmentOrder], int]:
        filters: list[Any] = [ReplenishmentOrder.organization_id == organization_id]
        if status:
            filters.append(ReplenishmentOrder.status == status)

        count_result = await self.session.execute(
            select(func.count()).select_from(ReplenishmentOrder).where(and_(*filters))
        )
        total = count_result.scalar_one()

        result = await self.session.execute(
            select(ReplenishmentOrder)
            .where(and_(*filters))
            .order_by(ReplenishmentOrder.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(result.scalars().all()), total

    async def get_for_org(
        self, order_id: uuid.UUID, organization_id: uuid.UUID
    ) -> ReplenishmentOrder:
        result = await self.session.execute(
            select(ReplenishmentOrder).where(
                ReplenishmentOrder.id == order_id,
                ReplenishmentOrder.organization_id == organization_id,
            )
        )
        order = result.scalar_one_or_none()
        if order is None:
            raise NotFoundError(f"ReplenishmentOrder {order_id} not found")
        return order
