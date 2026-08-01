"""
Organizations and Sites router.

Endpoints:
  GET    /api/v1/organizations              — list (IDS internal)
  POST   /api/v1/organizations              — create (org:manage)
  GET    /api/v1/organizations/{id}         — detail (org:read; customer: own only)
  PATCH  /api/v1/organizations/{id}         — update (org:manage)
  POST   /api/v1/organizations/{id}/deactivate   — deactivate (org:manage)
  POST   /api/v1/organizations/{id}/reactivate   — reactivate (org:manage)
  GET    /api/v1/organizations/{id}/sites        — list sites (org:read; tenant-scoped)
  POST   /api/v1/organizations/{id}/sites        — create site (org:manage)
  GET    /api/v1/organizations/{id}/sites/{sid}  — site detail
  PATCH  /api/v1/organizations/{id}/sites/{sid}  — update site
  POST   /api/v1/organizations/{id}/sites/{sid}/deactivate

No business logic here — delegate to OrganizationService.
"""
from __future__ import annotations

import uuid
from typing import Annotated

import structlog
from fastapi import APIRouter, Depends, Query, status

from app.application.services.organization_service import OrganizationService
from app.core.dependencies import (
    AuthUser,
    DbSession,
    RequestId,
    require_permission,
    verify_org_access,
)
from app.core.pagination import Page, PaginationParams, paginate
from app.core.permissions import Permission
from app.infrastructure.database.repositories.audit_repository import AuditRepository
from app.infrastructure.database.repositories.organization_repository import (
    OrganizationRepository,
    OrganizationSiteRepository,
)
from app.interfaces.schemas.organizations import (
    CreateOrganizationRequest,
    CreateSiteRequest,
    OrganizationInternalSchema,
    OrganizationPublicSchema,
    SiteSchema,
    UpdateOrganizationRequest,
    UpdateSiteRequest,
)

log = structlog.get_logger(__name__)

router = APIRouter(prefix="/organizations", tags=["Organizations"])


# ------------------------------------------------------------------ #
# Dependency helpers
# ------------------------------------------------------------------ #

def _get_org_service(session: DbSession) -> OrganizationService:
    return OrganizationService(
        org_repo=OrganizationRepository(session),
        site_repo=OrganizationSiteRepository(session),
        audit_repo=AuditRepository(session),
    )


OrgServiceDep = Annotated[OrganizationService, Depends(_get_org_service)]


# ------------------------------------------------------------------ #
# Helpers: pick the right response schema based on caller role
# ------------------------------------------------------------------ #

def _org_schema(org, user: AuthUser):
    if user.is_ids_internal:
        return OrganizationInternalSchema.model_validate(org)
    return OrganizationPublicSchema.model_validate(org)


# ------------------------------------------------------------------ #
# Organisation endpoints
# ------------------------------------------------------------------ #

@router.get(
    "",
    summary="List organisations (IDS internal)",
    response_model=Page[OrganizationInternalSchema],
)
async def list_organizations(
    user: Annotated[AuthUser, require_permission(Permission.ORG_READ)],
    service: OrgServiceDep,
    pagination: Annotated[PaginationParams, Depends()],
    active_only: bool = Query(default=True),
) -> Page[OrganizationInternalSchema]:
    """
    IDS internal endpoint — returns all organisations with the internal schema
    (including notes).  Customer users receive 403 because they lack org:read
    scope for all orgs (they use GET /organizations/{id} for their own).
    """
    items, total = await service._orgs.list_active(
        limit=pagination.limit, offset=pagination.offset
    )
    return paginate(
        [OrganizationInternalSchema.model_validate(o) for o in items],
        total=total,
        params=pagination,
    )


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    summary="Create a new customer organisation",
    response_model=OrganizationInternalSchema,
)
async def create_organization(
    body: CreateOrganizationRequest,
    user: Annotated[AuthUser, require_permission(Permission.ORG_MANAGE)],
    service: OrgServiceDep,
) -> OrganizationInternalSchema:
    org = await service.create_organization(
        name=body.name,
        slug=body.slug,
        actor_id=user.user_uuid,
        actor_role=str(user.role),
        tax_id=body.tax_id,
        industry=body.industry,
        country=body.country,
        city=body.city,
        address=body.address,
        postal_code=body.postal_code,
        phone=body.phone,
        website=body.website,
        notes=body.notes,
    )
    return OrganizationInternalSchema.model_validate(org)


@router.get(
    "/{org_id}",
    summary="Get organisation detail",
    response_model=OrganizationPublicSchema,
)
async def get_organization(
    org_id: uuid.UUID,
    user: Annotated[AuthUser, require_permission(Permission.ORG_READ)],
    service: OrgServiceDep,
):
    org = await service._orgs.get_by_id(org_id)
    # Customers can only see their own org
    if user.is_customer:
        verify_org_access(user, org.id)
    return _org_schema(org, user)


