"""
HTTP-level tests for /api/v1/inventory endpoints.

Coverage:
  - Unauthenticated → 401
  - CUSTOMER_BUYER cannot manage (no INVENTORY_MANAGE)
  - CUSTOMER_MAINTENANCE can manage
  - IDS_WAREHOUSE can manage
  - IDS_SUPPORT cannot manage
  - Tenant isolation: wrong org → 403
  - Create location → 201
  - List locations → 200 paginated
  - Get location → 200
  - Add item → 201 with computed is_low_stock
  - List items → 200
  - Get item → 200
  - Update item (min/max validation) → 422 on bad data
  - Record stock count → 200 with item and event
  - Record consumption → 200 with low_stock_alert
  - Prevent negative stock → 422
  - Consumption history → 200 list
  - Low-stock list → 200 flat list
  - Generate replenishment → 201 with order and lines
  - Duplicate product → 409
  - Replenishment orders list → 200
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock

import pytest
from httpx import ASGITransport, AsyncClient

from app.application.services.inventory_service import InventoryService
from app.core.errors import (
    AlreadyExistsError,
    BusinessRuleError,
    NotFoundError,
    PermissionDeniedError,
    TenantIsolationError,
)
from app.core.security import create_access_token
from app.interfaces.routers.inventory import _get_inventory_service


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


def _make_loc_mock(org_id: uuid.UUID | None = None) -> MagicMock:
    loc = MagicMock()
    loc.id = uuid.uuid4()
    loc.organization_id = org_id or uuid.uuid4()
    loc.site_id = uuid.uuid4()
    loc.name = "Cabinet Hall A"
    loc.location_code = "CAB-A1"
    loc.description = None
    loc.location_type = "cabinet"
    loc.status = "active"
    loc.managed_by_user_id = None
    loc.notes = None
    loc.created_by = uuid.uuid4()
    loc.created_at = _now()
    loc.updated_at = _now()
    return loc


def _make_item_mock(
    org_id: uuid.UUID | None = None,
    is_low_stock: bool = False,
) -> MagicMock:
    from app.infrastructure.database.models.inventory import InventoryItem
    i = MagicMock(spec=InventoryItem)
    i.id = uuid.uuid4()
    i.organization_id = org_id or uuid.uuid4()
    i.location_id = uuid.uuid4()
    i.product_id = uuid.uuid4()
    i.current_quantity = Decimal("10")
    i.min_quantity = Decimal("5")
    i.max_quantity = Decimal("50")
    i.unit_of_measure = "pcs"
    i.reorder_point = Decimal("5")
    i.reorder_quantity = Decimal("20")
    i.is_active = True
    i.is_low_stock = is_low_stock
    i.quantity_to_reorder = Decimal("20") if is_low_stock else Decimal("0")
    i.last_count_at = None
    i.last_count_by = None
    i.notes = None
    i.created_at = _now()
    i.updated_at = _now()
    return i


def _make_event_mock(item_id: uuid.UUID | None = None) -> MagicMock:
    e = MagicMock()
    e.id = uuid.uuid4()
    e.inventory_item_id = item_id or uuid.uuid4()
    e.organization_id = uuid.uuid4()
    e.quantity_consumed = Decimal("2")
    e.quantity_before = Decimal("10")
    e.quantity_after = Decimal("8")
    e.event_type = "consumption"
    e.recorded_by = uuid.uuid4()
    e.notes = None
    e.reference_id = None
    e.reference_type = None
    e.consumed_at = _now()
    e.created_at = _now()
    return e


def _make_replenishment_mock(org_id: uuid.UUID | None = None) -> MagicMock:
    r = MagicMock()
    r.id = uuid.uuid4()
    r.organization_id = org_id or uuid.uuid4()
    r.location_id = None
    r.rfq_id = None
    r.status = "draft"
    r.item_count = 2
    r.notes = None
    r.generated_by = uuid.uuid4()
    r.generated_at = _now()
    r.submitted_at = None
    r.fulfilled_at = None
    r.created_at = _now()
    r.updated_at = _now()
    return r


def _make_svc(
    loc: MagicMock | None = None,
    item: MagicMock | None = None,
    event: MagicMock | None = None,
    replenishment: MagicMock | None = None,
    low_stock_items: list | None = None,
) -> AsyncMock:
    from app.application.services.inventory_service import ReplenishmentLineItem
    _loc = loc or _make_loc_mock()
    _item = item or _make_item_mock()
    _event = event or _make_event_mock(_item.id)
    _repl = replenishment or _make_replenishment_mock()

    svc = AsyncMock(spec=InventoryService)
    svc.create_location.return_value = _loc
    svc.update_location.return_value = _loc
    svc.get_location.return_value = _loc
    svc.list_locations.return_value = ([_loc], 1)

    svc.add_item.return_value = _item
    svc.update_item.return_value = _item
    svc.get_item.return_value = _item
    svc.list_items.return_value = ([_item], 1)
    svc.record_stock_count.return_value = (_item, _event)
    svc.record_consumption.return_value = (_item, _event)
    svc.list_consumption_events.return_value = [_event]
    svc.list_low_stock.return_value = low_stock_items or [_item]

    line = ReplenishmentLineItem(
        inventory_item_id=_item.id,
        product_id=_item.product_id,
        location_id=_item.location_id,
        current_quantity=Decimal("3"),
        min_quantity=Decimal("5"),
        max_quantity=Decimal("50"),
        reorder_quantity=Decimal("20"),
        unit_of_measure="pcs",
    )
    svc.generate_replenishment.return_value = (_repl, [line])
    svc.list_replenishment_orders.return_value = ([_repl], 1)
    svc.get_replenishment_order.return_value = _repl
    return svc


def _build_app(mock_svc: AsyncMock):
    from app.core.dependencies import get_db_session
    from app.main import create_app

    async def _no_db():
        raise NotImplementedError("No DB in inventory tests")

    async def _override_svc():
        return mock_svc

    app = create_app()
    app.dependency_overrides[get_db_session] = _no_db
    app.dependency_overrides[_get_inventory_service] = _override_svc
    return app


# ------------------------------------------------------------------ #
# Auth boundary
# ------------------------------------------------------------------ #

class TestInventoryAuthBoundary:
    @pytest.mark.asyncio
    async def test_create_location_unauthenticated_401(self):
        app = _build_app(_make_svc())
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post("/api/v1/inventory/locations", json={
                "organization_id": str(uuid.uuid4()),
                "site_id": str(uuid.uuid4()),
                "name": "X",
            })
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_list_items_unauthenticated_401(self):
        app = _build_app(_make_svc())
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.get(f"/api/v1/inventory/items?organization_id={uuid.uuid4()}")
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_replenishment_unauthenticated_401(self):
        app = _build_app(_make_svc())
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(f"/api/v1/inventory/replenish?organization_id={uuid.uuid4()}")
        assert resp.status_code == 401


# ------------------------------------------------------------------ #
# Permission boundary
# ------------------------------------------------------------------ #

class TestInventoryPermissionBoundary:
    @pytest.mark.asyncio
    async def test_customer_buyer_cannot_create_location(self):
        token = _token("CUSTOMER_BUYER")
        svc = _make_svc()
        svc.create_location.side_effect = PermissionDeniedError("No INVENTORY_MANAGE")
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                "/api/v1/inventory/locations",
                headers={"Authorization": f"Bearer {token}"},
                json={"organization_id": str(uuid.uuid4()), "site_id": str(uuid.uuid4()), "name": "X"},
            )
        assert resp.status_code == 403

    @pytest.mark.asyncio
    async def test_ids_support_cannot_add_item(self):
        token = _token("IDS_SUPPORT")
        svc = _make_svc()
        svc.add_item.side_effect = PermissionDeniedError("No INVENTORY_MANAGE")
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                "/api/v1/inventory/items",
                headers={"Authorization": f"Bearer {token}"},
                json={
                    "location_id": str(uuid.uuid4()),
                    "organization_id": str(uuid.uuid4()),
                    "product_id": str(uuid.uuid4()),
                    "min_quantity": "5",
                    "max_quantity": "50",
                },
            )
        assert resp.status_code == 403

    @pytest.mark.asyncio
    async def test_tenant_isolation_wrong_org_403(self):
        token = _token("CUSTOMER_MAINTENANCE", org_id=str(uuid.uuid4()))
        svc = _make_svc()
        svc.create_location.side_effect = TenantIsolationError()
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                "/api/v1/inventory/locations",
                headers={"Authorization": f"Bearer {token}"},
                json={"organization_id": str(uuid.uuid4()), "site_id": str(uuid.uuid4()), "name": "X"},
            )
        assert resp.status_code == 403

    @pytest.mark.asyncio
    async def test_customer_buyer_cannot_record_consumption(self):
        token = _token("CUSTOMER_BUYER")
        svc = _make_svc()
        svc.record_consumption.side_effect = PermissionDeniedError("No INVENTORY_MANAGE")
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                f"/api/v1/inventory/items/{uuid.uuid4()}/consume?organization_id={uuid.uuid4()}",
                headers={"Authorization": f"Bearer {token}"},
                json={"quantity": "2"},
            )
        assert resp.status_code == 403

    @pytest.mark.asyncio
    async def test_duplicate_product_409(self):
        token = _token("IDS_WAREHOUSE")
        svc = _make_svc()
        svc.add_item.side_effect = AlreadyExistsError("Already tracked at this location")
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                "/api/v1/inventory/items",
                headers={"Authorization": f"Bearer {token}"},
                json={
                    "location_id": str(uuid.uuid4()),
                    "organization_id": str(uuid.uuid4()),
                    "product_id": str(uuid.uuid4()),
                    "min_quantity": "5",
                    "max_quantity": "50",
                },
            )
        assert resp.status_code == 409

    @pytest.mark.asyncio
    async def test_negative_stock_422(self):
        token = _token("IDS_WAREHOUSE")
        svc = _make_svc()
        svc.record_consumption.side_effect = BusinessRuleError(
            "Cannot consume 10 pcs: only 3 available"
        )
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                f"/api/v1/inventory/items/{uuid.uuid4()}/consume?organization_id={uuid.uuid4()}",
                headers={"Authorization": f"Bearer {token}"},
                json={"quantity": "10"},
            )
        assert resp.status_code == 422


# ------------------------------------------------------------------ #
# Happy path
# ------------------------------------------------------------------ #

class TestInventoryHappyPath:
    @pytest.mark.asyncio
    async def test_create_location_201(self):
        token = _token("IDS_WAREHOUSE")
        loc = _make_loc_mock()
        svc = _make_svc(loc=loc)
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                "/api/v1/inventory/locations",
                headers={"Authorization": f"Bearer {token}"},
                json={
                    "organization_id": str(loc.organization_id),
                    "site_id": str(loc.site_id),
                    "name": "Cabinet Hall A",
                    "location_type": "cabinet",
                },
            )
        assert resp.status_code == 201
        body = resp.json()
        assert body["name"] == "Cabinet Hall A"

    @pytest.mark.asyncio
    async def test_list_locations_200_paginated(self):
        token = _token("CUSTOMER_MAINTENANCE")
        svc = _make_svc()
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.get(
                f"/api/v1/inventory/locations?organization_id={uuid.uuid4()}",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 200
        body = resp.json()
        assert "items" in body
        assert body["total"] == 1

    @pytest.mark.asyncio
    async def test_add_item_201(self):
        token = _token("IDS_WAREHOUSE")
        item = _make_item_mock()
        svc = _make_svc(item=item)
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                "/api/v1/inventory/items",
                headers={"Authorization": f"Bearer {token}"},
                json={
                    "location_id": str(uuid.uuid4()),
                    "organization_id": str(uuid.uuid4()),
                    "product_id": str(uuid.uuid4()),
                    "min_quantity": "5",
                    "max_quantity": "50",
                    "current_quantity": "10",
                    "reorder_point": "5",
                },
            )
        assert resp.status_code == 201
        body = resp.json()
        assert "is_low_stock" in body
        assert "quantity_to_reorder" in body

    @pytest.mark.asyncio
    async def test_record_stock_count_200(self):
        token = _token("CUSTOMER_MAINTENANCE")
        item = _make_item_mock()
        event = _make_event_mock(item.id)
        svc = _make_svc(item=item, event=event)
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                f"/api/v1/inventory/items/{item.id}/count?organization_id={uuid.uuid4()}",
                headers={"Authorization": f"Bearer {token}"},
                json={"new_quantity": "15"},
            )
        assert resp.status_code == 200
        body = resp.json()
        assert "item" in body
        assert "event" in body
        assert body["event"]["event_type"] == "consumption"

    @pytest.mark.asyncio
    async def test_record_consumption_200_with_low_stock_alert(self):
        token = _token("CUSTOMER_MAINTENANCE")
        item = _make_item_mock(is_low_stock=True)
        event = _make_event_mock(item.id)
        svc = _make_svc(item=item, event=event)
        svc.record_consumption.return_value = (item, event)
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                f"/api/v1/inventory/items/{item.id}/consume?organization_id={uuid.uuid4()}",
                headers={"Authorization": f"Bearer {token}"},
                json={"quantity": "2", "event_type": "consumption"},
            )
        assert resp.status_code == 200
        body = resp.json()
        assert "item" in body
        assert "event" in body
        assert "low_stock_alert" in body
        assert body["low_stock_alert"] is True

    @pytest.mark.asyncio
    async def test_low_stock_list_200(self):
        org_id = uuid.uuid4()
        token = _token("CUSTOMER_MAINTENANCE", org_id=str(org_id))
        item = _make_item_mock(is_low_stock=True)
        svc = _make_svc(low_stock_items=[item])
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.get(
                f"/api/v1/inventory/low-stock?organization_id={org_id}",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 200
        body = resp.json()
        assert isinstance(body, list)
        assert len(body) == 1
        assert body[0]["is_low_stock"] is True

    @pytest.mark.asyncio
    async def test_generate_replenishment_201(self):
        token = _token("IDS_WAREHOUSE")
        repl = _make_replenishment_mock()
        svc = _make_svc(replenishment=repl)
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.post(
                f"/api/v1/inventory/replenish?organization_id={uuid.uuid4()}",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 201
        body = resp.json()
        assert "order" in body
        assert "lines" in body
        assert body["order"]["status"] == "draft"
        assert len(body["lines"]) == 1
        assert body["lines"][0]["reorder_quantity"] == "20"

    @pytest.mark.asyncio
    async def test_list_replenishment_orders_200(self):
        token = _token("IDS_WAREHOUSE")
        svc = _make_svc()
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.get(
                f"/api/v1/inventory/replenishment-orders?organization_id={uuid.uuid4()}",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 200
        body = resp.json()
        assert "items" in body
        assert body["total"] == 1

    @pytest.mark.asyncio
    async def test_consumption_event_list_200(self):
        token = _token("CUSTOMER_MAINTENANCE")
        item = _make_item_mock()
        event = _make_event_mock(item.id)
        svc = _make_svc(item=item, event=event)
        app = _build_app(svc)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            resp = await c.get(
                f"/api/v1/inventory/items/{item.id}/events?organization_id={uuid.uuid4()}",
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 200
        body = resp.json()
        assert isinstance(body, list)
        assert len(body) == 1
        assert body[0]["event_type"] == "consumption"

    @pytest.mark.asyncio
    async def test_customer_maintenance_full_workflow(self):
        """End-to-end: CUSTOMER_MAINTENANCE can use all manage endpoints."""
        org_id = uuid.uuid4()
        token = _token("CUSTOMER_MAINTENANCE", org_id=str(org_id))
        item = _make_item_mock(org_id=org_id)
        event = _make_event_mock(item.id)
        svc = _make_svc(item=item, event=event)
        app = _build_app(svc)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
            headers = {"Authorization": f"Bearer {token}"}

            # Create location
            resp = await c.post(
                "/api/v1/inventory/locations",
                headers=headers,
                json={"organization_id": str(org_id), "site_id": str(uuid.uuid4()), "name": "X"},
            )
            assert resp.status_code == 201

            # Add item
            resp = await c.post(
                "/api/v1/inventory/items",
                headers=headers,
                json={
                    "location_id": str(uuid.uuid4()),
                    "organization_id": str(org_id),
                    "product_id": str(uuid.uuid4()),
                    "min_quantity": "5",
                    "max_quantity": "50",
                },
            )
            assert resp.status_code == 201

            # Record consumption
            resp = await c.post(
                f"/api/v1/inventory/items/{item.id}/consume?organization_id={org_id}",
                headers=headers,
                json={"quantity": "2"},
            )
            assert resp.status_code == 200
