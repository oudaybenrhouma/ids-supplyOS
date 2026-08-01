"""
Unit tests — CatalogueService.
Tests business logic with mocked repositories (no DB required).
"""
from __future__ import annotations

import uuid
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.application.services.catalogue_service import CatalogueService
from app.core.errors import AlreadyExistsError, BusinessRuleError
from app.domain.enums import ProductStatus, ProductVisibility

pytestmark = [pytest.mark.unit]


def _make_product(**kw):
    p = MagicMock()
    p.id = uuid.uuid4()
    p.sku = kw.get("sku", "TEST-001")
    p.name = kw.get("name", "Test Product")
    p.status = kw.get("status", "draft")
    p.visibility = kw.get("visibility", "internal_only")
    p.brand = None
    p.brand_rel = None
    p.specs = []
    return p


def _make_service(product=None, sku_exists=False, slug_exists=False):
    pr = AsyncMock()
    cr = AsyncMock()
    br = AsyncMock()
    sr = AsyncMock()
    ar = AsyncMock()
    pr.exists_by_sku.return_value = sku_exists
    pr.exists_by_slug.return_value = slug_exists
    pr.create.return_value = product or _make_product()
    pr.get_by_id.return_value = product or _make_product()
    pr.save.side_effect = lambda x: x
    cr.exists_by_slug.return_value = False
    cr.create.return_value = MagicMock()
    cr.get_by_id.return_value = MagicMock()
    cr.save.side_effect = lambda x: x
    br.exists_by_slug.return_value = False
    br.create.return_value = MagicMock()
    br.get_by_id.return_value = MagicMock()
    br.save.side_effect = lambda x: x
    sr.list_for_product.return_value = []
    sr.delete_for_product.return_value = None
    sr.create.return_value = MagicMock()
    return CatalogueService(pr, cr, br, sr, ar), pr, cr, br, sr, ar


class TestCreateProduct:
    async def test_success(self):
        svc, pr, _, _, _, audit = _make_service()
        result = await svc.create_product(
            sku="PPE-001", name="Test Helmet",
            actor_id=uuid.uuid4(), actor_role="IDS_SALES",
        )
        pr.create.assert_called_once()
        assert audit.log.call_args.kwargs["action"] == "product_created"

    async def test_duplicate_sku_raises(self):
        svc, _, _, _, _, _ = _make_service(sku_exists=True)
        with pytest.raises(AlreadyExistsError):
            await svc.create_product(
                sku="EXISTS", name="Test",
                actor_id=uuid.uuid4(), actor_role="IDS_SALES",
            )

    async def test_sku_is_uppercased(self):
        svc, pr, _, _, _, _ = _make_service()
        await svc.create_product(
            sku="ppe-001-lower", name="Test",
            actor_id=uuid.uuid4(), actor_role="IDS_SALES",
        )
        stored_sku = pr.create.call_args.kwargs["sku"]
        assert stored_sku == "PPE-001-LOWER"

    async def test_cost_price_accepted(self):
        """Internal cost fields should be persisted without error."""
        svc, pr, _, _, _, _ = _make_service()
        await svc.create_product(
            sku="COST-001", name="Test",
            actor_id=uuid.uuid4(), actor_role="IDS_SALES",
            cost_price=Decimal("10.50"),
            supplier_id="supp-1",
        )
        kwargs = pr.create.call_args.kwargs
        assert kwargs["cost_price"] == Decimal("10.50")
        assert kwargs["supplier_id"] == "supp-1"

    async def test_audit_does_not_include_cost_price(self):
        """Cost fields must be stripped from audit log after_state."""
        svc, pr, _, _, _, audit = _make_service()
        await svc.create_product(
            sku="AUDIT-001", name="Test",
            actor_id=uuid.uuid4(), actor_role="IDS_SALES",
            cost_price=Decimal("5.00"),
        )
        after = audit.log.call_args.kwargs.get("after_state", {})
        assert "cost_price" not in after


class TestUpdateProduct:
    async def test_update_name(self):
        p = _make_product()
        svc, _, _, _, _, audit = _make_service(product=p)
        result = await svc.update_product(
            p.id, uuid.uuid4(), "IDS_SALES", {"name": "New Name"}
        )
        assert p.name == "New Name"
        assert audit.log.call_args.kwargs["action"] == "product_updated"

    async def test_update_audit_strips_cost_fields(self):
        p = _make_product()
        svc, _, _, _, _, audit = _make_service(product=p)
        await svc.update_product(
            p.id, uuid.uuid4(), "IDS_SALES",
            {"name": "X", "cost_price": Decimal("99.0"), "supplier_id": "s1"},
        )
        after = audit.log.call_args.kwargs.get("after_state", {})
        assert "cost_price" not in after
        assert "supplier_id" not in after


class TestArchiveProduct:
    async def test_archive_active(self):
        p = _make_product(status="active")
        svc, _, _, _, _, audit = _make_service(product=p)
        await svc.archive_product(p.id, uuid.uuid4(), "IDS_ADMIN")
        assert p.status == ProductStatus.ARCHIVED
        assert audit.log.call_args.kwargs["action"] == "product_archived"

    async def test_archive_already_archived_raises(self):
        p = _make_product(status="archived")
        svc, _, _, _, _, _ = _make_service(product=p)
        with pytest.raises(BusinessRuleError):
            await svc.archive_product(p.id, uuid.uuid4(), "IDS_ADMIN")


class TestSetProductSpecs:
    async def test_replaces_specs(self):
        p = _make_product()
        svc, _, _, _, sr, audit = _make_service(product=p)
        specs_input = [
            {"spec_name": "IP", "spec_value": "IP67", "sort_order": 0},
            {"spec_name": "Weight", "spec_value": "0.35", "spec_unit": "kg", "sort_order": 1},
        ]
        await svc.set_product_specs(p.id, uuid.uuid4(), "IDS_SALES", specs_input)
        sr.delete_for_product.assert_called_once_with(p.id)
        assert sr.create.call_count == 2
        assert audit.log.call_args.kwargs["action"] == "product_specs_updated"


class TestCreateCategory:
    async def test_success(self):
        svc, _, cr, _, _, audit = _make_service()
        cat = MagicMock()
        cat.id = uuid.uuid4()
        cr.create.return_value = cat
        await svc.create_category(name="EPI", actor_id=uuid.uuid4(), actor_role="IDS_ADMIN")
        cr.create.assert_called_once()
        assert audit.log.call_args.kwargs["action"] == "category_created"


class TestCreateBrand:
    async def test_success(self):
        svc, _, _, br, _, audit = _make_service()
        brand = MagicMock()
        brand.id = uuid.uuid4()
        br.create.return_value = brand
        await svc.create_brand(name="3M", actor_id=uuid.uuid4(), actor_role="IDS_ADMIN")
        br.create.assert_called_once()
        assert audit.log.call_args.kwargs["action"] == "brand_created"

    async def test_duplicate_slug_raises(self):
        svc, _, _, br, _, _ = _make_service()
        br.exists_by_slug.return_value = True
        with pytest.raises(AlreadyExistsError):
            await svc.create_brand(name="3M", actor_id=uuid.uuid4(), actor_role="IDS_ADMIN")
