"""
Auth router — login, refresh, logout, /me, change-password, register.

Design rules (REPO_STANDARDS.md §2):
  - No business logic in this file
  - All logic delegated to AuthService
  - Schemas validate input before reaching the service
  - Cookie handling is router responsibility (FastAPI Response object)
  - Audit logging is done inside AuthService, not here
"""
from __future__ import annotations

import uuid
from typing import Annotated

import structlog
from fastapi import APIRouter, Cookie, Depends, Request, Response, status

from app.application.services.auth_service import AuthService
from app.core.config import get_settings
from app.core.dependencies import AuthUser, DbSession, RequestId
from app.core.errors import AuthenticationError, PermissionDeniedError
from app.core.permissions import Permission, UserRole, has_permission
from app.core.security import (
    ACCESS_COOKIE_NAME,
    CSRF_COOKIE_NAME,
    REFRESH_COOKIE_NAME,
    get_cookie_kwargs,
)
from app.infrastructure.database.repositories.audit_repository import AuditRepository
from app.infrastructure.database.repositories.user_repository import (
    UserRepository,
    UserSessionRepository,
)
from app.interfaces.schemas.auth import (
    ChangePasswordRequest,
    LoginRequest,
    MeResponse,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserPublicSchema,
)

log = structlog.get_logger(__name__)
settings = get_settings()

router = APIRouter(prefix="/auth", tags=["Authentication"])


# ------------------------------------------------------------------ #
# Dependency factory
# ------------------------------------------------------------------ #

def _get_auth_service(session: DbSession) -> AuthService:
    """Build AuthService with the current request's DB session."""
    return AuthService(
        user_repo=UserRepository(session),
        session_repo=UserSessionRepository(session),
        audit_repo=AuditRepository(session),
    )


AuthServiceDep = Annotated[AuthService, Depends(_get_auth_service)]


# ------------------------------------------------------------------ #
# Cookie management helper
# ------------------------------------------------------------------ #

def _set_auth_cookies(
    response: Response,
    access_token: str,
    refresh_token: str,
    csrf_token: str,
) -> None:
    """
    Set all three auth cookies on the response.

    ids_access  — httpOnly, access token (short-lived)
    ids_refresh — httpOnly, refresh token (long-lived)
    ids_csrf    — JS-readable, CSRF token (matched with X-CSRF-Token header)
    """
    ck = get_cookie_kwargs()
    max_age_access = settings.access_token_expire_minutes * 60
    max_age_refresh = settings.refresh_token_expire_days * 86400

    response.set_cookie(
        ACCESS_COOKIE_NAME,
        access_token,
        max_age=max_age_access,
        **ck,
    )
    response.set_cookie(
        REFRESH_COOKIE_NAME,
        refresh_token,
        max_age=max_age_refresh,
        **ck,
    )
    # CSRF cookie must be readable by JavaScript (not httpOnly)
    response.set_cookie(
        CSRF_COOKIE_NAME,
        csrf_token,
        max_age=max_age_refresh,
        httponly=False,          # intentionally not httpOnly
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        path="/",
    )


def _clear_auth_cookies(response: Response) -> None:
    """Delete all auth cookies (logout)."""
    for name in (ACCESS_COOKIE_NAME, REFRESH_COOKIE_NAME, CSRF_COOKIE_NAME):
        response.delete_cookie(name, path="/")


# ------------------------------------------------------------------ #
# Endpoints
# ------------------------------------------------------------------ #

@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Login with email and password",
    description=(
        "Authenticate with email + password. "
        "Sets ids_access, ids_refresh, and ids_csrf httpOnly cookies. "
        "Also returns the access_token in the response body for API clients."
    ),
)
async def login(
    request: Request,
    body: LoginRequest,
    response: Response,
    service: AuthServiceDep,
    request_id: RequestId,
) -> TokenResponse:
    ip = request.client.host if request.client else None
    ua = request.headers.get("user-agent")

    tokens = await service.login(
        email=body.email,
        password=body.password,
        ip_address=ip,
        user_agent=ua,
    )

    _set_auth_cookies(
        response,
        tokens.access_token,
        tokens.refresh_token,
        tokens.csrf_token,
    )

    return TokenResponse(
        access_token=tokens.access_token,
        expires_in=settings.access_token_expire_minutes * 60,
    )


