"""
HTTP-level tests for /api/v1/quotes endpoints.

Coverage:
  - Unauthenticated → 401
  - Customer cannot create quote → 403
  - IDS_WAREHOUSE cannot create → 403
  - IDS creates quote → 201
  - Customer gets own quote — internal fields absent
  - IDS gets quote — internal fields present
  - Customer list → 200
  - IDS list → 200
  - Submit for approval → 200
  - Approve (IDS_MANAGER) → 200; IDS_SALES → 403
  - Send → 200
  - Customer accept SENT quote → 200 + order in response
  - IDS cannot accept → 403
  - Customer reject → 200
  - Expire → 200
  - Cancel → 200
  - Invalid transition → 422
  - Tenant isolation: customer sees 404 for other org
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock

import pytest
from httpx import ASGITransport, AsyncClient

from app.application.services.quote_service import QuoteService
from app.core.errors import (
    BusinessRuleError,
    NotFoundError,
    PermissionDeniedError,
    TenantIsolationError,
)
from app.core.permissions import UserRole
from app.core.security import create_access_token
from app.domain.enums import OrderStatus, QuoteStatus
from app.interfaces.routers.quote import _get_quote_service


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


def _make_quote_mock(
    org_id: uuid.UUID | None = None,
    status: str = QuoteStatus.DRAFT,
    with_internal: bool = False,
) -> MagicMock:
    q = MagicMock()
    q.id = uuid.uuid4()
    q.organization_id = org_id or uuid.uuid4()
    q.status = status
    q.reference_number = "QT-202607-00001"
    q.customer_reference = None
    q.rfq_id = None
    q.created_by = uuid.uuid4()
    q.approved_by = None
    q.currency = "TND"
    q.subtotal = Decimal("1000.0000")
    q.tax_rate = Decimal("0.19")
    q.tax_amount = Decimal("190.0000")
    q.total = Decimal("1190.0000")
    q.total_cost = Decimal("700.0000") if with_internal else None
    q.gross_margin = Decimal("0.30") if with_internal else None
    q.payment_terms = None
    q.delivery_terms = None
    q.delivery_days = None
    q.validity_days = 30
    q.notes_to_customer = None
    q.internal_notes = "SECRET MARGIN 30%" if with_internal else None
    q.ai_draft = False
    q.ai_draft_data = None
    q.approved_at = None
    q.sent_at = None
    q.expires_at = None
    q.accepted_at = None
    q.rejected_at = None
    q.accepted_by = None
    q.acceptance_ip = None
    q.rejection_reason = None
    q.items = []
    q.documents = []
    q.created_at = _now()
    q.updated_at = _now()
    return q


def _make_order_mock(quote: MagicMock) -> MagicMock:
    o = MagicMock()
    o.id = uuid.uuid4()
    o.reference_number = "ORD-202607-00001"
    o.status = OrderStatus.PENDING
    o.organization_id = quote.organization_id
    o.quote_id = quote.id
    o.currency = quote.currency
    o.subtotal = quote.subtotal
    o.total = quote.total
    o.tax_amount = quote.tax_amount
    o.created_at = _now()
    return o


def _make_svc(quote: MagicMock | None = None) -> AsyncMock:
    _q = quote or _make_quote_mock()
    _ord = _make_order_mock(_q)

    svc = AsyncMock(spec=QuoteService)
    svc.create_quote.return_value = _q
    svc.get_quote.return_value = _q
    svc.list_quotes.return_value = ([_q], 1)
    svc.update_quote.return_value = _q
    svc.set_lines.return_value = _q
    svc.submit_for_approval.return_value = _q
    svc.approve.return_value = _q
    svc.send_to_customer.return_value = _q
    svc.accept.return_value = (_q, _ord)
    svc.reject.return_value = _q
    svc.expire.return_value = _q
    svc.cancel.return_value = _q
    return svc


def _build_app(mock_svc: AsyncMock):
    from app.core.dependencies import get_db_session
    from app.main import create_app

    async def _no_db():
        raise NotImplementedError("No DB in quote tests")

    async def _override_svc():
        return mock_svc

    app = create_app()
    app.dependency_overrides[get_db_session] = _no_db
    app.dependency_overrides[_get_quote_service] = _override_svc
    return app


# ------------------------------------------------------------------ #
# Auth boundary tests
# ------------------------------------------------------------------ #

class TestQuoteAuthBoundary:
    @pytest.mark.asyncio
    async def test_create_unauthenticated_401(self):
        app = _build_app(_make_svc())
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post("/api/v1/quotes", json={"organization_id": str(uuid.uuid4())})
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_list_unauthenticated_401(self):
        app = _build_app(_make_svc())
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.get("/api/v1/quotes")
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_get_unauthenticated_401(self):
        app = _build_app(_make_svc())
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.get(f"/api/v1/quotes/{uuid.uuid4()}")
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_accept_unauthenticated_401(self):
        app = _build_app(_make_svc())
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(f"/api/v1/quotes/{uuid.uuid4()}/accept")
        assert resp.status_code == 401


# ------------------------------------------------------------------ #
# Permission boundary tests
# ------------------------------------------------------------------ #

class TestQuotePermissionBoundary:
    @pytest.mark.asyncio
    async def test_customer_cannot_create(self):
        token = _token("CUSTOMER_BUYER")
        svc = _make_svc()
        svc.create_quote.side_effect = PermissionDeniedError("Customers cannot create quotes")
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                "/api/v1/quotes",
                headers={"Authorization": f"Bearer {token}"},
                json={"organization_id": str(uuid.uuid4())},
            )
        assert resp.status_code == 403

    @pytest.mark.asyncio
    async def test_warehouse_cannot_create(self):
        token = _token("IDS_WAREHOUSE")
        svc = _make_svc()
        svc.create_quote.side_effect = PermissionDeniedError("No QUOTE_CREATE")
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                "/api/v1/quotes",
                headers={"Authorization": f"Bearer {token}"},
                json={"organization_id": str(uuid.uuid4())},
            )
        assert resp.status_code == 403

    @pytest.mark.asyncio
    async def test_ids_sales_cannot_approve(self):
        token = _token("IDS_SALES")
        svc = _make_svc()
        svc.approve.side_effect = PermissionDeniedError("No QUOTE_APPROVE")
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                f"/api/v1/quotes/{uuid.uuid4()}/approve",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 403

    @pytest.mark.asyncio
    async def test_ids_cannot_accept(self):
        token = _token("IDS_SALES")
        svc = _make_svc()
        svc.accept.side_effect = PermissionDeniedError("Only customer users can accept quotes")
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                f"/api/v1/quotes/{uuid.uuid4()}/accept",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 403

    @pytest.mark.asyncio
    async def test_tenant_isolation_customer_404(self):
        token = _token("CUSTOMER_BUYER", org_id=str(uuid.uuid4()))
        svc = _make_svc()
        svc.get_quote.side_effect = NotFoundError("Quote not found")
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.get(
                f"/api/v1/quotes/{uuid.uuid4()}",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_invalid_transition_422(self):
        token = _token("IDS_SALES")
        svc = _make_svc()
        svc.submit_for_approval.side_effect = BusinessRuleError(
            "Only DRAFT quotes can be submitted"
        )
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                f"/api/v1/quotes/{uuid.uuid4()}/submit-approval",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_accept_non_sent_quote_422(self):
        org_id = uuid.uuid4()
        token = _token("CUSTOMER_APPROVER", org_id=str(org_id))
        svc = _make_svc()
        svc.accept.side_effect = BusinessRuleError(
            "Quote cannot be accepted: current status is draft. Only SENT quotes can be accepted."
        )
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                f"/api/v1/quotes/{uuid.uuid4()}/accept",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 422


# ------------------------------------------------------------------ #
# Happy path tests
# ------------------------------------------------------------------ #

class TestQuoteHappyPath:
    @pytest.mark.asyncio
    async def test_ids_creates_quote_201(self):
        token = _token("IDS_SALES")
        q = _make_quote_mock()
        svc = _make_svc(q)
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                "/api/v1/quotes",
                headers={"Authorization": f"Bearer {token}"},
                json={
                    "organization_id": str(q.organization_id),
                    "currency": "TND",
                    "validity_days": 30,
                },
            )
        assert resp.status_code == 201
        body = resp.json()
        assert body["reference_number"] == q.reference_number

    @pytest.mark.asyncio
    async def test_customer_get_quote_no_internal_fields(self):
        """Customers must NEVER see total_cost, gross_margin, internal_notes."""
        org_id = uuid.uuid4()
        token = _token("CUSTOMER_BUYER", org_id=str(org_id))
        q = _make_quote_mock(org_id=org_id, with_internal=True)
        svc = _make_svc(q)
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.get(
                f"/api/v1/quotes/{q.id}",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 200
        body = resp.json()
        # 🔴 These fields must be absent from customer response
        assert "total_cost" not in body
        assert "gross_margin" not in body
        assert "internal_notes" not in body
        assert "ai_draft_data" not in body
        # SECRET string must not appear anywhere
        assert "SECRET" not in resp.text
        assert "MARGIN" not in resp.text

    @pytest.mark.asyncio
    async def test_ids_get_quote_sees_internal_fields(self):
        """IDS internal must see total_cost, gross_margin, internal_notes."""
        token = _token("IDS_SALES")
        q = _make_quote_mock(with_internal=True)
        svc = _make_svc(q)
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.get(
                f"/api/v1/quotes/{q.id}",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 200
        body = resp.json()
        assert "internal_notes" in body
        assert "total_cost" in body
        assert "gross_margin" in body
        assert body["internal_notes"] == "SECRET MARGIN 30%"

    @pytest.mark.asyncio
    async def test_customer_list_quotes_200(self):
        org_id = uuid.uuid4()
        token = _token("CUSTOMER_BUYER", org_id=str(org_id))
        svc = _make_svc()
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.get(
                "/api/v1/quotes",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 200
        body = resp.json()
        assert "items" in body
        assert body["total"] == 1

    @pytest.mark.asyncio
    async def test_submit_for_approval_200(self):
        token = _token("IDS_SALES")
        q = _make_quote_mock(status=QuoteStatus.PENDING_INTERNAL_APPROVAL)
        svc = _make_svc(q)
        svc.submit_for_approval.return_value = q
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                f"/api/v1/quotes/{q.id}/submit-approval",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == QuoteStatus.PENDING_INTERNAL_APPROVAL

    @pytest.mark.asyncio
    async def test_approve_by_manager_200(self):
        token = _token("IDS_MANAGER")
        q = _make_quote_mock(status=QuoteStatus.APPROVED)
        svc = _make_svc(q)
        svc.approve.return_value = q
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                f"/api/v1/quotes/{q.id}/approve",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == QuoteStatus.APPROVED

    @pytest.mark.asyncio
    async def test_send_quote_200(self):
        token = _token("IDS_SALES")
        q = _make_quote_mock(status=QuoteStatus.SENT)
        svc = _make_svc(q)
        svc.send_to_customer.return_value = q
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                f"/api/v1/quotes/{q.id}/send",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == QuoteStatus.SENT

    @pytest.mark.asyncio
    async def test_customer_accept_returns_order(self):
        org_id = uuid.uuid4()
        token = _token("CUSTOMER_APPROVER", org_id=str(org_id))
        q = _make_quote_mock(org_id=org_id, status=QuoteStatus.ACCEPTED)
        svc = _make_svc(q)
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                f"/api/v1/quotes/{q.id}/accept",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 200
        body = resp.json()
        assert "quote" in body
        assert "order" in body
        assert body["order"]["status"] == OrderStatus.PENDING
        # quote in response must NOT have internal fields
        assert "total_cost" not in body["quote"]
        assert "gross_margin" not in body["quote"]
        assert "internal_notes" not in body["quote"]

    @pytest.mark.asyncio
    async def test_customer_reject_quote_200(self):
        org_id = uuid.uuid4()
        token = _token("CUSTOMER_APPROVER", org_id=str(org_id))
        q = _make_quote_mock(org_id=org_id, status=QuoteStatus.REJECTED)
        svc = _make_svc(q)
        svc.reject.return_value = q
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                f"/api/v1/quotes/{q.id}/reject",
                headers={"Authorization": f"Bearer {token}"},
                json={"reason": "Price is too high"},
            )
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == QuoteStatus.REJECTED

    @pytest.mark.asyncio
    async def test_expire_quote_200(self):
        token = _token("IDS_SALES")
        q = _make_quote_mock(status=QuoteStatus.EXPIRED)
        svc = _make_svc(q)
        svc.expire.return_value = q
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                f"/api/v1/quotes/{q.id}/expire",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == QuoteStatus.EXPIRED

    @pytest.mark.asyncio
    async def test_cancel_quote_200(self):
        token = _token("IDS_SALES")
        q = _make_quote_mock(status=QuoteStatus.CANCELLED)
        svc = _make_svc(q)
        svc.cancel.return_value = q
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                f"/api/v1/quotes/{q.id}/cancel",
                headers={"Authorization": f"Bearer {token}"},
                json={"reason": "Superseded"},
            )
        assert resp.status_code == 200

    @pytest.mark.asyncio
    async def test_accept_response_structure(self):
        """AcceptQuoteResponse must have both quote and order keys."""
        org_id = uuid.uuid4()
        token = _token("CUSTOMER_ADMIN", org_id=str(org_id))
        q = _make_quote_mock(org_id=org_id, status=QuoteStatus.ACCEPTED)
        svc = _make_svc(q)
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                f"/api/v1/quotes/{q.id}/accept",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 200
        body = resp.json()
        assert "message" in body
        assert "quote" in body
        assert "order" in body
        required_order_fields = {"id", "reference_number", "status", "organization_id", "total"}
        for f in required_order_fields:
            assert f in body["order"], f"Missing order field: {f}"
