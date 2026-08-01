"""
Order router — order tracking and management endpoints.

Customer endpoints (ORDER_READ_OWN):
  GET    /orders                      — list own orders
  GET    /orders/{id}                 — order detail (customer-safe schema)

IDS internal endpoints (ORDER_READ_ALL / ORDER_MANAGE):
  GET    /orders                      — list all orders with filters
  GET    /orders/{id}                 — order detail with internal fields
  POST   /orders/from-quote           — create order from accepted quote
  POST   /orders/{id}/status          — update order status + timeline event
  POST   /orders/{id}/erp-reference   — set external ERP order ID
  POST   /orders/{id}/documents       — attach delivery note / invoice

Security:
  - Schema selection (public vs internal) based on actor.is_ids_internal
  - internal_notes / erp fields NEVER in public schema
  - OrderEvent / OrderDocument is_customer_visible filtered per actor role
  - Tenant isolation: customer queries scoped to own org at repo level
  - Idempotency: POST /from-quote returns 409 if order already exists
"""
from __future__ import annotations

import uuid
from typing import Annotated, Any

import structlog
from fastapi import APIRouter, Depends, Query, status

from app.application.services.order_service import (
    AttachOrderDocumentInput,
    OrderService,
    UpdateOrderStatusInput,
)
from app.core.dependencies import AuthUser, DbSession, require_permission
from app.core.pagination import Page, PaginationParams, paginate
from app.core.permissions import Permission
from app.infrastructure.database.models.order import Order
from app.infrastructure.database.repositories.audit_repository import AuditRepository
from app.infrastructure.database.repositories.order_repository import (
    OrderDocumentRepository,
    OrderEventRepository,
    OrderItemRepository,
    OrderRepository,
)
from app.infrastructure.database.repositories.quote_repository import (
    QuoteItemRepository,
    QuoteRepository,
)
from app.interfaces.schemas.order import (
    AttachOrderDocumentRequest,
    CreateOrderFromQuoteRequest,
    OrderDocumentSchema,
    OrderEventSchema,
    OrderInternalSchema,
    OrderItemSchema,
    OrderListItemSchema,
    OrderPublicSchema,
    SetERPReferenceRequest,
    UpdateOrderStatusRequest,
)

log = structlog.get_logger(__name__)

router = APIRouter(prefix="/orders", tags=["Orders"])


# ------------------------------------------------------------------ #
# Dependency factory
# ------------------------------------------------------------------ #

def _get_order_service(session: DbSession) -> OrderService:
    return OrderService(
        order_repo=OrderRepository(session),
        item_repo=OrderItemRepository(session),
        event_repo=OrderEventRepository(session),
        doc_repo=OrderDocumentRepository(session),
        quote_repo=QuoteRepository(session),
        quote_item_repo=QuoteItemRepository(session),
        audit_repo=AuditRepository(session),
    )


OrderServiceDep = Annotated[OrderService, Depends(_get_order_service)]


# ------------------------------------------------------------------ #
# Schema helpers — filter relations per actor role
# ------------------------------------------------------------------ #

