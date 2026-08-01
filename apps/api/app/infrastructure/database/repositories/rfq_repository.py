"""
RFQ Repository — data-access layer for RFQ, RFQItem, RFQDocument.

All customer-facing queries are tenant-scoped by organization_id.
IDS internal queries may cross org boundaries.

No business logic here — only query construction and persistence.
Status transition validation lives in RFQService.
"""
from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import selectinload

from app.core.errors import NotFoundError
from app.domain.enums import RFQStatus
from app.infrastructure.database.models.rfq import RFQ, RFQDocument, RFQItem
from app.infrastructure.database.repositories.base import BaseRepository


class RFQRepository(BaseRepository[RFQ]):
    model_class = RFQ

    # ------------------------------------------------------------------ #
    # Single-record fetches
    # ------------------------------------------------------------------ #

    async def get_with_items(self, rfq_id: uuid.UUID) -> RFQ:
        """
        Fetch an RFQ with its items and documents eagerly loaded.
        Raises NotFoundError if not found.
        """
        result = await self.session.execute(
            select(RFQ)
            .where(RFQ.id == rfq_id)
            .options(
                selectinload(RFQ.items),
                selectinload(RFQ.documents),
            )
        )
        rfq = result.scalar_one_or_none()
        if rfq is None:
            raise NotFoundError(f"RFQ {rfq_id} not found")
        return rfq

    async def get_with_items_for_org(
        self, rfq_id: uuid.UUID, organization_id: uuid.UUID
    ) -> RFQ:
        """
        Fetch an RFQ with items, scoped to a specific organisation.
        Raises NotFoundError if the RFQ does not exist or belongs to a different org.
        """
        result = await self.session.execute(
            select(RFQ)
            .where(
                RFQ.id == rfq_id,
                RFQ.organization_id == organization_id,
            )
            .options(
                selectinload(RFQ.items),
                selectinload(RFQ.documents),
            )
        )
        rfq = result.scalar_one_or_none()
        if rfq is None:
            raise NotFoundError(f"RFQ {rfq_id} not found")
        return rfq

    async def get_by_reference(self, reference_number: str) -> RFQ | None:
        """Fetch by reference number. Returns None if not found."""
        result = await self.session.execute(
            select(RFQ).where(RFQ.reference_number == reference_number)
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
    ) -> tuple[list[RFQ], int]:
        """
        List RFQs for a single organisation (customer view).
        Returns (items, total_count) for pagination.
        """
        filters: list[Any] = [RFQ.organization_id == organization_id]
        if status:
            filters.append(RFQ.status == status)

        count_result = await self.session.execute(
            select(func.count()).select_from(RFQ).where(and_(*filters))
        )
        total = count_result.scalar_one()

        result = await self.session.execute(
            select(RFQ)
            .where(and_(*filters))
            .order_by(RFQ.created_at.desc())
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
        assigned_to: uuid.UUID | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[RFQ], int]:
        """
        IDS internal view — all RFQs with optional filters.
        Returns (items, total_count).
        """
        filters: list[Any] = []
        if status:
            filters.append(RFQ.status == status)
        if organization_id:
            filters.append(RFQ.organization_id == organization_id)
        if assigned_to:
            filters.append(RFQ.assigned_to == assigned_to)

        stmt = select(RFQ)
        count_stmt = select(func.count()).select_from(RFQ)
        if filters:
            stmt = stmt.where(and_(*filters))
            count_stmt = count_stmt.where(and_(*filters))

        count_result = await self.session.execute(count_stmt)
        total = count_result.scalar_one()

        result = await self.session.execute(
            stmt.order_by(RFQ.created_at.desc()).offset(offset).limit(limit)
        )
        return list(result.scalars().all()), total

    # ------------------------------------------------------------------ #
    # Reference number uniqueness check
    # ------------------------------------------------------------------ #

    async def reference_exists(self, reference_number: str) -> bool:
        result = await self.session.execute(
            select(func.count())
            .select_from(RFQ)
            .where(RFQ.reference_number == reference_number)
        )
        return result.scalar_one() > 0

    async def count_for_org(self, organization_id: uuid.UUID) -> int:
        """Count all RFQs for an org — used for sequential reference numbers."""
        result = await self.session.execute(
            select(func.count())
            .select_from(RFQ)
            .where(RFQ.organization_id == organization_id)
        )
        return result.scalar_one()


class RFQItemRepository(BaseRepository[RFQItem]):
    model_class = RFQItem

    async def list_for_rfq(self, rfq_id: uuid.UUID) -> list[RFQItem]:
        result = await self.session.execute(
            select(RFQItem)
            .where(RFQItem.rfq_id == rfq_id)
            .order_by(RFQItem.sort_order.asc(), RFQItem.created_at.asc())
        )
        return list(result.scalars().all())

    async def count_for_rfq(self, rfq_id: uuid.UUID) -> int:
        result = await self.session.execute(
            select(func.count()).select_from(RFQItem).where(RFQItem.rfq_id == rfq_id)
        )
        return result.scalar_one()

    async def delete_all_for_rfq(self, rfq_id: uuid.UUID) -> None:
        """Remove all items for an RFQ — used in full-replace updates."""
        items = await self.list_for_rfq(rfq_id)
        for item in items:
            await self.session.delete(item)
        await self.session.flush()


class RFQDocumentRepository(BaseRepository[RFQDocument]):
    model_class = RFQDocument

    async def list_for_rfq(self, rfq_id: uuid.UUID) -> list[RFQDocument]:
        result = await self.session.execute(
            select(RFQDocument)
            .where(RFQDocument.rfq_id == rfq_id)
            .order_by(RFQDocument.created_at.asc())
        )
        return list(result.scalars().all())

    async def count_for_rfq(self, rfq_id: uuid.UUID) -> int:
        result = await self.session.execute(
            select(func.count())
            .select_from(RFQDocument)
            .where(RFQDocument.rfq_id == rfq_id)
        )
        return result.scalar_one()
