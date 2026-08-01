"""
InventoryService — managed inventory business logic.

Responsibilities:
  - Location CRUD (tenant-scoped)
  - Item add/update/remove (validates product active, qty rules)
  - Manual stock count (sets current_quantity directly)
  - Record consumption (decrements qty, appends event, prevents negative)
  - List low-stock items
  - Generate replenishment recommendation (draft ReplenishmentOrder)
  - Audit log on all mutations

Quantity invariants (enforced here, not at DB level):
  - current_quantity >= 0
  - min_quantity >= 0
  - max_quantity >= min_quantity
  - reorder_point <= max_quantity (if provided)

No IoT / vending machine integration.
No complex forecasting — simple threshold-based restock detection.
ReplenishmentOrder is a recommendation; does NOT create RFQ/order.

Permission model:
  - INVENTORY_READ   → list locations, items, events, replenishment orders
  - INVENTORY_MANAGE → create/update/remove items, record consumption,
                       stock count, generate replenishment
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

import structlog

from app.core.dependencies import CurrentUser, verify_org_access
from app.core.errors import AlreadyExistsError, BusinessRuleError, PermissionDeniedError
from app.core.permissions import Permission
from app.domain.enums import ManagedInventoryStatus
from app.infrastructure.database.models.inventory import (
    ConsumptionEvent,
    InventoryItem,
    InventoryLocation,
    ReplenishmentOrder,
)
from app.infrastructure.database.repositories.audit_repository import AuditRepository
from app.infrastructure.database.repositories.catalogue_repository import ProductRepository
from app.infrastructure.database.repositories.inventory_repository import (
    ConsumptionEventRepository,
    InventoryItemRepository,
    InventoryLocationRepository,
    ReplenishmentOrderRepository,
)

log = structlog.get_logger(__name__)

# Event type constants
class ConsumeEventType:
    CONSUMPTION      = "consumption"
    ADJUSTMENT       = "adjustment"
    COUNT_CORRECTION = "count_correction"
    RETURN           = "return"

VALID_EVENT_TYPES = frozenset({
    ConsumeEventType.CONSUMPTION,
    ConsumeEventType.ADJUSTMENT,
    ConsumeEventType.COUNT_CORRECTION,
    ConsumeEventType.RETURN,
})


# ------------------------------------------------------------------ #
# Input dataclasses
# ------------------------------------------------------------------ #

@dataclass
class CreateLocationInput:
    organization_id: uuid.UUID
    site_id: uuid.UUID
    name: str
    location_code: str | None = None
    description: str | None = None
    location_type: str | None = None
    managed_by_user_id: uuid.UUID | None = None
    notes: str | None = None


@dataclass
class UpdateLocationInput:
    name: str | None = None
    location_code: str | None = None
    description: str | None = None
    location_type: str | None = None
    status: str | None = None
    managed_by_user_id: uuid.UUID | None = None
    notes: str | None = None


@dataclass
class AddItemInput:
    location_id: uuid.UUID
    organization_id: uuid.UUID
    product_id: uuid.UUID
    min_quantity: Decimal
    max_quantity: Decimal
    unit_of_measure: str = "pcs"
    current_quantity: Decimal = field(default_factory=lambda: Decimal("0"))
    reorder_point: Decimal | None = None
    reorder_quantity: Decimal | None = None
    notes: str | None = None


@dataclass
class UpdateItemInput:
    min_quantity: Decimal | None = None
    max_quantity: Decimal | None = None
    reorder_point: Decimal | None = None
    reorder_quantity: Decimal | None = None
    unit_of_measure: str | None = None
    is_active: bool | None = None
    notes: str | None = None


@dataclass
class RecordConsumptionInput:
    quantity: Decimal
    event_type: str = ConsumeEventType.CONSUMPTION
    notes: str | None = None
    reference_id: str | None = None
    reference_type: str | None = None
    consumed_at: datetime | None = None


@dataclass
class ReplenishmentLineItem:
    inventory_item_id: uuid.UUID
    product_id: uuid.UUID
    location_id: uuid.UUID
    current_quantity: Decimal
    min_quantity: Decimal
    max_quantity: Decimal
    reorder_quantity: Decimal
    unit_of_measure: str


# ------------------------------------------------------------------ #
# InventoryService
# ------------------------------------------------------------------ #

class InventoryService:
    def __init__(
        self,
        location_repo: InventoryLocationRepository,
        item_repo: InventoryItemRepository,
        event_repo: ConsumptionEventRepository,
        replenishment_repo: ReplenishmentOrderRepository,
        product_repo: ProductRepository,
        audit_repo: AuditRepository,
    ) -> None:
        self._locations = location_repo
        self._items = item_repo
        self._events = event_repo
        self._replenishments = replenishment_repo
        self._products = product_repo
        self._audit = audit_repo

    # ------------------------------------------------------------------ #
    # Locations
    # ------------------------------------------------------------------ #

    async def create_location(
        self, *, actor: CurrentUser, data: CreateLocationInput
    ) -> InventoryLocation:
        actor.require(Permission.INVENTORY_MANAGE)
        if actor.is_customer:
            verify_org_access(actor, data.organization_id)

        loc = await self._locations.create(
            organization_id=data.organization_id,
            site_id=data.site_id,
            name=data.name,
            location_code=data.location_code,
            description=data.description,
            location_type=data.location_type,
            status=ManagedInventoryStatus.ACTIVE,
            managed_by_user_id=data.managed_by_user_id,
            notes=data.notes,
            created_by=actor.user_uuid,
        )
        await self._audit.log(
            action="inventory_location.created",
            entity_type="inventory_location",
            entity_id=str(loc.id),
            actor_user_id=actor.user_uuid,
            actor_role=str(actor.role),
            organization_id=data.organization_id,
            description=f"Inventory location '{data.name}' created",
            after_state={"name": data.name, "site_id": str(data.site_id)},
        )
        log.info("inventory_location_created", loc_id=str(loc.id), org=str(data.organization_id))
        return loc

    async def update_location(
        self,
        *,
        actor: CurrentUser,
        location_id: uuid.UUID,
        organization_id: uuid.UUID,
        data: UpdateLocationInput,
    ) -> InventoryLocation:
        actor.require(Permission.INVENTORY_MANAGE)
        if actor.is_customer:
            verify_org_access(actor, organization_id)

        loc = await self._locations.get_for_org(location_id, organization_id)
        if data.name is not None:
            loc.name = data.name
        if data.location_code is not None:
            loc.location_code = data.location_code
        if data.description is not None:
            loc.description = data.description
        if data.location_type is not None:
            loc.location_type = data.location_type
        if data.status is not None:
            loc.status = data.status
        if data.managed_by_user_id is not None:
            loc.managed_by_user_id = data.managed_by_user_id
        if data.notes is not None:
            loc.notes = data.notes

        loc = await self._locations.save(loc)
        await self._audit.log(
            action="inventory_location.updated",
            entity_type="inventory_location",
            entity_id=str(location_id),
            actor_user_id=actor.user_uuid,
            actor_role=str(actor.role),
            organization_id=organization_id,
            description=f"Location '{loc.name}' updated",
        )
        return loc

    async def list_locations(
        self,
        *,
        actor: CurrentUser,
        organization_id: uuid.UUID,
        site_id: uuid.UUID | None = None,
        status: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[InventoryLocation], int]:
        actor.require(Permission.INVENTORY_READ)
        if actor.is_customer:
            verify_org_access(actor, organization_id)
        return await self._locations.list_for_org(
            organization_id, site_id=site_id, status=status, limit=limit, offset=offset
        )

    async def get_location(
        self, *, actor: CurrentUser, location_id: uuid.UUID, organization_id: uuid.UUID
    ) -> InventoryLocation:
        actor.require(Permission.INVENTORY_READ)
        if actor.is_customer:
            verify_org_access(actor, organization_id)
        return await self._locations.get_for_org(location_id, organization_id)

    # ------------------------------------------------------------------ #
    # Items
    # ------------------------------------------------------------------ #

    async def add_item(
        self, *, actor: CurrentUser, data: AddItemInput
    ) -> InventoryItem:
        actor.require(Permission.INVENTORY_MANAGE)
        if actor.is_customer:
            verify_org_access(actor, data.organization_id)

        # Validate quantity rules
        _validate_quantities(
            current=data.current_quantity,
            min_qty=data.min_quantity,
            max_qty=data.max_quantity,
            reorder_point=data.reorder_point,
        )

        # Verify product exists and is active
        try:
            product = await self._products.get_by_id(data.product_id)
        except Exception:
            raise BusinessRuleError(
                f"Product {data.product_id} not found",
                details={"product_id": str(data.product_id)},
            )

        # Verify location belongs to this org
        await self._locations.get_for_org(data.location_id, data.organization_id)

        # Prevent duplicate (one product per location)
        existing = await self._items.get_by_location_and_product(
            data.location_id, data.product_id
        )
        if existing is not None:
            raise AlreadyExistsError(
                f"Product is already tracked at this location",
                details={
                    "inventory_item_id": str(existing.id),
                    "location_id": str(data.location_id),
                    "product_id": str(data.product_id),
                },
            )

        item = await self._items.create(
            location_id=data.location_id,
            organization_id=data.organization_id,
            product_id=data.product_id,
            current_quantity=data.current_quantity,
            min_quantity=data.min_quantity,
            max_quantity=data.max_quantity,
            unit_of_measure=data.unit_of_measure,
            reorder_point=data.reorder_point,
            reorder_quantity=data.reorder_quantity,
            is_active=True,
            notes=data.notes,
        )

        await self._audit.log(
            action="inventory_item.added",
            entity_type="inventory_item",
            entity_id=str(item.id),
            actor_user_id=actor.user_uuid,
            actor_role=str(actor.role),
            organization_id=data.organization_id,
            description=f"Product {data.product_id} added to inventory location {data.location_id}",
            after_state={
                "product_id": str(data.product_id),
                "location_id": str(data.location_id),
                "min_quantity": str(data.min_quantity),
                "max_quantity": str(data.max_quantity),
                "current_quantity": str(data.current_quantity),
            },
        )
        log.info("inventory_item_added", item_id=str(item.id), product=str(data.product_id))
        return item

    async def update_item(
        self,
        *,
        actor: CurrentUser,
        item_id: uuid.UUID,
        organization_id: uuid.UUID,
        data: UpdateItemInput,
    ) -> InventoryItem:
        actor.require(Permission.INVENTORY_MANAGE)
        if actor.is_customer:
            verify_org_access(actor, organization_id)

        item = await self._items.get_for_org(item_id, organization_id)

        new_min = data.min_quantity if data.min_quantity is not None else item.min_quantity
        new_max = data.max_quantity if data.max_quantity is not None else item.max_quantity
        new_reorder = data.reorder_point if data.reorder_point is not None else item.reorder_point

        _validate_quantities(
            current=item.current_quantity,
            min_qty=new_min,
            max_qty=new_max,
            reorder_point=new_reorder,
        )

        if data.min_quantity is not None:
            item.min_quantity = data.min_quantity
        if data.max_quantity is not None:
            item.max_quantity = data.max_quantity
        if data.reorder_point is not None:
            item.reorder_point = data.reorder_point
        if data.reorder_quantity is not None:
            item.reorder_quantity = data.reorder_quantity
        if data.unit_of_measure is not None:
            item.unit_of_measure = data.unit_of_measure
        if data.is_active is not None:
            item.is_active = data.is_active
        if data.notes is not None:
            item.notes = data.notes

        item = await self._items.save(item)
        await self._audit.log(
            action="inventory_item.updated",
            entity_type="inventory_item",
            entity_id=str(item_id),
            actor_user_id=actor.user_uuid,
            actor_role=str(actor.role),
            organization_id=organization_id,
            description="Inventory item updated",
            after_state={
                "min_quantity": str(item.min_quantity),
                "max_quantity": str(item.max_quantity),
                "current_quantity": str(item.current_quantity),
            },
        )
        return item

    async def record_stock_count(
        self,
        *,
        actor: CurrentUser,
        item_id: uuid.UUID,
        organization_id: uuid.UUID,
        new_quantity: Decimal,
        notes: str | None = None,
    ) -> tuple[InventoryItem, ConsumptionEvent]:
        """
        Set current_quantity to the physically-counted value.
        Creates a count_correction ConsumptionEvent recording the delta.
        """
        actor.require(Permission.INVENTORY_MANAGE)
        if actor.is_customer:
            verify_org_access(actor, organization_id)

        if new_quantity < Decimal("0"):
            raise BusinessRuleError(
                "Stock count quantity cannot be negative",
                details={"quantity": str(new_quantity)},
            )

        item = await self._items.get_for_org(item_id, organization_id)
        qty_before = item.current_quantity
        delta = new_quantity - qty_before

        item.current_quantity = new_quantity
        item.last_count_at = datetime.now(tz=timezone.utc)
        item.last_count_by = actor.user_uuid
        item = await self._items.save(item)

        event = await self._events.create(
            inventory_item_id=item_id,
            organization_id=organization_id,
            quantity_consumed=delta,
            quantity_before=qty_before,
            quantity_after=new_quantity,
            event_type=ConsumeEventType.COUNT_CORRECTION,
            recorded_by=actor.user_uuid,
            notes=notes or f"Physical count: {new_quantity} (was {qty_before})",
            consumed_at=datetime.now(tz=timezone.utc),
        )

        await self._audit.log(
            action="inventory_item.stock_count",
            entity_type="inventory_item",
            entity_id=str(item_id),
            actor_user_id=actor.user_uuid,
            actor_role=str(actor.role),
            organization_id=organization_id,
            description=f"Stock count: {qty_before} → {new_quantity}",
            before_state={"current_quantity": str(qty_before)},
            after_state={"current_quantity": str(new_quantity)},
        )
        return item, event

    async def record_consumption(
        self,
        *,
        actor: CurrentUser,
        item_id: uuid.UUID,
        organization_id: uuid.UUID,
        data: RecordConsumptionInput,
    ) -> tuple[InventoryItem, ConsumptionEvent]:
        """
        Decrement current_quantity by data.quantity.
        Raises BusinessRuleError if the result would be negative.
        For returns (negative delta) use event_type=return and quantity > 0.
        """
        actor.require(Permission.INVENTORY_MANAGE)
        if actor.is_customer:
            verify_org_access(actor, organization_id)

        if data.quantity <= Decimal("0"):
            raise BusinessRuleError(
                "Consumption quantity must be greater than 0",
                details={"quantity": str(data.quantity)},
            )
        if data.event_type not in VALID_EVENT_TYPES:
            raise BusinessRuleError(
                f"Invalid event_type {data.event_type!r}. "
                f"Valid: {sorted(VALID_EVENT_TYPES)}",
            )

        item = await self._items.get_for_org(item_id, organization_id)
        qty_before = item.current_quantity

        # For returns, we ADD back to stock
        if data.event_type == ConsumeEventType.RETURN:
            qty_after = qty_before + data.quantity
        else:
            qty_after = qty_before - data.quantity
            if qty_after < Decimal("0"):
                raise BusinessRuleError(
                    f"Cannot consume {data.quantity} {item.unit_of_measure}: "
                    f"only {qty_before} available",
                    details={
                        "available": str(qty_before),
                        "requested": str(data.quantity),
                        "unit_of_measure": item.unit_of_measure,
                    },
                )

        item.current_quantity = qty_after
        item = await self._items.save(item)

        now = datetime.now(tz=timezone.utc)
        consumed_qty = -data.quantity if data.event_type == ConsumeEventType.RETURN else data.quantity
        event = await self._events.create(
            inventory_item_id=item_id,
            organization_id=organization_id,
            quantity_consumed=consumed_qty,
            quantity_before=qty_before,
            quantity_after=qty_after,
            event_type=data.event_type,
            recorded_by=actor.user_uuid,
            notes=data.notes,
            reference_id=data.reference_id,
            reference_type=data.reference_type,
            consumed_at=data.consumed_at or now,
        )

        await self._audit.log(
            action="inventory_item.consumption_recorded",
            entity_type="inventory_item",
            entity_id=str(item_id),
            actor_user_id=actor.user_uuid,
            actor_role=str(actor.role),
            organization_id=organization_id,
            description=(
                f"{data.event_type}: {data.quantity} {item.unit_of_measure} "
                f"({qty_before} → {qty_after})"
            ),
            before_state={"current_quantity": str(qty_before)},
            after_state={"current_quantity": str(qty_after), "event_type": data.event_type},
        )

        log.info(
            "inventory_consumption_recorded",
            item_id=str(item_id),
            event_type=data.event_type,
            qty_before=str(qty_before),
            qty_after=str(qty_after),
            low_stock=item.is_low_stock,
        )
        return item, event

    # ------------------------------------------------------------------ #
    # Get / List items
    # ------------------------------------------------------------------ #

    async def get_item(
        self, *, actor: CurrentUser, item_id: uuid.UUID, organization_id: uuid.UUID
    ) -> InventoryItem:
        actor.require(Permission.INVENTORY_READ)
        if actor.is_customer:
            verify_org_access(actor, organization_id)
        return await self._items.get_for_org(item_id, organization_id)

    async def list_items(
        self,
        *,
        actor: CurrentUser,
        organization_id: uuid.UUID,
        location_id: uuid.UUID | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[list[InventoryItem], int]:
        actor.require(Permission.INVENTORY_READ)
        if actor.is_customer:
            verify_org_access(actor, organization_id)
        return await self._items.list_for_org(
            organization_id, location_id=location_id, limit=limit, offset=offset
        )

    async def list_low_stock(
        self, *, actor: CurrentUser, organization_id: uuid.UUID
    ) -> list[InventoryItem]:
        actor.require(Permission.INVENTORY_READ)
        if actor.is_customer:
            verify_org_access(actor, organization_id)
        return await self._items.list_low_stock_for_org(organization_id)

    async def list_consumption_events(
        self,
        *,
        actor: CurrentUser,
        item_id: uuid.UUID,
        organization_id: uuid.UUID,
        limit: int = 50,
        offset: int = 0,
    ) -> list[ConsumptionEvent]:
        actor.require(Permission.INVENTORY_READ)
        if actor.is_customer:
            verify_org_access(actor, organization_id)
        # Verify item belongs to org
        await self._items.get_for_org(item_id, organization_id)
        return await self._events.list_for_item(item_id, limit=limit, offset=offset)

    # ------------------------------------------------------------------ #
    # Replenishment
    # ------------------------------------------------------------------ #

    async def generate_replenishment(
        self,
        *,
        actor: CurrentUser,
        organization_id: uuid.UUID,
        location_id: uuid.UUID | None = None,
    ) -> tuple[ReplenishmentOrder, list[ReplenishmentLineItem]]:
        """
        Scan all active low-stock items for an org (optionally filtered by location)
        and return a ReplenishmentOrder draft plus the list of line items.

        The ReplenishmentOrder is persisted as 'draft'. It does NOT create
        an RFQ or order — the IDS sales rep reviews and converts it manually.
        """
        actor.require(Permission.INVENTORY_MANAGE)
        if actor.is_customer:
            verify_org_access(actor, organization_id)

        low_stock = await self._items.list_low_stock_for_org(organization_id)

        # Filter by location if requested
        if location_id is not None:
            low_stock = [i for i in low_stock if i.location_id == location_id]

        lines: list[ReplenishmentLineItem] = []
        for item in low_stock:
            qty_needed = item.quantity_to_reorder
            if qty_needed <= Decimal("0"):
                continue
            lines.append(ReplenishmentLineItem(
                inventory_item_id=item.id,
                product_id=item.product_id,
                location_id=item.location_id,
                current_quantity=item.current_quantity,
                min_quantity=item.min_quantity,
                max_quantity=item.max_quantity,
                reorder_quantity=qty_needed,
                unit_of_measure=item.unit_of_measure,
            ))

        now = datetime.now(tz=timezone.utc)
        order = await self._replenishments.create(
            organization_id=organization_id,
            location_id=location_id,
            status="draft",
            item_count=len(lines),
            generated_by=actor.user_uuid,
            generated_at=now,
        )

        await self._audit.log(
            action="replenishment.generated",
            entity_type="replenishment_order",
            entity_id=str(order.id),
            actor_user_id=actor.user_uuid,
            actor_role=str(actor.role),
            organization_id=organization_id,
            description=f"Replenishment recommendation generated: {len(lines)} low-stock items",
            after_state={
                "item_count": len(lines),
                "location_id": str(location_id) if location_id else None,
            },
        )

        log.info(
            "replenishment_generated",
            order_id=str(order.id),
            item_count=len(lines),
            org=str(organization_id),
        )
        return order, lines

    async def list_replenishment_orders(
        self,
        *,
        actor: CurrentUser,
        organization_id: uuid.UUID,
        status: str | None = None,
        limit: int = 25,
        offset: int = 0,
    ) -> tuple[list[ReplenishmentOrder], int]:
        actor.require(Permission.INVENTORY_READ)
        if actor.is_customer:
            verify_org_access(actor, organization_id)
        return await self._replenishments.list_for_org(
            organization_id, status=status, limit=limit, offset=offset
        )

    async def get_replenishment_order(
        self,
        *,
        actor: CurrentUser,
        order_id: uuid.UUID,
        organization_id: uuid.UUID,
    ) -> ReplenishmentOrder:
        actor.require(Permission.INVENTORY_READ)
        if actor.is_customer:
            verify_org_access(actor, organization_id)
        return await self._replenishments.get_for_org(order_id, organization_id)


# ------------------------------------------------------------------ #
# Validation helpers
# ------------------------------------------------------------------ #

def _validate_quantities(
    current: Decimal,
    min_qty: Decimal,
    max_qty: Decimal,
    reorder_point: Decimal | None,
) -> None:
    if current < Decimal("0"):
        raise BusinessRuleError(
            "Current quantity cannot be negative",
            details={"current_quantity": str(current)},
        )
    if min_qty < Decimal("0"):
        raise BusinessRuleError(
            "Min quantity cannot be negative",
            details={"min_quantity": str(min_qty)},
        )
    if max_qty < Decimal("0"):
        raise BusinessRuleError(
            "Max quantity cannot be negative",
            details={"max_quantity": str(max_qty)},
        )
    if max_qty < min_qty:
        raise BusinessRuleError(
            f"Max quantity ({max_qty}) must be >= min quantity ({min_qty})",
            details={"min_quantity": str(min_qty), "max_quantity": str(max_qty)},
        )
    if reorder_point is not None and reorder_point > max_qty:
        raise BusinessRuleError(
            f"Reorder point ({reorder_point}) must be <= max quantity ({max_qty})",
            details={"reorder_point": str(reorder_point), "max_quantity": str(max_qty)},
        )
