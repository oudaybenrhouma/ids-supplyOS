"""
FastAPI dependency injection for authentication and authorization.

All protected API endpoints must use dependencies from this module.
No business logic lives here — only request parsing and delegation
to `app/core/permissions.py` and `app/core/security.py`.

Dependency hierarchy:
  get_db_session            → yields AsyncSession per request
  get_current_user          → decodes JWT, returns CurrentUser
  require_authenticated_user → alias for get_current_user (explicit intent)
  require_permission(p)     → factory: checks specific permission
  require_ids_internal()    → factory: requires any IDS_* role
  require_customer()        → factory: requires any CUSTOMER_* role

Tenant access helper (not a FastAPI dependency):
  verify_org_access(user, resource_org_id)
    → raises TenantIsolationError if customer accesses another org's data
"""
from __future__ import annotations

import uuid
from typing import Annotated

import structlog
from fastapi import Cookie, Depends, Header, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import (
    AuthenticationError,
    PermissionDeniedError,
    TenantIsolationError,
)
from app.core.permissions import (
    Permission,
    UserRole,
    has_permission,
    is_customer_role,
    is_ids_internal,
)
from app.core.security import (
    ACCESS_COOKIE_NAME,
    CSRF_COOKIE_NAME,
    decode_access_token,
    verify_csrf_token,
)
from app.infrastructure.database.session import get_db_session

log = structlog.get_logger(__name__)

# ------------------------------------------------------------------ #
# Database session
# ------------------------------------------------------------------ #

DbSession = Annotated[AsyncSession, Depends(get_db_session)]

# ------------------------------------------------------------------ #
# Request ID
# ------------------------------------------------------------------ #


async def get_request_id(request: Request) -> str:
    """Extract or generate request ID. Set by the request_id_middleware."""
    return getattr(request.state, "request_id", str(uuid.uuid4()))


RequestId = Annotated[str, Depends(get_request_id)]


# ------------------------------------------------------------------ #
# CurrentUser — the resolved authenticated identity
# ------------------------------------------------------------------ #

class CurrentUser:
    """
    Resolved authenticated user attached to the request context.

    Populated from the JWT payload by ``get_current_user``.
    Available in all protected endpoints via ``AuthUser``.

    Fields:
      user_id         — UUID string of the authenticated user
      role            — UserRole enum value
      organization_id — UUID string of the user's organisation (tenant scope)
      email           — email address (present in token for logging only)

    Security note:
      organization_id is taken from the JWT claim — never from the request
      body. This prevents a customer from claiming a different org.
    """

    def __init__(
        self,
        user_id: str,
        role: UserRole,
        organization_id: str | None = None,
        email: str | None = None,
    ) -> None:
        self.user_id = user_id
        self.role = role
        self.organization_id = organization_id
        self.email = email

    @property
    def user_uuid(self) -> uuid.UUID:
        """Convenience: user_id as a UUID object."""
        return uuid.UUID(self.user_id)

    @property
    def organization_uuid(self) -> uuid.UUID | None:
        """Convenience: organization_id as a UUID object or None."""
        return uuid.UUID(self.organization_id) if self.organization_id else None

    @property
    def is_ids_internal(self) -> bool:
        return is_ids_internal(self.role)

    @property
    def is_customer(self) -> bool:
        return is_customer_role(self.role)

    def can(self, permission: Permission) -> bool:
        """Return True if this user's role grants the given permission."""
        return has_permission(self.role, permission)

    def require(self, permission: Permission) -> None:
        """Raise PermissionDeniedError if the user lacks the permission."""
        if not self.can(permission):
            raise PermissionDeniedError(
                f"Role {self.role} does not have permission: {permission}"
            )

    def __repr__(self) -> str:
        return (
            f"<CurrentUser user_id={self.user_id!r} role={self.role!r} "
            f"org={self.organization_id!r}>"
        )


# ------------------------------------------------------------------ #
# Token extraction
# ------------------------------------------------------------------ #

_bearer_scheme = HTTPBearer(auto_error=False)


async def _resolve_token(
    request: Request,
    bearer: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    ids_access: str | None = Cookie(default=None, alias=ACCESS_COOKIE_NAME),
) -> str:
    """
    Extract JWT from the Authorization header or the ids_access httpOnly cookie.

    Priority:
      1. ``Authorization: Bearer <token>`` header (API clients, OpenAPI UI)
      2. ``ids_access`` httpOnly cookie (browser sessions)

    Raises AuthenticationError if neither is present.
    """
    token: str | None = None

    if bearer and bearer.credentials:
        token = bearer.credentials
    elif ids_access:
        token = ids_access

    if not token:
        raise AuthenticationError("No authentication credentials provided")
    return token


# ------------------------------------------------------------------ #
# get_current_user — the core auth dependency
# ------------------------------------------------------------------ #

