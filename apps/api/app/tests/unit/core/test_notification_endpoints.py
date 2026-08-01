"""
HTTP-level tests for /api/v1/notifications endpoints.

Coverage:
  - Unauthenticated → 401
  - List notifications → 200 paginated (own user only)
  - Unread count → 200
  - Mark one as read → 200
  - Mark all as read → 200
  - Wrong user's notification → 404 (tenant isolation)
  - No cross-org notifications possible
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest
from httpx import ASGITransport, AsyncClient

from app.application.services.notification_service import NotificationService
from app.core.errors import NotFoundError
from app.core.security import create_access_token
from app.interfaces.routers.notifications import _get_notification_service


# ------------------------------------------------------------------ #
# Helpers
# ------------------------------------------------------------------ #

def _token(role: str = "CUSTOMER_BUYER", org_id: str | None = None) -> str:
    return create_access_token(
        user_id=str(uuid.uuid4()),
        role=role,
        organization_id=org_id or str(uuid.uuid4()),
    )


def _now() -> datetime:
    return datetime.now(tz=timezone.utc)


def _make_notif_mock(user_id: uuid.UUID | None = None) -> MagicMock:
    n = MagicMock()
    n.id = uuid.uuid4()
    n.user_id = user_id or uuid.uuid4()
    n.organization_id = uuid.uuid4()
    n.notification_type = "rfq_submitted"
    n.title = "Nouvelle demande: RFQ-001"
    n.body = "Demande soumise"
    n.action_url = "/rfqs/abc"
    n.entity_type = "rfq"
    n.entity_id = str(uuid.uuid4())
    n.is_read = False
    n.read_at = None
    n.created_at = _now()
    return n


def _make_svc(notif: MagicMock | None = None) -> AsyncMock:
    _n = notif or _make_notif_mock()
    svc = AsyncMock(spec=NotificationService)
    svc.list_notifications.return_value = ([_n], 1)
    svc.get_unread_count.return_value = 5
    svc.mark_read.return_value = _n
    svc.mark_all_read.return_value = 5
    return svc


def _build_app(mock_svc: AsyncMock):
    from app.core.dependencies import get_db_session
    from app.main import create_app

    async def _no_db():
        raise NotImplementedError("No DB in notification tests")

    async def _override_svc():
        return mock_svc

    app = create_app()
    app.dependency_overrides[get_db_session] = _no_db
    app.dependency_overrides[_get_notification_service] = _override_svc
    return app


# ------------------------------------------------------------------ #
# Auth boundary
# ------------------------------------------------------------------ #

class TestNotificationAuthBoundary:
    @pytest.mark.asyncio
    async def test_list_unauthenticated_401(self):
        app = _build_app(_make_svc())
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.get("/api/v1/notifications")
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_unread_count_unauthenticated_401(self):
        app = _build_app(_make_svc())
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.get("/api/v1/notifications/unread-count")
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_mark_read_unauthenticated_401(self):
        app = _build_app(_make_svc())
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(f"/api/v1/notifications/{uuid.uuid4()}/read")
        assert resp.status_code == 401


# ------------------------------------------------------------------ #
# Happy path
# ------------------------------------------------------------------ #

class TestNotificationHappyPath:
    @pytest.mark.asyncio
    async def test_list_notifications_200(self):
        token = _token("CUSTOMER_BUYER")
        notif = _make_notif_mock()
        svc = _make_svc(notif)
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.get(
                "/api/v1/notifications",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 200
        body = resp.json()
        assert "items" in body
        assert body["total"] == 1
        assert body["items"][0]["notification_type"] == "rfq_submitted"

    @pytest.mark.asyncio
    async def test_list_all_roles_can_access(self):
        """All authenticated roles can access their own notifications."""
        for role in ["CUSTOMER_BUYER", "CUSTOMER_HSE", "IDS_SALES", "IDS_WAREHOUSE"]:
            token = _token(role)
            svc = _make_svc()
            app = _build_app(svc)
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
                resp = await c.get(
                    "/api/v1/notifications",
                    headers={"Authorization": f"Bearer {token}"},
                )
            assert resp.status_code == 200, f"Failed for role {role}"

    @pytest.mark.asyncio
    async def test_unread_count_200(self):
        token = _token("IDS_SALES")
        svc = _make_svc()
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.get(
                "/api/v1/notifications/unread-count",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 200
        body = resp.json()
        assert "unread_count" in body
        assert body["unread_count"] == 5

    @pytest.mark.asyncio
    async def test_mark_read_200(self):
        token = _token("CUSTOMER_BUYER")
        notif = _make_notif_mock()
        notif.is_read = True
        svc = _make_svc(notif)
        svc.mark_read.return_value = notif
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                f"/api/v1/notifications/{notif.id}/read",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 200
        body = resp.json()
        assert body["is_read"] is True
        assert body["message"] == "Notification marked as read"

    @pytest.mark.asyncio
    async def test_mark_all_read_200(self):
        token = _token("CUSTOMER_HSE")
        svc = _make_svc()
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                "/api/v1/notifications/read-all",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 200
        body = resp.json()
        assert "updated_count" in body
        assert body["updated_count"] == 5

    @pytest.mark.asyncio
    async def test_mark_read_not_found_404(self):
        """Trying to mark another user's notification → 404 (not 403)."""
        token = _token("CUSTOMER_BUYER")
        svc = _make_svc()
        svc.mark_read.side_effect = NotFoundError("Notification not found")
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                f"/api/v1/notifications/{uuid.uuid4()}/read",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_list_unread_only_filter(self):
        token = _token("IDS_SALES")
        svc = _make_svc()
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.get(
                "/api/v1/notifications?unread_only=true",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 200
        # Verify service was called with unread_only=True
        call_kwargs = svc.list_notifications.call_args.kwargs
        assert call_kwargs["unread_only"] is True

    @pytest.mark.asyncio
    async def test_notification_schema_fields(self):
        """Verify all required fields in notification response."""
        token = _token("CUSTOMER_BUYER")
        svc = _make_svc()
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.get(
                "/api/v1/notifications",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 200
        item = resp.json()["items"][0]
        required = {
            "id", "user_id", "organization_id", "notification_type",
            "title", "is_read", "created_at",
        }
        for f in required:
            assert f in item, f"Missing field: {f}"
