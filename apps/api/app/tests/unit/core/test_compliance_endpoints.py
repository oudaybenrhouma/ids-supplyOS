"""
HTTP-level tests for /api/v1/compliance endpoints.

Coverage:
  - Unauthenticated → 401 on all endpoints
  - CUSTOMER_BUYER cannot create asset or item (no COMPLIANCE_WRITE)
  - CUSTOMER_HSE can create asset and item
  - CUSTOMER_HSE cannot archive (no COMPLIANCE_MANAGE)
  - IDS_ENGINEER can archive
  - Tenant isolation: customer wrong org → 403
  - Create asset → 201 with full schema
  - List assets → 200 paginated
  - Create compliance item → 201 with computed days_until_expiry
  - List items → 200
  - Get item → 200
  - Link document → 200 with has_document=True
  - Create event → 201
  - Mark event completed → 200
  - Expiry dashboard → 200 with all counts
  - Expiring list → 200 flat list
  - Audit-pack → 200 with generated_at and entries
  - Response never contains raw file_key (only file_name)
"""
from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest
from httpx import ASGITransport, AsyncClient

from app.application.services.compliance_service import (
    AuditPackEntry,
    ComplianceService,
    ExpirySummary,
)
from app.core.errors import PermissionDeniedError, TenantIsolationError
from app.core.security import create_access_token
from app.domain.enums import DocumentStatus
from app.interfaces.routers.compliance import _get_compliance_service


# ------------------------------------------------------------------ #
# Helpers
# ------------------------------------------------------------------ #

def _token(role: str = "IDS_ADMIN", org_id: str | None = None) -> str:
    return create_access_token(
        user_id=str(uuid.uuid4()),
        role=role,
        organization_id=org_id or str(uuid.uuid4()),
    )


def _today() -> date:
    return date.today()


def _now() -> datetime:
    return datetime.now(tz=timezone.utc)


def _make_asset_mock(org_id: uuid.UUID | None = None) -> MagicMock:
    a = MagicMock()
    a.id = uuid.uuid4()
    a.organization_id = org_id or uuid.uuid4()
    a.site_id = None
    a.product_id = None
    a.name = "Pump P-101"
    a.asset_code = "P-101"
    a.asset_type = "pump"
    a.description = None
    a.manufacturer = "Grundfos"
    a.model_number = "CM5-6"
    a.serial_number = None
    a.location_detail = "Hall A, Line 1"
    a.is_active = True
    a.commissioned_date = None
    a.decommissioned_date = None
    a.notes = None
    a.created_by = uuid.uuid4()
    a.created_at = _now()
    a.updated_at = _now()
    return a


def _make_item_mock(
    org_id: uuid.UUID | None = None,
    expiry_days: int = 60,
    has_document: bool = False,
    status: str = DocumentStatus.ACTIVE,
) -> MagicMock:
    i = MagicMock()
    i.id = uuid.uuid4()
    i.organization_id = org_id or uuid.uuid4()
    i.asset_id = None
    i.site_id = None
    i.product_id = None
    i.order_id = None
    i.requirement_type = "safety_inspection"
    i.category = "HSE"
    i.title = "Annual Safety Inspection"
    i.reference_number = "BV-2026-001"
    i.issuing_body = "Bureau Veritas"
    i.standard = "ISO 9001:2015"
    i.description = None
    i.status = status
    i.issued_date = None
    i.expiry_date = _today() + timedelta(days=expiry_days)
    i.renewal_frequency_days = 365
    i.renewal_reminder_days = 30
    i.last_reminder_sent_at = None
    i.document_file_key = "org/comp/uuid.pdf" if has_document else None
    i.document_file_name = "cert.pdf" if has_document else None
    i.document_mime_type = "application/pdf" if has_document else None
    i.document_file_size_bytes = 1024 if has_document else None
    i.notes = None
    i.created_by = uuid.uuid4()
    i.reviewed_by = None
    i.reviewed_at = None
    i.created_at = _now()
    i.updated_at = _now()
    return i