def _build_order_schema(
    order: Any, actor: Any
) -> OrderPublicSchema | OrderInternalSchema:
    """
    Build the correct schema for the actor.
    Filters events and documents based on actor role and is_customer_visible flag.
    """
    # Filter events
    if actor.is_ids_internal:
        events = [OrderEventSchema.model_validate(e) for e in order.events]
        docs = [OrderDocumentSchema.model_validate(d) for d in order.documents]
    else:
        events = [
            OrderEventSchema.model_validate(e)
            for e in order.events
            if e.is_customer_visible
        ]
        docs = [
            OrderDocumentSchema.model_validate(d)
            for d in order.documents
            if d.is_customer_visible
        ]

    items = [OrderItemSchema.model_validate(i) for i in order.items]

    if actor.is_ids_internal:
        return OrderInternalSchema(
            id=order.id,
            organization_id=order.organization_id,
            quote_id=order.quote_id,
            created_by=order.created_by,
            managed_by=order.managed_by,
            reference_number=order.reference_number,
            customer_po_number=order.customer_po_number,
            status=order.status,
            currency=order.currency,
            subtotal=order.subtotal,
            tax_amount=order.tax_amount,
            total=order.total,
            delivery_address=order.delivery_address,
            requested_delivery_date=order.requested_delivery_date,
            confirmed_delivery_date=order.confirmed_delivery_date,
            actual_delivery_date=order.actual_delivery_date,
            tracking_number=order.tracking_number,
            carrier=order.carrier,
            notes=order.notes,
            internal_notes=order.internal_notes,
            confirmed_at=order.confirmed_at,
            shipped_at=order.shipped_at,
            delivered_at=order.delivered_at,
            cancelled_at=order.cancelled_at,
            erp_order_id=order.erp_order_id,
            erp_synced_at=order.erp_synced_at,
            erp_sync_status=order.erp_sync_status,
            items=items,
            events=events,
            documents=docs,
            created_at=order.created_at,
            updated_at=order.updated_at,
        )
    else:
        return OrderPublicSchema(
            id=order.id,
            organization_id=order.organization_id,
            quote_id=order.quote_id,
            created_by=order.created_by,
            reference_number=order.reference_number,
            customer_po_number=order.customer_po_number,
            status=order.status,
            currency=order.currency,
            subtotal=order.subtotal,
            tax_amount=order.tax_amount,
            total=order.total,
            delivery_address=order.delivery_address,
            requested_delivery_date=order.requested_delivery_date,
            confirmed_delivery_date=order.confirmed_delivery_date,
            actual_delivery_date=order.actual_delivery_date,
            tracking_number=order.tracking_number,
            carrier=order.carrier,
            notes=order.notes,
            confirmed_at=order.confirmed_at,
            shipped_at=order.shipped_at,
            delivered_at=order.delivered_at,
            cancelled_at=order.cancelled_at,
            items=items,
            events=events,
            documents=docs,
            created_at=order.created_at,
            updated_at=order.updated_at,
        )


# ------------------------------------------------------------------ #
# Create order from accepted quote (IDS only)
# ------------------------------------------------------------------ #

@router.post(
    "/from-quote",
    status_code=status.HTTP_201_CREATED,
    summary="Create order from an accepted quote (IDS internal only)",
    description=(
        "Creates a PENDING order from an ACCEPTED quote. "
        "Idempotent: returns 409 if an order already exists for this quote. "
        "Copies all quote line items into order items."
    ),
)
async def create_from_quote(
    body: CreateOrderFromQuoteRequest,
    actor: AuthUser,
    svc: OrderServiceDep,
    _: None = require_permission(Permission.ORDER_MANAGE),
) -> OrderPublicSchema | OrderInternalSchema:
    order = await svc.create_from_quote(
        actor=actor,
        quote_id=body.quote_id,
        customer_po_number=body.customer_po_number,
        delivery_address=body.delivery_address,
        requested_delivery_date=body.requested_delivery_date,
    )
    # Reload with relations for response
    order = await svc.get_order(actor=actor, order_id=order.id)
    return _build_order_schema(order, actor)


# ------------------------------------------------------------------ #
# List orders
# ------------------------------------------------------------------ #

@router.get(
    "",
    response_model=Page[OrderListItemSchema],
    summary="List orders",
)
async def list_orders(
    actor: AuthUser,
    svc: OrderServiceDep,
    pagination: Annotated[PaginationParams, Depends()],
    status_filter: str | None = Query(None, alias="status"),
    organization_id: uuid.UUID | None = Query(None),
    erp_sync_status: str | None = Query(None),
) -> Page[OrderListItemSchema]:
    if actor.is_customer:
        actor.require(Permission.ORDER_READ_OWN)
    else:
        actor.require(Permission.ORDER_READ_ALL)

    items, total = await svc.list_orders(
        actor=actor,
        status=status_filter,
        organization_id=organization_id if actor.is_ids_internal else None,
        erp_sync_status=erp_sync_status if actor.is_ids_internal else None,
        limit=pagination.limit,
        offset=pagination.offset,
    )
    schemas = [OrderListItemSchema.model_validate(o) for o in items]
    return paginate(schemas, total, pagination)