async def get_current_user(
    request: Request,
    token: str = Depends(_resolve_token),
) -> CurrentUser:
    """
    Validate the JWT and construct a CurrentUser from its claims.

    Raises AuthenticationError if the token is missing, expired, or malformed.
    Binds user_id and role to the structlog context for automatic log enrichment.
    """
    payload = decode_access_token(token)
    user_id: str = payload.get("sub", "")
    role_str: str = payload.get("role", "")
    org_id: str | None = payload.get("org_id")
    email: str | None = payload.get("email")

    if not user_id or not role_str:
        raise AuthenticationError("Malformed token payload")

    try:
        role = UserRole(role_str)
    except ValueError:
        raise AuthenticationError(f"Unknown role in token: {role_str}")

    # Enrich all subsequent log entries in this request
    structlog.contextvars.bind_contextvars(
        user_id=user_id,
        role=role_str,
        organization_id=org_id,
    )

    return CurrentUser(
        user_id=user_id,
        role=role,
        organization_id=org_id,
        email=email,
    )


# Annotated shorthand — use in all protected route signatures
AuthUser = Annotated[CurrentUser, Depends(get_current_user)]

# Explicit alias — makes intent clear in endpoint signatures
require_authenticated_user = Depends(get_current_user)


# ------------------------------------------------------------------ #
# CSRF protection
# ------------------------------------------------------------------ #

async def verify_csrf(
    request: Request,
    x_csrf_token: str | None = Header(default=None, alias="X-CSRF-Token"),
    ids_csrf: str | None = Cookie(default=None, alias=CSRF_COOKIE_NAME),
) -> None:
    """
    Validate the CSRF double-submit token for cookie-auth write operations.

    Skipped for:
      - Safe methods (GET, HEAD, OPTIONS)
      - Requests using Bearer auth (those clients manage their own CSRF)
    """
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return
    auth_header = request.headers.get("authorization")
    if auth_header:
        return  # Bearer token clients — not subject to CSRF
    if not x_csrf_token or not ids_csrf:
        raise AuthenticationError("CSRF token missing")
    if not verify_csrf_token(x_csrf_token, ids_csrf):
        raise AuthenticationError("CSRF token mismatch")


CsrfVerified = Annotated[None, Depends(verify_csrf)]


# ------------------------------------------------------------------ #
# Tenant isolation helper
# ------------------------------------------------------------------ #

def verify_org_access(
    user: CurrentUser,
    resource_org_id: uuid.UUID | str,
) -> None:
    """
    Verify that the current user is allowed to access a resource belonging
    to ``resource_org_id``.

    Rules:
      - IDS internal users: always allowed (they manage all tenants)
      - Customer users: only allowed if their org matches the resource org

    Raises TenantIsolationError (HTTP 403) if access is denied.
    Logs the violation attempt for security monitoring.

    Usage in services:
        verify_org_access(user, rfq.organization_id)
    """
    if user.is_ids_internal:
        return  # IDS internal users cross org boundaries intentionally

    resource_org_str = str(resource_org_id)
    if user.organization_id != resource_org_str:
        log.warning(
            "tenant_isolation_violation_attempt",
            user_id=user.user_id,
            user_org=user.organization_id,
            resource_org=resource_org_str,
            role=str(user.role),
        )
        raise TenantIsolationError()


# ------------------------------------------------------------------ #
# Permission dependency factories
# ------------------------------------------------------------------ #

def require_permission(permission: Permission):
    """
    FastAPI dependency factory.

    Returns a Depends(...) that raises HTTP 403 if the current user's role
    does not grant the specified permission.

    Usage:
        @router.post("/rfqs/{id}/submit")
        async def submit_rfq(
            id: UUID,
            _: None = require_permission(Permission.RFQ_CREATE),
        ): ...
    """
    async def _check(user: AuthUser) -> CurrentUser:
        user.require(permission)
        return user

    return Depends(_check)


def require_ids_internal():
    """
    FastAPI dependency factory.

    Returns a Depends(...) that raises HTTP 403 if the caller is not an
    IDS internal user (any IDS_* role).

    Usage:
        @router.get("/admin/rfqs")
        async def list_all_rfqs(
            _: None = require_ids_internal(),
        ): ...
    """
    async def _check(user: AuthUser) -> CurrentUser:
        if not user.is_ids_internal:
            raise PermissionDeniedError(
                "This endpoint is restricted to IDS internal users"
            )
        return user

    return Depends(_check)


def require_customer():
    """
    FastAPI dependency factory.

    Returns a Depends(...) that raises HTTP 403 if the caller is not a
    customer user (any CUSTOMER_* role).
    """
    async def _check(user: AuthUser) -> CurrentUser:
        if not user.is_customer:
            raise PermissionDeniedError(
                "This endpoint is restricted to customer users"
            )
        return user

    return Depends(_check)
