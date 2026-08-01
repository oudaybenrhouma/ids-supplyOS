"""
OrderService — core business logic for order tracking.

Responsibilities:
  - Create order from accepted quote (idempotent — one order per quote)
  - Populate order items from quote items
  - Status transitions with validation (state machine)
  - Append immutable OrderEvent timeline entries
  - Attach delivery/invoice documents
  - Update ERP reference fields (erp_order_id, erp_sync_status)
  - Full audit log on every status change
  - Tenant isolation via verify_org_access()

Architecture compliance:
  - No FastAPI imports — pure business logic
  - All DB access through repositories
  - No accounting/financial logic beyond what's in the quote
  - ERP sync is a placeholder (Celery task hook) — not implemented here

Permission model:
  - ORDER_READ_OWN  → list/get own org's orders (customer roles)
  - ORDER_READ_ALL  → list/get any order (IDS roles with order:read:all)
  - ORDER_MANAGE    → update status, attach documents, set ERP fields
                      (IDS_MANAGER, IDS_WAREHOUSE, IDS_ADMIN)

Security rules:
  - internal_notes NEVER returned to customer callers
  - OrderEvent.is_customer_visible=False events NEVER in customer responses
  - OrderDocument.is_customer_visible=False docs NEVER in customer responses
  - Customers can only view their own org's orders (enforced in repo query)
  - Idempotency: one quote → at most one order (enforced by get_by_quote check)
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

import structlog

from app.core.dependencies import CurrentUser, verify_org_access
from app.core.errors import (
    AlreadyExistsError,
    BusinessRuleError,
    NotFoundError,
    PermissionDeniedError,
)
from app.core.permissions import Permission
from app.domain.enums import OrderStatus
from app.infrastructure.database.models.order import Order, OrderDocument, OrderEvent, OrderItem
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

log = structlog.get_logger(__name__)


# ------------------------------------------------------------------ #
# Reference number generator (matches quote_service convention)
# ------------------------------------------------------------------ #

def generate_order_reference(sequence: int) -> str:
    """
    Format: ORD-{YYYYMM}-{SEQ_ZERO_PADDED_5}
    Example: ORD-202607-00001
    """
    now = datetime.now(tz=timezone.utc)
    return f"ORD-{now.strftime('%Y%m')}-{sequence:05d}"


# ------------------------------------------------------------------ #
# Event type constants
# ------------------------------------------------------------------ #

class OrderEventType:
    ORDER_CREATED    = "order.created"
    STATUS_CHANGED   = "order.status_changed"
    CONFIRMED        = "order.confirmed"
    PROCESSING       = "order.processing"
    SHIPPED          = "order.shipped"
    PARTIALLY_SHIPPED = "order.partially_shipped"
    DELIVERED        = "order.delivered"
    CANCELLED        = "order.cancelled"
    DOCUMENT_ATTACHED = "order.document_attached"
    ERP_SYNCED       = "order.erp_synced"
    TRACKING_UPDATED = "order.tracking_updated"
    NOTES_UPDATED    = "order.notes_updated"


# ------------------------------------------------------------------ #
# Input dataclasses
# ------------------------------------------------------------------ #

@dataclass
class UpdateOrderStatusInput:
    """Input for an IDS internal status update."""
    new_status: str
    internal_notes: str | None = None
    confirmed_delivery_date: datetime | None = None
    tracking_number: str | None = None
    carrier: str | None = None
    event_description: str | None = None
    is_event_customer_visible: bool = True


@dataclass
class AttachOrderDocumentInput:
    """Input for attaching a document to an order."""
    document_type: str
    title: str
    file_key: str
    file_name: str
    file_size_bytes: int | None = None
    mime_type: str | None = None
    is_customer_visible: bool = True


# ------------------------------------------------------------------ #
# OrderService
# ------------------------------------------------------------------ #

class OrderService:
    """
    Core order tracking orchestrator.

    Injected dependencies:
      order_repo     — OrderRepository
      item_repo      — OrderItemRepository
      event_repo     — OrderEventRepository
      doc_repo       — OrderDocumentRepository
      quote_repo     — QuoteRepository (for reading quote on creation)
      quote_item_repo — QuoteItemRepository (for copying items)
      audit_repo     — AuditRepository
    """

    def __init__(
        self,
        order_repo: OrderRepository,
        item_repo: OrderItemRepository,
        event_repo: OrderEventRepository,
        doc_repo: OrderDocumentRepository,
        quote_repo: QuoteRepository,
        quote_item_repo: QuoteItemRepository,
        audit_repo: AuditRepository,
    ) -> None:
        self._orders = order_repo
        self._items = item_repo
        self._events = event_repo
        self._docs = doc_repo
        self._quotes = quote_repo
        self._quote_items = quote_item_repo
        self._audit = audit_repo

    # ------------------------------------------------------------------ #
    # Create order from accepted quote
    # ------------------------------------------------------------------ #

    async def create_from_quote(
        self,
        *,
        actor: CurrentUser,
        quote_id: uuid.UUID,
        customer_po_number: str | None = None,
        delivery_address: str | None = None,
        requested_delivery_date: datetime | None = None,
    ) -> Order:
        """
        Create an Order from an accepted Quote.

        Idempotency rule: if an Order already exists for this quote_id,
        return it without creating a duplicate (raises AlreadyExistsError
        with the existing order_id so the caller can retrieve it).

        Steps:
          1. Verify actor has ORDER_MANAGE
          2. Load the quote — must be ACCEPTED status
          3. Check no existing order for this quote (idempotency)
          4. Generate order reference
          5. Create Order with status PENDING
          6. Copy QuoteItems → OrderItems
          7. Append OrderEvent "order.created"
          8. Audit log
        """
        actor.require(Permission.ORDER_MANAGE)

        # Load quote and validate status
        quote = await self._quotes.get_with_items(quote_id)
        if quote.status != "accepted":
            raise BusinessRuleError(
                f"Orders can only be created from ACCEPTED quotes; "
                f"current quote status: {quote.status!r}",
                details={"quote_id": str(quote_id), "quote_status": quote.status},
            )

        # Idempotency: check for existing order
        existing = await self._orders.get_by_quote(quote_id)
        if existing is not None:
            raise AlreadyExistsError(
                f"An order already exists for quote {quote.reference_number}",
                details={
                    "existing_order_id": str(existing.id),
                    "existing_order_reference": existing.reference_number,
                },
            )

        # Generate reference number
        count = await self._orders.count_all()
        reference = generate_order_reference(count + 1)
        attempts = 0
        while await self._orders.reference_exists(reference):
            attempts += 1
            reference = generate_order_reference(count + 1 + attempts)
            if attempts > 10:
                raise BusinessRuleError("Could not generate a unique order reference")

        # Create Order
        order = await self._orders.create(
            organization_id=quote.organization_id,
            quote_id=quote.id,
            created_by=actor.user_uuid,
            reference_number=reference,
            customer_po_number=customer_po_number,
            status=OrderStatus.PENDING,
            currency=quote.currency,
            subtotal=quote.subtotal,
            tax_amount=quote.tax_amount,
            total=quote.total,
            delivery_address=delivery_address,
            requested_delivery_date=requested_delivery_date,
        )

        # Copy QuoteItems → OrderItems
        quote_items = await self._quote_items.list_for_quote(quote_id)
        for i, qi in enumerate(quote_items):
            await self._items.create(
                order_id=order.id,
                quote_item_id=qi.id,
                product_id=qi.product_id,
                product_description=qi.product_description,
                quantity=qi.quantity,
                quantity_shipped=Decimal("0"),
                unit_of_measure=qi.unit_of_measure,
                unit_price=qi.unit_price,
                line_total=qi.line_total,
                sort_order=qi.sort_order or i,
            )

        # Append creation event (customer-visible)
        await self._events.append_event(
            order_id=order.id,
            event_type=OrderEventType.ORDER_CREATED,
            description=f"Order {reference} created from quote {quote.reference_number}",
            actor_user_id=actor.user_uuid,
            is_customer_visible=True,
            metadata={"quote_reference": quote.reference_number},
        )

        # Audit log
        await self._audit.log(
            action="order.created",
            entity_type="order",
            entity_id=str(order.id),
            actor_user_id=actor.user_uuid,
            actor_role=str(actor.role),
            organization_id=quote.organization_id,
            description=f"Order {reference} created from quote {quote.reference_number}",
            after_state={
                "reference_number": reference,
                "status": OrderStatus.PENDING,
                "quote_id": str(quote_id),
                "item_count": len(quote_items),
                "total": str(order.total),
                "currency": order.currency,
            },
        )

        log.info(
            "order_created",
            order_id=str(order.id),
            reference=reference,
            quote_id=str(quote_id),
            item_count=len(quote_items),
            actor_id=actor.user_id,
        )
        return order

    # ------------------------------------------------------------------ #
    # Update status (IDS internal only)
    # ------------------------------------------------------------------ #

    async def update_status(
        self,
        *,
        actor: CurrentUser,
        order_id: uuid.UUID,
        data: UpdateOrderStatusInput,
    ) -> Order:
        """
        Transition an Order to a new status.

        Validates the transition against the state machine.
        Sets appropriate timestamps (confirmed_at, shipped_at, etc.).
        Appends an immutable OrderEvent for the customer timeline.
        Audit logged.
        """
        actor.require(Permission.ORDER_MANAGE)

        order = await self._orders.get_with_relations(order_id)
        current = OrderStatus(order.status)
        target = OrderStatus(data.new_status)

        if not current.can_transition_to(target):
            raise BusinessRuleError(
                f"Invalid order status transition: {current!r} → {data.new_status!r}",
                details={
                    "current_status": current,
                    "requested_status": data.new_status,
                    "allowed_transitions": sorted(
                        s.value
                        for s in OrderStatus.allowed_transitions().get(current, frozenset())
                    ),
                },
            )

        before_status = order.status
        order.status = target
        now = datetime.now(tz=timezone.utc)

        # Set timestamps per status
        if target == OrderStatus.CONFIRMED:
            order.confirmed_at = now
        elif target == OrderStatus.SHIPPED:
            order.shipped_at = now
        elif target == OrderStatus.DELIVERED:
            order.delivered_at = now
            order.actual_delivery_date = now
        elif target == OrderStatus.CANCELLED:
            order.cancelled_at = now

        # Update optional fields
        if data.internal_notes is not None:
            order.internal_notes = data.internal_notes
        if data.confirmed_delivery_date is not None:
            order.confirmed_delivery_date = data.confirmed_delivery_date
        if data.tracking_number is not None:
            order.tracking_number = data.tracking_number
        if data.carrier is not None:
            order.carrier = data.carrier

        order = await self._orders.save(order)

        # Append timeline event
        event_desc = data.event_description or (
            f"Order status changed: {before_status} → {data.new_status}"
        )
        event_type = _status_to_event_type(target)
        await self._events.append_event(
            order_id=order_id,
            event_type=event_type,
            description=event_desc,
            actor_user_id=actor.user_uuid,
            is_customer_visible=data.is_event_customer_visible,
            metadata={
                "from_status": before_status,
                "to_status": data.new_status,
                "tracking_number": data.tracking_number,
                "carrier": data.carrier,
            },
        )

        # Audit log
        await self._audit.log(
            action="order.status_changed",
            entity_type="order",
            entity_id=str(order_id),
            actor_user_id=actor.user_uuid,
            actor_role=str(actor.role),
            organization_id=order.organization_id,
            description=f"Order {order.reference_number}: {before_status} → {data.new_status}",
            before_state={"status": before_status},
            after_state={
                "status": data.new_status,
                "tracking_number": data.tracking_number,
                # 🔴 internal_notes never in audit after_state
            },
        )

        log.info(
            "order_status_changed",
            order_id=str(order_id),
            from_status=before_status,
            to_status=data.new_status,
            actor_id=actor.user_id,
        )
        return order

    # ------------------------------------------------------------------ #
    # Set ERP reference (IDS internal — Celery hook)
    # ------------------------------------------------------------------ #

    async def set_erp_reference(
        self,
        *,
        actor: CurrentUser,
        order_id: uuid.UUID,
        erp_order_id: str,
        erp_sync_status: str = "synced",
    ) -> Order:
        """
        Record the external ERP order reference after successful sync.
        Called by Celery tasks or IDS admin manually.
        Requires ORDER_MANAGE.
        """
        actor.require(Permission.ORDER_MANAGE)

        order = await self._orders.get_with_relations(order_id)
        before_erp_id = order.erp_order_id

        order.erp_order_id = erp_order_id
        order.erp_synced_at = datetime.now(tz=timezone.utc)
        order.erp_sync_status = erp_sync_status
        order = await self._orders.save(order)

        await self._events.append_event(
            order_id=order_id,
            event_type=OrderEventType.ERP_SYNCED,
            description=f"ERP order reference set: {erp_order_id}",
            actor_user_id=actor.user_uuid,
            is_customer_visible=False,  # ERP sync is internal
            metadata={"erp_order_id": erp_order_id, "erp_sync_status": erp_sync_status},
        )

        await self._audit.log(
            action="order.erp_reference_set",
            entity_type="order",
            entity_id=str(order_id),
            actor_user_id=actor.user_uuid,
            actor_role=str(actor.role),
            organization_id=order.organization_id,
            description=f"ERP order ID set: {erp_order_id}",
            before_state={"erp_order_id": before_erp_id},
            after_state={"erp_order_id": erp_order_id, "erp_sync_status": erp_sync_status},
        )

        log.info("order_erp_reference_set", order_id=str(order_id), erp_order_id=erp_order_id)
        return order

    # ------------------------------------------------------------------ #
    # Attach document
    # ------------------------------------------------------------------ #

    async def attach_document(
        self,
        *,
        actor: CurrentUser,
        order_id: uuid.UUID,
        data: AttachOrderDocumentInput,
    ) -> OrderDocument:
        """
        Attach a delivery note, invoice, or packing list to an order.

        Requires ORDER_MANAGE (IDS internal only).
        is_customer_visible controls whether the customer can see the document.
        """
        actor.require(Permission.ORDER_MANAGE)

        order = await self._orders.get_with_relations(order_id)

        doc = await self._doc_create(
            order_id=order_id,
            data=data,
            actor=actor,
        )

        await self._events.append_event(
            order_id=order_id,
            event_type=OrderEventType.DOCUMENT_ATTACHED,
            description=f"Document attached: {data.title} ({data.document_type})",
            actor_user_id=actor.user_uuid,
            is_customer_visible=data.is_customer_visible,
            metadata={"document_type": data.document_type, "file_name": data.file_name},
        )

        await self._audit.log(
            action="order.document_attached",
            entity_type="order",
            entity_id=str(order_id),
            actor_user_id=actor.user_uuid,
            actor_role=str(actor.role),
            organization_id=order.organization_id,
            description=f"Document '{data.title}' attached to order {order.reference_number}",
            after_state={
                "document_id": str(doc.id),
                "document_type": data.document_type,
                "is_customer_visible": data.is_customer_visible,
            },
        )

        log.info("order_document_attached", order_id=str(order_id), doc_id=str(doc.id))
        return doc

    async def _doc_create(
        self,
        order_id: uuid.UUID,
        data: AttachOrderDocumentInput,
        actor: CurrentUser,
    ) -> OrderDocument:
        return await self._docs.create(
            order_id=order_id,
            document_type=data.document_type,
            title=data.title,
            file_key=data.file_key,
            file_name=data.file_name,
            file_size_bytes=data.file_size_bytes,
            mime_type=data.mime_type,
            uploaded_by=actor.user_uuid,
            is_customer_visible=data.is_customer_visible,
        )

    # ------------------------------------------------------------------ #
    # Get / List
    # ------------------------------------------------------------------ #

    async def get_order(
        self,
        *,
        actor: CurrentUser,
        order_id: uuid.UUID,
    ) -> Order:
        """
        Fetch an Order with all relations, enforcing tenant isolation.
        Customers see only their own org's orders.
        """
        if actor.is_customer:
            actor.require(Permission.ORDER_READ_OWN)
            org_id = actor.organization_uuid
            if org_id is None:
                raise PermissionDeniedError("Customer user has no organisation")
            return await self._orders.get_with_relations_for_org(order_id, org_id)
        else:
            actor.require(Permission.ORDER_READ_ALL)
            return await self._orders.get_with_relations(order_id)

    async def list_orders(
        self,
        *,
        actor: CurrentUser,
        status: str | None = None,
        organization_id: uuid.UUID | None = None,
        erp_sync_status: str | None = None,
        limit: int = 25,
        offset: int = 0,
    ) -> tuple[list[Order], int]:
        """List orders with pagination and optional filters."""
        if actor.is_customer:
            actor.require(Permission.ORDER_READ_OWN)
            org_id = actor.organization_uuid
            if org_id is None:
                raise PermissionDeniedError("Customer user has no organisation")
            return await self._orders.list_for_org(
                org_id, status=status, limit=limit, offset=offset
            )
        else:
            actor.require(Permission.ORDER_READ_ALL)
            return await self._orders.list_all_internal(
                status=status,
                organization_id=organization_id,
                erp_sync_status=erp_sync_status,
                limit=limit,
                offset=offset,
            )


# ------------------------------------------------------------------ #
# Helper
# ------------------------------------------------------------------ #

def _status_to_event_type(status: OrderStatus) -> str:
    """Map an OrderStatus to the corresponding event type string."""
    mapping = {
        OrderStatus.CONFIRMED:        OrderEventType.CONFIRMED,
        OrderStatus.PROCESSING:       OrderEventType.PROCESSING,
        OrderStatus.SHIPPED:          OrderEventType.SHIPPED,
        OrderStatus.PARTIALLY_SHIPPED: OrderEventType.PARTIALLY_SHIPPED,
        OrderStatus.DELIVERED:        OrderEventType.DELIVERED,
        OrderStatus.CANCELLED:        OrderEventType.CANCELLED,
    }
    return mapping.get(status, OrderEventType.STATUS_CHANGED)