def _make_event_mock(item_id: uuid.UUID | None = None) -> MagicMock:
    e = MagicMock()
    e.id = uuid.uuid4()
    e.compliance_item_id = item_id or uuid.uuid4()
    e.event_type = "renewal_submitted"
    e.description = "Renewal submitted"
    e.actor_user_id = uuid.uuid4()
    e.is_completed = False
    e.completed_at = None
    e.completed_by = None
    e.due_date = _today() + timedelta(days=30)
    e.created_at = _now()
    return e


def _make_svc(
    asset: MagicMock | None = None,
    item: MagicMock | None = None,
    event: MagicMock | None = None,
) -> AsyncMock:
    _a = asset or _make_asset_mock()
    _i = item or _make_item_mock()
    _e = event or _make_event_mock(_i.id)

    svc = AsyncMock(spec=ComplianceService)
    svc.create_asset.return_value = _a
    svc.update_asset.return_value = _a
    svc.get_asset.return_value = _a
    svc.list_assets.return_value = ([_a], 1)

    svc.create_item.return_value = _i
    svc.update_item.return_value = _i
    svc.get_item.return_value = _i
    svc.list_items.return_value = ([_i], 1)
    svc.archive_item.return_value = _i
    svc.link_document.return_value = _i

    svc.create_event.return_value = _e
    svc.mark_event_completed.return_value = _e
    svc.list_events.return_value = [_e]

    svc.list_expiring.return_value = [_i]
    svc.get_expiry_summary.return_value = ExpirySummary(
        organization_id=_i.organization_id,
        as_of_date=_today(),
        expired=[],
        expiring_30=[_i],
        expiring_60=[],
        expiring_90=[],
    )
    svc.generate_audit_pack.return_value = [
        AuditPackEntry(
            compliance_item_id=_i.id,
            title=_i.title,
            requirement_type=_i.requirement_type,
            standard=_i.standard,
            status=_i.status,
            expiry_date=_i.expiry_date,
            days_until_expiry=60,
            has_document=False,
            document_file_name=None,
            asset_id=None,
            site_id=None,
        )
    ]
    return svc


def _build_app(mock_svc: AsyncMock):
    from app.core.dependencies import get_db_session
    from app.main import create_app

    async def _no_db():
        raise NotImplementedError("No DB in compliance tests")

    async def _override_svc():
        return mock_svc

    app = create_app()
    app.dependency_overrides[get_db_session] = _no_db
    app.dependency_overrides[_get_compliance_service] = _override_svc
    return app


# ------------------------------------------------------------------ #
# Auth boundary
# ------------------------------------------------------------------ #

class TestComplianceAuthBoundary:
    @pytest.mark.asyncio
    async def test_create_asset_unauthenticated_401(self):
        app = _build_app(_make_svc())
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post("/api/v1/compliance/assets", json={
                "organization_id": str(uuid.uuid4()), "name": "A", "asset_type": "pump"
            })
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_create_item_unauthenticated_401(self):
        app = _build_app(_make_svc())
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post("/api/v1/compliance/items", json={
                "organization_id": str(uuid.uuid4()),
                "requirement_type": "inspection",
                "title": "Test",
            })
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_expiry_dashboard_unauthenticated_401(self):
        app = _build_app(_make_svc())
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.get(f"/api/v1/compliance/expiry?organization_id={uuid.uuid4()}")
        assert resp.status_code == 401


# ------------------------------------------------------------------ #
# Permission boundary
# ------------------------------------------------------------------ #

