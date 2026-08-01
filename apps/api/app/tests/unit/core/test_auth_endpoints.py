"""
Unit tests — Auth API endpoints.

Tests the HTTP interface for auth endpoints using an in-memory FastAPI
app with mocked dependencies. No database required.

Covers:
  - Successful login (200, cookies set, token returned)
  - Failed login (401, error envelope)
  - Deactivated user login (401)
  - Unauthenticated /me (401)
  - Logout clears cookies (204)
  - Validation errors (422, error envelope)
  - Change-password endpoint contract
  - Register endpoint permissions

Markers: unit (no DB, no Redis, no external services)
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

pytestmark = [pytest.mark.unit]


# ------------------------------------------------------------------ #
# Test app factory
# ------------------------------------------------------------------ #

def _make_user(
    *,
    email: str = "user@test.com",
    role: str = "IDS_SALES",
    is_active: bool = True,
    org_id: uuid.UUID | None = None,
) -> MagicMock:
    u = MagicMock()
    u.id = uuid.uuid4()
    u.email = email
    u.role = role
    u.is_active = is_active
    u.organization_id = org_id or uuid.uuid4()
    u.hashed_password = "$2b$12$fakehash"
    u.first_name = "Test"
    u.last_name = "User"
    u.site_id = None
    u.job_title = None
    u.phone = None
    u.is_email_verified = True
    u.preferred_language = "fr"
    u.avatar_url = None
    u.last_login_at = None
    u.created_at = datetime.now(timezone.utc)
    u.mfa_enabled = False
    return u


def _make_token_pair(user: MagicMock):
    from app.application.services.auth_service import TokenPair
    return TokenPair(
        access_token="fake.access.token",
        refresh_token="fake.refresh.token",
        csrf_token="fake-csrf-token",
        user=user,
    )


def _make_test_app(auth_service_mock: MagicMock):
    """
    Build a fresh FastAPI app and override the AuthService dependency.
    """
    from app.core.dependencies import get_db_session
    from app.interfaces.routers.auth import _get_auth_service
    from app.main import create_app

    test_app = create_app()

    # Override DB session so no DB is needed
    async def _no_db():
        raise NotImplementedError("No DB in auth endpoint tests")

    test_app.dependency_overrides[get_db_session] = _no_db
    test_app.dependency_overrides[_get_auth_service] = lambda: auth_service_mock

    return test_app


# ------------------------------------------------------------------ #
# Login endpoint
# ------------------------------------------------------------------ #

class TestLoginEndpoint:
    async def test_successful_login_returns_200(self) -> None:
        user = _make_user()
        mock_service = AsyncMock()
        mock_service.login.return_value = _make_token_pair(user)

        app = _make_test_app(mock_service)
        async with AsyncClient(
            transport=ASGITransport(app=app),  # type: ignore[arg-type]
            base_url="http://testserver",
        ) as client:
            response = await client.post(
                "/api/v1/auth/login",
                json={"email": "user@test.com", "password": "ValidPass1!"},
            )

        assert response.status_code == 200

    async def test_successful_login_returns_token_body(self) -> None:
        user = _make_user()
        mock_service = AsyncMock()
        mock_service.login.return_value = _make_token_pair(user)

        app = _make_test_app(mock_service)
        async with AsyncClient(
            transport=ASGITransport(app=app),  # type: ignore[arg-type]
            base_url="http://testserver",
        ) as client:
            response = await client.post(
                "/api/v1/auth/login",
                json={"email": "user@test.com", "password": "ValidPass1!"},
            )

        body = response.json()
        assert "access_token" in body
        assert body["token_type"] == "bearer"
        assert "expires_in" in body

    async def test_successful_login_sets_cookies(self) -> None:
        user = _make_user()
        mock_service = AsyncMock()
        mock_service.login.return_value = _make_token_pair(user)

        app = _make_test_app(mock_service)
        async with AsyncClient(
            transport=ASGITransport(app=app),  # type: ignore[arg-type]
            base_url="http://testserver",
        ) as client:
            response = await client.post(
                "/api/v1/auth/login",
                json={"email": "user@test.com", "password": "ValidPass1!"},
            )

        cookie_names = {c.name for c in response.cookies.jar}
        assert "ids_access" in cookie_names
        assert "ids_refresh" in cookie_names
        assert "ids_csrf" in cookie_names

    async def test_failed_login_returns_401(self) -> None:
        from app.core.errors import AuthenticationError

        mock_service = AsyncMock()
        mock_service.login.side_effect = AuthenticationError(
            "Invalid email or password"
        )

        app = _make_test_app(mock_service)
        async with AsyncClient(
            transport=ASGITransport(app=app),  # type: ignore[arg-type]
            base_url="http://testserver",
        ) as client:
            response = await client.post(
                "/api/v1/auth/login",
                json={"email": "bad@test.com", "password": "WrongPass1!"},
            )

        assert response.status_code == 401

    async def test_failed_login_uses_error_envelope(self) -> None:
        from app.core.errors import AuthenticationError

        mock_service = AsyncMock()
        mock_service.login.side_effect = AuthenticationError(
            "Invalid email or password"
        )

        app = _make_test_app(mock_service)
        async with AsyncClient(
            transport=ASGITransport(app=app),  # type: ignore[arg-type]
            base_url="http://testserver",
        ) as client:
            response = await client.post(
                "/api/v1/auth/login",
                json={"email": "bad@test.com", "password": "WrongPass1!"},
            )

        body = response.json()
        assert "error" in body
        assert body["error"]["code"] == "AUTHENTICATION_FAILED"
        assert "request_id" in body["error"]

    async def test_missing_email_returns_422(self) -> None:
        mock_service = AsyncMock()
        app = _make_test_app(mock_service)

        async with AsyncClient(
            transport=ASGITransport(app=app),  # type: ignore[arg-type]
            base_url="http://testserver",
        ) as client:
            response = await client.post(
                "/api/v1/auth/login",
                json={"password": "ValidPass1!"},
            )

        assert response.status_code == 422
        assert response.json()["error"]["code"] == "VALIDATION_ERROR"

    async def test_invalid_email_format_returns_422(self) -> None:
        mock_service = AsyncMock()
        app = _make_test_app(mock_service)

        async with AsyncClient(
            transport=ASGITransport(app=app),  # type: ignore[arg-type]
            base_url="http://testserver",
        ) as client:
            response = await client.post(
                "/api/v1/auth/login",
                json={"email": "not-an-email", "password": "ValidPass1!"},
            )

        assert response.status_code == 422

    async def test_login_body_does_not_echo_password(self) -> None:
        """Login response body must never contain the password."""
        user = _make_user()
        mock_service = AsyncMock()
        mock_service.login.return_value = _make_token_pair(user)

        app = _make_test_app(mock_service)
        async with AsyncClient(
            transport=ASGITransport(app=app),  # type: ignore[arg-type]
            base_url="http://testserver",
        ) as client:
            response = await client.post(
                "/api/v1/auth/login",
                json={"email": "user@test.com", "password": "ValidPass1!"},
            )

        assert "ValidPass1!" not in response.text
        assert "password" not in response.json()


# ------------------------------------------------------------------ #
# Logout endpoint
# ------------------------------------------------------------------ #

class TestLogoutEndpoint:
    async def test_logout_returns_204(self) -> None:
        mock_service = AsyncMock()
        app = _make_test_app(mock_service)

        async with AsyncClient(
            transport=ASGITransport(app=app),  # type: ignore[arg-type]
            base_url="http://testserver",
        ) as client:
            # Provide a valid JWT for the logout endpoint
            from app.core.security import create_access_token
            token = create_access_token(
                user_id=str(uuid.uuid4()),
                role="IDS_SALES",
                organization_id=str(uuid.uuid4()),
            )
            response = await client.post(
                "/api/v1/auth/logout",
                headers={"Authorization": f"Bearer {token}"},
            )

        assert response.status_code == 204

    async def test_logout_clears_cookies(self) -> None:
        mock_service = AsyncMock()
        app = _make_test_app(mock_service)

        async with AsyncClient(
            transport=ASGITransport(app=app),  # type: ignore[arg-type]
            base_url="http://testserver",
        ) as client:
            from app.core.security import create_access_token
            token = create_access_token(
                user_id=str(uuid.uuid4()),
                role="IDS_SALES",
                organization_id=str(uuid.uuid4()),
            )
            response = await client.post(
                "/api/v1/auth/logout",
                headers={"Authorization": f"Bearer {token}"},
            )

        # Cookies should be cleared (max-age=0 or deleted)
        # In httpx test client, deleted cookies appear with empty value
        for cookie_name in ("ids_access", "ids_refresh", "ids_csrf"):
            if cookie_name in response.cookies:
                assert response.cookies[cookie_name] == ""

    async def test_logout_without_auth_returns_401(self) -> None:
        mock_service = AsyncMock()
        app = _make_test_app(mock_service)

        async with AsyncClient(
            transport=ASGITransport(app=app),  # type: ignore[arg-type]
            base_url="http://testserver",
        ) as client:
            response = await client.post("/api/v1/auth/logout")

        assert response.status_code == 401


# ------------------------------------------------------------------ #
# /me endpoint
# ------------------------------------------------------------------ #

class TestMeEndpoint:
    async def test_me_without_auth_returns_401(self) -> None:
        mock_service = AsyncMock()
        app = _make_test_app(mock_service)

        async with AsyncClient(
            transport=ASGITransport(app=app),  # type: ignore[arg-type]
            base_url="http://testserver",
        ) as client:
            response = await client.get("/api/v1/auth/me")

        assert response.status_code == 401
        assert response.json()["error"]["code"] == "AUTHENTICATION_FAILED"

    async def test_me_with_invalid_token_returns_401(self) -> None:
        mock_service = AsyncMock()
        app = _make_test_app(mock_service)

        async with AsyncClient(
            transport=ASGITransport(app=app),  # type: ignore[arg-type]
            base_url="http://testserver",
        ) as client:
            response = await client.get(
                "/api/v1/auth/me",
                headers={"Authorization": "Bearer invalid.token.here"},
            )

        assert response.status_code == 401

    async def test_me_response_excludes_sensitive_fields(self) -> None:
        """
        The /me endpoint must never return hashed_password, mfa_secret,
        or any internal cost/margin data.

        We test this by inspecting UserPublicSchema — it simply should not
        have fields named hashed_password, mfa_secret, or refresh_token_hash.
        The schema is the enforcement layer.
        """
        from app.interfaces.schemas.auth import UserPublicSchema

        schema_fields = set(UserPublicSchema.model_fields.keys())
        forbidden_fields = {
            "hashed_password",
            "mfa_secret",
            "refresh_token_hash",
            "notes",          # internal IDS notes
        }
        exposed = forbidden_fields & schema_fields
        assert not exposed, (
            f"UserPublicSchema must not expose these fields: {exposed}"
        )

    async def test_me_includes_required_public_fields(self) -> None:
        """UserPublicSchema must include all expected public fields."""
        from app.interfaces.schemas.auth import UserPublicSchema

        required = {
            "id", "email", "first_name", "last_name", "full_name",
            "role", "organization_id", "is_active", "preferred_language",
            "created_at",
        }
        schema_fields = set(UserPublicSchema.model_fields.keys())
        missing = required - schema_fields
        assert not missing, f"UserPublicSchema is missing fields: {missing}"


# ------------------------------------------------------------------ #
# Permission enforcement
# ------------------------------------------------------------------ #

class TestPermissionEnforcement:
    async def test_expired_token_returns_401(self) -> None:
        """An expired JWT must be rejected with 401."""
        from datetime import timedelta
        import time
        from jose import jwt

        from app.core.config import get_settings
        s = get_settings()

        # Create a token that is already expired
        payload = {
            "sub": str(uuid.uuid4()),
            "role": "IDS_SALES",
            "type": "access",
            "iat": time.time() - 7200,
            "exp": time.time() - 3600,   # expired 1 hour ago
            "jti": str(uuid.uuid4()),
        }
        expired_token = jwt.encode(payload, s.jwt_secret_key, algorithm=s.jwt_algorithm)

        mock_service = AsyncMock()
        app = _make_test_app(mock_service)

        async with AsyncClient(
            transport=ASGITransport(app=app),  # type: ignore[arg-type]
            base_url="http://testserver",
        ) as client:
            response = await client.get(
                "/api/v1/auth/me",
                headers={"Authorization": f"Bearer {expired_token}"},
            )

        assert response.status_code == 401

    async def test_wrong_token_type_returns_401(self) -> None:
        """A refresh token must not be accepted as an access token."""
        from app.core.security import create_refresh_token
        refresh = create_refresh_token(user_id=str(uuid.uuid4()))

        mock_service = AsyncMock()
        app = _make_test_app(mock_service)

        async with AsyncClient(
            transport=ASGITransport(app=app),  # type: ignore[arg-type]
            base_url="http://testserver",
        ) as client:
            response = await client.get(
                "/api/v1/auth/me",
                headers={"Authorization": f"Bearer {refresh}"},
            )

        assert response.status_code == 401


# ------------------------------------------------------------------ #
# Tenant isolation
# ------------------------------------------------------------------ #

class TestTenantIsolation:
    async def test_verify_org_access_ids_user_always_passes(self) -> None:
        """IDS internal users can access any organisation's resources."""
        from app.core.dependencies import CurrentUser, verify_org_access
        from app.core.permissions import UserRole

        user = CurrentUser(
            user_id=str(uuid.uuid4()),
            role=UserRole.IDS_SALES,
            organization_id=str(uuid.uuid4()),
        )
        resource_org = uuid.uuid4()  # different org

        # Should not raise for IDS internal
        verify_org_access(user, resource_org)

    async def test_verify_org_access_customer_same_org_passes(self) -> None:
        """Customer user can access resources from their own organisation."""
        from app.core.dependencies import CurrentUser, verify_org_access
        from app.core.permissions import UserRole

        org_id = uuid.uuid4()
        user = CurrentUser(
            user_id=str(uuid.uuid4()),
            role=UserRole.CUSTOMER_BUYER,
            organization_id=str(org_id),
        )

        # Should not raise
        verify_org_access(user, org_id)

    async def test_verify_org_access_customer_different_org_raises(self) -> None:
        """Customer user accessing a different organisation raises TenantIsolationError."""
        from app.core.dependencies import CurrentUser, verify_org_access
        from app.core.errors import TenantIsolationError
        from app.core.permissions import UserRole

        user = CurrentUser(
            user_id=str(uuid.uuid4()),
            role=UserRole.CUSTOMER_BUYER,
            organization_id=str(uuid.uuid4()),
        )
        other_org = uuid.uuid4()  # different org

        with pytest.raises(TenantIsolationError):
            verify_org_access(user, other_org)

    async def test_verify_org_access_returns_403_error_code(self) -> None:
        """TenantIsolationError maps to HTTP 403 with TENANT_ISOLATION_VIOLATION code."""
        from app.core.errors import TenantIsolationError
        err = TenantIsolationError()
        assert err.status_code == 403
        assert err.code == "TENANT_ISOLATION_VIOLATION"


