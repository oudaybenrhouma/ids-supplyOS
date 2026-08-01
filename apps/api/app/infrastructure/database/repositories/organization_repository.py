"""
OrganizationRepository and OrganizationSiteRepository.

These repositories follow the naming convention from docs/REPO_STANDARDS.md:
  - get_by_id_for_org(id, org_id) — tenant-scoped (customer-facing APIs)
  - get_by_id(id)                 — unscoped  (IDS internal APIs only)

All customer-facing service methods must use the ``_for_org`` variants.
"""
from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import NotFoundError
from app.infrastructure.database.models.organization import Organization, OrganizationSite
from app.infrastructure.database.repositories.base import BaseRepository


class OrganizationRepository(BaseRepository[Organization]):
    """
    Repository for the ``organizations`` table.

    The ``organizations`` table is the tenant anchor — it is NOT itself
    tenant-scoped (it IS the tenant), so there is no ``_for_org`` variant
    for the organization itself.

    Tenant isolation: callers enforce isolation by checking
    ``current_user.organization_id`` before exposing org data to customers.
    """

    model_class = Organization

    async def get_by_slug(self, slug: str) -> Organization | None:
        """Fetch by URL-safe slug. Returns None if not found."""
        result = await self.session.execute(
            select(Organization).where(Organization.slug == slug)
        )
        return result.scalar_one_or_none()

    async def get_by_slug_or_raise(self, slug: str) -> Organization:
        """Fetch by slug. Raises NotFoundError if missing."""
        org = await self.get_by_slug(slug)
        if org is None:
            raise NotFoundError(f"Organisation with slug '{slug}' not found")
        return org

    async def get_ids_tenant(self) -> Organization | None:
        """Return the IDS internal organisation (is_ids_tenant=True)."""
        result = await self.session.execute(
            select(Organization).where(Organization.is_ids_tenant.is_(True))
        )
        return result.scalar_one_or_none()

    async def list_active(
        self,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[list[Organization], int]:
        """
        List all active organisations with total count.
        Used by IDS internal org list endpoints.
        """
        from sqlalchemy import func as sa_func

        count_q = select(sa_func.count()).select_from(Organization).where(
            Organization.is_active.is_(True)
        )
        total = (await self.session.execute(count_q)).scalar_one()

        items_q = (
            select(Organization)
            .where(Organization.is_active.is_(True))
            .order_by(Organization.name)
            .offset(offset)
            .limit(limit)
        )
        items = list((await self.session.execute(items_q)).scalars().all())
        return items, total

    async def exists_by_slug(self, slug: str, exclude_id: uuid.UUID | None = None) -> bool:
        """Check if a slug is already in use (for uniqueness validation)."""
        q = select(Organization.id).where(Organization.slug == slug)
        if exclude_id is not None:
            q = q.where(Organization.id != exclude_id)
        result = await self.session.execute(q)
        return result.scalar_one_or_none() is not None

    async def exists_by_tax_id(self, tax_id: str, exclude_id: uuid.UUID | None = None) -> bool:
        """Check if a tax_id is already in use."""
        q = select(Organization.id).where(Organization.tax_id == tax_id)
        if exclude_id is not None:
            q = q.where(Organization.id != exclude_id)
        result = await self.session.execute(q)
        return result.scalar_one_or_none() is not None


class OrganizationSiteRepository(BaseRepository[OrganizationSite]):
    """
    Repository for the ``organization_sites`` table.

    All site queries are tenant-scoped — sites belong to an organisation
    and must only be returned to users of that organisation.
    """

    model_class = OrganizationSite

    async def get_by_id_for_org(
        self, site_id: uuid.UUID, organization_id: uuid.UUID
    ) -> OrganizationSite:
        """
        Fetch a site by ID, verified to belong to the specified organisation.
        Raises NotFoundError if missing or belongs to a different organisation.
        """
        result = await self.session.execute(
            select(OrganizationSite).where(
                OrganizationSite.id == site_id,
                OrganizationSite.organization_id == organization_id,
            )
        )
        site = result.scalar_one_or_none()
        if site is None:
            raise NotFoundError(f"Site {site_id} not found")
        return site

    async def list_for_org(
        self,
        organization_id: uuid.UUID,
        active_only: bool = True,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[list[OrganizationSite], int]:
        """
        List all sites for a given organisation.
        Always tenant-scoped — never returns sites from other organisations.
        """
        from sqlalchemy import func as sa_func

        q = select(OrganizationSite).where(
            OrganizationSite.organization_id == organization_id
        )
        count_q = select(sa_func.count()).select_from(OrganizationSite).where(
            OrganizationSite.organization_id == organization_id
        )
        if active_only:
            q = q.where(OrganizationSite.is_active.is_(True))
            count_q = count_q.where(OrganizationSite.is_active.is_(True))

        total = (await self.session.execute(count_q)).scalar_one()
        items = list(
            (
                await self.session.execute(
                    q.order_by(OrganizationSite.name).offset(offset).limit(limit)
                )
            )
            .scalars()
            .all()
        )
        return items, total
