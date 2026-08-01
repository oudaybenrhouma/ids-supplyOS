"""
Catalogue repositories: ProductRepository, CategoryRepository,
BrandRepository, ProductSpecRepository.

Visibility rule (enforced at repository level for customer queries):
  Customer-facing methods must filter to ACTIVE status +
  CUSTOMER_VISIBLE (or PUBLIC) visibility only.
  IDS internal methods have no such filter.
"""
from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import NotFoundError
from app.domain.enums import ProductStatus, ProductVisibility
from app.infrastructure.database.models.brand import Brand
from app.infrastructure.database.models.product import (
    Product,
    ProductCategory,
    ProductSpec,
)
from app.infrastructure.database.repositories.base import BaseRepository

# Visibility values that customer users may see
_CUSTOMER_VISIBLE_STATUSES = frozenset({ProductStatus.ACTIVE})
_CUSTOMER_VISIBLE_VISIBILITIES = frozenset(
    {ProductVisibility.CUSTOMER_VISIBLE, ProductVisibility.PUBLIC}
)


class ProductRepository(BaseRepository[Product]):
    model_class = Product

    # ---------------------------------------------------------------- #
    # Single-record fetches
    # ---------------------------------------------------------------- #

    async def get_by_id_customer(self, product_id: uuid.UUID) -> Product:
        """
        Fetch a product visible to customer users.
        Raises NotFoundError if the product doesn't exist or isn't customer-visible.
        """
        result = await self.session.execute(
            select(Product).where(
                Product.id == product_id,
                Product.status.in_([s.value for s in _CUSTOMER_VISIBLE_STATUSES]),
                Product.visibility.in_([v.value for v in _CUSTOMER_VISIBLE_VISIBILITIES]),
            )
        )
        product = result.scalar_one_or_none()
        if product is None:
            raise NotFoundError(f"Product {product_id} not found")
        return product

    async def get_by_sku(self, sku: str) -> Product | None:
        result = await self.session.execute(
            select(Product).where(Product.sku == sku)
        )
        return result.scalar_one_or_none()

    async def get_by_slug(self, slug: str) -> Product | None:
        result = await self.session.execute(
            select(Product).where(Product.slug == slug)
        )
        return result.scalar_one_or_none()

    # ---------------------------------------------------------------- #
    # List with filters — customer-safe variant
    # ---------------------------------------------------------------- #

    async def list_customer(
        self,
        *,
        category_id: uuid.UUID | None = None,
        brand_id: uuid.UUID | None = None,
        q: str | None = None,
        tags: list[str] | None = None,
        limit: int = 25,
        offset: int = 0,
    ) -> tuple[list[Product], int]:
        """
        List products visible to customer users.
        Automatically filters to ACTIVE + CUSTOMER_VISIBLE/PUBLIC.
        """
        base = (
            Product.status.in_([s.value for s in _CUSTOMER_VISIBLE_STATUSES]),
            Product.visibility.in_([v.value for v in _CUSTOMER_VISIBLE_VISIBILITIES]),
        )
        return await self._list_with_filters(
            *base,
            category_id=category_id,
            brand_id=brand_id,
            q=q,
            tags=tags,
            limit=limit,
            offset=offset,
        )

    # ---------------------------------------------------------------- #
    # List with filters — IDS internal variant (all statuses/visibilities)
    # ---------------------------------------------------------------- #

    async def list_internal(
        self,
        *,
        category_id: uuid.UUID | None = None,
        brand_id: uuid.UUID | None = None,
        status: str | None = None,
        visibility: str | None = None,
        q: str | None = None,
        tags: list[str] | None = None,
        limit: int = 25,
        offset: int = 0,
    ) -> tuple[list[Product], int]:
        """List products for IDS internal users — no visibility/status filter applied."""
        extra_filters: list[Any] = []
        if status:
            extra_filters.append(Product.status == status)
        if visibility:
            extra_filters.append(Product.visibility == visibility)

        return await self._list_with_filters(
            *extra_filters,
            category_id=category_id,
            brand_id=brand_id,
            q=q,
            tags=tags,
            limit=limit,
            offset=offset,
        )

    # ---------------------------------------------------------------- #
    # Shared filter builder
    # ---------------------------------------------------------------- #

    async def _list_with_filters(
        self,
        *base_filters: Any,
        category_id: uuid.UUID | None,
        brand_id: uuid.UUID | None,
        q: str | None,
        tags: list[str] | None,
        limit: int,
        offset: int,
    ) -> tuple[list[Product], int]:
        q_stmt = select(Product)
        cq_stmt = select(func.count()).select_from(Product)

        filters: list[Any] = list(base_filters)

        if category_id:
            filters.append(Product.category_id == category_id)
        if brand_id:
            filters.append(Product.brand_id == brand_id)
        if q and q.strip():
            term = f"%{q.strip().lower()}%"
            filters.append(
                or_(
                    Product.name.ilike(term),
                    Product.sku.ilike(term),
                    Product.short_description.ilike(term),
                )
            )
        if tags:
            from sqlalchemy.dialects.postgresql import array
            filters.append(Product.tags.overlap(array(tags)))

        if filters:
            q_stmt = q_stmt.where(*filters)
            cq_stmt = cq_stmt.where(*filters)

        total = (await self.session.execute(cq_stmt)).scalar_one()
        items = list(
            (
                await self.session.execute(
                    q_stmt.order_by(Product.name).offset(offset).limit(limit)
                )
            )
            .scalars()
            .all()
        )
        return items, total

    async def exists_by_sku(self, sku: str, exclude_id: uuid.UUID | None = None) -> bool:
        q = select(Product.id).where(Product.sku == sku)
        if exclude_id:
            q = q.where(Product.id != exclude_id)
        result = await self.session.execute(q)
        return result.scalar_one_or_none() is not None

    async def exists_by_slug(self, slug: str, exclude_id: uuid.UUID | None = None) -> bool:
        q = select(Product.id).where(Product.slug == slug)
        if exclude_id:
            q = q.where(Product.id != exclude_id)
        result = await self.session.execute(q)
        return result.scalar_one_or_none() is not None


