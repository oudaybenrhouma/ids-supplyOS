"""
Managed Inventory router.

Customer (INVENTORY_READ / INVENTORY_MANAGE):
  GET    /inventory/locations              — list locations
  POST   /inventory/locations             — create location (MANAGE)
  GET    /inventory/locations/{id}        — get location
  PATCH  /inventory/locations/{id}        — update location (MANAGE)

  GET    /inventory/items                 — list items
  POST   /inventory/items                — add product to inventory (MANAGE)
  GET    /inventory/items/{id}           — get item
  PATCH  /inventory/items/{id}           — update min/max/reorder (MANAGE)
  POST   /inventory/items/{id}/count     — record physical stock count (MANAGE)
  POST   /inventory/items/{id}/consume   — record consumption event (MANAGE)
  DELETE /inventory/items/{id}           — deactivate (MANAGE)
  GET    /inventory/items/{id}/events    — consumption history (READ)

  GET    /inventory/low-stock            — low-stock items (READ)
  POST   /inventory/replenish            — generate replenishment recommendation (MANAGE)
  GET    /inventory/replenishment-orders — list replenishment orders (READ)
  GET    /inventory/replenishment-orders/{id} — get replenishment order (READ)

Tenant isolation: customer org enforced in service via verify_org_access.
"""
from __future__ import annotations

import uuid
from decimal import Decimal
from typing import Annotated

import structlog
from fastapi import APIRouter, Depends, Query, status

from app.application.services.inventory_service import (
    AddItemInput,
    CreateLocationInput,
    InventoryService,
    RecordConsumptionInput,
    UpdateItemInput,
    UpdateLocationInput,
)
from app.core.dependencies import AuthUser, DbSession, require_permission
from app.core.pagination import Page, PaginationParams, paginate
from app.core.permissions import Permission
from app.infrastructure.database.repositories.audit_repository import AuditRepository
from app.infrastructure.database.repositories.catalogue_repository import ProductRepository
from app.infrastructure.database.repositories.inventory_repository import (
    ConsumptionEventRepository,
    InventoryItemRepository,
    InventoryLocationRepository,
    ReplenishmentOrderRepository,
)
from app.interfaces.schemas.inventory import (
    AddItemRequest,
    ConsumptionEventSchema,
    GenerateReplenishmentResponse,
    InventoryItemSchema,
    InventoryLocationSchema,
    RecordConsumptionRequest,
    RecordConsumptionResponse,
    ReplenishmentLineItemSchema,
    ReplenishmentOrderSchema,
    StockCountRequest,
    StockCountResponse,
    UpdateItemRequest,
    UpdateLocationRequest,
    CreateLocationRequest,
)

log = structlog.get_logger(__name__)

router = APIRouter(prefix="/inventory", tags=["Managed Inventory"])


# ------------------------------------------------------------------ #
# Dependency factory
# ------------------------------------------------------------------ #

def _get_inventory_service(session: DbSession) -> InventoryService:
    return InventoryService(
        location_repo=InventoryLocationRepository(session),
        item_repo=InventoryItemRepository(session),
        event_repo=ConsumptionEventRepository(session),
        replenishment_repo=ReplenishmentOrderRepository(session),
        product_repo=ProductRepository(session),
        audit_repo=AuditRepository(session),
    )


InvSvcDep = Annotated[InventoryService, Depends(_get_inventory_service)]


# ================================================================== #
# LOCATIONS
# ================================================================== #

@router.post(
    "/locations",
    status_code=status.HTTP_201_CREATED,
    response_model=InventoryLocationSchema,
    summary="Create a managed inventory location",
)
async def create_location(
    body: CreateLocationRequest,
    actor: AuthUser,
    svc: InvSvcDep,
    _: None = require_permission(Permission.INVENTORY_MANAGE),
) -> InventoryLocationSchema:
    loc = await svc.create_location(
        actor=actor,
        data=CreateLocationInput(
            organization_id=body.organization_id,
            site_id=body.site_id,
            name=body.name,
            location_code=body.location_code,
            description=body.description,
            location_type=body.location_type,
            managed_by_user_id=body.managed_by_user_id,
            notes=body.notes,
        ),
    )
    return InventoryLocationSchema.model_validate(loc)


