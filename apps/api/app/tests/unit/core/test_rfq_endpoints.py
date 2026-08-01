"""
HTTP-level tests for /api/v1/rfqs endpoints.

Coverage:
  - Unauthenticated → 401 on all key endpoints
  - IDS_WAREHOUSE (no RFQ_CREATE) → 403 on create
  - Customer creates RFQ → 201
  - Customer lists own RFQs → 200
  - Customer gets own RFQ → 200
  - Customer cannot see internal_notes in response
  - IDS sees internal_notes in response
  - Customer submits RFQ → 200
  - Submit empty RFQ → 422 (BusinessRuleError)
  - Customer cancels own DRAFT → 200
  - Customer cannot cancel SUBMITTED → 422
  - IDS assigns RFQ → 200
  - Customer cannot assign → 403
  - IDS updates status → 200
  - Customer cannot update status → 403
  - Invalid status transition → 422
  - Tenant isolation: customer cannot get another org's RFQ → 404
  - Attach document → 201
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock

import pytest
from httpx import ASGITransport, AsyncClient

from app.application.services.rfq_service import RFQService
from app.core.errors import (
    BusinessRuleError,
    NotFoundError,
    PermissionDeniedError,
    TenantIsolationError,
)
from app.core.permissions import UserRole
from app.core.security import create_access_token
from app.domain.enums import RFQStatus
from app.interfaces.routers.rfq import _get_rfq_service


# ------------------------------------------------------------------ #
# Helpers
# ------------------------------------------------------------------ #

def _token(role: str = "IDS_ADMIN", org_id: str | None = None) -> str:
    return create_access_token(
        user_id=str(uuid.uuid4()),
        role=role,
        organization_id=org_id or str(uuid.uuid4()),
    )


def _now() -> datetime:
    return datetime.now(tz=timezone.utc)


def _make_rfq_mock(
    org_id: uuid.UUID | None = None,
    status: str = RFQStatus.DRAFT,
    with_internal: bool = False,
) -> MagicMock:
    rfq = MagicMock()
    rfq.id = uuid.uuid4()
    rfq.organization_id = org_id or uuid.uuid4()
    rfq.status = status
    rfq.reference_number = "RFQ-TEST-202607-0001"
    rfq.customer_reference = None
    rfq.subject = "Test RFQ"
    rfq.description = None
    rfq.site_id = None
    rfq.created_by = uuid.uuid4()
    rfq.assigned_to = None
    rfq.internal_notes = "SECRET IDS NOTE" if with_internal else None
    rfq.ai_extracted = False
    rfq.ai_extraction_data = None
    rfq.required_delivery_date = None
    rfq.delivery_address = None
    rfq.special_requirements = None
    rfq.submitted_at = None
    rfq.reviewed_at = None
    rfq.quoted_at = None
    rfq.closed_at = None
    rfq.items = []
    rfq.documents = []
    rfq.created_at = _now()
    rfq.updated_at = _now()
    return rfq


def _make_svc(rfq: MagicMock | None = None) -> AsyncMock:
    _rfq = rfq or _make_rfq_mock()
    svc = AsyncMock(spec=RFQService)
    svc.create_draft.return_value = _rfq
    svc.get_rfq.return_value = _rfq
    svc.list_rfqs.return_value = ([_rfq], 1)
    svc.update_draft.return_value = _rfq
    svc.set_items.return_value = []
    svc.submit.return_value = _rfq
    svc.cancel.return_value = _rfq
    svc.assign.return_value = _rfq
    svc.update_status.return_value = _rfq

    doc = MagicMock()
    doc.id = uuid.uuid4()
    doc.rfq_id = _rfq.id
    doc.document_type = "rfq_document"
    doc.title = "Drawing"
    doc.file_name = "drawing.pdf"
    doc.file_size_bytes = 1024
    doc.mime_type = "application/pdf"
    doc.uploaded_by = uuid.uuid4()
    doc.created_at = _now()
    svc.attach_document.return_value = doc

    return svc


def _build_app(mock_svc: AsyncMock):
    from app.core.dependencies import get_db_session
    from app.main import create_app

    async def _no_db():
        raise NotImplementedError("No DB in RFQ endpoint tests")

    async def _override_svc():
        return mock_svc

    app = create_app()
    app.dependency_overrides[get_db_session] = _no_db
    app.dependency_overrides[_get_rfq_service] = _override_svc
    return app


# ------------------------------------------------------------------ #
# Auth boundary tests
# ------------------------------------------------------------------ #

class TestRFQAuthBoundary:
    @pytest.mark.asyncio
    async def test_create_unauthenticated_401(self):
        app = _build_app(_make_svc())
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post("/api/v1/rfqs", json={
                "subject": "Test", "organization_id": str(uuid.uuid4())
            })
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_list_unauthenticated_401(self):
        app = _build_app(_make_svc())
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.get("/api/v1/rfqs")
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_get_unauthenticated_401(self):
        app = _build_app(_make_svc())
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.get(f"/api/v1/rfqs/{uuid.uuid4()}")
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_submit_unauthenticated_401(self):
        app = _build_app(_make_svc())
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(f"/api/v1/rfqs/{uuid.uuid4()}/submit")
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_cancel_unauthenticated_401(self):
        app = _build_app(_make_svc())
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(f"/api/v1/rfqs/{uuid.uuid4()}/cancel", json={})
        assert resp.status_code == 401


# ------------------------------------------------------------------ #
# Permission boundary tests
# ------------------------------------------------------------------ #

class TestRFQPermissionBoundary:
    @pytest.mark.asyncio
    async def test_warehouse_cannot_create_rfq(self):
        """IDS_WAREHOUSE lacks RFQ_CREATE."""
        token = _token("IDS_WAREHOUSE")
        svc = _make_svc()
        svc.create_draft.side_effect = PermissionDeniedError("No RFQ_CREATE")
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                "/api/v1/rfqs",
                headers={"Authorization": f"Bearer {token}"},
                json={"subject": "Test", "organization_id": str(uuid.uuid4())},
            )
        assert resp.status_code == 403

    @pytest.mark.asyncio
    async def test_customer_cannot_assign_rfq(self):
        token = _token("CUSTOMER_BUYER")
        svc = _make_svc()
        svc.assign.side_effect = PermissionDeniedError("Customers cannot assign RFQs")
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                f"/api/v1/rfqs/{uuid.uuid4()}/assign",
                headers={"Authorization": f"Bearer {token}"},
                json={"assignee_id": str(uuid.uuid4())},
            )
        assert resp.status_code == 403

    @pytest.mark.asyncio
    async def test_customer_cannot_update_status(self):
        token = _token("CUSTOMER_BUYER")
        svc = _make_svc()
        svc.update_status.side_effect = PermissionDeniedError("Customers cannot update status")
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                f"/api/v1/rfqs/{uuid.uuid4()}/status",
                headers={"Authorization": f"Bearer {token}"},
                json={"status": "in_review"},
            )
        assert resp.status_code == 403

    @pytest.mark.asyncio
    async def test_tenant_isolation_not_found(self):
        """Customer accessing another org's RFQ → 404 (not 200)."""
        token = _token("CUSTOMER_BUYER", org_id=str(uuid.uuid4()))
        svc = _make_svc()
        svc.get_rfq.side_effect = NotFoundError("RFQ not found")
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.get(
                f"/api/v1/rfqs/{uuid.uuid4()}",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_customer_cancel_submitted_422(self):
        token = _token("CUSTOMER_BUYER")
        svc = _make_svc()
        svc.cancel.side_effect = BusinessRuleError("Customers can only cancel DRAFT RFQs")
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                f"/api/v1/rfqs/{uuid.uuid4()}/cancel",
                headers={"Authorization": f"Bearer {token}"},
                json={},
            )
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_invalid_status_transition_422(self):
        token = _token("IDS_SALES")
        svc = _make_svc()
        svc.update_status.side_effect = BusinessRuleError(
            "Invalid status transition: draft → quoted",
            details={"allowed_transitions": ["submitted", "cancelled"]},
        )
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                f"/api/v1/rfqs/{uuid.uuid4()}/status",
                headers={"Authorization": f"Bearer {token}"},
                json={"status": "quoted"},
            )
        assert resp.status_code == 422


