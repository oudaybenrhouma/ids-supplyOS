"""
Notifications router — in-app notification management.

All endpoints are authenticated. Users can only see their own notifications.
Tenant isolation is enforced at the repository level (user_id filter).

Endpoints:
  GET    /notifications              — list current user's notifications
  GET    /notifications/unread-count — count unread notifications
  POST   /notifications/{id}/read   — mark one notification as read
  POST   /notifications/read-all    — mark all as read
"""
from __future__ import annotations

import uuid
from typing import Annotated

import structlog
from fastapi import APIRouter, Depends, Query, status

from app.application.services.notification_service import NotificationService
from app.core.dependencies import AuthUser, DbSession
from app.core.pagination import Page, PaginationParams, paginate
from app.infrastructure.database.repositories.notification_repository import (
    NotificationRepository,
)
from app.infrastructure.database.repositories.user_repository import UserRepository
from app.interfaces.schemas.notification import (
    MarkAllReadResponse,
    MarkReadResponse,
    NotificationSchema,
    UnreadCountSchema,
)

log = structlog.get_logger(__name__)

router = APIRouter(prefix="/notifications", tags=["Notifications"])


# ------------------------------------------------------------------ #
# Dependency factory
# ------------------------------------------------------------------ #

def _get_notification_service(session: DbSession) -> NotificationService:
    return NotificationService(
        notification_repo=NotificationRepository(session),
        user_repo=UserRepository(session),
    )


NotifSvcDep = Annotated[NotificationService, Depends(_get_notification_service)]


# ------------------------------------------------------------------ #
# List notifications
# ------------------------------------------------------------------ #

@router.get(
    "",
    response_model=Page[NotificationSchema],
    summary="List current user's notifications",
)
async def list_notifications(
    actor: AuthUser,
    svc: NotifSvcDep,
    pagination: Annotated[PaginationParams, Depends()],
    unread_only: bool = Query(False, description="If true, return only unread notifications"),
) -> Page[NotificationSchema]:
    items, total = await svc.list_notifications(
        actor=actor,
        unread_only=unread_only,
        limit=pagination.limit,
        offset=pagination.offset,
    )
    return paginate(
        [NotificationSchema.model_validate(n) for n in items], total, pagination
    )


# ------------------------------------------------------------------ #
# Unread count
# ------------------------------------------------------------------ #

@router.get(
    "/unread-count",
    response_model=UnreadCountSchema,
    summary="Get unread notification count",
)
async def get_unread_count(
    actor: AuthUser,
    svc: NotifSvcDep,
) -> UnreadCountSchema:
    count = await svc.get_unread_count(actor=actor)
    return UnreadCountSchema(unread_count=count)


# ------------------------------------------------------------------ #
# Mark one as read
# ------------------------------------------------------------------ #

@router.post(
    "/{notification_id}/read",
    response_model=MarkReadResponse,
    summary="Mark a notification as read",
)
async def mark_read(
    notification_id: uuid.UUID,
    actor: AuthUser,
    svc: NotifSvcDep,
) -> MarkReadResponse:
    notif = await svc.mark_read(actor=actor, notification_id=notification_id)
    return MarkReadResponse(id=notif.id, is_read=notif.is_read)


# ------------------------------------------------------------------ #
# Mark all as read
# ------------------------------------------------------------------ #

@router.post(
    "/read-all",
    response_model=MarkAllReadResponse,
    summary="Mark all notifications as read",
)
async def mark_all_read(
    actor: AuthUser,
    svc: NotifSvcDep,
) -> MarkAllReadResponse:
    count = await svc.mark_all_read(actor=actor)
    return MarkAllReadResponse(updated_count=count)