@router.get(
    "/locations",
    response_model=Page[InventoryLocationSchema],
    summary="List inventory locations",
)
async def list_locations(
    actor: AuthUser,
    svc: InvSvcDep,
    pagination: Annotated[PaginationParams, Depends()],
    organization_id: uuid.UUID = Query(...),
    site_id: uuid.UUID | None = Query(None),
    status_filter: str | None = Query(None, alias="status"),
    _: None = require_permission(Permission.INVENTORY_READ),
) -> Page[InventoryLocationSchema]:
    items, total = await svc.list_locations(
        actor=actor,
        organization_id=organization_id,
        site_id=site_id,
        status=status_filter,
        limit=pagination.limit,
        offset=pagination.offset,
    )
    return paginate(
        [InventoryLocationSchema.model_validate(loc) for loc in items], total, pagination
    )


@router.get(
    "/locations/{location_id}",
    response_model=InventoryLocationSchema,
    summary="Get an inventory location",
)
async def get_location(
    location_id: uuid.UUID,
    actor: AuthUser,
    svc: InvSvcDep,
    organization_id: uuid.UUID = Query(...),
    _: None = require_permission(Permission.INVENTORY_READ),
) -> InventoryLocationSchema:
    loc = await svc.get_location(
        actor=actor, location_id=location_id, organization_id=organization_id
    )
    return InventoryLocationSchema.model_validate(loc)


@router.patch(
    "/locations/{location_id}",
    response_model=InventoryLocationSchema,
    summary="Update an inventory location",
)
async def update_location(
    location_id: uuid.UUID,
    body: UpdateLocationRequest,
    actor: AuthUser,
    svc: InvSvcDep,
    organization_id: uuid.UUID = Query(...),
    _: None = require_permission(Permission.INVENTORY_MANAGE),
) -> InventoryLocationSchema:
    loc = await svc.update_location(
        actor=actor,
        location_id=location_id,
        organization_id=organization_id,
        data=UpdateLocationInput(
            name=body.name,
            location_code=body.location_code,
            description=body.description,
            location_type=body.location_type,
            status=body.status,
            managed_by_user_id=body.managed_by_user_id,
            notes=body.notes,
        ),
    )
    return InventoryLocationSchema.model_validate(loc)


# ================================================================== #
# ITEMS
# ================================================================== #

@router.post(
    "/items",
    status_code=status.HTTP_201_CREATED,
    response_model=InventoryItemSchema,
    summary="Add a product to a managed inventory location",
)
async def add_item(
    body: AddItemRequest,
    actor: AuthUser,
    svc: InvSvcDep,
    _: None = require_permission(Permission.INVENTORY_MANAGE),
) -> InventoryItemSchema:
    item = await svc.add_item(
        actor=actor,
        data=AddItemInput(
            location_id=body.location_id,
            organization_id=body.organization_id,
            product_id=body.product_id,
            min_quantity=body.min_quantity,
            max_quantity=body.max_quantity,
            unit_of_measure=body.unit_of_measure,
            current_quantity=body.current_quantity,
            reorder_point=body.reorder_point,
            reorder_quantity=body.reorder_quantity,
            notes=body.notes,
        ),
    )
    return InventoryItemSchema.from_orm_computed(item)


@router.get(
    "/items",
    response_model=Page[InventoryItemSchema],
    summary="List managed inventory items",
)
async def list_items(
    actor: AuthUser,
    svc: InvSvcDep,
    pagination: Annotated[PaginationParams, Depends()],
    organization_id: uuid.UUID = Query(...),
    location_id: uuid.UUID | None = Query(None),
    _: None = require_permission(Permission.INVENTORY_READ),
) -> Page[InventoryItemSchema]:
    items, total = await svc.list_items(
        actor=actor,
        organization_id=organization_id,
        location_id=location_id,
        limit=pagination.limit,
        offset=pagination.offset,
    )
    return paginate([InventoryItemSchema.from_orm_computed(i) for i in items], total, pagination)


