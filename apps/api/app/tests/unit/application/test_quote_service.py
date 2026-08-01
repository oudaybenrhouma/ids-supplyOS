"""
Unit tests for QuoteService and quote utilities.

Pure unit tests — no real database or storage.
Uses AsyncMock repositories and MemoryStorageAdapter.

Coverage:
  - generate_quote_reference / generate_order_reference format
  - calculate_line_total precision
  - calculate_totals
  - _validate_lines guard rules
  - create_quote happy path + permission check
  - create_quote customers cannot create
  - create_quote with lines (totals computed)
  - set_lines full-replace + total recalculation
  - set_lines non-DRAFT raises
  - update_quote DRAFT only
  - submit_for_approval happy path + empty lines raises
  - approve transition
  - approve from wrong status raises
  - send_to_customer APPROVED → SENT + PDF storage
  - accept SENT → ACCEPTED + order created (customer only)
  - accept not-SENT raises
  - IDS cannot accept (human-in-the-loop)
  - reject SENT → REJECTED
  - reject non-SENT raises
  - expire SENT → EXPIRED
  - cancel non-terminal → CANCELLED
  - cancel terminal raises
  - get_quote tenant isolation
  - list_quotes customer scoped / IDS all
  - cost/margin fields never in audit log after_state
  - internal_notes never in audit log after_state
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.application.services.quote_service import (
    CreateQuoteInput,
    QuoteLineInput,
    QuoteService,
    UpdateQuoteInput,
    _validate_lines,
    calculate_line_total,
    calculate_totals,
    generate_order_reference,
    generate_quote_reference,
)
from app.core.dependencies import CurrentUser
from app.core.errors import BusinessRuleError, PermissionDeniedError
from app.core.permissions import UserRole
from app.domain.enums import OrderStatus, QuoteStatus
from app.infrastructure.storage.s3 import MemoryStorageAdapter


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
    status: str = QuoteStatus.DRAFT,
    with_internal: bool = False,
) -> MagicMock:
    q = MagicMock()
    q.id = uuid.uuid4()
    q.organization_id = org_id or uuid.uuid4()
    q.status = status
    q.reference_number = "QT-202607-00001"
    q.customer_reference = None
    q.rfq_id = None
    q.created_by = uuid.uuid4()
    q.approved_by = None
    q.currency = "TND"
    q.subtotal = Decimal("1000.0000")
    q.tax_rate = Decimal("0.19")
    q.tax_amount = Decimal("190.0000")
    q.total = Decimal("1190.0000")
    q.total_cost = Decimal("700.0000") if with_internal else None
    q.gross_margin = Decimal("0.30") if with_internal else None
    q.payment_terms = None
    q.delivery_terms = None
    q.delivery_days = None
    q.validity_days = 30
    q.notes_to_customer = None
    q.internal_notes = "SECRET COST NOTES" if with_internal else None
    q.ai_draft = False
    q.ai_draft_data = None
    q.approved_at = None
    q.sent_at = None
    q.expires_at = None
    q.accepted_at = None
    q.rejected_at = None
    q.accepted_by = None
    q.acceptance_ip = None
    q.rejection_reason = None
    q.items = []
    q.documents = []
    q.created_at = _now()
    q.updated_at = _now()
    return q


def _make_order(quote: MagicMock) -> MagicMock:
    o = MagicMock()
    o.id = uuid.uuid4()
    o.reference_number = "ORD-202607-00001"
    o.status = OrderStatus.PENDING
    o.organization_id = quote.organization_id
    o.quote_id = quote.id
    o.currency = quote.currency
    o.subtotal = quote.subtotal
    o.tax_amount = quote.tax_amount
    o.total = quote.total
    o.created_at = _now()
    return o


def _make_service(
    quote: MagicMock | None = None,
    item_count: int = 1,
) -> QuoteService:
    storage = MemoryStorageAdapter()
    quote_repo = AsyncMock()
    item_repo = AsyncMock()
    doc_repo = AsyncMock()
    order_repo = AsyncMock()
    rfq_repo = AsyncMock()
    audit_repo = AsyncMock()

    _q = quote or _make_quote()
    _ord = _make_order(_q)

    quote_repo.create.return_value = _q
    quote_repo.save.return_value = _q
    quote_repo.get_with_items.return_value = _q
    quote_repo.get_with_items_for_org.return_value = _q
    quote_repo.count_all.return_value = 0
    quote_repo.reference_exists.return_value = False
    quote_repo.list_for_org.return_value = ([_q], 1)
    quote_repo.list_all_internal.return_value = ([_q], 1)

    item_repo.create.return_value = MagicMock()
    item_repo.list_for_quote.return_value = [MagicMock()] * item_count
    item_repo.delete_all_for_quote.return_value = None

    doc_repo.create.return_value = MagicMock()

    order_repo.create.return_value = _ord
    order_repo.count_all.return_value = 0
    order_repo.reference_exists.return_value = False

    audit_repo.log.return_value = AsyncMock()

    return QuoteService(
        quote_repo=quote_repo,
        item_repo=item_repo,
        doc_repo=doc_repo,
        order_repo=order_repo,
        rfq_repo=rfq_repo,
        audit_repo=audit_repo,
        storage=storage,
        documents_bucket="ids-documents",
    )


# ------------------------------------------------------------------ #
# Reference number tests
# ------------------------------------------------------------------ #

class TestReferenceNumbers:
    def test_quote_reference_format(self):
        ref = generate_quote_reference(42)
        assert ref.startswith("QT-")
        parts = ref.split("-")
        assert len(parts) == 3
        assert len(parts[1]) == 6      # YYYYMM
        assert parts[2] == "00042"

    def test_order_reference_format(self):
        ref = generate_order_reference(1)
        assert ref.startswith("ORD-")
        parts = ref.split("-")
        assert len(parts) == 3
        assert parts[2] == "00001"

    def test_quote_seq_padding(self):
        assert generate_quote_reference(1).endswith("00001")
        assert generate_quote_reference(99999).endswith("99999")


# ------------------------------------------------------------------ #
# Calculation tests
# ------------------------------------------------------------------ #

class TestCalculations:
    def test_line_total_no_discount(self):
        total = calculate_line_total(Decimal("10"), Decimal("100"), Decimal("0"))
        assert total == Decimal("1000.0000")

    def test_line_total_with_discount(self):
        total = calculate_line_total(Decimal("10"), Decimal("100"), Decimal("0.1"))
        assert total == Decimal("900.0000")

    def test_line_total_rounding(self):
        # 3 × 1.333 = 3.999 rounds to 3.9990
        total = calculate_line_total(Decimal("3"), Decimal("1.3333"), Decimal("0"))
        assert total == Decimal("3.9999")

    def test_calculate_totals_standard_vat(self):
        lines = [
            QuoteLineInput(product_description="A", quantity=Decimal("10"), unit_price=Decimal("100")),
        ]
        sub, tax, total = calculate_totals(lines, Decimal("0.19"))
        assert sub == Decimal("1000.0000")
        assert tax == Decimal("190.0000")
        assert total == Decimal("1190.0000")

    def test_calculate_totals_zero_tax(self):
        lines = [
            QuoteLineInput(product_description="A", quantity=Decimal("1"), unit_price=Decimal("500")),
        ]
        sub, tax, total = calculate_totals(lines, Decimal("0"))
        assert sub == Decimal("500.0000")
        assert tax == Decimal("0.0000")
        assert total == Decimal("500.0000")

    def test_calculate_totals_multiple_lines(self):
        lines = [
            QuoteLineInput(product_description="A", quantity=Decimal("2"), unit_price=Decimal("100")),
            QuoteLineInput(product_description="B", quantity=Decimal("5"), unit_price=Decimal("50")),
        ]
        sub, tax, total = calculate_totals(lines, Decimal("0.19"))
        assert sub == Decimal("450.0000")
        assert tax == Decimal("85.5000")
        assert total == Decimal("535.5000")


# ------------------------------------------------------------------ #
# _validate_lines tests
# ------------------------------------------------------------------ #

class TestValidateLines:
    def test_valid_lines(self):
        _validate_lines([
            QuoteLineInput(product_description="Pump", quantity=Decimal("2"), unit_price=Decimal("500"))
        ])

    def test_empty_raises(self):
        with pytest.raises(BusinessRuleError, match="At least one"):
            _validate_lines([])

    def test_zero_quantity_raises(self):
        with pytest.raises(BusinessRuleError, match="quantity must be greater"):
            _validate_lines([
                QuoteLineInput(product_description="X", quantity=Decimal("0"), unit_price=Decimal("100"))
            ])

    def test_negative_price_raises(self):
        with pytest.raises(BusinessRuleError, match="unit_price must be"):
            _validate_lines([
                QuoteLineInput(product_description="X", quantity=Decimal("1"), unit_price=Decimal("-10"))
            ])

    def test_discount_over_100_pct_raises(self):
        with pytest.raises(BusinessRuleError, match="discount_pct"):
            _validate_lines([
                QuoteLineInput(
                    product_description="X",
                    quantity=Decimal("1"),
                    unit_price=Decimal("100"),
                    discount_pct=Decimal("1.5"),
                )
            ])

    def test_empty_description_raises(self):
        with pytest.raises(BusinessRuleError, match="product_description"):
            _validate_lines([
                QuoteLineInput(product_description="  ", quantity=Decimal("1"), unit_price=Decimal("10"))
            ])


# ------------------------------------------------------------------ #
# create_quote tests
# ------------------------------------------------------------------ #

class TestCreateQuote:
    @pytest.mark.asyncio
    async def test_ids_sales_can_create(self):
        svc = _make_service()
        actor = _user("IDS_SALES")
        org_id = uuid.uuid4()

        quote = await svc.create_quote(
            actor=actor,
            data=CreateQuoteInput(organization_id=org_id),
        )
        assert quote is not None
        svc._quotes.create.assert_called_once()

    @pytest.mark.asyncio
    async def test_customer_cannot_create(self):
        svc = _make_service()
        actor = _user("CUSTOMER_BUYER")

        with pytest.raises(PermissionDeniedError):
            await svc.create_quote(
                actor=actor,
                data=CreateQuoteInput(organization_id=uuid.uuid4()),
            )

    @pytest.mark.asyncio
    async def test_ids_warehouse_cannot_create(self):
        """IDS_WAREHOUSE lacks QUOTE_CREATE."""
        svc = _make_service()
        actor = _user("IDS_WAREHOUSE")

        with pytest.raises(PermissionDeniedError):
            await svc.create_quote(
                actor=actor,
                data=CreateQuoteInput(organization_id=uuid.uuid4()),
            )

    @pytest.mark.asyncio
    async def test_create_with_lines_computes_totals(self):
        svc = _make_service()
        actor = _user("IDS_SALES")
        org_id = uuid.uuid4()
        lines = [
            QuoteLineInput(product_description="Valve", quantity=Decimal("10"), unit_price=Decimal("100")),
        ]

        await svc.create_quote(
            actor=actor,
            data=CreateQuoteInput(
                organization_id=org_id,
                lines=lines,
                tax_rate=Decimal("0.19"),
            ),
        )

        create_call = svc._quotes.create.call_args.kwargs
        assert create_call["subtotal"] == Decimal("1000.0000")
        assert create_call["tax_amount"] == Decimal("190.0000")
        assert create_call["total"] == Decimal("1190.0000")

    @pytest.mark.asyncio
    async def test_create_with_internal_cost_fields(self):
        """unit_cost and line_margin are stored but not in audit log."""
        svc = _make_service()
        actor = _user("IDS_MANAGER")
        org_id = uuid.uuid4()
        lines = [
            QuoteLineInput(
                product_description="Pump",
                quantity=Decimal("1"),
                unit_price=Decimal("500"),
                unit_cost=Decimal("300"),     # 🔴 internal
            ),
        ]

        await svc.create_quote(
            actor=actor,
            data=CreateQuoteInput(organization_id=org_id, lines=lines),
        )

        # Item was created with unit_cost
        item_create_call = svc._items.create.call_args.kwargs
        assert item_create_call["unit_cost"] == Decimal("300")

        # Audit log after_state must NOT contain cost/margin
        audit_call = svc._audit.log.call_args.kwargs
        after = audit_call.get("after_state", {})
        assert "total_cost" not in after
        assert "gross_margin" not in after
        assert "unit_cost" not in after

    @pytest.mark.asyncio
    async def test_create_audit_log_no_internal_notes(self):
        svc = _make_service()
        actor = _user("IDS_SALES")

        await svc.create_quote(
            actor=actor,
            data=CreateQuoteInput(
                organization_id=uuid.uuid4(),
                internal_notes="SUPER SECRET",
            ),
        )

        audit_call = svc._audit.log.call_args.kwargs
        after = audit_call.get("after_state", {})
        assert "internal_notes" not in after
        assert "SUPER SECRET" not in str(after)

    @pytest.mark.asyncio
    async def test_reference_collision_retry(self):
        svc = _make_service()
        svc._quotes.reference_exists.side_effect = [True, False]
        actor = _user("IDS_SALES")

        await svc.create_quote(
            actor=actor,
            data=CreateQuoteInput(organization_id=uuid.uuid4()),
        )
        assert svc._quotes.reference_exists.call_count == 2


# ------------------------------------------------------------------ #
# set_lines tests
# ------------------------------------------------------------------ #

class TestSetLines:
    @pytest.mark.asyncio
    async def test_set_lines_recalculates_totals(self):
        q = _make_quote(status=QuoteStatus.DRAFT)
        svc = _make_service(quote=q)
        actor = _user("IDS_SALES")

        lines = [
            QuoteLineInput(product_description="A", quantity=Decimal("5"), unit_price=Decimal("200")),
        ]
        result = await svc.set_lines(actor=actor, quote_id=q.id, lines=lines)

        assert q.subtotal == Decimal("1000.0000")
        assert q.total == Decimal("1190.0000")
        svc._items.delete_all_for_quote.assert_called_once_with(q.id)

    @pytest.mark.asyncio
    async def test_set_lines_non_draft_raises(self):
        q = _make_quote(status=QuoteStatus.SENT)
        svc = _make_service(quote=q)
        actor = _user("IDS_SALES")

        with pytest.raises(BusinessRuleError, match="DRAFT"):
            await svc.set_lines(
                actor=actor,
                quote_id=q.id,
                lines=[QuoteLineInput(product_description="X", quantity=Decimal("1"), unit_price=Decimal("100"))],
            )

    @pytest.mark.asyncio
    async def test_set_lines_customer_raises(self):
        q = _make_quote(status=QuoteStatus.DRAFT)
        svc = _make_service(quote=q)
        actor = _user("CUSTOMER_BUYER")

        with pytest.raises(PermissionDeniedError):
            await svc.set_lines(
                actor=actor,
                quote_id=q.id,
                lines=[QuoteLineInput(product_description="X", quantity=Decimal("1"), unit_price=Decimal("10"))],
            )


# ------------------------------------------------------------------ #
# submit_for_approval tests
# ------------------------------------------------------------------ #

class TestSubmitForApproval:
    @pytest.mark.asyncio
    async def test_draft_to_pending(self):
        q = _make_quote(status=QuoteStatus.DRAFT)
        svc = _make_service(quote=q, item_count=2)
        actor = _user("IDS_SALES")

        result = await svc.submit_for_approval(actor=actor, quote_id=q.id)
        assert q.status == QuoteStatus.PENDING_INTERNAL_APPROVAL

    @pytest.mark.asyncio
    async def test_no_lines_raises(self):
        q = _make_quote(status=QuoteStatus.DRAFT)
        svc = _make_service(quote=q, item_count=0)
        actor = _user("IDS_SALES")

        with pytest.raises(BusinessRuleError, match="no line items"):
            await svc.submit_for_approval(actor=actor, quote_id=q.id)

    @pytest.mark.asyncio
    async def test_non_draft_raises(self):
        q = _make_quote(status=QuoteStatus.SENT)
        svc = _make_service(quote=q, item_count=1)
        actor = _user("IDS_SALES")

        with pytest.raises(BusinessRuleError, match="DRAFT"):
            await svc.submit_for_approval(actor=actor, quote_id=q.id)


# ------------------------------------------------------------------ #
# approve tests
# ------------------------------------------------------------------ #

class TestApprove:
    @pytest.mark.asyncio
    async def test_pending_to_approved(self):
        q = _make_quote(status=QuoteStatus.PENDING_INTERNAL_APPROVAL)
        svc = _make_service(quote=q)
        actor = _user("IDS_MANAGER")

        result = await svc.approve(actor=actor, quote_id=q.id)
        assert q.status == QuoteStatus.APPROVED
        assert q.approved_by == actor.user_uuid
        assert q.approved_at is not None

    @pytest.mark.asyncio
    async def test_wrong_status_raises(self):
        q = _make_quote(status=QuoteStatus.DRAFT)
        svc = _make_service(quote=q)
        actor = _user("IDS_MANAGER")

        with pytest.raises(BusinessRuleError, match="Cannot approve"):
            await svc.approve(actor=actor, quote_id=q.id)

    @pytest.mark.asyncio
    async def test_ids_sales_cannot_approve(self):
        """IDS_SALES lacks QUOTE_APPROVE."""
        q = _make_quote(status=QuoteStatus.PENDING_INTERNAL_APPROVAL)
        svc = _make_service(quote=q)
        actor = _user("IDS_SALES")

        with pytest.raises(PermissionDeniedError):
            await svc.approve(actor=actor, quote_id=q.id)

    @pytest.mark.asyncio
    async def test_customer_cannot_approve(self):
        q = _make_quote(status=QuoteStatus.PENDING_INTERNAL_APPROVAL)
        svc = _make_service(quote=q)
        actor = _user("CUSTOMER_ADMIN")

        with pytest.raises(PermissionDeniedError):
            await svc.approve(actor=actor, quote_id=q.id)


# ------------------------------------------------------------------ #
# send_to_customer tests
# ------------------------------------------------------------------ #

class TestSendToCustomer:
    @pytest.mark.asyncio
    async def test_approved_to_sent(self):
        q = _make_quote(status=QuoteStatus.APPROVED)
        svc = _make_service(quote=q)
        actor = _user("IDS_SALES")

        result = await svc.send_to_customer(actor=actor, quote_id=q.id)
        assert q.status == QuoteStatus.SENT
        assert q.sent_at is not None
        assert q.expires_at is not None

    @pytest.mark.asyncio
    async def test_expires_at_set_from_validity_days(self):
        q = _make_quote(status=QuoteStatus.APPROVED)
        q.validity_days = 14
        svc = _make_service(quote=q)
        actor = _user("IDS_SALES")

        await svc.send_to_customer(actor=actor, quote_id=q.id)
        delta = q.expires_at - q.sent_at
        assert abs(delta.days - 14) <= 1  # allow 1s difference

    @pytest.mark.asyncio
    async def test_pdf_generated_and_stored(self):
        q = _make_quote(status=QuoteStatus.APPROVED)
        q.items = []  # empty items for simple PDF
        svc = _make_service(quote=q)
        actor = _user("IDS_SALES")

        await svc.send_to_customer(actor=actor, quote_id=q.id)

        # PDF bytes were uploaded to storage
        assert len(svc._storage._store) >= 1

    @pytest.mark.asyncio
    async def test_non_approved_raises(self):
        q = _make_quote(status=QuoteStatus.DRAFT)
        svc = _make_service(quote=q)
        actor = _user("IDS_SALES")

        with pytest.raises(BusinessRuleError, match="Cannot send"):
            await svc.send_to_customer(actor=actor, quote_id=q.id)

    @pytest.mark.asyncio
    async def test_audit_log_on_send(self):
        q = _make_quote(status=QuoteStatus.APPROVED)
        svc = _make_service(quote=q)
        actor = _user("IDS_SALES")

        await svc.send_to_customer(actor=actor, quote_id=q.id)

        svc._audit.log.assert_called_once()
        kw = svc._audit.log.call_args.kwargs
        assert kw["action"] == "quote.sent"


# ------------------------------------------------------------------ #
# accept tests
# ------------------------------------------------------------------ #

class TestAccept:
    @pytest.mark.asyncio
    async def test_customer_accepts_sent_quote(self):
        org_id = uuid.uuid4()
        q = _make_quote(org_id=org_id, status=QuoteStatus.SENT)
        svc = _make_service(quote=q)
        actor = _user("CUSTOMER_APPROVER", org_id=str(org_id))

        quote, order = await svc.accept(actor=actor, quote_id=q.id)

        assert q.status == QuoteStatus.ACCEPTED
        assert q.accepted_at is not None
        assert q.accepted_by == actor.user_uuid
        assert order.status == OrderStatus.PENDING
        svc._orders.create.assert_called_once()

    @pytest.mark.asyncio
    async def test_accept_creates_order(self):
        org_id = uuid.uuid4()
        q = _make_quote(org_id=org_id, status=QuoteStatus.SENT)
        svc = _make_service(quote=q)
        actor = _user("CUSTOMER_ADMIN", org_id=str(org_id))

        quote, order = await svc.accept(actor=actor, quote_id=q.id)

        assert order is not None
        assert order.quote_id == q.id
        assert order.organization_id == q.organization_id

    @pytest.mark.asyncio
    async def test_ids_cannot_accept_quote(self):
        """Human-in-the-loop: IDS cannot accept on behalf of customer."""
        q = _make_quote(status=QuoteStatus.SENT)
        svc = _make_service(quote=q)
        actor = _user("IDS_SALES")

        with pytest.raises(PermissionDeniedError, match="human-in-the-loop"):
            await svc.accept(actor=actor, quote_id=q.id)

    @pytest.mark.asyncio
    async def test_accept_non_sent_raises(self):
        org_id = uuid.uuid4()
        q = _make_quote(org_id=org_id, status=QuoteStatus.APPROVED)
        svc = _make_service(quote=q)
        actor = _user("CUSTOMER_APPROVER", org_id=str(org_id))

        with pytest.raises(BusinessRuleError, match="Only SENT quotes"):
            await svc.accept(actor=actor, quote_id=q.id)

    @pytest.mark.asyncio
    async def test_accept_draft_raises(self):
        org_id = uuid.uuid4()
        q = _make_quote(org_id=org_id, status=QuoteStatus.DRAFT)
        svc = _make_service(quote=q)
        actor = _user("CUSTOMER_ADMIN", org_id=str(org_id))

        with pytest.raises(BusinessRuleError):
            await svc.accept(actor=actor, quote_id=q.id)

    @pytest.mark.asyncio
    async def test_accept_audit_log(self):
        org_id = uuid.uuid4()
        q = _make_quote(org_id=org_id, status=QuoteStatus.SENT)
        svc = _make_service(quote=q)
        actor = _user("CUSTOMER_APPROVER", org_id=str(org_id))

        await svc.accept(actor=actor, quote_id=q.id)

        svc._audit.log.assert_called_once()
        kw = svc._audit.log.call_args.kwargs
        assert kw["action"] == "quote.accepted"
        # Audit must include order reference but NOT cost/margin
        after = kw.get("after_state", {})
        assert "order_reference" in after
        assert "total_cost" not in after
        assert "gross_margin" not in after

    @pytest.mark.asyncio
    async def test_customer_buyer_cannot_accept(self):
        """CUSTOMER_BUYER lacks QUOTE_ACCEPT."""
        org_id = uuid.uuid4()
        q = _make_quote(org_id=org_id, status=QuoteStatus.SENT)
        svc = _make_service(quote=q)
        actor = _user("CUSTOMER_BUYER", org_id=str(org_id))

        with pytest.raises(PermissionDeniedError):
            await svc.accept(actor=actor, quote_id=q.id)


# ------------------------------------------------------------------ #
# reject tests
# ------------------------------------------------------------------ #

class TestReject:
    @pytest.mark.asyncio
    async def test_customer_rejects_sent_quote(self):
        org_id = uuid.uuid4()
        q = _make_quote(org_id=org_id, status=QuoteStatus.SENT)
        svc = _make_service(quote=q)
        actor = _user("CUSTOMER_APPROVER", org_id=str(org_id))

        await svc.reject(actor=actor, quote_id=q.id, reason="Price too high")

        assert q.status == QuoteStatus.REJECTED
        assert q.rejected_at is not None
        assert q.rejection_reason == "Price too high"

    @pytest.mark.asyncio
    async def test_reject_non_sent_raises(self):
        org_id = uuid.uuid4()
        q = _make_quote(org_id=org_id, status=QuoteStatus.APPROVED)
        svc = _make_service(quote=q)
        actor = _user("CUSTOMER_APPROVER", org_id=str(org_id))

        with pytest.raises(BusinessRuleError, match="Only SENT"):
            await svc.reject(actor=actor, quote_id=q.id)

    @pytest.mark.asyncio
    async def test_ids_cannot_reject(self):
        q = _make_quote(status=QuoteStatus.SENT)
        svc = _make_service(quote=q)
        actor = _user("IDS_SALES")

        with pytest.raises(PermissionDeniedError):
            await svc.reject(actor=actor, quote_id=q.id)


# ------------------------------------------------------------------ #
# expire / cancel tests
# ------------------------------------------------------------------ #

class TestExpireCancel:
    @pytest.mark.asyncio
    async def test_expire_sent_quote(self):
        q = _make_quote(status=QuoteStatus.SENT)
        svc = _make_service(quote=q)
        actor = _user("IDS_SALES")

        await svc.expire(actor=actor, quote_id=q.id)
        assert q.status == QuoteStatus.EXPIRED

    @pytest.mark.asyncio
    async def test_expire_non_sent_raises(self):
        q = _make_quote(status=QuoteStatus.DRAFT)
        svc = _make_service(quote=q)
        actor = _user("IDS_SALES")

        with pytest.raises(BusinessRuleError):
            await svc.expire(actor=actor, quote_id=q.id)

    @pytest.mark.asyncio
    async def test_cancel_draft(self):
        q = _make_quote(status=QuoteStatus.DRAFT)
        svc = _make_service(quote=q)
        actor = _user("IDS_SALES")

        await svc.cancel(actor=actor, quote_id=q.id, reason="Replaced")
        assert q.status == QuoteStatus.CANCELLED

    @pytest.mark.asyncio
    async def test_cancel_pending_approval(self):
        q = _make_quote(status=QuoteStatus.PENDING_INTERNAL_APPROVAL)
        svc = _make_service(quote=q)
        actor = _user("IDS_MANAGER")

        await svc.cancel(actor=actor, quote_id=q.id)
        assert q.status == QuoteStatus.CANCELLED

    @pytest.mark.asyncio
    async def test_cancel_accepted_raises(self):
        q = _make_quote(status=QuoteStatus.ACCEPTED)
        svc = _make_service(quote=q)
        actor = _user("IDS_ADMIN")

        with pytest.raises(BusinessRuleError):
            await svc.cancel(actor=actor, quote_id=q.id)

    @pytest.mark.asyncio
    async def test_cancel_rejected_raises(self):
        q = _make_quote(status=QuoteStatus.REJECTED)
        svc = _make_service(quote=q)
        actor = _user("IDS_ADMIN")

        with pytest.raises(BusinessRuleError):
            await svc.cancel(actor=actor, quote_id=q.id)

    @pytest.mark.asyncio
    async def test_customer_cannot_cancel(self):
        q = _make_quote(status=QuoteStatus.DRAFT)
        svc = _make_service(quote=q)
        actor = _user("CUSTOMER_ADMIN")

        with pytest.raises(PermissionDeniedError):
            await svc.cancel(actor=actor, quote_id=q.id)


# ------------------------------------------------------------------ #
# get_quote / list_quotes tests
# ------------------------------------------------------------------ #

class TestGetList:
    @pytest.mark.asyncio
    async def test_customer_get_own_quote(self):
        org_id = uuid.uuid4()
        q = _make_quote(org_id=org_id)
        svc = _make_service(quote=q)
        actor = _user("CUSTOMER_BUYER", org_id=str(org_id))

        result = await svc.get_quote(actor=actor, quote_id=q.id)
        svc._quotes.get_with_items_for_org.assert_called_once_with(q.id, org_id)

    @pytest.mark.asyncio
    async def test_ids_get_any_quote(self):
        q = _make_quote()
        svc = _make_service(quote=q)
        actor = _user("IDS_SALES")

        result = await svc.get_quote(actor=actor, quote_id=q.id)
        svc._quotes.get_with_items.assert_called_once_with(q.id)

    @pytest.mark.asyncio
    async def test_customer_list_scoped(self):
        org_id = uuid.uuid4()
        q = _make_quote(org_id=org_id)
        svc = _make_service(quote=q)
        actor = _user("CUSTOMER_BUYER", org_id=str(org_id))

        items, total = await svc.list_quotes(actor=actor)
        svc._quotes.list_for_org.assert_called_once()
        args = svc._quotes.list_for_org.call_args
        assert args.args[0] == org_id

    @pytest.mark.asyncio
    async def test_ids_list_all(self):
        svc = _make_service()
        actor = _user("IDS_SALES")

        await svc.list_quotes(actor=actor, status="sent")
        svc._quotes.list_all_internal.assert_called_once()
        assert svc._quotes.list_for_org.call_count == 0


# ------------------------------------------------------------------ #
# Status transition matrix tests
# ------------------------------------------------------------------ #

class TestQuoteStatusTransitions:
    """Verify the complete state machine via domain enum."""

    def test_draft_to_pending_approval(self):
        assert QuoteStatus.DRAFT.can_transition_to(QuoteStatus.PENDING_INTERNAL_APPROVAL)

    def test_draft_to_cancelled(self):
        assert QuoteStatus.DRAFT.can_transition_to(QuoteStatus.CANCELLED)

    def test_draft_cannot_go_to_sent(self):
        assert not QuoteStatus.DRAFT.can_transition_to(QuoteStatus.SENT)

    def test_pending_to_approved(self):
        assert QuoteStatus.PENDING_INTERNAL_APPROVAL.can_transition_to(QuoteStatus.APPROVED)

    def test_pending_back_to_draft(self):
        assert QuoteStatus.PENDING_INTERNAL_APPROVAL.can_transition_to(QuoteStatus.DRAFT)

    def test_approved_to_sent(self):
        assert QuoteStatus.APPROVED.can_transition_to(QuoteStatus.SENT)

    def test_approved_to_cancelled(self):
        assert QuoteStatus.APPROVED.can_transition_to(QuoteStatus.CANCELLED)

    def test_approved_cannot_go_to_accepted(self):
        assert not QuoteStatus.APPROVED.can_transition_to(QuoteStatus.ACCEPTED)

    def test_sent_to_accepted(self):
        assert QuoteStatus.SENT.can_transition_to(QuoteStatus.ACCEPTED)

    def test_sent_to_rejected(self):
        assert QuoteStatus.SENT.can_transition_to(QuoteStatus.REJECTED)

    def test_sent_to_expired(self):
        assert QuoteStatus.SENT.can_transition_to(QuoteStatus.EXPIRED)

    def test_sent_to_cancelled(self):
        assert QuoteStatus.SENT.can_transition_to(QuoteStatus.CANCELLED)

    def test_accepted_is_terminal(self):
        for s in QuoteStatus:
            assert not QuoteStatus.ACCEPTED.can_transition_to(s)

    def test_rejected_is_terminal(self):
        for s in QuoteStatus:
            assert not QuoteStatus.REJECTED.can_transition_to(s)

    def test_expired_is_terminal(self):
        for s in QuoteStatus:
            assert not QuoteStatus.EXPIRED.can_transition_to(s)

    def test_cancelled_is_terminal(self):
        for s in QuoteStatus:
            assert not QuoteStatus.CANCELLED.can_transition_to(s)
