"""
CRM activities router — IDS internal only.

All endpoints require Permission.CRM_READ or CRM_WRITE.
Customer roles receive 403 at the permission check before any data is returned.

Endpoints:
  GET    /api/v1/crm/activities              — list (crm:read; filter by org)
  POST   /api/v1/crm/activities              — create (crm:write)
  GET    /api/v1/crm/activities/{id}         — detail (crm:read)
  PATCH  /api/v1/crm/activities/{id}         — update (crm:write)
  POST   /api/v1/crm/activities/{id}/complete-follow-up  — mark done (crm:write)
  GET    /api/v1/crm/follow-ups/overdue      — overdue list (crm:read)
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Annotated

import structlog
from fastapi import APIRouter, Depends, Query, status

from app.application.services.crm_service import CRMService
from app.core.dependencies import AuthUser, DbSession, require_permission
from app.core.pagination import Page, PaginationParams, paginate
from app.core.permissions import Permission
from app.infrastructure.database.repositories.audit_repository import AuditRepository
from app.infrastructure.database.repositories.crm_repository import CRMRepository
from app.interfaces.schemas.crm import (
    CompleteFollowUpRequest,
    CreateCRMActivityRequest,
    CRMActivitySchema,
    UpdateCRMActivityRequest,
)

log = structlog.get_logger(__name__)

router = APIRouter(prefix="/crm", tags=["CRM"])


def _get_crm_service(session: DbSession) -> CRMService:
    return CRMService(
        crm_repo=CRMRepository(session),
        audit_repo=AuditRepository(session),
    )


CRMServiceDep = Annotated[CRMService, Depends(_get_crm_service)]


@router.get(
    "/activities",
    summary="List CRM activities (IDS internal)",
    response_model=Page[CRMActivitySchema],
)
async def list_activities(
    caller: Annotated[AuthUser, require_permission(Permission.CRM_READ)],
    service: CRMServiceDep,
    pagination: Annotated[PaginationParams, Depends()],
    organization_id: uuid.UUID = Query(..., description="Filter by organisation"),
    activity_type: str | None = Query(default=None),
    created_by: uuid.UUID | None = Query(default=None),
    from_date: datetime | None = Query(default=None),
    to_date: datetime | None = Query(default=None),
) -> Page[CRMActivitySchema]:
    items, total = await service._crm.list_for_org(
        organization_id=organization_id,
        activity_type=activity_type,
        created_by=created_by,
        from_date=from_date,
        to_date=to_date,
        limit=pagination.limit,
        offset=pagination.offset,
    )
    return paginate(
        [CRMActivitySchema.model_validate(a) for a in items],
        total=total,
        params=pagination,
    )


@router.post(
    "/activities",
    status_code=status.HTTP_201_CREATED,
    summary="Log a CRM activity",
    response_model=CRMActivitySchema,
)
async def create_activity(
    body: CreateCRMActivityRequest,
    caller: Annotated[AuthUser, require_permission(Permission.CRM_WRITE)],
    service: CRMServiceDep,
) -> CRMActivitySchema:
    activity = await service.create_activity(
        organization_id=body.organization_id,
        actor_id=caller.user_uuid,
        actor_role=str(caller.role),
        activity_type=body.activity_type,
        subject=body.subject,
        activity_date=body.activity_date,
        description=body.description,
        outcome=body.outcome,
        follow_up_date=body.follow_up_date,
        contact_user_id=body.contact_user_id,
        rfq_id=body.rfq_id,
        quote_id=body.quote_id,
        order_id=body.order_id,
    )
    return CRMActivitySchema.model_validate(activity)


@router.get(
    "/activities/{activity_id}",
    summary="Get CRM activity detail",
    response_model=CRMActivitySchema,
)
async def get_activity(
    activity_id: uuid.UUID,
    organization_id: uuid.UUID = Query(...),
    caller: Annotated[AuthUser, require_permission(Permission.CRM_READ)] = None,
    service: CRMServiceDep = None,
) -> CRMActivitySchema:
    activity = await service._crm.get_by_id_for_org(activity_id, organization_id)
    return CRMActivitySchema.model_validate(activity)


@router.patch(
    "/activities/{activity_id}",
    summary="Update a CRM activity",
    response_model=CRMActivitySchema,
)
async def update_activity(
    activity_id: uuid.UUID,
    body: UpdateCRMActivityRequest,
    caller: Annotated[AuthUser, require_permission(Permission.CRM_WRITE)],
    service: CRMServiceDep,
    organization_id: uuid.UUID = Query(...),
) -> CRMActivitySchema:
    activity = await service.update_activity(
        activity_id=activity_id,
        organization_id=organization_id,
        actor_id=caller.user_uuid,
        actor_role=str(caller.role),
        updates=body.to_update_dict(),
    )
    return CRMActivitySchema.model_validate(activity)


@router.post(
    "/activities/{activity_id}/complete-follow-up",
    status_code=status.HTTP_200_OK,
    summary="Mark a follow-up as completed",
    response_model=CRMActivitySchema,
)
async def complete_follow_up(
    activity_id: uuid.UUID,
    body: CompleteFollowUpRequest,
    caller: Annotated[AuthUser, require_permission(Permission.CRM_WRITE)],
    service: CRMServiceDep,
    organization_id: uuid.UUID = Query(...),
) -> CRMActivitySchema:
    activity = await service.mark_follow_up_complete(
        activity_id=activity_id,
        organization_id=organization_id,
        actor_id=caller.user_uuid,
        actor_role=str(caller.role),
        outcome=body.outcome,
    )
    return CRMActivitySchema.model_validate(activity)


@router.get(
    "/follow-ups/overdue",
    summary="List overdue follow-ups (IDS internal)",
    response_model=Page[CRMActivitySchema],
)
async def list_overdue_follow_ups(
    caller: Annotated[AuthUser, require_permission(Permission.CRM_READ)],
    service: CRMServiceDep,
    pagination: Annotated[PaginationParams, Depends()],
    organization_id: uuid.UUID | None = Query(default=None),
) -> Page[CRMActivitySchema]:
    """
    Returns activities with a past follow_up_date that haven't been cleared.
    IDS_SALES: can filter by their own org; IDS_MANAGER: any org.
    """
    from datetime import timezone
    org_id = organization_id or caller.organization_uuid
    if org_id is None:
        return Page(items=[], page=pagination.page, page_size=pagination.page_size, total=0)

    items, total = await service._crm.list_for_org(
        organization_id=org_id,
        overdue_follow_ups_only=True,
        limit=pagination.limit,
        offset=pagination.offset,
    )
    return paginate(
        [CRMActivitySchema.model_validate(a) for a in items],
        total=total,
        params=pagination,
    )