@router.get(
    "/items/{item_id}",
    response_model=InventoryItemSchema,
    summary="Get an inventory item",
)
async def get_item(
    item_id: uuid.UUID,
    actor: AuthUser,
    svc: InvSvcDep,
    organization_id: uuid.UUID = Query(...),
    _: None = require_permission(Permission.INVENTORY_READ),
) -> InventoryItemSchema:
    item = await svc.get_item(
        actor=actor, item_id=item_id, organization_id=organization_id
    )
    return InventoryItemSchema.from_orm_computed(item)


@router.patch(
    "/items/{item_id}",
    response_model=InventoryItemSchema,
    summary="Update min/max/reorder quantities",
)
async def update_item(
    item_id: uuid.UUID,
    body: UpdateItemRequest,
    actor: AuthUser,
    svc: InvSvcDep,
    organization_id: uuid.UUID = Query(...),
    _: None = require_permission(Permission.INVENTORY_MANAGE),
) -> InventoryItemSchema:
    item = await svc.update_item(
        actor=actor,
        item_id=item_id,
        organization_id=organization_id,
        data=UpdateItemInput(
            min_quantity=body.min_quantity,
            max_quantity=body.max_quantity,
            reorder_point=body.reorder_point,
            reorder_quantity=body.reorder_quantity,
            unit_of_measure=body.unit_of_measure,
            is_active=body.is_active,
            notes=body.notes,
        ),
    )
    return InventoryItemSchema.from_orm_computed(item)


@router.post(
    "/items/{item_id}/count",
    response_model=StockCountResponse,
    summary="Record a physical stock count",
    description=(
        "Set current_quantity to the physically-counted value. "
        "Creates a count_correction event recording the delta. "
        "Result can never be negative."
    ),
)
async def record_stock_count(
    item_id: uuid.UUID,
    body: StockCountRequest,
    actor: AuthUser,
    svc: InvSvcDep,
    organization_id: uuid.UUID = Query(...),
    _: None = require_permission(Permission.INVENTORY_MANAGE),
) -> StockCountResponse:
    item, event = await svc.record_stock_count(
        actor=actor,
        item_id=item_id,
        organization_id=organization_id,
        new_quantity=body.new_quantity,
        notes=body.notes,
    )
    return StockCountResponse(
        item=InventoryItemSchema.from_orm_computed(item),
        event=ConsumptionEventSchema.model_validate(event),
    )


@router.post(
    "/items/{item_id}/consume",
    response_model=RecordConsumptionResponse,
    summary="Record a consumption event",
    description=(
        "Decrement current_quantity by the given quantity. "
        "Raises 422 if the result would be negative. "
        "Use event_type=return to add back to stock."
    ),
)
async def record_consumption(
    item_id: uuid.UUID,
    body: RecordConsumptionRequest,
    actor: AuthUser,
    svc: InvSvcDep,
    organization_id: uuid.UUID = Query(...),
    _: None = require_permission(Permission.INVENTORY_MANAGE),
) -> RecordConsumptionResponse:
    item, event = await svc.record_consumption(
        actor=actor,
        item_id=item_id,
        organization_id=organization_id,
        data=RecordConsumptionInput(
            quantity=body.quantity,
            event_type=body.event_type,
            notes=body.notes,
            reference_id=body.reference_id,
            reference_type=body.reference_type,
        ),
    )
    return RecordConsumptionResponse(
        item=InventoryItemSchema.from_orm_computed(item),
        event=ConsumptionEventSchema.model_validate(event),
        low_stock_alert=item.is_low_stock,
        message=(
            "⚠ Low stock — replenishment recommended"
            if item.is_low_stock
            else "Consumption recorded"
        ),
    )


