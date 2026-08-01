"""
Unit tests — Organization / User / CRM endpoint authorization.

Uses in-process FastAPI test clients with mocked services.
Tests the authorization boundaries (who can do what) without a DB.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest
from httpx import ASGITransport, AsyncClient

pytestmark = [pytest.mark.unit]

ORG_ID = uuid.uuid4()
USER_ID = uuid.uuid4()


# ------------------------------------------------------------------ #
# Helpers: build access tokens for different roles
# ------------------------------------------------------------------ #

def _token(role: str, org_id: uuid.UUID | None = None) -> str:
    from app.core.security import create_access_token
    return create_access_token(
        user_id=str(uuid.uuid4()),
        role=role,
        organization_id=str(org_id or uuid.uuid4()),
    )


def _auth(role: str, org_id: uuid.UUID | None = None) -> dict:
    return {"Authorization": f"Bearer {_token(role, org_id)}"}


# ------------------------------------------------------------------ #
# Test app factory (override DB and services)
# ------------------------------------------------------------------ #

def _make_app():
    from app.core.dependencies import get_db_session
    from app.main import create_app

    async def _no_db():
        raise NotImplementedError("no DB in these tests")

    app = create_app()
    app.dependency_overrides[get_db_session] = _no_db
    return app


# ------------------------------------------------------------------ #
# Organization endpoint authorization tests
# ------------------------------------------------------------------ #

class TestOrganizationEndpointPermissions:
    async def test_ids_manager_can_list_organizations(self):
        """GET /organizations requires org:read — IDS_MANAGER has it."""
        app = _make_app()

        from app.interfaces.routers.organizations import _get_org_service
        mock_service = MagicMock()
        mock_service._orgs = AsyncMock()
        mock_service._orgs.list_active.return_value = ([], 0)
        app.dependency_overrides[_get_org_service] = lambda: mock_service

        async with AsyncClient(
            transport=ASGITransport(app=app),  # type: ignore[arg-type]
            base_url="http://testserver",
        ) as client:
            r = await client.get("/api/v1/organizations", headers=_auth("IDS_MANAGER"))
        assert r.status_code == 200

    async def test_customer_buyer_cannot_list_organizations(self):
        """GET /organizations — CUSTOMER_BUYER lacks org:read for all orgs → 403."""
        app = _make_app()
        async with AsyncClient(
            transport=ASGITransport(app=app),  # type: ignore[arg-type]
            base_url="http://testserver",
        ) as client:
            r = await client.get(
                "/api/v1/organizations", headers=_auth("CUSTOMER_BUYER")
            )
        assert r.status_code == 403

    async def test_unauthenticated_cannot_list_organizations(self):
        app = _make_app()
        async with AsyncClient(
            transport=ASGITransport(app=app),  # type: ignore[arg-type]
            base_url="http://testserver",
        ) as client:
            r = await client.get("/api/v1/organizations")
        assert r.status_code == 401

    async def test_ids_sales_cannot_create_organization(self):
        """POST /organizations requires org:manage — IDS_SALES lacks it → 403."""
        app = _make_app()
        async with AsyncClient(
            transport=ASGITransport(app=app),  # type: ignore[arg-type]
            base_url="http://testserver",
        ) as client:
            r = await client.post(
                "/api/v1/organizations",
                json={"name": "New Org"},
                headers=_auth("IDS_SALES"),
            )
        assert r.status_code == 403

    async def test_ids_admin_can_create_organization(self):
        """POST /organizations — IDS_ADMIN has org:manage."""
        app = _make_app()
        from app.interfaces.routers.organizations import _get_org_service
        mock_service = MagicMock()
        mock_org = MagicMock()
        mock_org.id = uuid.uuid4()
        mock_org.name = "New Org"
        mock_org.slug = "new-org"
        mock_org.tax_id = None
        mock_org.industry = None
        mock_org.country = "TN"
        mock_org.city = None
        mock_org.address = None
        mock_org.postal_code = None
        mock_org.phone = None
        mock_org.website = None
        mock_org.logo_url = None
        mock_org.is_active = True
        mock_org.is_ids_tenant = False
        mock_org.notes = None
        mock_org.created_at = datetime.now(timezone.utc)
        mock_org.updated_at = datetime.now(timezone.utc)
        mock_service.create_organization = AsyncMock(return_value=mock_org)
        app.dependency_overrides[_get_org_service] = lambda: mock_service

        async with AsyncClient(
            transport=ASGITransport(app=app),  # type: ignore[arg-type]
            base_url="http://testserver",
        ) as client:
            r = await client.post(
                "/api/v1/organizations",
                json={"name": "New Org", "country": "TN"},
                headers=_auth("IDS_ADMIN"),
            )
        assert r.status_code == 201


# ------------------------------------------------------------------ #
# User endpoint authorization tests
# ------------------------------------------------------------------ #

class TestUserEndpointPermissions:
    async def test_ids_sales_can_list_users(self):
        """GET /users?organization_id=... — IDS_SALES has user:read."""
        app = _make_app()
        from app.interfaces.routers.users import _get_user_mgmt_service
        mock_svc = MagicMock()
        mock_svc._users = AsyncMock()
        mock_svc._users.list_by_organization.return_value = ([], 0)
        app.dependency_overrides[_get_user_mgmt_service] = lambda: mock_svc

        async with AsyncClient(
            transport=ASGITransport(app=app),  # type: ignore[arg-type]
            base_url="http://testserver",
        ) as client:
            r = await client.get(
                f"/api/v1/users?organization_id={ORG_ID}",
                headers=_auth("IDS_SALES"),
            )
        assert r.status_code == 200

    async def test_customer_buyer_cannot_list_users(self):
        """GET /users — CUSTOMER_BUYER lacks user:read → 403."""
        app = _make_app()
        async with AsyncClient(
            transport=ASGITransport(app=app),  # type: ignore[arg-type]
            base_url="http://testserver",
        ) as client:
            r = await client.get("/api/v1/users", headers=_auth("CUSTOMER_BUYER"))
        assert r.status_code == 403

    async def test_customer_admin_cannot_create_ids_user(self):
        """
        POST /users with role=IDS_SALES by CUSTOMER_ADMIN → 403.
        The UserManagementService raises PermissionDeniedError.
        """
        app = _make_app()
        from app.interfaces.routers.users import _get_user_mgmt_service
        from app.core.errors import PermissionDeniedError

        mock_svc = MagicMock()
        mock_svc.create_user = AsyncMock(
            side_effect=PermissionDeniedError(
                "Customer administrators can only assign customer roles"
            )
        )
        app.dependency_overrides[_get_user_mgmt_service] = lambda: mock_svc

        org_id = uuid.uuid4()
        async with AsyncClient(
            transport=ASGITransport(app=app),  # type: ignore[arg-type]
            base_url="http://testserver",
        ) as client:
            r = await client.post(
                "/api/v1/users",
                json={
                    "email": "ids@demo.tn",
                    "password": "ValidPass1!",
                    "first_name": "A",
                    "last_name": "B",
                    "role": "IDS_SALES",
                    "organization_id": str(org_id),
                },
                headers=_auth("CUSTOMER_ADMIN", org_id),
            )
        assert r.status_code == 403

    async def test_customer_admin_cannot_access_other_org_users(self):
        """
        POST /users with organization_id != caller's org by CUSTOMER_ADMIN → 403.
        The router enforces this before calling the service.
        """
        app = _make_app()
        from app.interfaces.routers.users import _get_user_mgmt_service
        mock_svc = MagicMock()
        mock_svc.create_user = AsyncMock()
        app.dependency_overrides[_get_user_mgmt_service] = lambda: mock_svc

        caller_org = uuid.uuid4()
        other_org = uuid.uuid4()  # different org

        async with AsyncClient(
            transport=ASGITransport(app=app),  # type: ignore[arg-type]
            base_url="http://testserver",
        ) as client:
            r = await client.post(
                "/api/v1/users",
                json={
                    "email": "buyer@demo.tn",
                    "password": "ValidPass1!",
                    "first_name": "A",
                    "last_name": "B",
                    "role": "CUSTOMER_BUYER",
                    "organization_id": str(other_org),  # not caller's org
                },
                headers=_auth("CUSTOMER_ADMIN", caller_org),
            )
        assert r.status_code == 403


# ------------------------------------------------------------------ #
# CRM endpoint authorization tests
# ------------------------------------------------------------------ #

class TestCRMEndpointPermissions:
    async def test_customer_buyer_cannot_read_crm(self):
        """GET /crm/activities — any customer role → 403."""
        app = _make_app()
        for role in ("CUSTOMER_BUYER", "CUSTOMER_ADMIN", "CUSTOMER_HSE"):
            async with AsyncClient(
                transport=ASGITransport(app=app),  # type: ignore[arg-type]
                base_url="http://testserver",
            ) as client:
                r = await client.get(
                    f"/api/v1/crm/activities?organization_id={ORG_ID}",
                    headers=_auth(role),
                )
            assert r.status_code == 403, f"Expected 403 for {role}, got {r.status_code}"

    async def test_ids_sales_can_read_crm(self):
        """GET /crm/activities — IDS_SALES has crm:read."""
        app = _make_app()
        from app.interfaces.routers.crm import _get_crm_service
        mock_svc = MagicMock()
        mock_svc._crm = AsyncMock()
        mock_svc._crm.list_for_org.return_value = ([], 0)
        app.dependency_overrides[_get_crm_service] = lambda: mock_svc

        async with AsyncClient(
            transport=ASGITransport(app=app),  # type: ignore[arg-type]
            base_url="http://testserver",
        ) as client:
            r = await client.get(
                f"/api/v1/crm/activities?organization_id={ORG_ID}",
                headers=_auth("IDS_SALES"),
            )
        assert r.status_code == 200

    async def test_ids_warehouse_cannot_write_crm(self):
        """POST /crm/activities — IDS_WAREHOUSE lacks crm:write → 403."""
        app = _make_app()
        async with AsyncClient(
            transport=ASGITransport(app=app),  # type: ignore[arg-type]
            base_url="http://testserver",
        ) as client:
            r = await client.post(
                "/api/v1/crm/activities",
                json={
                    "organization_id": str(ORG_ID),
                    "activity_type": "call",
                    "subject": "Test",
                    "activity_date": datetime.now(timezone.utc).isoformat(),
                },
                headers=_auth("IDS_WAREHOUSE"),
            )
        assert r.status_code == 403

    async def test_internal_notes_not_in_org_public_schema(self):
        """OrganizationPublicSchema must not include 'notes' field."""
        from app.interfaces.schemas.organizations import OrganizationPublicSchema
        fields = set(OrganizationPublicSchema.model_fields.keys())
        assert "notes" not in fields, "notes is IDS internal and must not be in PublicSchema"

    async def test_internal_notes_in_org_internal_schema(self):
        """OrganizationInternalSchema must include 'notes'."""
        from app.interfaces.schemas.organizations import OrganizationInternalSchema
        assert "notes" in OrganizationInternalSchema.model_fields

    async def test_user_internal_schema_has_notes(self):
        """UserInternalSchema must have notes; UserPublicSchema must not."""
        from app.interfaces.schemas.auth import UserPublicSchema
        from app.interfaces.schemas.users_mgmt import UserInternalSchema
        assert "notes" not in UserPublicSchema.model_fields
        assert "notes" in UserInternalSchema.model_fields


# ------------------------------------------------------------------ #
# Tenant isolation tests
# ------------------------------------------------------------------ #

class TestTenantIsolationEndpoints:
    async def test_customer_admin_cannot_get_other_org(self):
        """
        GET /organizations/{id} — CUSTOMER_ADMIN (has org:read) requesting
        another org's data returns 403 (TenantIsolationError via verify_org_access).
        CUSTOMER_BUYER would fail earlier (lacks org:read → PERMISSION_DENIED).
        """
        app = _make_app()
        from app.interfaces.routers.organizations import _get_org_service

        other_org_id = uuid.uuid4()
        mock_org = MagicMock()
        mock_org.id = other_org_id  # ← a different org from caller's

        mock_service = MagicMock()
        mock_service._orgs = AsyncMock()
        mock_service._orgs.get_by_id.return_value = mock_org
        app.dependency_overrides[_get_org_service] = lambda: mock_service

        caller_org_id = uuid.uuid4()  # caller belongs to a DIFFERENT org
        async with AsyncClient(
            transport=ASGITransport(app=app),  # type: ignore[arg-type]
            base_url="http://testserver",
        ) as client:
            r = await client.get(
                f"/api/v1/organizations/{other_org_id}",
                headers=_auth("CUSTOMER_ADMIN", caller_org_id),
            )
        assert r.status_code == 403
        assert r.json()["error"]["code"] == "TENANT_ISOLATION_VIOLATION"