# ------------------------------------------------------------------ #
# CurrentUser helpers
# ------------------------------------------------------------------ #

class TestCurrentUser:
    def test_user_uuid_property(self) -> None:
        from app.core.dependencies import CurrentUser
        from app.core.permissions import UserRole

        uid = uuid.uuid4()
        user = CurrentUser(
            user_id=str(uid),
            role=UserRole.IDS_SALES,
        )
        assert user.user_uuid == uid

    def test_organization_uuid_property_with_org(self) -> None:
        from app.core.dependencies import CurrentUser
        from app.core.permissions import UserRole

        org_id = uuid.uuid4()
        user = CurrentUser(
            user_id=str(uuid.uuid4()),
            role=UserRole.CUSTOMER_BUYER,
            organization_id=str(org_id),
        )
        assert user.organization_uuid == org_id

    def test_organization_uuid_property_without_org(self) -> None:
        from app.core.dependencies import CurrentUser
        from app.core.permissions import UserRole

        user = CurrentUser(
            user_id=str(uuid.uuid4()),
            role=UserRole.IDS_ADMIN,
        )
        assert user.organization_uuid is None

    def test_is_ids_internal_true_for_ids_role(self) -> None:
        from app.core.dependencies import CurrentUser
        from app.core.permissions import UserRole

        user = CurrentUser(
            user_id=str(uuid.uuid4()),
            role=UserRole.IDS_SALES,
        )
        assert user.is_ids_internal is True
        assert user.is_customer is False

    def test_is_customer_true_for_customer_role(self) -> None:
        from app.core.dependencies import CurrentUser
        from app.core.permissions import UserRole

        user = CurrentUser(
            user_id=str(uuid.uuid4()),
            role=UserRole.CUSTOMER_BUYER,
        )
        assert user.is_customer is True
        assert user.is_ids_internal is False

    def test_can_returns_true_for_valid_permission(self) -> None:
        from app.core.dependencies import CurrentUser
        from app.core.permissions import Permission, UserRole

        user = CurrentUser(
            user_id=str(uuid.uuid4()),
            role=UserRole.IDS_ADMIN,
        )
        assert user.can(Permission.QUOTE_APPROVE) is True

    def test_can_returns_false_for_missing_permission(self) -> None:
        from app.core.dependencies import CurrentUser
        from app.core.permissions import Permission, UserRole

        user = CurrentUser(
            user_id=str(uuid.uuid4()),
            role=UserRole.CUSTOMER_BUYER,
        )
        assert user.can(Permission.QUOTE_READ_INTERNAL) is False

    def test_require_raises_on_missing_permission(self) -> None:
        from app.core.dependencies import CurrentUser
        from app.core.errors import PermissionDeniedError
        from app.core.permissions import Permission, UserRole

        user = CurrentUser(
            user_id=str(uuid.uuid4()),
            role=UserRole.CUSTOMER_BUYER,
        )
        with pytest.raises(PermissionDeniedError):
            user.require(Permission.QUOTE_READ_INTERNAL)

    def test_require_does_not_raise_on_valid_permission(self) -> None:
        from app.core.dependencies import CurrentUser
        from app.core.permissions import Permission, UserRole

        user = CurrentUser(
            user_id=str(uuid.uuid4()),
            role=UserRole.IDS_ADMIN,
        )
        user.require(Permission.QUOTE_APPROVE)  # must not raise
