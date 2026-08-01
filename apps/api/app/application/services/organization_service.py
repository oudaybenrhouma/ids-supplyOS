"""
OrganizationService — CRUD for organisations and their sites.

Permission model:
  - IDS internal (org:read)   → read any organisation
  - IDS internal (org:manage) → create / update / deactivate any org or site
  - CUSTOMER_ADMIN (org:read) → read own organisation and its sites only
  - Customers cannot create organisations or manage other orgs' sites

Tenant isolation:
  Customer reads are gated at the router by checking
  current_user.organization_id == requested org id before calling here.
  Services in this module trust that the router has already verified access.

No FastAPI imports — pure business logic.
"""
from __future__ import annotations

import uuid
from typing import Any

import structlog

from app.core.errors import AlreadyExistsError, BusinessRuleError
from app.infrastructure.database.models.organization import Organization, OrganizationSite
from app.infrastructure.database.repositories.audit_repository import AuditRepository
from app.infrastructure.database.repositories.organization_repository import (
    OrganizationRepository,
    OrganizationSiteRepository,
)

log = structlog.get_logger(__name__)


class OrganizationService:
    def __init__(
        self,
        org_repo: OrganizationRepository,
        site_repo: OrganizationSiteRepository,
        audit_repo: AuditRepository,
    ) -> None:
        self._orgs = org_repo
        self._sites = site_repo
        self._audit = audit_repo

    # ---------------------------------------------------------------- #
    # Organisation CRUD
    # ---------------------------------------------------------------- #

    async def create_organization(
        self,
        *,
        name: str,
        slug: str,
        actor_id: uuid.UUID,
        actor_role: str,
        tax_id: str | None = None,
        industry: str | None = None,
        country: str = "TN",
        city: str | None = None,
        address: str | None = None,
        postal_code: str | None = None,
        phone: str | None = None,
        website: str | None = None,
        notes: str | None = None,
        assigned_sales_rep_id: uuid.UUID | None = None,
    ) -> Organization:
        if await self._orgs.exists_by_slug(slug):
            raise AlreadyExistsError(f"Slug '{slug}' is already in use")
        if tax_id and await self._orgs.exists_by_tax_id(tax_id):
            raise AlreadyExistsError(f"Tax ID '{tax_id}' is already in use")

        org = await self._orgs.create(
            name=name,
            slug=slug,
            tax_id=tax_id,
            industry=industry,
            country=country,
            city=city,
            address=address,
            postal_code=postal_code,
            phone=phone,
            website=website,
            notes=notes,
            is_ids_tenant=False,
            is_active=True,
        )
        await self._audit.log(
            action="organization_created",
            entity_type="organization",
            entity_id=str(org.id),
            actor_user_id=actor_id,
            actor_role=actor_role,
            after_state={"name": name, "slug": slug},
        )
        log.info("organization_created", org_id=str(org.id), name=name)
        return org

    async def update_organization(
        self,
        org_id: uuid.UUID,
        actor_id: uuid.UUID,
        actor_role: str,
        updates: dict[str, Any],
    ) -> Organization:
        org = await self._orgs.get_by_id(org_id)
        before = {"name": org.name, "slug": org.slug, "is_active": org.is_active}

        if "slug" in updates and updates["slug"] != org.slug:
            if await self._orgs.exists_by_slug(updates["slug"], exclude_id=org_id):
                raise AlreadyExistsError(f"Slug '{updates['slug']}' is already in use")

        if "tax_id" in updates and updates["tax_id"] and updates["tax_id"] != org.tax_id:
            if await self._orgs.exists_by_tax_id(updates["tax_id"], exclude_id=org_id):
                raise AlreadyExistsError(f"Tax ID '{updates['tax_id']}' is already in use")

        # Apply updates
        for field, value in updates.items():
            setattr(org, field, value)

        org = await self._orgs.save(org)
        await self._audit.log(
            action="organization_updated",
            entity_type="organization",
            entity_id=str(org.id),
            actor_user_id=actor_id,
            actor_role=actor_role,
            before_state=before,
            after_state=updates,
        )
        return org

    async def deactivate_organization(
        self,
        org_id: uuid.UUID,
        actor_id: uuid.UUID,
        actor_role: str,
    ) -> Organization:
        org = await self._orgs.get_by_id(org_id)
        if org.is_ids_tenant:
            raise BusinessRuleError("Cannot deactivate the IDS tenant organisation")
        org.is_active = False
        org = await self._orgs.save(org)
        await self._audit.log(
            action="organization_deactivated",
            entity_type="organization",
            entity_id=str(org.id),
            actor_user_id=actor_id,
            actor_role=actor_role,
        )
        return org

    async def reactivate_organization(
        self,
        org_id: uuid.UUID,
        actor_id: uuid.UUID,
        actor_role: str,
    ) -> Organization:
        org = await self._orgs.get_by_id(org_id)
        org.is_active = True
        org = await self._orgs.save(org)
        await self._audit.log(
            action="organization_reactivated",
            entity_type="organization",
            entity_id=str(org.id),
            actor_user_id=actor_id,
            actor_role=actor_role,
        )
        return org

    # ---------------------------------------------------------------- #
    # Site CRUD
    # ---------------------------------------------------------------- #

    async def create_site(
        self,
        org_id: uuid.UUID,
        actor_id: uuid.UUID,
        actor_role: str,
        *,
        name: str,
        site_code: str | None = None,
        address: str | None = None,
        city: str | None = None,
        postal_code: str | None = None,
        contact_name: str | None = None,
        contact_email: str | None = None,
        contact_phone: str | None = None,
        notes: str | None = None,
    ) -> OrganizationSite:
        # Verify org exists
        await self._orgs.get_by_id(org_id)

        site = await self._sites.create(
            organization_id=org_id,
            name=name,
            site_code=site_code,
            address=address,
            city=city,
            postal_code=postal_code,
            contact_name=contact_name,
            contact_email=contact_email,
            contact_phone=contact_phone,
            notes=notes,
            is_active=True,
        )
        await self._audit.log(
            action="site_created",
            entity_type="organization_site",
            entity_id=str(site.id),
            actor_user_id=actor_id,
            actor_role=actor_role,
            organization_id=org_id,
            after_state={"name": name, "org_id": str(org_id)},
        )
        return site

    async def update_site(
        self,
        org_id: uuid.UUID,
        site_id: uuid.UUID,
        actor_id: uuid.UUID,
        actor_role: str,
        updates: dict[str, Any],
    ) -> OrganizationSite:
        site = await self._sites.get_by_id_for_org(site_id, org_id)
        before = {"name": site.name, "is_active": site.is_active}
        for field, value in updates.items():
            setattr(site, field, value)
        site = await self._sites.save(site)
        await self._audit.log(
            action="site_updated",
            entity_type="organization_site",
            entity_id=str(site.id),
            actor_user_id=actor_id,
            actor_role=actor_role,
            organization_id=org_id,
            before_state=before,
            after_state=updates,
        )
        return site

    async def deactivate_site(
        self,
        org_id: uuid.UUID,
        site_id: uuid.UUID,
        actor_id: uuid.UUID,
        actor_role: str,
    ) -> OrganizationSite:
        site = await self._sites.get_by_id_for_org(site_id, org_id)
        site.is_active = False
        site = await self._sites.save(site)
        await self._audit.log(
            action="site_deactivated",
            entity_type="organization_site",
            entity_id=str(site.id),
            actor_user_id=actor_id,
            actor_role=actor_role,
            organization_id=org_id,
        )
        return site
