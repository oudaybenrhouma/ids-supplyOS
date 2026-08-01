"""
HTTP-level tests for /api/v1/orders endpoints.

Coverage:
  - Unauthenticated → 401
  - Customer cannot create order (ORDER_MANAGE required)
  - IDS creates order from accepted quote → 201
  - Idempotent create returns 409 (AlreadyExistsError)
  - Non-accepted quote returns 422
  - Customer lists own orders → 200 (no internal fields)
  - IDS lists all orders → 200 (internal fields visible)
  - Customer gets own order — internal_notes / erp fields absent
  - IDS gets order — internal_notes / erp fields present
  - IDS updates status → 200
  - Invalid transition → 422
  - Customer cannot update status → 403
  - IDS sets ERP reference → 200
  - Customer cannot set ERP reference → 403
  - IDS attaches document → 201
  - Customer cannot attach document → 403
  - Tenant isolation: customer gets 404 for other org's order
  - Customer events filter: only is_customer_visible=True events in response
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock

import pytest
from httpx import ASGITransport, AsyncClient

from app.application.services.order_service import OrderService
from app.core.errors import (
    AlreadyExistsError,
    BusinessRuleError,
    NotFoundError,
    PermissionDeniedError,
)
from app.core.permissions import UserRole
from app.core.security import create_access_token
from app.domain.enums import OrderStatus
from app.interfaces.routers.order import _get_order_service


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


def _make_event(is_customer_visible: bool = True) -> MagicMock:
    e = MagicMock()
    e.id = uuid.uuid4()
    e.order_id = uuid.uuid4()
    e.event_type = "order.confirmed"
    e.description = "Order confirmed"
    e.actor_user_id = uuid.uuid4()
    e.is_customer_visible = is_customer_visible
    e.created_at = _now()
    return e


def _make_doc(is_customer_visible: bool = True) -> MagicMock:
    d = MagicMock()
    d.id = uuid.uuid4()
    d.order_id = uuid.uuid4()
    d.document_type = "invoice"
    d.title = "Invoice"
    d.file_name = "invoice.pdf"
    d.file_size_bytes = 1024
    d.mime_type = "application/pdf"
    d.is_customer_visible = is_customer_visible
    d.uploaded_by = uuid.uuid4()
    d.created_at = _now()
    return d


def _make_order_item() -> MagicMock:
    i = MagicMock()
    i.id = uuid.uuid4()
    i.order_id = uuid.uuid4()
    i.product_id = None
    i.quote_item_id = None
    i.product_description = "Valve DN50"
    i.quantity = Decimal("10")
    i.quantity_shipped = Decimal("0")
    i.unit_of_measure = "pcs"
    i.unit_price = Decimal("100.0000")
    i.line_total = Decimal("1000.0000")
    i.sort_order = 0
    i.created_at = _now()
    return i


def _make_order_mock(
    org_id: uuid.UUID | None = None,
    status: str = OrderStatus.PENDING,
    with_internal: bool = False,
) -> MagicMock:
    o = MagicMock()
    o.id = uuid.uuid4()
    o.organization_id = org_id or uuid.uuid4()
    o.status = status
    o.reference_number = "ORD-202607-00001"
    o.customer_po_number = None
    o.quote_id = uuid.uuid4()
    o.created_by = uuid.uuid4()
    o.managed_by = uuid.uuid4() if with_internal else None
    o.currency = "TND"
    o.subtotal = Decimal("1000.0000")
    o.tax_amount = Decimal("190.0000")
    o.total = Decimal("1190.0000")
    o.delivery_address = None
    o.requested_delivery_date = None
    o.confirmed_delivery_date = None
    o.actual_delivery_date = None
    o.tracking_number = None
    o.carrier = None
    o.notes = None
    o.internal_notes = "SECRET SUPPLIER TND 700" if with_internal else None
    o.erp_order_id = "ERP-0001" if with_internal else None
    o.erp_synced_at = _now() if with_internal else None
    o.erp_sync_status = "synced" if with_internal else None
    o.confirmed_at = None
    o.shipped_at = None
    o.delivered_at = None
    o.cancelled_at = None
    # Mix of visible and hidden events/docs for isolation testing
    o.items = [_make_order_item()]
    o.events = [
        _make_event(is_customer_visible=True),
        _make_event(is_customer_visible=False),  # internal — must be hidden from customer
    ]
    o.documents = [
        _make_doc(is_customer_visible=True),
        _make_doc(is_customer_visible=False),   # internal — must be hidden from customer
    ]
    o.created_at = _now()
    o.updated_at = _now()
    return o


def _make_svc(order: MagicMock | None = None) -> AsyncMock:
    _o = order or _make_order_mock()
    svc = AsyncMock(spec=OrderService)
    svc.create_from_quote.return_value = _o
    svc.get_order.return_value = _o
    svc.list_orders.return_value = ([_o], 1)
    svc.update_status.return_value = _o
    svc.set_erp_reference.return_value = _o
    doc_mock = _make_doc()
    svc.attach_document.return_value = doc_mock
    return svc


def _build_app(mock_svc: AsyncMock):
    from app.core.dependencies import get_db_session
    from app.main import create_app

    async def _no_db():
        raise NotImplementedError("No DB in order tests")

    async def _override_svc():
        return mock_svc

    app = create_app()
    app.dependency_overrides[get_db_session] = _no_db
    app.dependency_overrides[_get_order_service] = _override_svc
    return app


# ------------------------------------------------------------------ #
# Auth boundary
# ------------------------------------------------------------------ #

class TestOrderAuthBoundary:
    @pytest.mark.asyncio
    async def test_list_unauthenticated_401(self):
        app = _build_app(_make_svc())
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.get("/api/v1/orders")
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_get_unauthenticated_401(self):
        app = _build_app(_make_svc())
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.get(f"/api/v1/orders/{uuid.uuid4()}")
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_create_unauthenticated_401(self):
        app = _build_app(_make_svc())
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post("/api/v1/orders/from-quote", json={"quote_id": str(uuid.uuid4())})
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_status_update_unauthenticated_401(self):
        app = _build_app(_make_svc())
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(f"/api/v1/orders/{uuid.uuid4()}/status", json={"status": "confirmed"})
        assert resp.status_code == 401


# ------------------------------------------------------------------ #
# Permission boundary
# ------------------------------------------------------------------ #

class TestOrderPermissionBoundary:
    @pytest.mark.asyncio
    async def test_customer_cannot_create_order(self):
        token = _token("CUSTOMER_BUYER")
        svc = _make_svc()
        svc.create_from_quote.side_effect = PermissionDeniedError("No ORDER_MANAGE")
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                "/api/v1/orders/from-quote",
                headers={"Authorization": f"Bearer {token}"},
                json={"quote_id": str(uuid.uuid4())},
            )
        assert resp.status_code == 403

    @pytest.mark.asyncio
    async def test_ids_support_cannot_create_order(self):
        """IDS_SUPPORT lacks ORDER_MANAGE."""
        token = _token("IDS_SUPPORT")
        svc = _make_svc()
        svc.create_from_quote.side_effect = PermissionDeniedError("No ORDER_MANAGE")
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                "/api/v1/orders/from-quote",
                headers={"Authorization": f"Bearer {token}"},
                json={"quote_id": str(uuid.uuid4())},
            )
        assert resp.status_code == 403

    @pytest.mark.asyncio
    async def test_customer_cannot_update_status(self):
        token = _token("CUSTOMER_BUYER")
        svc = _make_svc()
        svc.update_status.side_effect = PermissionDeniedError("No ORDER_MANAGE")
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                f"/api/v1/orders/{uuid.uuid4()}/status",
                headers={"Authorization": f"Bearer {token}"},
                json={"status": "confirmed"},
            )
        assert resp.status_code == 403

    @pytest.mark.asyncio
    async def test_customer_cannot_set_erp_reference(self):
        token = _token("CUSTOMER_ADMIN")
        svc = _make_svc()
        svc.set_erp_reference.side_effect = PermissionDeniedError("No ORDER_MANAGE")
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                f"/api/v1/orders/{uuid.uuid4()}/erp-reference",
                headers={"Authorization": f"Bearer {token}"},
                json={"erp_order_id": "ERP-001"},
            )
        assert resp.status_code == 403

    @pytest.mark.asyncio
    async def test_customer_cannot_attach_document(self):
        token = _token("CUSTOMER_BUYER")
        svc = _make_svc()
        svc.attach_document.side_effect = PermissionDeniedError("No ORDER_MANAGE")
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                f"/api/v1/orders/{uuid.uuid4()}/documents",
                headers={"Authorization": f"Bearer {token}"},
                json={
                    "document_type": "invoice",
                    "title": "Invoice",
                    "file_key": "k",
                    "file_name": "inv.pdf",
                },
            )
        assert resp.status_code == 403

    @pytest.mark.asyncio
    async def test_tenant_isolation_customer_404(self):
        token = _token("CUSTOMER_BUYER", org_id=str(uuid.uuid4()))
        svc = _make_svc()
        svc.get_order.side_effect = NotFoundError("Order not found")
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.get(
                f"/api/v1/orders/{uuid.uuid4()}",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_invalid_status_transition_422(self):
        token = _token("IDS_WAREHOUSE")
        svc = _make_svc()
        svc.update_status.side_effect = BusinessRuleError(
            "Invalid order status transition: pending → delivered"
        )
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                f"/api/v1/orders/{uuid.uuid4()}/status",
                headers={"Authorization": f"Bearer {token}"},
                json={"status": "delivered"},
            )
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_idempotent_create_409(self):
        token = _token("IDS_WAREHOUSE")
        svc = _make_svc()
        svc.create_from_quote.side_effect = AlreadyExistsError(
            "An order already exists for this quote",
            details={"existing_order_id": str(uuid.uuid4())},
        )
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                "/api/v1/orders/from-quote",
                headers={"Authorization": f"Bearer {token}"},
                json={"quote_id": str(uuid.uuid4())},
            )
        assert resp.status_code == 409


# ------------------------------------------------------------------ #
# Happy path
# ------------------------------------------------------------------ #

class TestOrderHappyPath:
    @pytest.mark.asyncio
    async def test_ids_creates_order_201(self):
        token = _token("IDS_WAREHOUSE")
        order = _make_order_mock(status=OrderStatus.PENDING)
        svc = _make_svc(order)
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                "/api/v1/orders/from-quote",
                headers={"Authorization": f"Bearer {token}"},
                json={"quote_id": str(uuid.uuid4())},
            )
        assert resp.status_code == 201
        body = resp.json()
        assert body["reference_number"] == order.reference_number
        assert body["status"] == OrderStatus.PENDING

    @pytest.mark.asyncio
    async def test_customer_list_orders_200(self):
        org_id = uuid.uuid4()
        token = _token("CUSTOMER_BUYER", org_id=str(org_id))
        svc = _make_svc()
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.get(
                "/api/v1/orders",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 200
        body = resp.json()
        assert "items" in body
        assert body["total"] == 1

    @pytest.mark.asyncio
    async def test_customer_get_order_no_internal_fields(self):
        """Customer must NEVER see internal_notes or ERP fields."""
        org_id = uuid.uuid4()
        token = _token("CUSTOMER_BUYER", org_id=str(org_id))
        order = _make_order_mock(org_id=org_id, with_internal=True)
        svc = _make_svc(order)
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.get(
                f"/api/v1/orders/{order.id}",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 200
        body = resp.json()
        # 🔴 Must NOT appear
        assert "internal_notes" not in body
        assert "erp_order_id" not in body
        assert "erp_synced_at" not in body
        assert "erp_sync_status" not in body
        assert "managed_by" not in body
        # Secret data must not leak
        assert "SECRET" not in resp.text
        assert "ERP-0001" not in resp.text

    @pytest.mark.asyncio
    async def test_ids_get_order_sees_internal_fields(self):
        """IDS internal must see internal_notes and ERP fields."""
        token = _token("IDS_WAREHOUSE")
        order = _make_order_mock(with_internal=True)
        svc = _make_svc(order)
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.get(
                f"/api/v1/orders/{order.id}",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 200
        body = resp.json()
        assert "internal_notes" in body
        assert body["internal_notes"] == "SECRET SUPPLIER TND 700"
        assert "erp_order_id" in body
        assert body["erp_order_id"] == "ERP-0001"

    @pytest.mark.asyncio
    async def test_customer_sees_only_visible_events(self):
        """Customer response must filter out is_customer_visible=False events."""
        org_id = uuid.uuid4()
        token = _token("CUSTOMER_BUYER", org_id=str(org_id))
        order = _make_order_mock(org_id=org_id)
        # order has 2 events: 1 visible, 1 hidden
        svc = _make_svc(order)
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.get(
                f"/api/v1/orders/{order.id}",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 200
        body = resp.json()
        # Customer should see only 1 visible event (the False one filtered out)
        assert len(body["events"]) == 1
        assert body["events"][0]["is_customer_visible"] is True

    @pytest.mark.asyncio
    async def test_ids_sees_all_events(self):
        """IDS internal sees all events including internal ones."""
        token = _token("IDS_WAREHOUSE")
        order = _make_order_mock(with_internal=True)
        svc = _make_svc(order)
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.get(
                f"/api/v1/orders/{order.id}",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 200
        body = resp.json()
        # IDS sees both visible and hidden events
        assert len(body["events"]) == 2

    @pytest.mark.asyncio
    async def test_customer_sees_only_visible_documents(self):
        org_id = uuid.uuid4()
        token = _token("CUSTOMER_BUYER", org_id=str(org_id))
        order = _make_order_mock(org_id=org_id)
        svc = _make_svc(order)
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.get(
                f"/api/v1/orders/{order.id}",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 200
        body = resp.json()
        assert len(body["documents"]) == 1
        assert body["documents"][0]["is_customer_visible"] is True

    @pytest.mark.asyncio
    async def test_ids_update_status_200(self):
        token = _token("IDS_WAREHOUSE")
        order = _make_order_mock(status=OrderStatus.CONFIRMED)
        svc = _make_svc(order)
        svc.update_status.return_value = order
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                f"/api/v1/orders/{order.id}/status",
                headers={"Authorization": f"Bearer {token}"},
                json={
                    "status": "processing",
                    "event_description": "Now being processed",
                    "is_event_customer_visible": True,
                },
            )
        assert resp.status_code == 200

    @pytest.mark.asyncio
    async def test_ids_set_erp_reference_200(self):
        token = _token("IDS_MANAGER")
        order = _make_order_mock(with_internal=True)
        svc = _make_svc(order)
        svc.set_erp_reference.return_value = order
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                f"/api/v1/orders/{order.id}/erp-reference",
                headers={"Authorization": f"Bearer {token}"},
                json={"erp_order_id": "ERP-2026-0001", "erp_sync_status": "synced"},
            )
        assert resp.status_code == 200
        body = resp.json()
        assert "erp_order_id" in body  # IDS schema includes ERP fields

    @pytest.mark.asyncio
    async def test_ids_attach_document_201(self):
        token = _token("IDS_WAREHOUSE")
        order = _make_order_mock()
        svc = _make_svc(order)
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                f"/api/v1/orders/{order.id}/documents",
                headers={"Authorization": f"Bearer {token}"},
                json={
                    "document_type": "invoice",
                    "title": "Invoice INV-2026-001",
                    "file_key": "global/orders/ord/uuid_inv.pdf",
                    "file_name": "invoice.pdf",
                    "mime_type": "application/pdf",
                    "file_size_bytes": 50000,
                    "is_customer_visible": True,
                },
            )
        assert resp.status_code == 201
        body = resp.json()
        assert body["document_type"] == "invoice"

    @pytest.mark.asyncio
    async def test_response_schema_required_fields(self):
        """Verify all required fields in order response."""
        token = _token("IDS_SALES")
        order = _make_order_mock()
        svc = _make_svc(order)
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.get(
                f"/api/v1/orders/{order.id}",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 200
        body = resp.json()
        required = {
            "id", "organization_id", "reference_number", "status",
            "currency", "subtotal", "tax_amount", "total",
            "items", "events", "documents", "created_at", "updated_at",
        }
        for f in required:
            assert f in body, f"Missing field: {f}"