# ------------------------------------------------------------------ #
# Get single order
# ------------------------------------------------------------------ #

@router.get(
    "/{order_id}",
    summary="Get order detail",
)
async def get_order(
    order_id: uuid.UUID,
    actor: AuthUser,
    svc: OrderServiceDep,
) -> OrderPublicSchema | OrderInternalSchema:
    if actor.is_customer:
        actor.require(Permission.ORDER_READ_OWN)
    else:
        actor.require(Permission.ORDER_READ_ALL)

    order = await svc.get_order(actor=actor, order_id=order_id)
    return _build_order_schema(order, actor)


# ------------------------------------------------------------------ #
# Update status (IDS only)
# ------------------------------------------------------------------ #

@router.post(
    "/{order_id}/status",
    summary="Update order status and append timeline event (IDS only)",
)
async def update_order_status(
    order_id: uuid.UUID,
    body: UpdateOrderStatusRequest,
    actor: AuthUser,
    svc: OrderServiceDep,
    _: None = require_permission(Permission.ORDER_MANAGE),
) -> OrderPublicSchema | OrderInternalSchema:
    order = await svc.update_status(
        actor=actor,
        order_id=order_id,
        data=UpdateOrderStatusInput(
            new_status=body.status,
            internal_notes=body.internal_notes,
            confirmed_delivery_date=body.confirmed_delivery_date,
            tracking_number=body.tracking_number,
            carrier=body.carrier,
            event_description=body.event_description,
            is_event_customer_visible=body.is_event_customer_visible,
        ),
    )
    return _build_order_schema(order, actor)


# ------------------------------------------------------------------ #
# Set ERP reference (IDS only)
# ------------------------------------------------------------------ #

@router.post(
    "/{order_id}/erp-reference",
    summary="Set external ERP order ID (IDS only)",
    description=(
        "Records the Odoo/SAP order reference and sync timestamp. "
        "Called by Celery tasks after successful ERP sync or manually by IDS admin. "
        "The ERP event is internal-only (not shown to customers)."
    ),
)
async def set_erp_reference(
    order_id: uuid.UUID,
    body: SetERPReferenceRequest,
    actor: AuthUser,
    svc: OrderServiceDep,
    _: None = require_permission(Permission.ORDER_MANAGE),
) -> OrderInternalSchema:
    order = await svc.set_erp_reference(
        actor=actor,
        order_id=order_id,
        erp_order_id=body.erp_order_id,
        erp_sync_status=body.erp_sync_status,
    )
    order = await svc.get_order(actor=actor, order_id=order_id)
    schema = _build_order_schema(order, actor)
    assert isinstance(schema, OrderInternalSchema)
    return schema


# ------------------------------------------------------------------ #
# Attach document (IDS only)
# ------------------------------------------------------------------ #

@router.post(
    "/{order_id}/documents",
    status_code=status.HTTP_201_CREATED,
    response_model=OrderDocumentSchema,
    summary="Attach delivery note / invoice to order (IDS only)",
    description=(
        "Attach a document to an order. "
        "The file must already be uploaded via POST /api/v1/documents/upload. "
        "Set is_customer_visible=false for internal IDS documents."
    ),
)
async def attach_document(
    order_id: uuid.UUID,
    body: AttachOrderDocumentRequest,
    actor: AuthUser,
    svc: OrderServiceDep,
    _: None = require_permission(Permission.ORDER_MANAGE),
) -> OrderDocumentSchema:
    doc = await svc.attach_document(
        actor=actor,
        order_id=order_id,
        data=AttachOrderDocumentInput(
            document_type=body.document_type,
            title=body.title,
            file_key=body.file_key,
            file_name=body.file_name,
            file_size_bytes=body.file_size_bytes,
            mime_type=body.mime_type,
            is_customer_visible=body.is_customer_visible,
        ),
    )
    return OrderDocumentSchema.model_validate(doc)