@router.patch(
    "/{org_id}",
    summary="Update organisation",
    response_model=OrganizationInternalSchema,
)
async def update_organization(
    org_id: uuid.UUID,
    body: UpdateOrganizationRequest,
    user: Annotated[AuthUser, require_permission(Permission.ORG_MANAGE)],
    service: OrgServiceDep,
) -> OrganizationInternalSchema:
    updates = body.to_update_dict()
    org = await service.update_organization(
        org_id=org_id,
        actor_id=user.user_uuid,
        actor_role=str(user.role),
        updates=updates,
    )
    return OrganizationInternalSchema.model_validate(org)


@router.post(
    "/{org_id}/deactivate",
    status_code=status.HTTP_200_OK,
    summary="Deactivate organisation",
    response_model=OrganizationInternalSchema,
)
async def deactivate_organization(
    org_id: uuid.UUID,
    user: Annotated[AuthUser, require_permission(Permission.ORG_MANAGE)],
    service: OrgServiceDep,
) -> OrganizationInternalSchema:
    org = await service.deactivate_organization(
        org_id=org_id,
        actor_id=user.user_uuid,
        actor_role=str(user.role),
    )
    return OrganizationInternalSchema.model_validate(org)


@router.post(
    "/{org_id}/reactivate",
    status_code=status.HTTP_200_OK,
    summary="Reactivate organisation",
    response_model=OrganizationInternalSchema,
)
async def reactivate_organization(
    org_id: uuid.UUID,
    user: Annotated[AuthUser, require_permission(Permission.ORG_MANAGE)],
    service: OrgServiceDep,
) -> OrganizationInternalSchema:
    org = await service.reactivate_organization(
        org_id=org_id,
        actor_id=user.user_uuid,
        actor_role=str(user.role),
    )
    return OrganizationInternalSchema.model_validate(org)


# ------------------------------------------------------------------ #
# Site endpoints
# ------------------------------------------------------------------ #

@router.get(
    "/{org_id}/sites",
    summary="List sites for an organisation",
    response_model=Page[SiteSchema],
)
async def list_sites(
    org_id: uuid.UUID,
    user: Annotated[AuthUser, require_permission(Permission.ORG_READ)],
    service: OrgServiceDep,
    pagination: Annotated[PaginationParams, Depends()],
    active_only: bool = Query(default=True),
) -> Page[SiteSchema]:
    if user.is_customer:
        verify_org_access(user, org_id)
    items, total = await service._sites.list_for_org(
        organization_id=org_id,
        active_only=active_only,
        limit=pagination.limit,
        offset=pagination.offset,
    )
    return paginate(
        [SiteSchema.model_validate(s) for s in items],
        total=total,
        params=pagination,
    )


@router.post(
    "/{org_id}/sites",
    status_code=status.HTTP_201_CREATED,
    summary="Add a site to an organisation",
    response_model=SiteSchema,
)
async def create_site(
    org_id: uuid.UUID,
    body: CreateSiteRequest,
    user: Annotated[AuthUser, require_permission(Permission.ORG_MANAGE)],
    service: OrgServiceDep,
) -> SiteSchema:
    site = await service.create_site(
        org_id=org_id,
        actor_id=user.user_uuid,
        actor_role=str(user.role),
        name=body.name,
        site_code=body.site_code,
        address=body.address,
        city=body.city,
        postal_code=body.postal_code,
        contact_name=body.contact_name,
        contact_email=body.contact_email,
        contact_phone=body.contact_phone,
        notes=body.notes,
    )
    return SiteSchema.model_validate(site)


@router.get(
    "/{org_id}/sites/{site_id}",
    summary="Get site detail",
    response_model=SiteSchema,
)
async def get_site(
    org_id: uuid.UUID,
    site_id: uuid.UUID,
    user: Annotated[AuthUser, require_permission(Permission.ORG_READ)],
    service: OrgServiceDep,
) -> SiteSchema:
    if user.is_customer:
        verify_org_access(user, org_id)
    site = await service._sites.get_by_id_for_org(site_id, org_id)
    return SiteSchema.model_validate(site)


@router.patch(
    "/{org_id}/sites/{site_id}",
    summary="Update a site",
    response_model=SiteSchema,
)
async def update_site(
    org_id: uuid.UUID,
    site_id: uuid.UUID,
    body: UpdateSiteRequest,
    user: Annotated[AuthUser, require_permission(Permission.ORG_MANAGE)],
    service: OrgServiceDep,
) -> SiteSchema:
    site = await service.update_site(
        org_id=org_id,
        site_id=site_id,
        actor_id=user.user_uuid,
        actor_role=str(user.role),
        updates=body.to_update_dict(),
    )
    return SiteSchema.model_validate(site)


@router.post(
    "/{org_id}/sites/{site_id}/deactivate",
    status_code=status.HTTP_200_OK,
    summary="Deactivate a site",
    response_model=SiteSchema,
)
async def deactivate_site(
    org_id: uuid.UUID,
    site_id: uuid.UUID,
    user: Annotated[AuthUser, require_permission(Permission.ORG_MANAGE)],
    service: OrgServiceDep,
) -> SiteSchema:
    site = await service.deactivate_site(
        org_id=org_id,
        site_id=site_id,
        actor_id=user.user_uuid,
        actor_role=str(user.role),
    )
    return SiteSchema.model_validate(site)
