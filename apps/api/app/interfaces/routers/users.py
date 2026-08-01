"""
User management router.

Endpoints:
  GET    /api/v1/users             — list users (user:read; scoped by role)
  POST   /api/v1/users             — create user (user:manage)
  GET    /api/v1/users/{id}        — user detail (user:read; scoped)
  PATCH  /api/v1/users/{id}        — update user (user:manage)
  POST   /api/v1/users/{id}/deactivate  — deactivate (user:manage)
  POST   /api/v1/users/{id}/reactivate  — reactivate (IDS_ADMIN only)

Tenant isolation:
  - IDS internal: can list/view users across all orgs
  - CUSTOMER_ADMIN: can only see/manage users in their own org
  - All other customer roles: user:read but only their own profile via /me
"""
from __future__ import annotations

import uuid
from typing import Annotated

import structlog
from fastapi import APIRouter, Depends, Query, status

from app.application.services.user_management_service import UserManagementService
from app.core.dependencies import (
    AuthUser,
    DbSession,
    require_permission,
    verify_org_access,
)
from app.core.errors import PermissionDeniedError
from app.core.pagination import Page, PaginationParams, paginate
from app.core.permissions import Permission, UserRole
from app.infrastructure.database.repositories.audit_repository import AuditRepository
from app.infrastructure.database.repositories.user_repository import (
    UserRepository,
    UserSessionRepository,
)
from app.interfaces.schemas.auth import UserPublicSchema
from app.interfaces.schemas.users_mgmt import (
    CreateUserRequest,
    UpdateUserRequest,
    UserInternalSchema,
    UserListSchema,
)

log = structlog.get_logger(__name__)

router = APIRouter(prefix="/users", tags=["Users"])


def _get_user_mgmt_service(session: DbSession) -> UserManagementService:
    return UserManagementService(
        user_repo=UserRepository(session),
        session_repo=UserSessionRepository(session),
        audit_repo=AuditRepository(session),
    )


UserMgmtDep = Annotated[UserManagementService, Depends(_get_user_mgmt_service)]


def _user_schema(user, caller: AuthUser):
    if caller.is_ids_internal:
        return UserInternalSchema.model_validate(user)
    return UserPublicSchema.model_validate(user)


# ------------------------------------------------------------------ #
# List users
# ------------------------------------------------------------------ #

@router.get(
    "",
    summary="List users",
    response_model=Page[UserListSchema],
)
async def list_users(
    user: Annotated[AuthUser, require_permission(Permission.USER_READ)],
    service: UserMgmtDep,
    pagination: Annotated[PaginationParams, Depends()],
    organization_id: uuid.UUID | None = Query(
        default=None,
        description="Filter by organisation (IDS internal only)",
    ),
    role: str | None = Query(default=None),
    active_only: bool = Query(default=True),
) -> Page[UserListSchema]:
    """
    IDS internal: can filter by any organisation.
    CUSTOMER_ADMIN: always scoped to their own organisation.
    """
    if user.is_customer:
        org_id = user.organization_uuid
    elif organization_id:
        org_id = organization_id
    else:
        # IDS without filter — they'd need to specify org or we return nothing useful
        # In practice they always filter by org in the UI
        org_id = None

    if org_id is None:
        # Return empty list rather than all users across all orgs
        return Page(items=[], page=pagination.page, page_size=pagination.page_size, total=0)

    items, total = await service._users.list_by_organization(
        organization_id=org_id,
        limit=pagination.limit,
        offset=pagination.offset,
        active_only=active_only,
    )
    schemas = [UserListSchema.model_validate(u) for u in items]
    return paginate(schemas, total=total, params=pagination)


# ------------------------------------------------------------------ #
# Create user
# ------------------------------------------------------------------ #

@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    summary="Create a new user",
    response_model=UserPublicSchema,
)
async def create_user(
    body: CreateUserRequest,
    user: Annotated[AuthUser, require_permission(Permission.USER_MANAGE)],
    service: UserMgmtDep,
) -> UserPublicSchema:
    """
    IDS_ADMIN: any role, any org.
    CUSTOMER_ADMIN: CUSTOMER_* roles only within their own org.
    """
    # CUSTOMER_ADMIN must only create users in their own org
    if user.is_customer and str(body.organization_id) != str(user.organization_id):
        raise PermissionDeniedError(
            "Customer administrators can only create users within their own organisation"
        )

    new_user = await service.create_user(
        email=body.email,
        password=body.password,
        first_name=body.first_name,
        last_name=body.last_name,
        role=UserRole(body.role),
        organization_id=body.organization_id,
        actor_id=user.user_uuid,
        actor_role=user.role,
        job_title=body.job_title,
        phone=body.phone,
        site_id=body.site_id,
        preferred_language=body.preferred_language,
    )
    return UserPublicSchema.model_validate(new_user)


# ------------------------------------------------------------------ #
# Get / update user
# ------------------------------------------------------------------ #

@router.get(
    "/{user_id}",
    summary="Get user detail",
    response_model=UserPublicSchema,
)
async def get_user(
    user_id: uuid.UUID,
    caller: Annotated[AuthUser, require_permission(Permission.USER_READ)],
    service: UserMgmtDep,
):
    target = await service._users.get_by_id(user_id)
    if caller.is_customer:
        verify_org_access(caller, target.organization_id)
    return _user_schema(target, caller)


@router.patch(
    "/{user_id}",
    summary="Update user",
    response_model=UserPublicSchema,
)
async def update_user(
    user_id: uuid.UUID,
    body: UpdateUserRequest,
    caller: Annotated[AuthUser, require_permission(Permission.USER_MANAGE)],
    service: UserMgmtDep,
):
    updated = await service.update_user(
        user_id=user_id,
        actor_id=caller.user_uuid,
        actor_role=caller.role,
        actor_org_id=caller.organization_uuid,
        updates=body.to_update_dict(),
    )
    return _user_schema(updated, caller)


# ------------------------------------------------------------------ #
# Deactivate / reactivate
# ------------------------------------------------------------------ #

@router.post(
    "/{user_id}/deactivate",
    status_code=status.HTTP_200_OK,
    summary="Deactivate a user account",
    response_model=UserPublicSchema,
)
async def deactivate_user(
    user_id: uuid.UUID,
    caller: Annotated[AuthUser, require_permission(Permission.USER_MANAGE)],
    service: UserMgmtDep,
):
    deactivated = await service.deactivate_user(
        user_id=user_id,
        actor_id=caller.user_uuid,
        actor_role=caller.role,
        actor_org_id=caller.organization_uuid,
    )
    return _user_schema(deactivated, caller)


@router.post(
    "/{user_id}/reactivate",
    status_code=status.HTTP_200_OK,
    summary="Reactivate a user account (IDS internal only)",
    response_model=UserPublicSchema,
)
async def reactivate_user(
    user_id: uuid.UUID,
    caller: Annotated[AuthUser, require_permission(Permission.USER_MANAGE)],
    service: UserMgmtDep,
):
    # Only IDS roles can reactivate — CUSTOMER_ADMIN cannot reinstate accounts
    if caller.is_customer:
        raise PermissionDeniedError(
            "Only IDS administrators can reactivate user accounts"
        )
    reactivated = await service.reactivate_user(
        user_id=user_id,
        actor_id=caller.user_uuid,
        actor_role=caller.role,
    )
    return _user_schema(reactivated, caller)