@router.get(
    "/items/{item_id}/events",
    response_model=list[ConsumptionEventSchema],
    summary="List consumption history for an item",
)
async def list_consumption_events(
    item_id: uuid.UUID,
    actor: AuthUser,
    svc: InvSvcDep,
    organization_id: uuid.UUID = Query(...),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    _: None = require_permission(Permission.INVENTORY_READ),
) -> list[ConsumptionEventSchema]:
    events = await svc.list_consumption_events(
        actor=actor,
        item_id=item_id,
        organization_id=organization_id,
        limit=limit,
        offset=offset,
    )
    return [ConsumptionEventSchema.model_validate(e) for e in events]


# ================================================================== #
# LOW-STOCK + REPLENISHMENT
# ================================================================== #

@router.get(
    "/low-stock",
    response_model=list[InventoryItemSchema],
    summary="List low-stock inventory items",
    description="Returns active items where current_quantity <= reorder_point (or min_quantity).",
)
async def list_low_stock(
    actor: AuthUser,
    svc: InvSvcDep,
    organization_id: uuid.UUID = Query(...),
    _: None = require_permission(Permission.INVENTORY_READ),
) -> list[InventoryItemSchema]:
    items = await svc.list_low_stock(actor=actor, organization_id=organization_id)
    return [InventoryItemSchema.from_orm_computed(i) for i in items]


@router.post(
    "/replenish",
    status_code=status.HTTP_201_CREATED,
    response_model=GenerateReplenishmentResponse,
    summary="Generate a replenishment recommendation",
    description=(
        "Scans all low-stock items and creates a DRAFT replenishment order. "
        "Does NOT create an actual RFQ or purchase order. "
        "IDS sales rep reviews and converts manually."
    ),
)
async def generate_replenishment(
    actor: AuthUser,
    svc: InvSvcDep,
    organization_id: uuid.UUID = Query(...),
    location_id: uuid.UUID | None = Query(None),
    _: None = require_permission(Permission.INVENTORY_MANAGE),
) -> GenerateReplenishmentResponse:
    order, lines = await svc.generate_replenishment(
        actor=actor,
        organization_id=organization_id,
        location_id=location_id,
    )
    return GenerateReplenishmentResponse(
        order=ReplenishmentOrderSchema.model_validate(order),
        lines=[
            ReplenishmentLineItemSchema(
                inventory_item_id=l.inventory_item_id,
                product_id=l.product_id,
                location_id=l.location_id,
                current_quantity=l.current_quantity,
                min_quantity=l.min_quantity,
                max_quantity=l.max_quantity,
                reorder_quantity=l.reorder_quantity,
                unit_of_measure=l.unit_of_measure,
            )
            for l in lines
        ],
    )


@router.get(
    "/replenishment-orders",
    response_model=Page[ReplenishmentOrderSchema],
    summary="List replenishment orders",
)
async def list_replenishment_orders(
    actor: AuthUser,
    svc: InvSvcDep,
    pagination: Annotated[PaginationParams, Depends()],
    organization_id: uuid.UUID = Query(...),
    status_filter: str | None = Query(None, alias="status"),
    _: None = require_permission(Permission.INVENTORY_READ),
) -> Page[ReplenishmentOrderSchema]:
    items, total = await svc.list_replenishment_orders(
        actor=actor,
        organization_id=organization_id,
        status=status_filter,
        limit=pagination.limit,
        offset=pagination.offset,
    )
    return paginate(
        [ReplenishmentOrderSchema.model_validate(o) for o in items], total, pagination
    )


@router.get(
    "/replenishment-orders/{order_id}",
    response_model=ReplenishmentOrderSchema,
    summary="Get a replenishment order",
)
async def get_replenishment_order(
    order_id: uuid.UUID,
    actor: AuthUser,
    svc: InvSvcDep,
    organization_id: uuid.UUID = Query(...),
    _: None = require_permission(Permission.INVENTORY_READ),
) -> ReplenishmentOrderSchema:
    order = await svc.get_replenishment_order(
        actor=actor, order_id=order_id, organization_id=organization_id
    )
    return ReplenishmentOrderSchema.model_validate(order)