# ------------------------------------------------------------------ #
# Happy path tests
# ------------------------------------------------------------------ #

class TestRFQHappyPath:
    @pytest.mark.asyncio
    async def test_customer_creates_rfq_201(self):
        org_id = uuid.uuid4()
        token = _token("CUSTOMER_BUYER", org_id=str(org_id))
        rfq = _make_rfq_mock(org_id=org_id)
        svc = _make_svc(rfq)
        app = _build_app(svc)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                "/api/v1/rfqs",
                headers={"Authorization": f"Bearer {token}"},
                json={
                    "subject": "Valves and Fittings Q2-2026",
                    "organization_id": str(org_id),
                    "items": [
                        {"product_description": "Ball Valve DN50", "quantity": "10"}
                    ],
                },
            )

        assert resp.status_code == 201
        body = resp.json()
        assert body["reference_number"] == rfq.reference_number
        assert body["status"] == RFQStatus.DRAFT

    @pytest.mark.asyncio
    async def test_customer_list_rfqs_200(self):
        org_id = uuid.uuid4()
        token = _token("CUSTOMER_BUYER", org_id=str(org_id))
        rfq = _make_rfq_mock(org_id=org_id)
        svc = _make_svc(rfq)
        app = _build_app(svc)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.get(
                "/api/v1/rfqs",
                headers={"Authorization": f"Bearer {token}"},
            )

        assert resp.status_code == 200
        body = resp.json()
        assert "items" in body
        assert body["total"] == 1

    @pytest.mark.asyncio
    async def test_ids_list_rfqs_with_filter_200(self):
        token = _token("IDS_SALES")
        rfq = _make_rfq_mock(status=RFQStatus.SUBMITTED)
        svc = _make_svc(rfq)
        app = _build_app(svc)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.get(
                "/api/v1/rfqs?status=submitted",
                headers={"Authorization": f"Bearer {token}"},
            )

        assert resp.status_code == 200

    @pytest.mark.asyncio
    async def test_customer_get_rfq_no_internal_notes(self):
        """Customers must never see internal_notes in response."""
        org_id = uuid.uuid4()
        token = _token("CUSTOMER_BUYER", org_id=str(org_id))
        rfq = _make_rfq_mock(org_id=org_id, with_internal=True)
        svc = _make_svc(rfq)
        app = _build_app(svc)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.get(
                f"/api/v1/rfqs/{rfq.id}",
                headers={"Authorization": f"Bearer {token}"},
            )

        assert resp.status_code == 200
        body = resp.json()
        # internal_notes MUST NOT appear
        assert "internal_notes" not in body
        # SECRET string must not leak anywhere in response
        assert "SECRET" not in resp.text

    @pytest.mark.asyncio
    async def test_ids_get_rfq_sees_internal_notes(self):
        """IDS internal users get RFQInternalSchema with internal_notes."""
        token = _token("IDS_SALES")
        rfq = _make_rfq_mock(with_internal=True)
        svc = _make_svc(rfq)
        app = _build_app(svc)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.get(
                f"/api/v1/rfqs/{rfq.id}",
                headers={"Authorization": f"Bearer {token}"},
            )

        assert resp.status_code == 200
        body = resp.json()
        assert "internal_notes" in body
        assert body["internal_notes"] == "SECRET IDS NOTE"

    @pytest.mark.asyncio
    async def test_submit_rfq_200(self):
        org_id = uuid.uuid4()
        token = _token("CUSTOMER_BUYER", org_id=str(org_id))
        rfq = _make_rfq_mock(org_id=org_id, status=RFQStatus.SUBMITTED)
        rfq.submitted_at = _now()
        svc = _make_svc(rfq)
        svc.submit.return_value = rfq
        app = _build_app(svc)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                f"/api/v1/rfqs/{rfq.id}/submit",
                headers={"Authorization": f"Bearer {token}"},
            )

        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == RFQStatus.SUBMITTED

    @pytest.mark.asyncio
    async def test_submit_empty_rfq_422(self):
        org_id = uuid.uuid4()
        token = _token("CUSTOMER_BUYER", org_id=str(org_id))
        svc = _make_svc()
        svc.submit.side_effect = BusinessRuleError(
            "Cannot submit an RFQ with no line items"
        )
        app = _build_app(svc)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                f"/api/v1/rfqs/{uuid.uuid4()}/submit",
                headers={"Authorization": f"Bearer {token}"},
            )

        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_customer_cancel_draft_200(self):
        org_id = uuid.uuid4()
        token = _token("CUSTOMER_BUYER", org_id=str(org_id))
        rfq = _make_rfq_mock(org_id=org_id, status=RFQStatus.CANCELLED)
        svc = _make_svc(rfq)
        svc.cancel.return_value = rfq
        app = _build_app(svc)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                f"/api/v1/rfqs/{rfq.id}/cancel",
                headers={"Authorization": f"Bearer {token}"},
                json={"reason": "Changed my mind"},
            )

        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == RFQStatus.CANCELLED

    @pytest.mark.asyncio
    async def test_ids_assign_rfq_200(self):
        token = _token("IDS_SALES")
        rfq = _make_rfq_mock(status=RFQStatus.SUBMITTED)
        assignee = uuid.uuid4()
        rfq.assigned_to = assignee
        svc = _make_svc(rfq)
        svc.assign.return_value = rfq
        app = _build_app(svc)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                f"/api/v1/rfqs/{rfq.id}/assign",
                headers={"Authorization": f"Bearer {token}"},
                json={"assignee_id": str(assignee)},
            )

        assert resp.status_code == 200
        body = resp.json()
        assert body["assigned_to"] == str(assignee)

    @pytest.mark.asyncio
    async def test_ids_update_status_in_review_200(self):
        token = _token("IDS_SALES")
        rfq = _make_rfq_mock(status=RFQStatus.IN_REVIEW)
        rfq.reviewed_at = _now()
        svc = _make_svc(rfq)
        svc.update_status.return_value = rfq
        app = _build_app(svc)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                f"/api/v1/rfqs/{rfq.id}/status",
                headers={"Authorization": f"Bearer {token}"},
                json={"status": "in_review", "internal_notes": "Reviewing now"},
            )

        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == RFQStatus.IN_REVIEW

    @pytest.mark.asyncio
    async def test_attach_document_201(self):
        org_id = uuid.uuid4()
        token = _token("CUSTOMER_BUYER", org_id=str(org_id))
        rfq = _make_rfq_mock(org_id=org_id)
        svc = _make_svc(rfq)
        app = _build_app(svc)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                f"/api/v1/rfqs/{rfq.id}/documents",
                headers={"Authorization": f"Bearer {token}"},
                json={
                    "document_type": "rfq_document",
                    "title": "Technical Drawing",
                    "file_key": "global/rfq/rfq-id/uuid_drawing.pdf",
                    "file_name": "drawing.pdf",
                    "mime_type": "application/pdf",
                    "file_size_bytes": 50000,
                },
            )

        assert resp.status_code == 201
        body = resp.json()
        assert body["document_type"] == "rfq_document"

    @pytest.mark.asyncio
    async def test_set_items_returns_full_rfq_200(self):
        org_id = uuid.uuid4()
        token = _token("CUSTOMER_BUYER", org_id=str(org_id))
        rfq = _make_rfq_mock(org_id=org_id)
        svc = _make_svc(rfq)
        app = _build_app(svc)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.put(
                f"/api/v1/rfqs/{rfq.id}/items",
                headers={"Authorization": f"Bearer {token}"},
                json={
                    "items": [
                        {"product_description": "Pump P101", "quantity": "2"},
                        {"product_description": "Valve DN100", "quantity": "5"},
                    ]
                },
            )

        assert resp.status_code == 200
        body = resp.json()
        assert body["reference_number"] == rfq.reference_number

    @pytest.mark.asyncio
    async def test_rfq_response_schema_fields(self):
        """Verify all required response fields are present."""
        token = _token("IDS_SALES")
        rfq = _make_rfq_mock()
        svc = _make_svc(rfq)
        app = _build_app(svc)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.get(
                f"/api/v1/rfqs/{rfq.id}",
                headers={"Authorization": f"Bearer {token}"},
            )

        assert resp.status_code == 200
        body = resp.json()
        required_fields = {
            "id", "organization_id", "reference_number", "status",
            "subject", "created_by", "ai_extracted", "items", "documents",
            "created_at", "updated_at",
        }
        for field in required_fields:
            assert field in body, f"Missing field: {field}"