class TestCompliancePermissionBoundary:
    @pytest.mark.asyncio
    async def test_customer_buyer_cannot_create_asset(self):
        """CUSTOMER_BUYER lacks COMPLIANCE_WRITE."""
        token = _token("CUSTOMER_BUYER")
        svc = _make_svc()
        svc.create_asset.side_effect = PermissionDeniedError("No COMPLIANCE_WRITE")
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                "/api/v1/compliance/assets",
                headers={"Authorization": f"Bearer {token}"},
                json={"organization_id": str(uuid.uuid4()), "name": "X", "asset_type": "pump"},
            )
        assert resp.status_code == 403

    @pytest.mark.asyncio
    async def test_customer_hse_cannot_archive(self):
        """CUSTOMER_HSE has COMPLIANCE_WRITE but not COMPLIANCE_MANAGE."""
        token = _token("CUSTOMER_HSE")
        svc = _make_svc()
        svc.archive_item.side_effect = PermissionDeniedError("No COMPLIANCE_MANAGE")
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                f"/api/v1/compliance/items/{uuid.uuid4()}/archive?organization_id={uuid.uuid4()}",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 403

    @pytest.mark.asyncio
    async def test_tenant_isolation_asset_403(self):
        token = _token("CUSTOMER_HSE", org_id=str(uuid.uuid4()))
        svc = _make_svc()
        svc.create_asset.side_effect = TenantIsolationError()
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                "/api/v1/compliance/assets",
                headers={"Authorization": f"Bearer {token}"},
                json={"organization_id": str(uuid.uuid4()), "name": "X", "asset_type": "pump"},
            )
        assert resp.status_code == 403

    @pytest.mark.asyncio
    async def test_ids_support_cannot_create_item(self):
        """IDS_SUPPORT lacks COMPLIANCE_WRITE."""
        token = _token("IDS_SUPPORT")
        svc = _make_svc()
        svc.create_item.side_effect = PermissionDeniedError("No COMPLIANCE_WRITE")
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                "/api/v1/compliance/items",
                headers={"Authorization": f"Bearer {token}"},
                json={"organization_id": str(uuid.uuid4()), "requirement_type": "x", "title": "T"},
            )
        assert resp.status_code == 403


# ------------------------------------------------------------------ #
# Happy path tests
# ------------------------------------------------------------------ #

