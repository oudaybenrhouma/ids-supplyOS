"""
Unit tests — Catalogue endpoint authorization and visibility.

Tests:
  - Customer-visible filtering (only active + customer_visible/public)
  - Internal-only products blocked from customers
  - CATALOGUE_WRITE/MANAGE permission enforcement
  - Cost/margin fields excluded from customer schema
  - Pagination response shape
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock

import pytest
from httpx import ASGITransport, AsyncClient

pytestmark = [pytest.mark.unit]


def _token(role: str, org_id: uuid.UUID | None = None) -> str:
    from app.core.security import create_access_token
    return create_access_token(
        user_id=str(uuid.uuid4()),
        role=role,
        organization_id=str(org_id or uuid.uuid4()),
    )


def _auth(role: str) -> dict:
    return {"Authorization": f"Bearer {_token(role)}"}


def _make_app(mock_service):
    from app.core.dependencies import get_db_session
    from app.interfaces.routers.catalogue import _get_catalogue_service
    from app.main import create_app

    async def _no_db():
        raise NotImplementedError("no DB")

    app = create_app()
    app.dependency_overrides[get_db_session] = _no_db
    app.dependency_overrides[_get_catalogue_service] = lambda: mock_service
    return app


def _product_mock(
    *,
    product_id: uuid.UUID | None = None,
    status: str = "active",
    visibility: str = "customer_visible",
    cost_price: Decimal | None = Decimal("10.00"),
):
    p = MagicMock()
    p.id = product_id or uuid.uuid4()
    p.sku = "TST-001"
    p.name = "Test Product"
    p.slug = "test-product"
    p.short_description = "A test"
    p.description = None
    p.category_id = None
    p.brand_id = None
    p.brand = None
    p.brand_rel = None
    p.manufacturer_part_number = None
    p.tags = None
    p.status = status
    p.visibility = visibility
    p.list_price = None
    p.currency = "TND"
    p.is_quote_based = True
    p.unit_of_measure = "pcs"
    p.min_order_quantity = None
    p.weight_kg = None
    p.primary_image_url = None
    p.attributes = None
    p.is_ai_indexable = False
    p.specs = []
    p.cost_price = cost_price         # 🔴 INTERNAL
    p.supplier_id = "supp-1"          # 🔴 INTERNAL
    p.supplier_sku = "S-001"          # 🔴 INTERNAL
    p.lead_time_days = 5              # 🔴 INTERNAL
    p.created_by = uuid.uuid4()
    p.updated_by = uuid.uuid4()
    p.created_at = datetime.now(timezone.utc)
    p.updated_at = datetime.now(timezone.utc)
    return p


class TestProductListPermissions:
    async def test_catalogue_read_required(self):
        """Unauthenticated → 401."""
        mock_svc = MagicMock()
        app = _make_app(mock_svc)
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            r = await client.get("/api/v1/products")
        assert r.status_code == 401

    async def test_all_roles_can_list_products(self):
        """catalogue:read is granted to all active roles."""
        for role in (
            "IDS_SALES", "IDS_ENGINEER", "IDS_WAREHOUSE", "IDS_SUPPORT",
            "CUSTOMER_BUYER", "CUSTOMER_ADMIN", "CUSTOMER_HSE",
        ):
            mock_svc = MagicMock()
            mock_svc._products = AsyncMock()
            mock_svc._products.list_customer.return_value = ([], 0)
            mock_svc._products.list_internal.return_value = ([], 0)
            app = _make_app(mock_svc)
            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://testserver"
            ) as client:
                r = await client.get("/api/v1/products", headers=_auth(role))
            assert r.status_code == 200, f"Role {role} got {r.status_code}"

    async def test_customer_uses_customer_list(self):
        """Customer callers must use list_customer (visibility-filtered)."""
        mock_svc = MagicMock()
        mock_svc._products = AsyncMock()
        mock_svc._products.list_customer.return_value = ([], 0)
        app = _make_app(mock_svc)
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            await client.get("/api/v1/products", headers=_auth("CUSTOMER_BUYER"))
        mock_svc._products.list_customer.assert_called_once()
        mock_svc._products.list_internal.assert_not_called()

    async def test_ids_user_uses_internal_list(self):
        """IDS callers must use list_internal (no visibility filter)."""
        mock_svc = MagicMock()
        mock_svc._products = AsyncMock()
        mock_svc._products.list_internal.return_value = ([], 0)
        app = _make_app(mock_svc)
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            await client.get("/api/v1/products", headers=_auth("IDS_SALES"))
        mock_svc._products.list_internal.assert_called_once()
        mock_svc._products.list_customer.assert_not_called()


class TestProductDetailVisibility:
    async def test_customer_gets_customer_method(self):
        """Customer detail must use get_by_id_customer (visibility-safe)."""
        pid = uuid.uuid4()
        mock_svc = MagicMock()
        mock_svc._products = AsyncMock()
        mock_svc._products.get_by_id_customer.return_value = _product_mock(
            product_id=pid
        )
        app = _make_app(mock_svc)
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            r = await client.get(f"/api/v1/products/{pid}", headers=_auth("CUSTOMER_BUYER"))
        assert r.status_code == 200
        mock_svc._products.get_by_id_customer.assert_called_once()
        mock_svc._products.get_by_id.assert_not_called()

    async def test_ids_gets_full_product_method(self):
        """IDS detail must use unfiltered get_by_id."""
        pid = uuid.uuid4()
        mock_svc = MagicMock()
        mock_svc._products = AsyncMock()
        mock_svc._products.get_by_id.return_value = _product_mock(
            product_id=pid, visibility="internal_only"
        )
        app = _make_app(mock_svc)
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            r = await client.get(f"/api/v1/products/{pid}", headers=_auth("IDS_SALES"))
        assert r.status_code == 200
        mock_svc._products.get_by_id.assert_called_once()

    async def test_customer_schema_excludes_internal_fields(self):
        """ProductPublicSchema must not contain cost/margin/supplier fields."""
        from app.interfaces.schemas.catalogue import ProductPublicSchema
        fields = set(ProductPublicSchema.model_fields.keys())
        forbidden = {"cost_price", "supplier_id", "supplier_sku", "lead_time_days"}
        leaked = forbidden & fields
        assert not leaked, f"Internal fields leaked to customer schema: {leaked}"

    async def test_internal_schema_includes_cost_fields(self):
        """ProductInternalSchema must contain all internal fields."""
        from app.interfaces.schemas.catalogue import ProductInternalSchema
        required_internal = {"cost_price", "supplier_id", "supplier_sku", "lead_time_days"}
        fields = set(ProductInternalSchema.model_fields.keys())
        missing = required_internal - fields
        assert not missing, f"Internal schema missing fields: {missing}"


class TestProductWritePermissions:
    async def test_customer_cannot_create_product(self):
        """POST /products requires catalogue:write — no customer role has it."""
        for role in ("CUSTOMER_BUYER", "CUSTOMER_ADMIN", "CUSTOMER_HSE"):
            app = _make_app(MagicMock())
            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://testserver"
            ) as client:
                r = await client.post(
                    "/api/v1/products",
                    json={"sku": "T", "name": "T"},
                    headers=_auth(role),
                )
            assert r.status_code == 403, f"{role} should get 403"

    async def test_ids_warehouse_cannot_create_product(self):
        """IDS_WAREHOUSE lacks catalogue:write → 403."""
        app = _make_app(MagicMock())
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            r = await client.post(
                "/api/v1/products",
                json={"sku": "T", "name": "T"},
                headers=_auth("IDS_WAREHOUSE"),
            )
        assert r.status_code == 403

    async def test_ids_sales_can_create_product(self):
        """IDS_SALES has catalogue:write → delegates to service."""
        product = _product_mock()
        mock_svc = MagicMock()
        mock_svc.create_product = AsyncMock(return_value=product)
        app = _make_app(mock_svc)
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            r = await client.post(
                "/api/v1/products",
                json={"sku": "PPE-001", "name": "Test Helmet"},
                headers=_auth("IDS_SALES"),
            )
        assert r.status_code == 201

    async def test_customer_cannot_manage_categories(self):
        """POST /products/categories requires catalogue:manage → 403 for customers."""
        for role in ("CUSTOMER_ADMIN", "CUSTOMER_BUYER"):
            app = _make_app(MagicMock())
            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://testserver"
            ) as client:
                r = await client.post(
                    "/api/v1/products/categories",
                    json={"name": "EPI"},
                    headers=_auth(role),
                )
            assert r.status_code == 403

    async def test_ids_sales_cannot_manage_categories(self):
        """IDS_SALES lacks catalogue:manage → 403."""
        app = _make_app(MagicMock())
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            r = await client.post(
                "/api/v1/products/categories",
                json={"name": "EPI"},
                headers=_auth("IDS_SALES"),
            )
        assert r.status_code == 403

    async def test_ids_admin_can_manage_categories(self):
        """IDS_ADMIN has catalogue:manage → delegates to service."""
        cat = MagicMock()
        cat.id = uuid.uuid4()
        cat.name = "EPI"
        cat.slug = "epi"
        cat.description = None
        cat.parent_id = None
        cat.sort_order = 0
        cat.is_active = True
        cat.created_at = datetime.now(timezone.utc)
        mock_svc = MagicMock()
        mock_svc.create_category = AsyncMock(return_value=cat)
        app = _make_app(mock_svc)
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            r = await client.post(
                "/api/v1/products/categories",
                json={"name": "EPI"},
                headers=_auth("IDS_ADMIN"),
            )
        assert r.status_code == 201


class TestPaginationShape:
    async def test_list_returns_page_envelope(self):
        """GET /products returns the standard Page envelope."""
        product = _product_mock()
        mock_svc = MagicMock()
        mock_svc._products = AsyncMock()
        mock_svc._products.list_customer.return_value = ([product], 1)
        app = _make_app(mock_svc)
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            r = await client.get("/api/v1/products", headers=_auth("CUSTOMER_BUYER"))
        body = r.json()
        assert "items" in body
        assert "total" in body
        assert "page" in body
        assert "page_size" in body
        assert body["total"] == 1
        assert len(body["items"]) == 1

    async def test_page_size_param_forwarded(self):
        """page_size query param is forwarded to the repository."""
        mock_svc = MagicMock()
        mock_svc._products = AsyncMock()
        mock_svc._products.list_customer.return_value = ([], 0)
        app = _make_app(mock_svc)
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            await client.get(
                "/api/v1/products?page=2&page_size=10",
                headers=_auth("CUSTOMER_BUYER"),
            )
        call_kwargs = mock_svc._products.list_customer.call_args.kwargs
        assert call_kwargs["limit"] == 10
        assert call_kwargs["offset"] == 10  # (page-1) * page_size

    async def test_category_filter_forwarded(self):
        """category_id query param is forwarded correctly."""
        cat_id = uuid.uuid4()
        mock_svc = MagicMock()
        mock_svc._products = AsyncMock()
        mock_svc._products.list_internal.return_value = ([], 0)
        app = _make_app(mock_svc)
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            await client.get(
                f"/api/v1/products?category_id={cat_id}",
                headers=_auth("IDS_SALES"),
            )
        kwargs = mock_svc._products.list_internal.call_args.kwargs
        assert kwargs["category_id"] == cat_id


class TestInternalFieldsNotLeaked:
    async def test_product_public_has_no_cost_fields(self):
        """Structural: schema fields must not include internal ones."""
        from app.interfaces.schemas.catalogue import ProductPublicSchema
        for field in ("cost_price", "supplier_id", "supplier_sku", "lead_time_days"):
            assert field not in ProductPublicSchema.model_fields, \
                f"'{field}' leaked into ProductPublicSchema"

    async def test_product_internal_has_cost_fields(self):
        """ProductInternalSchema must expose internal fields for IDS staff."""
        from app.interfaces.schemas.catalogue import ProductInternalSchema
        for field in ("cost_price", "supplier_id", "supplier_sku", "lead_time_days"):
            assert field in ProductInternalSchema.model_fields, \
                f"'{field}' missing from ProductInternalSchema"
