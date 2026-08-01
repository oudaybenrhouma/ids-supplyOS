"""
Unit tests for OrderService.

Pure unit tests — no real database.
Uses AsyncMock repositories.

Coverage:
  - generate_order_reference format
  - create_from_quote happy path (copies quote items, creates event)
  - create_from_quote non-accepted quote raises
  - create_from_quote idempotency (existing order raises AlreadyExistsError)
  - create_from_quote reference collision retry
  - create_from_quote customer cannot call
  - update_status happy path (pending→confirmed, sets timestamp, appends event)
  - update_status invalid transition raises BusinessRuleError
  - update_status sets tracking fields
  - update_status customer cannot call
  - update_status audit log never has internal_notes
  - set_erp_reference happy path
  - set_erp_reference customer cannot call
  - attach_document happy path
  - attach_document customer cannot call
  - get_order customer scoped vs IDS unrestricted
  - list_orders customer scoped vs IDS all
  - status transition matrix (all OrderStatus transitions)
  - IDS_WAREHOUSE can manage orders (has ORDER_MANAGE)
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.application.services.order_service import (
    AttachOrderDocumentInput,
    OrderService,
    UpdateOrderStatusInput,
    generate_order_reference,
)
from app.core.dependencies import CurrentUser
from app.core.errors import (
    AlreadyExistsError,
    BusinessRuleError,
    PermissionDeniedError,
)
from app.core.permissions import UserRole
from app.domain.enums import OrderStatus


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


def _now() -> datetime:
    return datetime.now(tz=timezone.utc)


def _make_quote(
    org_id: uuid.UUID | None = None,
    status: str = "accepted",
) -> MagicMock:
    q = MagicMock()
    q.id = uuid.uuid4()
    q.organization_id = org_id or uuid.uuid4()
    q.status = status
    q.reference_number = "QT-202607-00001"
    q.currency = "TND"
    q.subtotal = Decimal("1000.0000")
    q.tax_amount = Decimal("190.0000")
    q.total = Decimal("1190.0000")
    q.items = []
    return q


def _make_quote_item(quote_id: uuid.UUID | None = None) -> MagicMock:
    qi = MagicMock()
    qi.id = uuid.uuid4()
    qi.quote_id = quote_id or uuid.uuid4()
    qi.product_id = None
    qi.product_description = "Valve DN50"
    qi.quantity = Decimal("10")
    qi.unit_of_measure = "pcs"
    qi.unit_price = Decimal("100.0000")
    qi.line_total = Decimal("1000.0000")
    qi.sort_order = 0
    return qi


def _make_order(
    org_id: uuid.UUID | None = None,
    status: str = OrderStatus.PENDING,
) -> MagicMock:
    o = MagicMock()
    o.id = uuid.uuid4()
    o.organization_id = org_id or uuid.uuid4()
    o.status = status
    o.reference_number = "ORD-202607-00001"
    o.customer_po_number = None
    o.quote_id = uuid.uuid4()
    o.created_by = uuid.uuid4()
    o.managed_by = None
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
    o.internal_notes = None
    o.erp_order_id = None
    o.erp_synced_at = None
    o.erp_sync_status = None
    o.confirmed_at = None
    o.shipped_at = None
    o.delivered_at = None
    o.cancelled_at = None
    o.items = []
    o.events = []
    o.documents = []
    o.created_at = _now()
    o.updated_at = _now()
    return o


def _make_doc() -> MagicMock:
    d = MagicMock()
    d.id = uuid.uuid4()
    d.document_type = "invoice"
    d.title = "Invoice INV-001"
    d.file_name = "invoice.pdf"
    d.is_customer_visible = True
    d.created_at = _now()
    return d


def _make_service(
    order: MagicMock | None = None,
    quote: MagicMock | None = None,
    existing_order: MagicMock | None = None,
    quote_items: list | None = None,
) -> OrderService:
    _order = order or _make_order()
    _quote = quote or _make_quote()

    order_repo = AsyncMock()
    item_repo = AsyncMock()
    event_repo = AsyncMock()
    doc_repo = AsyncMock()
    quote_repo = AsyncMock()
    quote_item_repo = AsyncMock()
    audit_repo = AsyncMock()

    order_repo.create.return_value = _order
    order_repo.save.return_value = _order
    order_repo.get_with_relations.return_value = _order
    order_repo.get_with_relations_for_org.return_value = _order
    order_repo.get_by_quote.return_value = existing_order  # None = no existing order
    order_repo.count_all.return_value = 0
    order_repo.reference_exists.return_value = False
    order_repo.list_for_org.return_value = ([_order], 1)
    order_repo.list_all_internal.return_value = ([_order], 1)

    item_repo.create.return_value = MagicMock()

    event_repo.append_event.return_value = MagicMock()

    doc_repo.create.return_value = _make_doc()

    quote_repo.get_with_items.return_value = _quote

    _qi = quote_items if quote_items is not None else [_make_quote_item(_quote.id)]
    quote_item_repo.list_for_quote.return_value = _qi

    audit_repo.log.return_value = AsyncMock()

    return OrderService(
        order_repo=order_repo,
        item_repo=item_repo,
        event_repo=event_repo,
        doc_repo=doc_repo,
        quote_repo=quote_repo,
        quote_item_repo=quote_item_repo,
        audit_repo=audit_repo,
    )


# ------------------------------------------------------------------ #
# Reference number tests
# ------------------------------------------------------------------ #

class TestGenerateOrderReference:
    def test_format(self):
        ref = generate_order_reference(1)
        assert ref.startswith("ORD-")
        parts = ref.split("-")
        assert len(parts) == 3
        assert len(parts[1]) == 6   # YYYYMM
        assert parts[2] == "00001"

    def test_padding(self):
        assert generate_order_reference(99999).endswith("99999")
        assert generate_order_reference(1).endswith("00001")


# ------------------------------------------------------------------ #
# create_from_quote tests
# ------------------------------------------------------------------ #

class TestCreateFromQuote:
    @pytest.mark.asyncio
    async def test_happy_path_copies_items(self):
        quote = _make_quote(status="accepted")
        qi1 = _make_quote_item(quote.id)
        qi2 = _make_quote_item(quote.id)
        svc = _make_service(quote=quote, quote_items=[qi1, qi2])
        actor = _user("IDS_MANAGER")

        order = await svc.create_from_quote(actor=actor, quote_id=quote.id)

        assert order is not None
        svc._orders.create.assert_called_once()
        assert svc._items.create.call_count == 2

    @pytest.mark.asyncio
    async def test_create_event_appended(self):
        quote = _make_quote(status="accepted")
        svc = _make_service(quote=quote)
        actor = _user("IDS_WAREHOUSE")

        await svc.create_from_quote(actor=actor, quote_id=quote.id)

        svc._events.append_event.assert_called_once()
        call_kw = svc._events.append_event.call_args.kwargs
        assert call_kw["event_type"] == "order.created"
        assert call_kw["is_customer_visible"] is True

    @pytest.mark.asyncio
    async def test_non_accepted_quote_raises(self):
        quote = _make_quote(status="sent")
        svc = _make_service(quote=quote)
        actor = _user("IDS_MANAGER")

        with pytest.raises(BusinessRuleError, match="ACCEPTED"):
            await svc.create_from_quote(actor=actor, quote_id=quote.id)

    @pytest.mark.asyncio
    async def test_idempotency_raises_if_order_exists(self):
        quote = _make_quote(status="accepted")
        existing = _make_order()
        svc = _make_service(quote=quote, existing_order=existing)
        actor = _user("IDS_MANAGER")

        with pytest.raises(AlreadyExistsError):
            await svc.create_from_quote(actor=actor, quote_id=quote.id)

        svc._orders.create.assert_not_called()

    @pytest.mark.asyncio
    async def test_reference_collision_retry(self):
        quote = _make_quote(status="accepted")
        svc = _make_service(quote=quote)
        svc._orders.reference_exists.side_effect = [True, False]
        actor = _user("IDS_WAREHOUSE")

        await svc.create_from_quote(actor=actor, quote_id=quote.id)
        assert svc._orders.reference_exists.call_count == 2

    @pytest.mark.asyncio
    async def test_customer_cannot_create(self):
        svc = _make_service()
        actor = _user("CUSTOMER_BUYER")

        with pytest.raises(PermissionDeniedError):
            await svc.create_from_quote(actor=actor, quote_id=uuid.uuid4())

    @pytest.mark.asyncio
    async def test_ids_support_cannot_create(self):
        """IDS_SUPPORT lacks ORDER_MANAGE."""
        svc = _make_service()
        actor = _user("IDS_SUPPORT")

        with pytest.raises(PermissionDeniedError):
            await svc.create_from_quote(actor=actor, quote_id=uuid.uuid4())

    @pytest.mark.asyncio
    async def test_ids_warehouse_can_create(self):
        """IDS_WAREHOUSE has ORDER_MANAGE."""
        quote = _make_quote(status="accepted")
        svc = _make_service(quote=quote)
        actor = _user("IDS_WAREHOUSE")

        order = await svc.create_from_quote(actor=actor, quote_id=quote.id)
        assert order is not None

    @pytest.mark.asyncio
    async def test_audit_log_called_with_correct_action(self):
        quote = _make_quote(status="accepted")
        svc = _make_service(quote=quote)
        actor = _user("IDS_MANAGER")

        await svc.create_from_quote(actor=actor, quote_id=quote.id)

        svc._audit.log.assert_called_once()
        call_kw = svc._audit.log.call_args.kwargs
        assert call_kw["action"] == "order.created"
        # internal_notes must never be in after_state
        after = call_kw.get("after_state", {})
        assert "internal_notes" not in after

    @pytest.mark.asyncio
    async def test_empty_quote_items_creates_no_order_items(self):
        quote = _make_quote(status="accepted")
        svc = _make_service(quote=quote, quote_items=[])
        actor = _user("IDS_MANAGER")

        await svc.create_from_quote(actor=actor, quote_id=quote.id)
        svc._items.create.assert_not_called()


# ------------------------------------------------------------------ #
# update_status tests
# ------------------------------------------------------------------ #

class TestUpdateStatus:
    @pytest.mark.asyncio
    async def test_pending_to_confirmed_sets_timestamp(self):
        order = _make_order(status=OrderStatus.PENDING)
        svc = _make_service(order=order)
        actor = _user("IDS_WAREHOUSE")

        await svc.update_status(
            actor=actor,
            order_id=order.id,
            data=UpdateOrderStatusInput(new_status=OrderStatus.CONFIRMED),
        )

        assert order.status == OrderStatus.CONFIRMED
        assert order.confirmed_at is not None

    @pytest.mark.asyncio
    async def test_confirmed_to_processing(self):
        order = _make_order(status=OrderStatus.CONFIRMED)
        svc = _make_service(order=order)
        actor = _user("IDS_WAREHOUSE")

        await svc.update_status(
            actor=actor,
            order_id=order.id,
            data=UpdateOrderStatusInput(new_status=OrderStatus.PROCESSING),
        )
        assert order.status == OrderStatus.PROCESSING

    @pytest.mark.asyncio
    async def test_shipped_sets_shipped_at(self):
        order = _make_order(status=OrderStatus.PROCESSING)
        svc = _make_service(order=order)
        actor = _user("IDS_WAREHOUSE")

        await svc.update_status(
            actor=actor,
            order_id=order.id,
            data=UpdateOrderStatusInput(new_status=OrderStatus.SHIPPED),
        )
        assert order.shipped_at is not None

    @pytest.mark.asyncio
    async def test_delivered_sets_delivered_at(self):
        order = _make_order(status=OrderStatus.SHIPPED)
        svc = _make_service(order=order)
        actor = _user("IDS_WAREHOUSE")

        await svc.update_status(
            actor=actor,
            order_id=order.id,
            data=UpdateOrderStatusInput(new_status=OrderStatus.DELIVERED),
        )
        assert order.delivered_at is not None
        assert order.actual_delivery_date is not None

    @pytest.mark.asyncio
    async def test_cancelled_sets_cancelled_at(self):
        order = _make_order(status=OrderStatus.PENDING)
        svc = _make_service(order=order)
        actor = _user("IDS_MANAGER")

        await svc.update_status(
            actor=actor,
            order_id=order.id,
            data=UpdateOrderStatusInput(new_status=OrderStatus.CANCELLED),
        )
        assert order.cancelled_at is not None

    @pytest.mark.asyncio
    async def test_invalid_transition_raises(self):
        order = _make_order(status=OrderStatus.PENDING)
        svc = _make_service(order=order)
        actor = _user("IDS_WAREHOUSE")

        with pytest.raises(BusinessRuleError, match="Invalid order status transition"):
            await svc.update_status(
                actor=actor,
                order_id=order.id,
                data=UpdateOrderStatusInput(new_status=OrderStatus.DELIVERED),
            )

    @pytest.mark.asyncio
    async def test_skip_step_raises(self):
        """Cannot jump from PENDING directly to SHIPPED."""
        order = _make_order(status=OrderStatus.PENDING)
        svc = _make_service(order=order)
        actor = _user("IDS_WAREHOUSE")

        with pytest.raises(BusinessRuleError):
            await svc.update_status(
                actor=actor,
                order_id=order.id,
                data=UpdateOrderStatusInput(new_status=OrderStatus.SHIPPED),
            )

    @pytest.mark.asyncio
    async def test_tracking_number_saved(self):
        order = _make_order(status=OrderStatus.PROCESSING)
        svc = _make_service(order=order)
        actor = _user("IDS_WAREHOUSE")

        await svc.update_status(
            actor=actor,
            order_id=order.id,
            data=UpdateOrderStatusInput(
                new_status=OrderStatus.SHIPPED,
                tracking_number="TN12345678",
                carrier="DHL",
            ),
        )

        assert order.tracking_number == "TN12345678"
        assert order.carrier == "DHL"

    @pytest.mark.asyncio
    async def test_customer_cannot_update_status(self):
        order = _make_order(status=OrderStatus.PENDING)
        svc = _make_service(order=order)
        actor = _user("CUSTOMER_BUYER")

        with pytest.raises(PermissionDeniedError):
            await svc.update_status(
                actor=actor,
                order_id=order.id,
                data=UpdateOrderStatusInput(new_status=OrderStatus.CONFIRMED),
            )

    @pytest.mark.asyncio
    async def test_event_appended_on_status_change(self):
        order = _make_order(status=OrderStatus.PENDING)
        svc = _make_service(order=order)
        actor = _user("IDS_WAREHOUSE")

        await svc.update_status(
            actor=actor,
            order_id=order.id,
            data=UpdateOrderStatusInput(
                new_status=OrderStatus.CONFIRMED,
                event_description="Confirmed by warehouse team",
                is_event_customer_visible=True,
            ),
        )

        svc._events.append_event.assert_called_once()
        kw = svc._events.append_event.call_args.kwargs
        assert kw["is_customer_visible"] is True
        assert kw["description"] == "Confirmed by warehouse team"

    @pytest.mark.asyncio
    async def test_audit_log_no_internal_notes(self):
        order = _make_order(status=OrderStatus.PENDING)
        svc = _make_service(order=order)
        actor = _user("IDS_WAREHOUSE")

        await svc.update_status(
            actor=actor,
            order_id=order.id,
            data=UpdateOrderStatusInput(
                new_status=OrderStatus.CONFIRMED,
                internal_notes="SECRET SUPPLIER INFO",
            ),
        )

        # internal_notes saved to order
        assert order.internal_notes == "SECRET SUPPLIER INFO"
        # but never in audit log after_state
        call_kw = svc._audit.log.call_args.kwargs
        after = call_kw.get("after_state", {})
        assert "internal_notes" not in after
        assert "SECRET" not in str(after)

    @pytest.mark.asyncio
    async def test_terminal_to_any_raises(self):
        """DELIVERED is terminal — cannot transition to any status."""
        order = _make_order(status=OrderStatus.DELIVERED)
        svc = _make_service(order=order)
        actor = _user("IDS_ADMIN")

        with pytest.raises(BusinessRuleError):
            await svc.update_status(
                actor=actor,
                order_id=order.id,
                data=UpdateOrderStatusInput(new_status=OrderStatus.PROCESSING),
            )


# ------------------------------------------------------------------ #
# set_erp_reference tests
# ------------------------------------------------------------------ #

class TestSetERPReference:
    @pytest.mark.asyncio
    async def test_sets_erp_fields(self):
        order = _make_order()
        svc = _make_service(order=order)
        actor = _user("IDS_MANAGER")

        await svc.set_erp_reference(
            actor=actor,
            order_id=order.id,
            erp_order_id="ERP-2026-0001",
            erp_sync_status="synced",
        )

        assert order.erp_order_id == "ERP-2026-0001"
        assert order.erp_sync_status == "synced"
        assert order.erp_synced_at is not None

    @pytest.mark.asyncio
    async def test_erp_event_is_not_customer_visible(self):
        order = _make_order()
        svc = _make_service(order=order)
        actor = _user("IDS_MANAGER")

        await svc.set_erp_reference(
            actor=actor,
            order_id=order.id,
            erp_order_id="ERP-001",
        )

        kw = svc._events.append_event.call_args.kwargs
        assert kw["is_customer_visible"] is False

    @pytest.mark.asyncio
    async def test_customer_cannot_set_erp(self):
        svc = _make_service()
        actor = _user("CUSTOMER_ADMIN")

        with pytest.raises(PermissionDeniedError):
            await svc.set_erp_reference(
                actor=actor,
                order_id=uuid.uuid4(),
                erp_order_id="ERP-001",
            )

    @pytest.mark.asyncio
    async def test_audit_log_includes_erp_id(self):
        order = _make_order()
        svc = _make_service(order=order)
        actor = _user("IDS_ADMIN")

        await svc.set_erp_reference(
            actor=actor,
            order_id=order.id,
            erp_order_id="ERP-2026-999",
        )

        kw = svc._audit.log.call_args.kwargs
        assert kw["action"] == "order.erp_reference_set"
        assert "ERP-2026-999" in str(kw.get("after_state", {}))


# ------------------------------------------------------------------ #
# attach_document tests
# ------------------------------------------------------------------ #

class TestAttachDocument:
    @pytest.mark.asyncio
    async def test_attach_invoice_customer_visible(self):
        order = _make_order()
        svc = _make_service(order=order)
        actor = _user("IDS_WAREHOUSE")

        doc = await svc.attach_document(
            actor=actor,
            order_id=order.id,
            data=AttachOrderDocumentInput(
                document_type="invoice",
                title="Invoice INV-001",
                file_key="global/orders/ord-id/uuid_invoice.pdf",
                file_name="invoice.pdf",
                is_customer_visible=True,
            ),
        )

        assert doc is not None
        svc._docs.create.assert_called_once()
        svc._events.append_event.assert_called_once()

    @pytest.mark.asyncio
    async def test_attach_internal_doc_not_customer_visible(self):
        order = _make_order()
        svc = _make_service(order=order)
        actor = _user("IDS_WAREHOUSE")

        await svc.attach_document(
            actor=actor,
            order_id=order.id,
            data=AttachOrderDocumentInput(
                document_type="delivery_note",
                title="Internal Packing Slip",
                file_key="global/orders/ord/uuid_slip.pdf",
                file_name="slip.pdf",
                is_customer_visible=False,
            ),
        )

        # Event should also be internal
        kw = svc._events.append_event.call_args.kwargs
        assert kw["is_customer_visible"] is False

    @pytest.mark.asyncio
    async def test_customer_cannot_attach(self):
        svc = _make_service()
        actor = _user("CUSTOMER_ADMIN")

        with pytest.raises(PermissionDeniedError):
            await svc.attach_document(
                actor=actor,
                order_id=uuid.uuid4(),
                data=AttachOrderDocumentInput(
                    document_type="invoice",
                    title="X",
                    file_key="k",
                    file_name="f.pdf",
                ),
            )

    @pytest.mark.asyncio
    async def test_audit_log_on_attach(self):
        order = _make_order()
        svc = _make_service(order=order)
        actor = _user("IDS_WAREHOUSE")

        await svc.attach_document(
            actor=actor,
            order_id=order.id,
            data=AttachOrderDocumentInput(
                document_type="invoice",
                title="Invoice",
                file_key="k",
                file_name="inv.pdf",
            ),
        )

        kw = svc._audit.log.call_args.kwargs
        assert kw["action"] == "order.document_attached"


# ------------------------------------------------------------------ #
# get_order / list_orders tests
# ------------------------------------------------------------------ #

class TestGetList:
    @pytest.mark.asyncio
    async def test_customer_get_scoped(self):
        org_id = uuid.uuid4()
        order = _make_order(org_id=org_id)
        svc = _make_service(order=order)
        actor = _user("CUSTOMER_BUYER", org_id=str(org_id))

        await svc.get_order(actor=actor, order_id=order.id)
        svc._orders.get_with_relations_for_org.assert_called_once_with(order.id, org_id)

    @pytest.mark.asyncio
    async def test_ids_get_unrestricted(self):
        order = _make_order()
        svc = _make_service(order=order)
        actor = _user("IDS_SALES")

        await svc.get_order(actor=actor, order_id=order.id)
        svc._orders.get_with_relations.assert_called_once_with(order.id)

    @pytest.mark.asyncio
    async def test_customer_list_scoped(self):
        org_id = uuid.uuid4()
        order = _make_order(org_id=org_id)
        svc = _make_service(order=order)
        actor = _user("CUSTOMER_BUYER", org_id=str(org_id))

        items, total = await svc.list_orders(actor=actor)
        svc._orders.list_for_org.assert_called_once()
        args = svc._orders.list_for_org.call_args
        assert args.args[0] == org_id

    @pytest.mark.asyncio
    async def test_ids_list_all(self):
        svc = _make_service()
        actor = _user("IDS_WAREHOUSE")

        items, total = await svc.list_orders(actor=actor, status="pending")
        svc._orders.list_all_internal.assert_called_once()
        assert svc._orders.list_for_org.call_count == 0

    @pytest.mark.asyncio
    async def test_ids_list_erp_filter(self):
        svc = _make_service()
        actor = _user("IDS_MANAGER")

        await svc.list_orders(actor=actor, erp_sync_status="failed")
        kw = svc._orders.list_all_internal.call_args.kwargs
        assert kw["erp_sync_status"] == "failed"


# ------------------------------------------------------------------ #
# Status transition matrix tests
# ------------------------------------------------------------------ #

class TestOrderStatusTransitions:
    def test_pending_to_confirmed(self):
        assert OrderStatus.PENDING.can_transition_to(OrderStatus.CONFIRMED)

    def test_pending_to_cancelled(self):
        assert OrderStatus.PENDING.can_transition_to(OrderStatus.CANCELLED)

    def test_pending_cannot_go_to_shipped(self):
        assert not OrderStatus.PENDING.can_transition_to(OrderStatus.SHIPPED)

    def test_confirmed_to_processing(self):
        assert OrderStatus.CONFIRMED.can_transition_to(OrderStatus.PROCESSING)

    def test_confirmed_to_cancelled(self):
        assert OrderStatus.CONFIRMED.can_transition_to(OrderStatus.CANCELLED)

    def test_processing_to_partially_shipped(self):
        assert OrderStatus.PROCESSING.can_transition_to(OrderStatus.PARTIALLY_SHIPPED)

    def test_processing_to_shipped(self):
        assert OrderStatus.PROCESSING.can_transition_to(OrderStatus.SHIPPED)

    def test_processing_to_cancelled(self):
        assert OrderStatus.PROCESSING.can_transition_to(OrderStatus.CANCELLED)

    def test_partially_shipped_to_shipped(self):
        assert OrderStatus.PARTIALLY_SHIPPED.can_transition_to(OrderStatus.SHIPPED)

    def test_partially_shipped_to_delivered(self):
        assert OrderStatus.PARTIALLY_SHIPPED.can_transition_to(OrderStatus.DELIVERED)

    def test_shipped_to_delivered(self):
        assert OrderStatus.SHIPPED.can_transition_to(OrderStatus.DELIVERED)

    def test_delivered_is_terminal(self):
        for s in OrderStatus:
            assert not OrderStatus.DELIVERED.can_transition_to(s)

    def test_cancelled_is_terminal(self):
        for s in OrderStatus:
            assert not OrderStatus.CANCELLED.can_transition_to(s)
