"""
Quote Repository — data-access layer for Quote, QuoteItem, QuoteDocument, Order.

All customer-facing queries are tenant-scoped by organization_id.
IDS internal queries may cross org boundaries.

No business logic here — only query construction and persistence.
Status transition validation lives in QuoteService.

Security rule: Repositories return raw ORM objects. The SERVICE layer
is responsible for stripping internal cost/margin fields before handing
data to the router. Repositories NEVER filter internal columns.
"""
from __future__ import annotations

import uuid
from decimal import Decimal
from typing import Any

from sqlalchemy import and_, func, select
from sqlalchemy.orm import selectinload

from app.core.errors import NotFoundError
from app.domain.enums import OrderStatus, QuoteStatus
from app.infrastructure.database.models.order import Order, OrderItem
from app.infrastructure.database.models.quote import Quote, QuoteDocument, QuoteItem
from app.infrastructure.database.repositories.base import BaseRepository


class QuoteRepository(BaseRepository[Quote]):
    model_class = Quote

    # ------------------------------------------------------------------ #
    # Single-record fetches
    # ------------------------------------------------------------------ #

    async def get_with_items(self, quote_id: uuid.UUID) -> Quote:
        """Fetch a Quote with items and documents eagerly loaded."""
        result = await self.session.execute(
            select(Quote)
            .where(Quote.id == quote_id)
            .options(
                selectinload(Quote.items),
                selectinload(Quote.documents),
            )
        )
        quote = result.scalar_one_or_none()
        if quote is None:
            raise NotFoundError(f"Quote {quote_id} not found")
        return quote

    async def get_with_items_for_org(
        self, quote_id: uuid.UUID, organization_id: uuid.UUID
    ) -> Quote:
        """Fetch a Quote, scoped to a specific organisation (customer view)."""
        result = await self.session.execute(
            select(Quote)
            .where(
                Quote.id == quote_id,
                Quote.organization_id == organization_id,
            )
            .options(
                selectinload(Quote.items),
                selectinload(Quote.documents),
            )
        )
        quote = result.scalar_one_or_none()
        if quote is None:
            raise NotFoundError(f"Quote {quote_id} not found")
        return quote

    async def get_by_reference(self, reference_number: str) -> Quote | None:
        result = await self.session.execute(
            select(Quote).where(Quote.reference_number == reference_number)
        )
        return result.scalar_one_or_none()

    async def get_by_idempotency_key(self, key: str) -> Quote | None:
        result = await self.session.execute(
            select(Quote).where(Quote.idempotency_key == key)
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
    ) -> tuple[list[Quote], int]:
        """List quotes for a single organisation (customer view)."""
        filters: list[Any] = [Quote.organization_id == organization_id]
        if status:
            filters.append(Quote.status == status)

        count_result = await self.session.execute(
            select(func.count()).select_from(Quote).where(and_(*filters))
        )
        total = count_result.scalar_one()

        result = await self.session.execute(
            select(Quote)
            .where(and_(*filters))
            .order_by(Quote.created_at.desc())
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
        rfq_id: uuid.UUID | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[Quote], int]:
        """IDS internal view — all quotes with optional filters."""
        filters: list[Any] = []
        if status:
            filters.append(Quote.status == status)
        if organization_id:
            filters.append(Quote.organization_id == organization_id)
        if rfq_id:
            filters.append(Quote.rfq_id == rfq_id)

        count_stmt = select(func.count()).select_from(Quote)
        stmt = select(Quote)
        if filters:
            count_stmt = count_stmt.where(and_(*filters))
            stmt = stmt.where(and_(*filters))

        count_result = await self.session.execute(count_stmt)
        total = count_result.scalar_one()

        result = await self.session.execute(
            stmt.order_by(Quote.created_at.desc()).offset(offset).limit(limit)
        )
        return list(result.scalars().all()), total

    # ------------------------------------------------------------------ #
    # Reference number helpers
    # ------------------------------------------------------------------ #

    async def reference_exists(self, reference_number: str) -> bool:
        result = await self.session.execute(
            select(func.count())
            .select_from(Quote)
            .where(Quote.reference_number == reference_number)
        )
        return result.scalar_one() > 0

    async def count_all(self) -> int:
        """Global quote count — used for sequential reference numbers."""
        result = await self.session.execute(
            select(func.count()).select_from(Quote)
        )
        return result.scalar_one()

    async def count_for_org(self, organization_id: uuid.UUID) -> int:
        result = await self.session.execute(
            select(func.count())
            .select_from(Quote)
            .where(Quote.organization_id == organization_id)
        )
        return result.scalar_one()


class QuoteItemRepository(BaseRepository[QuoteItem]):
    model_class = QuoteItem

    async def list_for_quote(self, quote_id: uuid.UUID) -> list[QuoteItem]:
        result = await self.session.execute(
            select(QuoteItem)
            .where(QuoteItem.quote_id == quote_id)
            .order_by(QuoteItem.sort_order.asc(), QuoteItem.created_at.asc())
        )
        return list(result.scalars().all())

    async def delete_all_for_quote(self, quote_id: uuid.UUID) -> None:
        """Remove all items for a quote — used in full-replace updates."""
        items = await self.list_for_quote(quote_id)
        for item in items:
            await self.session.delete(item)
        await self.session.flush()


class QuoteDocumentRepository(BaseRepository[QuoteDocument]):
    model_class = QuoteDocument

    async def list_for_quote(
        self, quote_id: uuid.UUID, *, customer_only: bool = False
    ) -> list[QuoteDocument]:
        filters: list[Any] = [QuoteDocument.quote_id == quote_id]
        if customer_only:
            filters.append(QuoteDocument.is_customer_visible.is_(True))
        result = await self.session.execute(
            select(QuoteDocument)
            .where(and_(*filters))
            .order_by(QuoteDocument.created_at.asc())
        )
        return list(result.scalars().all())


class OrderRepository(BaseRepository[Order]):
    model_class = Order

    async def get_for_org(
        self, order_id: uuid.UUID, organization_id: uuid.UUID
    ) -> Order:
        result = await self.session.execute(
            select(Order).where(
                Order.id == order_id,
                Order.organization_id == organization_id,
            )
        )
        order = result.scalar_one_or_none()
        if order is None:
            raise NotFoundError(f"Order {order_id} not found")
        return order

    async def get_by_quote(self, quote_id: uuid.UUID) -> Order | None:
        result = await self.session.execute(
            select(Order).where(Order.quote_id == quote_id)
        )
        return result.scalar_one_or_none()

    async def count_all(self) -> int:
        result = await self.session.execute(
            select(func.count()).select_from(Order)
        )
        return result.scalar_one()

    async def reference_exists(self, reference_number: str) -> bool:
        result = await self.session.execute(
            select(func.count())
            .select_from(Order)
            .where(Order.reference_number == reference_number)
        )
        return result.scalar_one() > 0
