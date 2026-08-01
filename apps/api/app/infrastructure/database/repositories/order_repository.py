"""
Order Repository — data-access layer for Order, OrderItem, OrderEvent, OrderDocument.

All customer-facing queries are tenant-scoped by organization_id.
IDS internal queries may cross org boundaries.

No business logic here — only query construction and persistence.
Status transition validation lives in OrderService.

Security:
  - internal_notes never exposed here; the service layer decides
    which schema to use (public vs internal).
  - is_customer_visible on OrderEvent and OrderDocument is enforced
    at repository level for customer queries.
"""
from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import selectinload

from app.core.errors import NotFoundError
from app.domain.enums import OrderStatus
from app.infrastructure.database.models.order import (
    Order,
    OrderDocument,
    OrderEvent,
    OrderItem,
)
from app.infrastructure.database.repositories.base import BaseRepository


class OrderRepository(BaseRepository[Order]):
    model_class = Order

    # ------------------------------------------------------------------ #
    # Single-record fetches
    # ------------------------------------------------------------------ #

    async def get_with_relations(self, order_id: uuid.UUID) -> Order:
        """
        Fetch an Order with items, events, and documents eagerly loaded.
        IDS internal view — no org filter.
        """
        result = await self.session.execute(
            select(Order)
            .where(Order.id == order_id)
            .options(
                selectinload(Order.items),
                selectinload(Order.events),
                selectinload(Order.documents),
            )
        )
        order = result.scalar_one_or_none()
        if order is None:
            raise NotFoundError(f"Order {order_id} not found")
        return order

    async def get_with_relations_for_org(
        self, order_id: uuid.UUID, organization_id: uuid.UUID
    ) -> Order:
        """Fetch an Order scoped to a specific organisation (customer view)."""
        result = await self.session.execute(
            select(Order)
            .where(
                Order.id == order_id,
                Order.organization_id == organization_id,
            )
            .options(
                selectinload(Order.items),
                selectinload(Order.events),
                selectinload(Order.documents),
            )
        )
        order = result.scalar_one_or_none()
        if order is None:
            raise NotFoundError(f"Order {order_id} not found")
        return order

    async def get_by_quote(self, quote_id: uuid.UUID) -> Order | None:
        """Fetch the Order associated with a quote (prevents duplicate orders)."""
        result = await self.session.execute(
            select(Order).where(Order.quote_id == quote_id)
        )
        return result.scalar_one_or_none()

    async def get_by_erp_order_id(self, erp_order_id: str) -> Order | None:
        """Look up an order by its external ERP reference."""
        result = await self.session.execute(
            select(Order).where(Order.erp_order_id == erp_order_id)
        )
        return result.scalar_one_or_none()

    # ------------------------------------------------------------------ #
    # Listing — customer-scoped
    # ------------------------------------------------------------------ #

    async def list_for_org(
        self,
        organization_id: uuid.UUID,
        *,
        status: str | None = None,
        limit: int = 25,
        offset: int = 0,
    ) -> tuple[list[Order], int]:
        """List orders for a single organisation (customer view)."""
        filters: list[Any] = [Order.organization_id == organization_id]
        if status:
            filters.append(Order.status == status)

        count_result = await self.session.execute(
            select(func.count()).select_from(Order).where(and_(*filters))
        )
        total = count_result.scalar_one()

        result = await self.session.execute(
            select(Order)
            .where(and_(*filters))
            .order_by(Order.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(result.scalars().all()), total

    # ------------------------------------------------------------------ #
    # Listing — IDS internal (all orgs)
    # ------------------------------------------------------------------ #

    async def list_all_internal(
        self,
        *,
        status: str | None = None,
        organization_id: uuid.UUID | None = None,
        erp_sync_status: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[Order], int]:
        """IDS internal view — all orders with optional filters."""
        filters: list[Any] = []
        if status:
            filters.append(Order.status == status)
        if organization_id:
            filters.append(Order.organization_id == organization_id)
        if erp_sync_status:
            filters.append(Order.erp_sync_status == erp_sync_status)

        count_stmt = select(func.count()).select_from(Order)
        stmt = select(Order)
        if filters:
            count_stmt = count_stmt.where(and_(*filters))
            stmt = stmt.where(and_(*filters))

        count_result = await self.session.execute(count_stmt)
        total = count_result.scalar_one()

        result = await self.session.execute(
            stmt.order_by(Order.created_at.desc()).offset(offset).limit(limit)
        )
        return list(result.scalars().all()), total

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #

    async def reference_exists(self, reference_number: str) -> bool:
        result = await self.session.execute(
            select(func.count())
            .select_from(Order)
            .where(Order.reference_number == reference_number)
        )
        return result.scalar_one() > 0

    async def count_all(self) -> int:
        result = await self.session.execute(
            select(func.count()).select_from(Order)
        )
        return result.scalar_one()


class OrderItemRepository(BaseRepository[OrderItem]):
    model_class = OrderItem

    async def list_for_order(self, order_id: uuid.UUID) -> list[OrderItem]:
        result = await self.session.execute(
            select(OrderItem)
            .where(OrderItem.order_id == order_id)
            .order_by(OrderItem.sort_order.asc())
        )
        return list(result.scalars().all())


class OrderEventRepository(BaseRepository[OrderEvent]):
    model_class = OrderEvent

    async def list_for_order(
        self, order_id: uuid.UUID, *, customer_only: bool = False
    ) -> list[OrderEvent]:
        """
        List events for an order.
        customer_only=True: only return is_customer_visible=True events.
        """
        filters: list[Any] = [OrderEvent.order_id == order_id]
        if customer_only:
            filters.append(OrderEvent.is_customer_visible.is_(True))

        result = await self.session.execute(
            select(OrderEvent)
            .where(and_(*filters))
            .order_by(OrderEvent.created_at.asc())
        )
        return list(result.scalars().all())

    async def append_event(
        self,
        order_id: uuid.UUID,
        event_type: str,
        description: str | None = None,
        actor_user_id: uuid.UUID | None = None,
        is_customer_visible: bool = True,
        metadata: dict | None = None,
    ) -> OrderEvent:
        """Append an immutable event record to an order's timeline."""
        return await self.create(
            order_id=order_id,
            event_type=event_type,
            description=description,
            actor_user_id=actor_user_id,
            is_customer_visible=is_customer_visible,
            metadata_=metadata,
        )


class OrderDocumentRepository(BaseRepository[OrderDocument]):
    model_class = OrderDocument

    async def list_for_order(
        self, order_id: uuid.UUID, *, customer_only: bool = False
    ) -> list[OrderDocument]:
        filters: list[Any] = [OrderDocument.order_id == order_id]
        if customer_only:
            filters.append(OrderDocument.is_customer_visible.is_(True))

        result = await self.session.execute(
            select(OrderDocument)
            .where(and_(*filters))
            .order_by(OrderDocument.created_at.asc())
        )
        return list(result.scalars().all())