@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Refresh access token",
    description=(
        "Exchange a valid refresh token for a new token pair. "
        "Browser clients send the ids_refresh cookie automatically. "
        "API clients may send the token in the request body."
    ),
)
async def refresh_token(
    request: Request,
    response: Response,
    service: AuthServiceDep,
    body: RefreshRequest | None = None,
    ids_refresh: str | None = Cookie(default=None, alias=REFRESH_COOKIE_NAME),
) -> TokenResponse:
    refresh = ids_refresh or (body.refresh_token if body else None)
    if not refresh:
        raise AuthenticationError("No refresh token provided")

    ip = request.client.host if request.client else None
    tokens = await service.refresh(refresh_token=refresh, ip_address=ip)

    _set_auth_cookies(
        response,
        tokens.access_token,
        tokens.refresh_token,
        tokens.csrf_token,
    )

    return TokenResponse(
        access_token=tokens.access_token,
        expires_in=settings.access_token_expire_minutes * 60,
    )


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Logout current session",
    description="Revoke the current refresh token session and clear all auth cookies.",
)
async def logout(
    request: Request,
    response: Response,
    service: AuthServiceDep,
    current_user: AuthUser,
    ids_refresh: str | None = Cookie(default=None, alias=REFRESH_COOKIE_NAME),
) -> None:
    ip = request.client.host if request.client else None

    if ids_refresh:
        await service.logout(
            refresh_token=ids_refresh,
            user_id=current_user.user_uuid,   # UUID object, not str
            ip_address=ip,
        )

    _clear_auth_cookies(response)


@router.post(
    "/logout-all",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Logout all sessions",
    description=(
        "Revoke all active sessions for the current user. "
        "Use after a security event (e.g. suspected compromise)."
    ),
)
async def logout_all(
    request: Request,
    response: Response,
    service: AuthServiceDep,
    current_user: AuthUser,
) -> None:
    ip = request.client.host if request.client else None
    await service.logout_all(
        user_id=current_user.user_uuid,
        ip_address=ip,
    )
    _clear_auth_cookies(response)


@router.get(
    "/me",
    response_model=MeResponse,
    summary="Get current user profile and permissions",
    description=(
        "Returns the authenticated user's public profile and the list of "
        "permission strings granted by their role. "
        "Never returns hashed_password, mfa_secret, or internal notes."
    ),
)
async def me(
    current_user: AuthUser,
    session: DbSession,
) -> MeResponse:
    repo = UserRepository(session)
    user = await repo.get_by_id(current_user.user_uuid)

    permissions = [
        p.value
        for p in Permission
        if has_permission(current_user.role, p)
    ]

    return MeResponse(
        user=UserPublicSchema.model_validate(user),
        permissions=permissions,
    )


@router.post(
    "/change-password",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Change current user's password",
    description=(
        "Change own password. Requires the current password. "
        "Revokes all other active sessions after a successful change."
    ),
)
async def change_password(
    request: Request,
    body: ChangePasswordRequest,
    response: Response,
    service: AuthServiceDep,
    current_user: AuthUser,
    ids_refresh: str | None = Cookie(default=None, alias=REFRESH_COOKIE_NAME),
) -> None:
    ip = request.client.host if request.client else None

    await service.change_password(
        user_id=current_user.user_uuid,
        current_password=body.current_password,
        new_password=body.new_password,
        ip_address=ip,
    )

    # Clear cookies — user must re-login on this device too
    _clear_auth_cookies(response)


@router.post(
    "/register",
    response_model=UserPublicSchema,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user (IDS_ADMIN only)",
    description=(
        "Create a new user account. "
        "Only IDS_ADMIN may call this endpoint. "
        "The new user's password is hashed before storage."
    ),
)
async def register(
    body: RegisterRequest,
    service: AuthServiceDep,
    current_user: AuthUser,
) -> UserPublicSchema:
    if current_user.role != UserRole.IDS_ADMIN:
        raise PermissionDeniedError("Only IDS administrators can create users")

    try:
        role = UserRole(body.role)
    except ValueError:
        from app.core.errors import ValidationError
        raise ValidationError(f"Unknown role: {body.role}")

    user = await service.register_user(
        email=body.email,
        password=body.password,
        first_name=body.first_name,
        last_name=body.last_name,
        role=role,
        organization_id=body.organization_id,
        actor_user_id=current_user.user_uuid,
        job_title=body.job_title,
        phone=body.phone,
        site_id=body.site_id,
    )
    return UserPublicSchema.model_validate(user)
