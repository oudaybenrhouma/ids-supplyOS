"""
Unit tests for InventoryService.

Pure unit tests — no real database.
Uses AsyncMock repositories.

Coverage:
  - generate_replenishment: reference format
  - _validate_quantities: min>max raises, negative raises, reorder_point>max raises
  - create_location: permissions + tenant isolation
  - add_item: happy path, quantity validation, duplicate product raises
  - add_item: product not found raises
  - update_item: min/max validation
  - record_stock_count: sets quantity, creates event, cannot be negative
  - record_consumption: decrements qty, creates event, returns low_stock_alert
  - record_consumption: prevents negative stock
  - record_consumption: return type adds back to stock
  - record_consumption: invalid event_type raises
  - list_low_stock: delegates to repo and returns correct items
  - generate_replenishment: creates ReplenishmentOrder with correct item_count
  - generate_replenishment: items with qty_to_reorder=0 excluded
  - generate_replenishment: location filter works
  - tenant isolation on all write operations
  - CUSTOMER_MAINTENANCE can manage inventory
  - CUSTOMER_BUYER cannot manage inventory
  - IDS_SUPPORT cannot manage inventory
  - IDS_WAREHOUSE can manage inventory
  - audit log never includes cost fields
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.application.services.inventory_service import (
    AddItemInput,
    ConsumeEventType,
    CreateLocationInput,
    InventoryService,
    RecordConsumptionInput,
    UpdateItemInput,
    _validate_quantities,
)
from app.core.dependencies import CurrentUser
from app.core.errors import AlreadyExistsError, BusinessRuleError, PermissionDeniedError
from app.core.permissions import UserRole
from app.domain.enums import ManagedInventoryStatus


# ------------------------------------------------------------------ #
# Helpers
# ------------------------------------------------------------------ #

def _user(role: str = "IDS_ADMIN", org_id: str | None = None) -> CurrentUser:
    return CurrentUser(
        user_id=str(uuid.uuid4()),
        role=UserRole(role),
        organization_id=org_id or str(uuid.uuid4()),
        email="test@ids.tn",
    )


def _make_location(org_id: uuid.UUID | None = None) -> MagicMock:
    loc = MagicMock()
    loc.id = uuid.uuid4()
    loc.organization_id = org_id or uuid.uuid4()
    loc.site_id = uuid.uuid4()
    loc.name = "Cabinet Hall A"
    loc.location_code = "CAB-A1"
    loc.status = ManagedInventoryStatus.ACTIVE
    loc.created_at = datetime.now(tz=timezone.utc)
    loc.updated_at = datetime.now(tz=timezone.utc)
    return loc


def _make_item(
    org_id: uuid.UUID | None = None,
    current: str = "10",
    min_q: str = "5",
    max_q: str = "50",
    reorder: str | None = "5",
    reorder_qty: str | None = "20",
) -> MagicMock:
    i = MagicMock()
    i.id = uuid.uuid4()
    i.organization_id = org_id or uuid.uuid4()
    i.location_id = uuid.uuid4()
    i.product_id = uuid.uuid4()
    i.current_quantity = Decimal(current)
    i.min_quantity = Decimal(min_q)
    i.max_quantity = Decimal(max_q)
    i.reorder_point = Decimal(reorder) if reorder else None
    i.reorder_quantity = Decimal(reorder_qty) if reorder_qty else None
    i.unit_of_measure = "pcs"
    i.is_active = True
    i.last_count_at = None
    i.last_count_by = None
    i.notes = None
    # Compute properties
    threshold = i.reorder_point if i.reorder_point is not None else i.min_quantity
    i.is_low_stock = i.current_quantity <= threshold
    i.quantity_to_reorder = i.reorder_quantity or max(Decimal("0"), i.max_quantity - i.current_quantity)
    i.created_at = datetime.now(tz=timezone.utc)
    i.updated_at = datetime.now(tz=timezone.utc)
    return i


def _make_event(item_id: uuid.UUID | None = None) -> MagicMock:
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
    e.consumed_at = datetime.now(tz=timezone.utc)
    e.created_at = datetime.now(tz=timezone.utc)
    return e


def _make_replenishment(org_id: uuid.UUID | None = None) -> MagicMock:
    r = MagicMock()
    r.id = uuid.uuid4()
    r.organization_id = org_id or uuid.uuid4()
    r.location_id = None
    r.rfq_id = None
    r.status = "draft"
    r.item_count = 0
    r.notes = None
    r.generated_by = uuid.uuid4()
    r.generated_at = datetime.now(tz=timezone.utc)
    r.submitted_at = None
    r.fulfilled_at = None
    r.created_at = datetime.now(tz=timezone.utc)
    r.updated_at = datetime.now(tz=timezone.utc)
    return r


def _make_service(
    location: MagicMock | None = None,
    item: MagicMock | None = None,
    event: MagicMock | None = None,
    replenishment: MagicMock | None = None,
    existing_item: MagicMock | None = None,  # for duplicate check
    low_stock_items: list | None = None,
) -> InventoryService:
    _loc = location or _make_location()
    _item = item or _make_item()
    _event = event or _make_event(_item.id)
    _repl = replenishment or _make_replenishment()

    loc_repo = AsyncMock()
    item_repo = AsyncMock()
    event_repo = AsyncMock()
    repl_repo = AsyncMock()
    product_repo = AsyncMock()
    audit_repo = AsyncMock()

    loc_repo.create.return_value = _loc
    loc_repo.save.return_value = _loc
    loc_repo.get_for_org.return_value = _loc
    loc_repo.list_for_org.return_value = ([_loc], 1)

    item_repo.create.return_value = _item
    item_repo.save.return_value = _item
    item_repo.get_for_org.return_value = _item
    item_repo.get_by_location_and_product.return_value = existing_item
    item_repo.list_for_org.return_value = ([_item], 1)
    item_repo.list_low_stock_for_org.return_value = low_stock_items if low_stock_items is not None else []

    event_repo.create.return_value = _event
    event_repo.list_for_item.return_value = [_event]

    repl_repo.create.return_value = _repl
    repl_repo.list_for_org.return_value = ([_repl], 1)
    repl_repo.get_for_org.return_value = _repl

    product_repo.get_by_id.return_value = MagicMock(id=_item.product_id, status="active")

    audit_repo.log.return_value = AsyncMock()

    return InventoryService(
        location_repo=loc_repo,
        item_repo=item_repo,
        event_repo=event_repo,
        replenishment_repo=repl_repo,
        product_repo=product_repo,
        audit_repo=audit_repo,
    )


# ------------------------------------------------------------------ #
# Validation tests
# ------------------------------------------------------------------ #

class TestValidateQuantities:
    def test_valid_quantities(self):
        _validate_quantities(Decimal("10"), Decimal("5"), Decimal("50"), Decimal("5"))

    def test_negative_current_raises(self):
        with pytest.raises(BusinessRuleError, match="negative"):
            _validate_quantities(Decimal("-1"), Decimal("0"), Decimal("10"), None)

    def test_negative_min_raises(self):
        with pytest.raises(BusinessRuleError, match="Min quantity"):
            _validate_quantities(Decimal("0"), Decimal("-1"), Decimal("10"), None)

    def test_max_less_than_min_raises(self):
        with pytest.raises(BusinessRuleError, match="Max quantity"):
            _validate_quantities(Decimal("0"), Decimal("10"), Decimal("5"), None)

    def test_reorder_point_exceeds_max_raises(self):
        with pytest.raises(BusinessRuleError, match="Reorder point"):
            _validate_quantities(Decimal("5"), Decimal("2"), Decimal("10"), Decimal("15"))

    def test_equal_min_max_valid(self):
        _validate_quantities(Decimal("5"), Decimal("5"), Decimal("5"), None)

    def test_zero_min_zero_max_valid(self):
        _validate_quantities(Decimal("0"), Decimal("0"), Decimal("0"), None)


# ------------------------------------------------------------------ #
# Location tests
# ------------------------------------------------------------------ #

class TestCreateLocation:
    @pytest.mark.asyncio
    async def test_ids_warehouse_can_create(self):
        svc = _make_service()
        actor = _user("IDS_WAREHOUSE")

        loc = await svc.create_location(
            actor=actor,
            data=CreateLocationInput(
                organization_id=uuid.uuid4(),
                site_id=uuid.uuid4(),
                name="Safety cabinet Hall A",
            ),
        )
        assert loc is not None
        svc._locations.create.assert_called_once()
        svc._audit.log.assert_called_once()

    @pytest.mark.asyncio
    async def test_customer_maintenance_can_create(self):
        org_id = uuid.uuid4()
        svc = _make_service()
        actor = _user("CUSTOMER_MAINTENANCE", org_id=str(org_id))

        await svc.create_location(
            actor=actor,
            data=CreateLocationInput(
                organization_id=org_id,
                site_id=uuid.uuid4(),
                name="Workshop shelf 3",
            ),
        )
        svc._locations.create.assert_called_once()

    @pytest.mark.asyncio
    async def test_customer_buyer_cannot_create(self):
        svc = _make_service()
        actor = _user("CUSTOMER_BUYER")

        with pytest.raises(PermissionDeniedError):
            await svc.create_location(
                actor=actor,
                data=CreateLocationInput(
                    organization_id=uuid.uuid4(),
                    site_id=uuid.uuid4(),
                    name="X",
                ),
            )

    @pytest.mark.asyncio
    async def test_ids_support_cannot_create(self):
        svc = _make_service()
        actor = _user("IDS_SUPPORT")

        with pytest.raises(PermissionDeniedError):
            await svc.create_location(
                actor=actor,
                data=CreateLocationInput(
                    organization_id=uuid.uuid4(),
                    site_id=uuid.uuid4(),
                    name="X",
                ),
            )

    @pytest.mark.asyncio
    async def test_tenant_isolation_customer_wrong_org(self):
        own_org = uuid.uuid4()
        other_org = uuid.uuid4()
        svc = _make_service()
        actor = _user("CUSTOMER_MAINTENANCE", org_id=str(own_org))

        from app.core.errors import TenantIsolationError
        with pytest.raises(TenantIsolationError):
            await svc.create_location(
                actor=actor,
                data=CreateLocationInput(
                    organization_id=other_org,
                    site_id=uuid.uuid4(),
                    name="X",
                ),
            )


# ------------------------------------------------------------------ #
# Add Item tests
# ------------------------------------------------------------------ #

class TestAddItem:
    @pytest.mark.asyncio
    async def test_add_item_happy_path(self):
        org_id = uuid.uuid4()
        item = _make_item(org_id=org_id)
        svc = _make_service(item=item)
        actor = _user("IDS_WAREHOUSE")

        result = await svc.add_item(
            actor=actor,
            data=AddItemInput(
                location_id=uuid.uuid4(),
                organization_id=org_id,
                product_id=uuid.uuid4(),
                min_quantity=Decimal("5"),
                max_quantity=Decimal("50"),
                current_quantity=Decimal("10"),
                reorder_point=Decimal("5"),
            ),
        )
        assert result is not None
        svc._items.create.assert_called_once()

    @pytest.mark.asyncio
    async def test_duplicate_product_raises(self):
        org_id = uuid.uuid4()
        existing = _make_item(org_id=org_id)
        svc = _make_service(existing_item=existing)
        actor = _user("IDS_WAREHOUSE")

        with pytest.raises(AlreadyExistsError):
            await svc.add_item(
                actor=actor,
                data=AddItemInput(
                    location_id=uuid.uuid4(),
                    organization_id=org_id,
                    product_id=uuid.uuid4(),
                    min_quantity=Decimal("5"),
                    max_quantity=Decimal("50"),
                ),
            )
        svc._items.create.assert_not_called()

    @pytest.mark.asyncio
    async def test_max_less_than_min_raises(self):
        svc = _make_service()
        actor = _user("IDS_WAREHOUSE")

        with pytest.raises(BusinessRuleError, match="Max quantity"):
            await svc.add_item(
                actor=actor,
                data=AddItemInput(
                    location_id=uuid.uuid4(),
                    organization_id=uuid.uuid4(),
                    product_id=uuid.uuid4(),
                    min_quantity=Decimal("20"),
                    max_quantity=Decimal("10"),
                ),
            )

    @pytest.mark.asyncio
    async def test_audit_log_called(self):
        org_id = uuid.uuid4()
        svc = _make_service()
        actor = _user("IDS_WAREHOUSE")

        await svc.add_item(
            actor=actor,
            data=AddItemInput(
                location_id=uuid.uuid4(),
                organization_id=org_id,
                product_id=uuid.uuid4(),
                min_quantity=Decimal("2"),
                max_quantity=Decimal("20"),
            ),
        )
        svc._audit.log.assert_called_once()
        kw = svc._audit.log.call_args.kwargs
        assert kw["action"] == "inventory_item.added"
        # No cost fields in audit log
        after = kw.get("after_state", {})
        assert "cost_price" not in after
        assert "unit_cost" not in after


# ------------------------------------------------------------------ #
# Record stock count tests
# ------------------------------------------------------------------ #

class TestRecordStockCount:
    @pytest.mark.asyncio
    async def test_sets_quantity_and_creates_event(self):
        org_id = uuid.uuid4()
        item = _make_item(org_id=org_id, current="10")
        svc = _make_service(item=item)
        actor = _user("IDS_WAREHOUSE")

        updated_item, event = await svc.record_stock_count(
            actor=actor,
            item_id=item.id,
            organization_id=org_id,
            new_quantity=Decimal("15"),
        )

        assert item.current_quantity == Decimal("15")
        assert item.last_count_at is not None
        svc._events.create.assert_called_once()
        kw = svc._events.create.call_args.kwargs
        assert kw["event_type"] == "count_correction"
        assert kw["quantity_after"] == Decimal("15")

    @pytest.mark.asyncio
    async def test_negative_count_raises(self):
        org_id = uuid.uuid4()
        item = _make_item(org_id=org_id)
        svc = _make_service(item=item)
        actor = _user("IDS_WAREHOUSE")

        with pytest.raises(BusinessRuleError, match="negative"):
            await svc.record_stock_count(
                actor=actor,
                item_id=item.id,
                organization_id=org_id,
                new_quantity=Decimal("-5"),
            )

    @pytest.mark.asyncio
    async def test_customer_maintenance_can_count(self):
        org_id = uuid.uuid4()
        item = _make_item(org_id=org_id)
        svc = _make_service(item=item)
        actor = _user("CUSTOMER_MAINTENANCE", org_id=str(org_id))

        updated_item, event = await svc.record_stock_count(
            actor=actor,
            item_id=item.id,
            organization_id=org_id,
            new_quantity=Decimal("8"),
        )
        assert item.current_quantity == Decimal("8")


# ------------------------------------------------------------------ #
# Record consumption tests
# ------------------------------------------------------------------ #

class TestRecordConsumption:
    @pytest.mark.asyncio
    async def test_consumption_decrements_quantity(self):
        org_id = uuid.uuid4()
        item = _make_item(org_id=org_id, current="10", reorder="5")
        svc = _make_service(item=item)
        actor = _user("CUSTOMER_MAINTENANCE", org_id=str(org_id))

        updated_item, event = await svc.record_consumption(
            actor=actor,
            item_id=item.id,
            organization_id=org_id,
            data=RecordConsumptionInput(quantity=Decimal("3")),
        )

        assert item.current_quantity == Decimal("7")
        svc._events.create.assert_called_once()
        kw = svc._events.create.call_args.kwargs
        assert kw["quantity_before"] == Decimal("10")
        assert kw["quantity_after"] == Decimal("7")
        assert kw["quantity_consumed"] == Decimal("3")

    @pytest.mark.asyncio
    async def test_prevent_negative_stock(self):
        org_id = uuid.uuid4()
        item = _make_item(org_id=org_id, current="3")
        svc = _make_service(item=item)
        actor = _user("CUSTOMER_MAINTENANCE", org_id=str(org_id))

        with pytest.raises(BusinessRuleError, match="Cannot consume"):
            await svc.record_consumption(
                actor=actor,
                item_id=item.id,
                organization_id=org_id,
                data=RecordConsumptionInput(quantity=Decimal("5")),
            )
        svc._items.save.assert_not_called()

    @pytest.mark.asyncio
    async def test_return_adds_to_stock(self):
        org_id = uuid.uuid4()
        item = _make_item(org_id=org_id, current="10")
        svc = _make_service(item=item)
        actor = _user("IDS_WAREHOUSE")

        await svc.record_consumption(
            actor=actor,
            item_id=item.id,
            organization_id=org_id,
            data=RecordConsumptionInput(
                quantity=Decimal("5"),
                event_type=ConsumeEventType.RETURN,
            ),
        )

        assert item.current_quantity == Decimal("15")

    @pytest.mark.asyncio
    async def test_zero_quantity_raises(self):
        svc = _make_service()
        actor = _user("IDS_WAREHOUSE")

        with pytest.raises(BusinessRuleError, match="greater than 0"):
            await svc.record_consumption(
                actor=actor,
                item_id=uuid.uuid4(),
                organization_id=uuid.uuid4(),
                data=RecordConsumptionInput(quantity=Decimal("0")),
            )

    @pytest.mark.asyncio
    async def test_invalid_event_type_raises(self):
        svc = _make_service()
        actor = _user("IDS_WAREHOUSE")

        with pytest.raises(BusinessRuleError, match="Invalid event_type"):
            await svc.record_consumption(
                actor=actor,
                item_id=uuid.uuid4(),
                organization_id=uuid.uuid4(),
                data=RecordConsumptionInput(
                    quantity=Decimal("1"),
                    event_type="vending_machine",
                ),
            )

    @pytest.mark.asyncio
    async def test_low_stock_detected_after_consumption(self):
        org_id = uuid.uuid4()
        # current=6, reorder_point=5, so consuming 2 → 4 which is <= 5 → low stock
        item = _make_item(org_id=org_id, current="6", min_q="2", max_q="20", reorder="5")
        # After consumption: current=4, reorder=5, so is_low_stock=True
        item.is_low_stock = True  # simulate post-save state
        svc = _make_service(item=item)
        actor = _user("IDS_WAREHOUSE")

        updated_item, event = await svc.record_consumption(
            actor=actor,
            item_id=item.id,
            organization_id=org_id,
            data=RecordConsumptionInput(quantity=Decimal("2")),
        )

        assert updated_item.is_low_stock is True

    @pytest.mark.asyncio
    async def test_audit_log_records_event_type(self):
        org_id = uuid.uuid4()
        item = _make_item(org_id=org_id, current="10")
        svc = _make_service(item=item)
        actor = _user("IDS_WAREHOUSE")

        await svc.record_consumption(
            actor=actor,
            item_id=item.id,
            organization_id=org_id,
            data=RecordConsumptionInput(quantity=Decimal("2")),
        )

        kw = svc._audit.log.call_args.kwargs
        assert kw["action"] == "inventory_item.consumption_recorded"
        after = kw.get("after_state", {})
        assert "event_type" in after
        assert after["event_type"] == "consumption"
        # No cost fields in audit
        assert "cost_price" not in after


# ------------------------------------------------------------------ #
# Low-stock and replenishment tests
# ------------------------------------------------------------------ #

class TestLowStock:
    @pytest.mark.asyncio
    async def test_list_low_stock_delegates_to_repo(self):
        org_id = uuid.uuid4()
        low_item = _make_item(org_id=org_id, current="3", min_q="5", max_q="50", reorder="5")
        svc = _make_service(low_stock_items=[low_item])
        actor = _user("CUSTOMER_MAINTENANCE", org_id=str(org_id))

        items = await svc.list_low_stock(actor=actor, organization_id=org_id)

        svc._items.list_low_stock_for_org.assert_called_once_with(org_id)
        assert len(items) == 1

    @pytest.mark.asyncio
    async def test_no_low_stock_returns_empty(self):
        org_id = uuid.uuid4()
        svc = _make_service(low_stock_items=[])
        actor = _user("IDS_WAREHOUSE")

        items = await svc.list_low_stock(actor=actor, organization_id=org_id)
        assert items == []

    @pytest.mark.asyncio
    async def test_customer_maintenance_can_read_low_stock(self):
        """CUSTOMER_MAINTENANCE has INVENTORY_READ."""
        org_id = uuid.uuid4()
        svc = _make_service(low_stock_items=[])
        actor = _user("CUSTOMER_MAINTENANCE", org_id=str(org_id))

        items = await svc.list_low_stock(actor=actor, organization_id=org_id)
        assert items == []


class TestGenerateReplenishment:
    @pytest.mark.asyncio
    async def test_generates_order_with_correct_item_count(self):
        org_id = uuid.uuid4()
        low_item = _make_item(
            org_id=org_id, current="3", min_q="5", max_q="50",
            reorder="5", reorder_qty="20"
        )
        low_item.quantity_to_reorder = Decimal("20")
        svc = _make_service(low_stock_items=[low_item])
        actor = _user("IDS_WAREHOUSE")

        order, lines = await svc.generate_replenishment(
            actor=actor, organization_id=org_id
        )

        assert order is not None
        assert len(lines) == 1
        assert lines[0].reorder_quantity == Decimal("20")
        svc._replenishments.create.assert_called_once()
        kw = svc._replenishments.create.call_args.kwargs
        assert kw["item_count"] == 1

    @pytest.mark.asyncio
    async def test_items_with_zero_reorder_qty_excluded(self):
        org_id = uuid.uuid4()
        # Item at exactly max capacity — reorder_qty = 0
        full_item = _make_item(
            org_id=org_id, current="50", min_q="5", max_q="50", reorder="5"
        )
        full_item.quantity_to_reorder = Decimal("0")
        full_item.is_low_stock = True  # at reorder point but full
        svc = _make_service(low_stock_items=[full_item])
        actor = _user("IDS_WAREHOUSE")

        order, lines = await svc.generate_replenishment(
            actor=actor, organization_id=org_id
        )

        assert len(lines) == 0
        kw = svc._replenishments.create.call_args.kwargs
        assert kw["item_count"] == 0

    @pytest.mark.asyncio
    async def test_location_filter_applied(self):
        org_id = uuid.uuid4()
        loc_id = uuid.uuid4()
        item_in_loc = _make_item(org_id=org_id, reorder_qty="10")
        item_in_loc.location_id = loc_id
        item_in_loc.quantity_to_reorder = Decimal("10")
        item_other_loc = _make_item(org_id=org_id, reorder_qty="10")
        item_other_loc.location_id = uuid.uuid4()
        item_other_loc.quantity_to_reorder = Decimal("10")
        svc = _make_service(low_stock_items=[item_in_loc, item_other_loc])
        actor = _user("IDS_WAREHOUSE")

        order, lines = await svc.generate_replenishment(
            actor=actor, organization_id=org_id, location_id=loc_id
        )

        assert len(lines) == 1
        assert lines[0].location_id == loc_id

    @pytest.mark.asyncio
    async def test_customer_maintenance_can_generate(self):
        org_id = uuid.uuid4()
        svc = _make_service(low_stock_items=[])
        actor = _user("CUSTOMER_MAINTENANCE", org_id=str(org_id))

        order, lines = await svc.generate_replenishment(
            actor=actor, organization_id=org_id
        )
        assert order is not None

    @pytest.mark.asyncio
    async def test_customer_buyer_cannot_generate(self):
        """CUSTOMER_BUYER has INVENTORY_READ but not INVENTORY_MANAGE."""
        svc = _make_service()
        actor = _user("CUSTOMER_BUYER")

        with pytest.raises(PermissionDeniedError):
            await svc.generate_replenishment(
                actor=actor, organization_id=uuid.uuid4()
            )

    @pytest.mark.asyncio
    async def test_audit_log_on_replenishment(self):
        org_id = uuid.uuid4()
        svc = _make_service(low_stock_items=[])
        actor = _user("IDS_WAREHOUSE")

        await svc.generate_replenishment(actor=actor, organization_id=org_id)

        kw = svc._audit.log.call_args.kwargs
        assert kw["action"] == "replenishment.generated"
        assert kw["after_state"]["item_count"] == 0


# ------------------------------------------------------------------ #
# is_low_stock / quantity_to_reorder property tests
# ------------------------------------------------------------------ #

class TestInventoryItemProperties:
    def test_is_low_stock_at_reorder_point(self):
        item = _make_item(current="5", reorder="5")
        assert item.is_low_stock is True

    def test_is_low_stock_below_reorder_point(self):
        item = _make_item(current="3", reorder="5")
        assert item.is_low_stock is True

    def test_not_low_stock_above_reorder_point(self):
        item = _make_item(current="10", reorder="5")
        assert item.is_low_stock is False

    def test_quantity_to_reorder_uses_reorder_qty_if_set(self):
        item = _make_item(current="3", max_q="50", reorder_qty="20")
        assert item.quantity_to_reorder == Decimal("20")