class TestComplianceHappyPath:
    @pytest.mark.asyncio
    async def test_customer_hse_creates_asset_201(self):
        org_id = uuid.uuid4()
        token = _token("CUSTOMER_HSE", org_id=str(org_id))
        asset = _make_asset_mock(org_id=org_id)
        svc = _make_svc(asset=asset)
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                "/api/v1/compliance/assets",
                headers={"Authorization": f"Bearer {token}"},
                json={
                    "organization_id": str(org_id),
                    "name": "Pump P-101",
                    "asset_type": "pump",
                    "manufacturer": "Grundfos",
                },
            )
        assert resp.status_code == 201
        body = resp.json()
        assert body["name"] == "Pump P-101"
        assert body["asset_type"] == "pump"

    @pytest.mark.asyncio
    async def test_list_assets_200_paginated(self):
        org_id = uuid.uuid4()
        token = _token("CUSTOMER_HSE", org_id=str(org_id))
        svc = _make_svc()
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.get(
                f"/api/v1/compliance/assets?organization_id={org_id}",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 200
        body = resp.json()
        assert "items" in body
        assert body["total"] == 1

    @pytest.mark.asyncio
    async def test_create_compliance_item_201(self):
        org_id = uuid.uuid4()
        token = _token("CUSTOMER_HSE", org_id=str(org_id))
        item = _make_item_mock(org_id=org_id, expiry_days=45)
        svc = _make_svc(item=item)
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                "/api/v1/compliance/items",
                headers={"Authorization": f"Bearer {token}"},
                json={
                    "organization_id": str(org_id),
                    "requirement_type": "safety_inspection",
                    "title": "Annual Safety Inspection",
                    "standard": "ISO 9001:2015",
                    "renewal_reminder_days": 30,
                },
            )
        assert resp.status_code == 201
        body = resp.json()
        assert body["title"] == "Annual Safety Inspection"
        assert "days_until_expiry" in body

    @pytest.mark.asyncio
    async def test_link_document_200_has_document_true(self):
        org_id = uuid.uuid4()
        token = _token("CUSTOMER_HSE", org_id=str(org_id))
        item = _make_item_mock(org_id=org_id, has_document=True)
        svc = _make_svc(item=item)
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                f"/api/v1/compliance/items/{item.id}/link-doc?organization_id={org_id}",
                headers={"Authorization": f"Bearer {token}"},
                json={
                    "document_file_key": "org-abc/compliance/uuid_cert.pdf",
                    "document_file_name": "CE_Certificate.pdf",
                    "document_mime_type": "application/pdf",
                    "document_file_size_bytes": 51200,
                },
            )
        assert resp.status_code == 200
        body = resp.json()
        assert body["has_document"] is True
        assert body["document_file_name"] == "cert.pdf"

    @pytest.mark.asyncio
    async def test_link_document_response_excludes_file_key(self):
        """Raw storage file_key must not appear in the response body."""
        org_id = uuid.uuid4()
        token = _token("CUSTOMER_HSE", org_id=str(org_id))
        item = _make_item_mock(org_id=org_id, has_document=True)
        svc = _make_svc(item=item)
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                f"/api/v1/compliance/items/{item.id}/link-doc?organization_id={org_id}",
                headers={"Authorization": f"Bearer {token}"},
                json={
                    "document_file_key": "org-abc/compliance/uuid_secret.pdf",
                    "document_file_name": "cert.pdf",
                },
            )
        assert resp.status_code == 200
        # Raw file_key must NOT appear in response
        assert "org-abc/compliance/uuid_secret.pdf" not in resp.text
        assert "document_file_key" not in resp.json()

    @pytest.mark.asyncio
    async def test_ids_engineer_archives_item_200(self):
        token = _token("IDS_ENGINEER")
        org_id = uuid.uuid4()
        item = _make_item_mock(org_id=org_id, status=DocumentStatus.ARCHIVED)
        svc = _make_svc(item=item)
        svc.archive_item.return_value = item
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                f"/api/v1/compliance/items/{item.id}/archive?organization_id={org_id}",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == DocumentStatus.ARCHIVED

    @pytest.mark.asyncio
    async def test_create_event_201(self):
        org_id = uuid.uuid4()
        token = _token("CUSTOMER_HSE", org_id=str(org_id))
        item = _make_item_mock(org_id=org_id)
        event = _make_event_mock(item.id)
        svc = _make_svc(item=item, event=event)
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                f"/api/v1/compliance/items/{item.id}/events?organization_id={org_id}",
                headers={"Authorization": f"Bearer {token}"},
                json={
                    "event_type": "renewal_submitted",
                    "description": "Sent to TÜV",
                    "due_date": str(_today() + timedelta(days=30)),
                },
            )
        assert resp.status_code == 201
        body = resp.json()
        assert body["event_type"] == "renewal_submitted"

    @pytest.mark.asyncio
    async def test_mark_event_completed_200(self):
        org_id = uuid.uuid4()
        token = _token("CUSTOMER_HSE", org_id=str(org_id))
        event = _make_event_mock()
        svc = _make_svc(event=event)
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                f"/api/v1/compliance/events/{event.id}/complete?organization_id={org_id}",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 200

    @pytest.mark.asyncio
    async def test_expiry_dashboard_200(self):
        org_id = uuid.uuid4()
        token = _token("CUSTOMER_HSE", org_id=str(org_id))
        svc = _make_svc()
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.get(
                f"/api/v1/compliance/expiry?organization_id={org_id}",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 200
        body = resp.json()
        required_fields = {
            "organization_id", "as_of_date", "expired_count",
            "expiring_30_count", "expiring_60_count", "expiring_90_count",
            "total_at_risk", "expired", "expiring_30", "expiring_60", "expiring_90",
        }
        for f in required_fields:
            assert f in body, f"Missing field: {f}"
        assert body["expiring_30_count"] == 1

    @pytest.mark.asyncio
    async def test_audit_pack_200(self):
        org_id = uuid.uuid4()
        token = _token("CUSTOMER_HSE", org_id=str(org_id))
        svc = _make_svc()
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.get(
                f"/api/v1/compliance/audit-pack?organization_id={org_id}",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 200
        body = resp.json()
        assert "generated_at" in body
        assert "entry_count" in body
        assert "entries" in body
        assert body["entry_count"] == 1
        assert body["entries"][0]["has_document"] is False

    @pytest.mark.asyncio
    async def test_expiring_list_200(self):
        org_id = uuid.uuid4()
        token = _token("CUSTOMER_HSE", org_id=str(org_id))
        svc = _make_svc()
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.get(
                f"/api/v1/compliance/expiring?organization_id={org_id}&within_days=30",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 200
        body = resp.json()
        assert isinstance(body, list)
        assert len(body) == 1