class CategoryRepository(BaseRepository[ProductCategory]):
    model_class = ProductCategory

    async def get_by_slug(self, slug: str) -> ProductCategory | None:
        result = await self.session.execute(
            select(ProductCategory).where(ProductCategory.slug == slug)
        )
        return result.scalar_one_or_none()

    async def get_tree(self) -> list[ProductCategory]:
        """Return all active root categories (parent_id IS NULL)."""
        result = await self.session.execute(
            select(ProductCategory)
            .where(
                ProductCategory.parent_id.is_(None),
                ProductCategory.is_active.is_(True),
            )
            .order_by(ProductCategory.sort_order, ProductCategory.name)
        )
        return list(result.scalars().all())

    async def list_active(
        self, limit: int = 200, offset: int = 0
    ) -> tuple[list[ProductCategory], int]:
        cq = select(func.count()).select_from(ProductCategory).where(
            ProductCategory.is_active.is_(True)
        )
        total = (await self.session.execute(cq)).scalar_one()
        items = list(
            (
                await self.session.execute(
                    select(ProductCategory)
                    .where(ProductCategory.is_active.is_(True))
                    .order_by(ProductCategory.sort_order, ProductCategory.name)
                    .offset(offset)
                    .limit(limit)
                )
            )
            .scalars()
            .all()
        )
        return items, total

    async def exists_by_slug(
        self, slug: str, exclude_id: uuid.UUID | None = None
    ) -> bool:
        q = select(ProductCategory.id).where(ProductCategory.slug == slug)
        if exclude_id:
            q = q.where(ProductCategory.id != exclude_id)
        result = await self.session.execute(q)
        return result.scalar_one_or_none() is not None


class BrandRepository(BaseRepository[Brand]):
    model_class = Brand

    async def get_by_slug(self, slug: str) -> Brand | None:
        result = await self.session.execute(
            select(Brand).where(Brand.slug == slug)
        )
        return result.scalar_one_or_none()

    async def list_active(
        self, limit: int = 200, offset: int = 0
    ) -> tuple[list[Brand], int]:
        cq = select(func.count()).select_from(Brand).where(Brand.is_active.is_(True))
        total = (await self.session.execute(cq)).scalar_one()
        items = list(
            (
                await self.session.execute(
                    select(Brand)
                    .where(Brand.is_active.is_(True))
                    .order_by(Brand.name)
                    .offset(offset)
                    .limit(limit)
                )
            )
            .scalars()
            .all()
        )
        return items, total

    async def exists_by_slug(
        self, slug: str, exclude_id: uuid.UUID | None = None
    ) -> bool:
        q = select(Brand.id).where(Brand.slug == slug)
        if exclude_id:
            q = q.where(Brand.id != exclude_id)
        result = await self.session.execute(q)
        return result.scalar_one_or_none() is not None


class ProductSpecRepository(BaseRepository[ProductSpec]):
    model_class = ProductSpec

    async def list_for_product(self, product_id: uuid.UUID) -> list[ProductSpec]:
        result = await self.session.execute(
            select(ProductSpec)
            .where(ProductSpec.product_id == product_id)
            .order_by(ProductSpec.sort_order, ProductSpec.spec_name)
        )
        return list(result.scalars().all())

    async def delete_for_product(self, product_id: uuid.UUID) -> None:
        """Remove all specs for a product (used when replacing spec set)."""
        specs = await self.list_for_product(product_id)
        for spec in specs:
            await self.session.delete(spec)
        await self.session.flush()
