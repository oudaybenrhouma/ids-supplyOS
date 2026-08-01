"""
QuoteService — core business logic for the Quote workflow.

Responsibilities:
  - Create Quote from RFQ (or standalone)
  - Add / replace / remove quote line items with totals recalculation
  - Submit for internal approval (DRAFT → PENDING_INTERNAL_APPROVAL)
  - Approve quote (PENDING_INTERNAL_APPROVAL → APPROVED) — requires QUOTE_APPROVE
  - Send quote to customer (APPROVED → SENT)
  - Customer accept (SENT → ACCEPTED) + create placeholder Order
  - Customer reject (SENT → REJECTED)
  - Expire / cancel quote (IDS internal)
  - Generate and store quote PDF on send
  - Full audit log on every status change
  - Tenant isolation via verify_org_access()

Architecture compliance:
  - No FastAPI imports — pure business logic
  - All DB access through repositories
  - PDF generation via quote_pdf module (swappable)
  - Storage via StorageAdapter (injected)
  - Cost/margin fields NEVER passed to schemas/logs; computed internally only

Permission model (from ROLE_PERMISSIONS):
  - QUOTE_CREATE         → create draft, add lines (IDS_SALES, IDS_MANAGER)
  - QUOTE_READ_ALL       → list/get any quote (IDS internal)
  - QUOTE_READ_OWN       → list/get own org's quotes (customer roles)
  - QUOTE_APPROVE        → approve (IDS_MANAGER, IDS_ADMIN)
  - QUOTE_SEND           → send to customer (IDS_SALES, IDS_MANAGER)
  - QUOTE_ACCEPT         → accept quote (CUSTOMER_ADMIN, CUSTOMER_APPROVER)
  - QUOTE_READ_INTERNAL  → read cost/margin fields (IDS internal only)

Security rules enforced here:
  - total_cost, gross_margin, unit_cost, line_margin NEVER logged
  - internal_notes NEVER logged in after_state
  - Customers can only accept/reject SENT quotes
  - Customer can only view their own org's quotes
  - IDS cannot accept on behalf of customer (human-in-the-loop rule)
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

import structlog

from app.application.services.quote_pdf import (
    generate_quote_pdf,
    quote_pdf_extension,
    quote_pdf_mime_type,
)
from app.core.dependencies import CurrentUser, verify_org_access
from app.core.errors import (
    BusinessRuleError,
    NotFoundError,
    PermissionDeniedError,
)
from app.core.permissions import Permission
from app.domain.enums import OrderStatus, QuoteStatus, RFQStatus
from app.infrastructure.database.models.order import Order
from app.infrastructure.database.models.quote import Quote, QuoteDocument, QuoteItem
from app.infrastructure.database.repositories.audit_repository import AuditRepository
from app.infrastructure.database.repositories.quote_repository import (
    OrderRepository,
    QuoteDocumentRepository,
    QuoteItemRepository,
    QuoteRepository,
)
from app.infrastructure.database.repositories.rfq_repository import RFQRepository
from app.infrastructure.storage.protocols import StorageAdapter

log = structlog.get_logger(__name__)

# Default validity and tax configuration
DEFAULT_VALIDITY_DAYS: int = 30
DEFAULT_TAX_RATE: Decimal = Decimal("0.19")  # 19% TVA (Tunisia standard)
CENT: Decimal = Decimal("0.0001")            # rounding precision for TND


# ------------------------------------------------------------------ #
# Reference number generator
# ------------------------------------------------------------------ #

def generate_quote_reference(sequence: int) -> str:
    """
    Global quote reference number.
    Format: QT-{YYYYMM}-{SEQ_ZERO_PADDED_5}
    Example: QT-202607-00042
    """
    now = datetime.now(tz=timezone.utc)
    return f"QT-{now.strftime('%Y%m')}-{sequence:05d}"


def generate_order_reference(sequence: int) -> str:
    """
    Global order reference number.
    Format: ORD-{YYYYMM}-{SEQ_ZERO_PADDED_5}
    Example: ORD-202607-00001
    """
    now = datetime.now(tz=timezone.utc)
    return f"ORD-{now.strftime('%Y%m')}-{sequence:05d}"


# ------------------------------------------------------------------ #
# Input dataclasses
# ------------------------------------------------------------------ #

@dataclass
class QuoteLineInput:
    """Data for a single quote line item."""
    product_description: str
    quantity: Decimal
    unit_price: Decimal
    unit_of_measure: str = "pcs"
    product_id: uuid.UUID | None = None
    rfq_item_id: uuid.UUID | None = None
    discount_pct: Decimal = field(default_factory=lambda: Decimal("0"))
    notes: str | None = None
    sort_order: int = 0
    # Internal-only fields (never exposed to customers)
    unit_cost: Decimal | None = None          # 🔴 internal only
    line_margin: Decimal | None = None        # 🔴 internal only


@dataclass
class CreateQuoteInput:
    """Input for creating a new draft Quote."""
    organization_id: uuid.UUID
    rfq_id: uuid.UUID | None = None
    customer_reference: str | None = None
    currency: str = "TND"
    tax_rate: Decimal = field(default_factory=lambda: DEFAULT_TAX_RATE)
    payment_terms: str | None = None
    delivery_terms: str | None = None
    delivery_days: int | None = None
    validity_days: int = DEFAULT_VALIDITY_DAYS
    notes_to_customer: str | None = None
    internal_notes: str | None = None         # 🔴 internal only
    lines: list[QuoteLineInput] | None = None


@dataclass
class UpdateQuoteInput:
    """Fields that may be updated on a DRAFT quote."""
    customer_reference: str | None = None
    currency: str | None = None
    tax_rate: Decimal | None = None
    payment_terms: str | None = None
    delivery_terms: str | None = None
    delivery_days: int | None = None
    validity_days: int | None = None
    notes_to_customer: str | None = None
    internal_notes: str | None = None         # 🔴 internal only


# ------------------------------------------------------------------ #
# Totals calculation
# ------------------------------------------------------------------ #

def calculate_line_total(
    quantity: Decimal,
    unit_price: Decimal,
    discount_pct: Decimal,
) -> Decimal:
    """Compute line total: qty × unit_price × (1 - discount_pct)."""
    gross = quantity * unit_price
    discount_amount = gross * discount_pct
    return (gross - discount_amount).quantize(CENT, rounding=ROUND_HALF_UP)


def calculate_totals(
    lines: list[QuoteLineInput],
    tax_rate: Decimal,
) -> tuple[Decimal, Decimal, Decimal]:
    """
    Compute (subtotal, tax_amount, total) from line inputs.
    Returns three Decimal values rounded to 4 decimal places.
    """
    subtotal = sum(
        (calculate_line_total(l.quantity, l.unit_price, l.discount_pct) for l in lines),
        Decimal("0"),
    )
    subtotal = subtotal.quantize(CENT, rounding=ROUND_HALF_UP)
    tax_amount = (subtotal * tax_rate).quantize(CENT, rounding=ROUND_HALF_UP)
    total = (subtotal + tax_amount).quantize(CENT, rounding=ROUND_HALF_UP)
    return subtotal, tax_amount, total


def recalculate_quote_totals_from_items(
    items: list[QuoteItem],
    tax_rate: Decimal,
) -> tuple[Decimal, Decimal, Decimal]:
    """Re-derive totals from already-persisted QuoteItem rows."""
    subtotal = sum(item.line_total for item in items)
    subtotal = subtotal.quantize(CENT, rounding=ROUND_HALF_UP)
    tax_amount = (subtotal * tax_rate).quantize(CENT, rounding=ROUND_HALF_UP)
    total = (subtotal + tax_amount).quantize(CENT, rounding=ROUND_HALF_UP)
    return subtotal, tax_amount, total


# ------------------------------------------------------------------ #
# QuoteService
# ------------------------------------------------------------------ #

class QuoteService:
    """
    Core quote workflow orchestrator.

    Injected dependencies:
      quote_repo  — QuoteRepository
      item_repo   — QuoteItemRepository
      doc_repo    — QuoteDocumentRepository
      order_repo  — OrderRepository
      rfq_repo    — RFQRepository (for RFQ status updates)
      audit_repo  — AuditRepository
      storage     — StorageAdapter
      documents_bucket — bucket name for quote PDFs
    """

    def __init__(
        self,
        quote_repo: QuoteRepository,
        item_repo: QuoteItemRepository,
        doc_repo: QuoteDocumentRepository,
        order_repo: OrderRepository,
        rfq_repo: RFQRepository,
        audit_repo: AuditRepository,
        storage: StorageAdapter,
        documents_bucket: str,
    ) -> None:
        self._quotes = quote_repo
        self._items = item_repo
        self._docs = doc_repo
        self._orders = order_repo
        self._rfqs = rfq_repo
        self._audit = audit_repo
        self._storage = storage
        self._documents_bucket = documents_bucket

    # ------------------------------------------------------------------ #
    # Create draft
    # ------------------------------------------------------------------ #

    async def create_quote(
        self,
        *,
        actor: CurrentUser,
        data: CreateQuoteInput,
    ) -> Quote:
        """
        Create a new DRAFT quote.

        Only IDS internal users with QUOTE_CREATE may call this.
        Optionally bootstraps from an RFQ (populates organization_id).
        Optional lines may be provided at creation.
        """
        actor.require(Permission.QUOTE_CREATE)

        if actor.is_customer:
            raise PermissionDeniedError("Customers cannot create quotes")

        # Generate reference number
        count = await self._quotes.count_all()
        reference = generate_quote_reference(count + 1)
        attempts = 0
        while await self._quotes.reference_exists(reference):
            attempts += 1
            reference = generate_quote_reference(count + 1 + attempts)
            if attempts > 10:
                raise BusinessRuleError("Could not generate a unique quote reference")

        # Validate lines if provided
        if data.lines:
            _validate_lines(data.lines)

        # Calculate initial totals
        lines = data.lines or []
        subtotal, tax_amount, total = calculate_totals(lines, data.tax_rate)

        # Compute total_cost (internal only — stored but never returned to customers)
        total_cost: Decimal | None = None
        if lines and any(l.unit_cost is not None for l in lines):
            total_cost = sum(
                (l.unit_cost or Decimal("0")) * l.quantity
                for l in lines
            ).quantize(CENT, rounding=ROUND_HALF_UP)

        gross_margin: Decimal | None = None
        if total_cost is not None and subtotal > Decimal("0"):
            gross_margin = ((subtotal - total_cost) / subtotal).quantize(
                Decimal("0.0001"), rounding=ROUND_HALF_UP
            )

        quote = await self._quotes.create(
            organization_id=data.organization_id,
            rfq_id=data.rfq_id,
            created_by=actor.user_uuid,
            reference_number=reference,
            customer_reference=data.customer_reference,
            status=QuoteStatus.DRAFT,
            currency=data.currency,
            subtotal=subtotal,
            tax_rate=data.tax_rate,
            tax_amount=tax_amount,
            total=total,
            payment_terms=data.payment_terms,
            delivery_terms=data.delivery_terms,
            delivery_days=data.delivery_days,
            validity_days=data.validity_days,
            notes_to_customer=data.notes_to_customer,
            internal_notes=data.internal_notes,
            total_cost=total_cost,
            gross_margin=gross_margin,
            ai_draft=False,
        )

        # Create line items
        for i, line in enumerate(lines):
            line_total = calculate_line_total(line.quantity, line.unit_price, line.discount_pct)
            await self._items.create(
                quote_id=quote.id,
                rfq_item_id=line.rfq_item_id,
                product_id=line.product_id,
                product_description=line.product_description,
                quantity=line.quantity,
                unit_of_measure=line.unit_of_measure,
                unit_price=line.unit_price,
                discount_pct=line.discount_pct,
                line_total=line_total,
                sort_order=line.sort_order or i,
                notes=line.notes,
                unit_cost=line.unit_cost,       # 🔴 stored; never returned to customer
                line_margin=line.line_margin,   # 🔴 stored; never returned to customer
            )

        await self._audit.log(
            action="quote.created",
            entity_type="quote",
            entity_id=str(quote.id),
            actor_user_id=actor.user_uuid,
            actor_role=str(actor.role),
            organization_id=data.organization_id,
            description=f"Quote {reference} created as DRAFT",
            after_state={
                "reference_number": reference,
                "status": QuoteStatus.DRAFT,
                "currency": data.currency,
                "line_count": len(lines),
                "rfq_id": str(data.rfq_id) if data.rfq_id else None,
                # 🔴 total_cost / gross_margin NEVER in audit after_state
            },
        )

        log.info(
            "quote_created",
            quote_id=str(quote.id),
            reference=reference,
            actor_id=actor.user_id,
            org_id=str(data.organization_id),
        )
        return quote

    # ------------------------------------------------------------------ #
    # Set / replace lines (full-replace)
    # ------------------------------------------------------------------ #

    async def set_lines(
        self,
        *,
        actor: CurrentUser,
        quote_id: uuid.UUID,
        lines: list[QuoteLineInput],
    ) -> Quote:
        """
        Replace all line items on a DRAFT quote (full-replace semantics).
        Recalculates subtotal, tax_amount, and total.
        Only DRAFT quotes may have lines replaced.
        """
        actor.require(Permission.QUOTE_CREATE)
        if actor.is_customer:
            raise PermissionDeniedError("Customers cannot modify quote lines")

        quote = await self._quotes.get_with_items(quote_id)
        if quote.status != QuoteStatus.DRAFT:
            raise BusinessRuleError(
                f"Lines can only be modified on DRAFT quotes; current status: {quote.status}",
                details={"current_status": quote.status},
            )

        _validate_lines(lines)

        # Full replace
        await self._items.delete_all_for_quote(quote_id)

        for i, line in enumerate(lines):
            line_total = calculate_line_total(line.quantity, line.unit_price, line.discount_pct)
            await self._items.create(
                quote_id=quote_id,
                rfq_item_id=line.rfq_item_id,
                product_id=line.product_id,
                product_description=line.product_description,
                quantity=line.quantity,
                unit_of_measure=line.unit_of_measure,
                unit_price=line.unit_price,
                discount_pct=line.discount_pct,
                line_total=line_total,
                sort_order=line.sort_order or i,
                notes=line.notes,
                unit_cost=line.unit_cost,
                line_margin=line.line_margin,
            )

        # Recalculate totals
        subtotal, tax_amount, total = calculate_totals(lines, quote.tax_rate)
        total_cost: Decimal | None = None
        if any(l.unit_cost is not None for l in lines):
            total_cost = sum(
                (l.unit_cost or Decimal("0")) * l.quantity for l in lines
            ).quantize(CENT, rounding=ROUND_HALF_UP)
        gross_margin: Decimal | None = None
        if total_cost is not None and subtotal > Decimal("0"):
            gross_margin = ((subtotal - total_cost) / subtotal).quantize(
                Decimal("0.0001"), rounding=ROUND_HALF_UP
            )

        quote.subtotal = subtotal
        quote.tax_amount = tax_amount
        quote.total = total
        quote.total_cost = total_cost
        quote.gross_margin = gross_margin
        quote = await self._quotes.save(quote)

        await self._audit.log(
            action="quote.lines_updated",
            entity_type="quote",
            entity_id=str(quote_id),
            actor_user_id=actor.user_uuid,
            actor_role=str(actor.role),
            organization_id=quote.organization_id,
            description=f"Quote {quote.reference_number}: {len(lines)} lines set",
            after_state={"line_count": len(lines)},  # 🔴 no cost/margin in log
        )

        log.info("quote_lines_set", quote_id=str(quote_id), line_count=len(lines))
        return quote

    # ------------------------------------------------------------------ #
    # Update draft metadata
    # ------------------------------------------------------------------ #

    async def update_quote(
        self,
        *,
        actor: CurrentUser,
        quote_id: uuid.UUID,
        data: UpdateQuoteInput,
    ) -> Quote:
        """Update mutable fields on a DRAFT quote. Only DRAFT quotes may be updated."""
        actor.require(Permission.QUOTE_CREATE)
        if actor.is_customer:
            raise PermissionDeniedError("Customers cannot modify quotes")

        quote = await self._quotes.get_with_items(quote_id)
        if quote.status != QuoteStatus.DRAFT:
            raise BusinessRuleError(
                f"Only DRAFT quotes may be updated; current status: {quote.status}",
                details={"current_status": quote.status},
            )

        if data.customer_reference is not None:
            quote.customer_reference = data.customer_reference
        if data.currency is not None:
            quote.currency = data.currency
        if data.tax_rate is not None:
            # Recalculate tax with new rate
            quote.tax_rate = data.tax_rate
            items = await self._items.list_for_quote(quote_id)
            subtotal, tax_amount, total = recalculate_quote_totals_from_items(items, data.tax_rate)
            quote.subtotal = subtotal
            quote.tax_amount = tax_amount
            quote.total = total
        if data.payment_terms is not None:
            quote.payment_terms = data.payment_terms
        if data.delivery_terms is not None:
            quote.delivery_terms = data.delivery_terms
        if data.delivery_days is not None:
            quote.delivery_days = data.delivery_days
        if data.validity_days is not None:
            quote.validity_days = data.validity_days
        if data.notes_to_customer is not None:
            quote.notes_to_customer = data.notes_to_customer
        if data.internal_notes is not None:
            quote.internal_notes = data.internal_notes

        quote = await self._quotes.save(quote)

        await self._audit.log(
            action="quote.updated",
            entity_type="quote",
            entity_id=str(quote_id),
            actor_user_id=actor.user_uuid,
            actor_role=str(actor.role),
            organization_id=quote.organization_id,
            description=f"Quote {quote.reference_number} draft updated",
        )
        return quote

    # ------------------------------------------------------------------ #
    # Submit for internal approval
    # ------------------------------------------------------------------ #

    async def submit_for_approval(
        self,
        *,
        actor: CurrentUser,
        quote_id: uuid.UUID,
    ) -> Quote:
        """
        Submit a DRAFT quote for internal approval.
        Requires QUOTE_CREATE (IDS internal only).
        Validates at least one line item exists.
        """
        actor.require(Permission.QUOTE_CREATE)
        if actor.is_customer:
            raise PermissionDeniedError("Customers cannot submit quotes for approval")

        quote = await self._quotes.get_with_items(quote_id)

        if quote.status != QuoteStatus.DRAFT:
            raise BusinessRuleError(
                f"Only DRAFT quotes can be submitted; current status: {quote.status}",
                details={"current_status": quote.status},
            )

        items = await self._items.list_for_quote(quote_id)
        if not items:
            raise BusinessRuleError(
                "Cannot submit a quote with no line items",
                details={"quote_id": str(quote_id)},
            )

        quote.status = QuoteStatus.PENDING_INTERNAL_APPROVAL
        quote = await self._quotes.save(quote)

        await self._audit.log(
            action="quote.submitted_for_approval",
            entity_type="quote",
            entity_id=str(quote_id),
            actor_user_id=actor.user_uuid,
            actor_role=str(actor.role),
            organization_id=quote.organization_id,
            description=f"Quote {quote.reference_number} submitted for internal approval",
            before_state={"status": QuoteStatus.DRAFT},
            after_state={"status": QuoteStatus.PENDING_INTERNAL_APPROVAL},
        )

        log.info("quote_submitted_for_approval", quote_id=str(quote_id), actor_id=actor.user_id)
        return quote

    # ------------------------------------------------------------------ #
    # Approve
    # ------------------------------------------------------------------ #

    async def approve(
        self,
        *,
        actor: CurrentUser,
        quote_id: uuid.UUID,
    ) -> Quote:
        """
        Approve a quote (PENDING_INTERNAL_APPROVAL → APPROVED).
        Requires QUOTE_APPROVE. Cannot be the same user who created it
        in production workflows (enforced at manager level, not code).
        """
        actor.require(Permission.QUOTE_APPROVE)
        if actor.is_customer:
            raise PermissionDeniedError("Customers cannot approve quotes")

        quote = await self._quotes.get_with_items(quote_id)
        current = QuoteStatus(quote.status)
        if not current.can_transition_to(QuoteStatus.APPROVED):
            raise BusinessRuleError(
                f"Cannot approve: quote is in status {quote.status!r}",
                details={"current_status": quote.status},
            )

        quote.status = QuoteStatus.APPROVED
        quote.approved_by = actor.user_uuid
        quote.approved_at = datetime.now(tz=timezone.utc)
        quote = await self._quotes.save(quote)

        await self._audit.log(
            action="quote.approved",
            entity_type="quote",
            entity_id=str(quote_id),
            actor_user_id=actor.user_uuid,
            actor_role=str(actor.role),
            organization_id=quote.organization_id,
            description=f"Quote {quote.reference_number} approved by {actor.user_id}",
            before_state={"status": QuoteStatus.PENDING_INTERNAL_APPROVAL},
            after_state={"status": QuoteStatus.APPROVED},
        )

        log.info("quote_approved", quote_id=str(quote_id), actor_id=actor.user_id)
        return quote

    # ------------------------------------------------------------------ #
    # Send to customer (generates PDF)
    # ------------------------------------------------------------------ #

    async def send_to_customer(
        self,
        *,
        actor: CurrentUser,
        quote_id: uuid.UUID,
    ) -> Quote:
        """
        Send an APPROVED quote to the customer (APPROVED → SENT).
        Requires QUOTE_SEND.
        Generates a PDF, uploads it to storage, records a QuoteDocument.
        Sets expires_at based on validity_days.
        """
        actor.require(Permission.QUOTE_SEND)
        if actor.is_customer:
            raise PermissionDeniedError("Customers cannot send quotes")

        quote = await self._quotes.get_with_items(quote_id)
        current = QuoteStatus(quote.status)
        if not current.can_transition_to(QuoteStatus.SENT):
            raise BusinessRuleError(
                f"Cannot send: quote is in status {quote.status!r}",
                details={"current_status": quote.status},
            )

        now = datetime.now(tz=timezone.utc)
        quote.status = QuoteStatus.SENT
        quote.sent_at = now
        quote.expires_at = now + timedelta(days=quote.validity_days)
        quote = await self._quotes.save(quote)

        # Generate and store PDF (best-effort — failure is logged but non-fatal)
        try:
            pdf_bytes = generate_quote_pdf(quote)
            ext = quote_pdf_extension()
            mime = quote_pdf_mime_type()
            safe_ref = quote.reference_number.replace("-", "_")
            storage_key = f"global/quotes/{quote.id}/{safe_ref}_quote{ext}"

            await self._storage.upload(
                bucket=self._documents_bucket,
                key=storage_key,
                data=pdf_bytes,
                content_type=mime,
                metadata={
                    "quote_id": str(quote.id),
                    "reference_number": quote.reference_number,
                },
            )

            await self._docs.create(
                quote_id=quote.id,
                document_type="quote_document",
                title=f"Devis {quote.reference_number}",
                file_key=storage_key,
                file_name=f"{safe_ref}_quote{ext}",
                file_size_bytes=len(pdf_bytes),
                mime_type=mime,
                uploaded_by=actor.user_uuid,
                is_customer_visible=True,
            )
            log.info(
                "quote_pdf_generated",
                quote_id=str(quote_id),
                key=storage_key,
                size=len(pdf_bytes),
            )
        except Exception as exc:  # noqa: BLE001
            log.error(
                "quote_pdf_generation_failed",
                quote_id=str(quote_id),
                error=str(exc),
            )

        await self._audit.log(
            action="quote.sent",
            entity_type="quote",
            entity_id=str(quote_id),
            actor_user_id=actor.user_uuid,
            actor_role=str(actor.role),
            organization_id=quote.organization_id,
            description=f"Quote {quote.reference_number} sent to customer",
            before_state={"status": QuoteStatus.APPROVED},
            after_state={"status": QuoteStatus.SENT, "expires_at": str(quote.expires_at)},
        )

        log.info("quote_sent", quote_id=str(quote_id), actor_id=actor.user_id)
        return quote

    # ------------------------------------------------------------------ #
    # Customer: accept
    # ------------------------------------------------------------------ #

    async def accept(
        self,
        *,
        actor: CurrentUser,
        quote_id: uuid.UUID,
        acceptance_ip: str | None = None,
    ) -> tuple[Quote, Order]:
        """
        Customer accepts a SENT quote (SENT → ACCEPTED).
        Requires QUOTE_ACCEPT.
        Creates a placeholder Order (PENDING) from the accepted quote.
        Human-in-the-loop: IDS cannot accept on behalf of customer.
        Returns (quote, order).
        """
        if not actor.is_customer:
            raise PermissionDeniedError(
                "Only customer users can accept quotes (human-in-the-loop requirement)"
            )
        actor.require(Permission.QUOTE_ACCEPT)

        org_id = actor.organization_uuid
        if org_id is None:
            raise PermissionDeniedError("Customer user has no organisation")

        quote = await self._quotes.get_with_items_for_org(quote_id, org_id)
        current = QuoteStatus(quote.status)

        if not current.can_transition_to(QuoteStatus.ACCEPTED):
            raise BusinessRuleError(
                f"Quote cannot be accepted: current status is {quote.status!r}. "
                "Only SENT quotes can be accepted.",
                details={"current_status": quote.status, "required_status": "sent"},
            )

        now = datetime.now(tz=timezone.utc)
        quote.status = QuoteStatus.ACCEPTED
        quote.accepted_at = now
        quote.accepted_by = actor.user_uuid
        quote.acceptance_ip = acceptance_ip
        quote = await self._quotes.save(quote)

        # Create placeholder Order
        order = await self._create_order_from_quote(actor=actor, quote=quote, now=now)

        await self._audit.log(
            action="quote.accepted",
            entity_type="quote",
            entity_id=str(quote_id),
            actor_user_id=actor.user_uuid,
            actor_role=str(actor.role),
            organization_id=quote.organization_id,
            description=f"Quote {quote.reference_number} ACCEPTED by customer — order {order.reference_number} created",
            before_state={"status": QuoteStatus.SENT},
            after_state={
                "status": QuoteStatus.ACCEPTED,
                "accepted_by": str(actor.user_uuid),
                "order_id": str(order.id),
                "order_reference": order.reference_number,
            },
        )

        log.info(
            "quote_accepted",
            quote_id=str(quote_id),
            order_id=str(order.id),
            actor_id=actor.user_id,
            org_id=str(org_id),
        )
        return quote, order

    async def _create_order_from_quote(
        self,
        *,
        actor: CurrentUser,
        quote: Quote,
        now: datetime,
    ) -> Order:
        """Create a PENDING Order from an accepted Quote."""
        count = await self._orders.count_all()
        order_ref = generate_order_reference(count + 1)
        attempts = 0
        while await self._orders.reference_exists(order_ref):
            attempts += 1
            order_ref = generate_order_reference(count + 1 + attempts)
            if attempts > 10:
                raise BusinessRuleError("Could not generate a unique order reference")

        order = await self._orders.create(
            organization_id=quote.organization_id,
            quote_id=quote.id,
            created_by=actor.user_uuid,
            reference_number=order_ref,
            status=OrderStatus.PENDING,
            currency=quote.currency,
            subtotal=quote.subtotal,
            tax_amount=quote.tax_amount,
            total=quote.total,
        )
        return order

    # ------------------------------------------------------------------ #
    # Customer: reject
    # ------------------------------------------------------------------ #

    async def reject(
        self,
        *,
        actor: CurrentUser,
        quote_id: uuid.UUID,
        reason: str | None = None,
    ) -> Quote:
        """
        Customer rejects a SENT quote (SENT → REJECTED).
        Requires QUOTE_ACCEPT (same permission — customer action).
        """
        if not actor.is_customer:
            raise PermissionDeniedError("Only customer users can reject quotes")
        actor.require(Permission.QUOTE_ACCEPT)

        org_id = actor.organization_uuid
        if org_id is None:
            raise PermissionDeniedError("Customer user has no organisation")

        quote = await self._quotes.get_with_items_for_org(quote_id, org_id)
        current = QuoteStatus(quote.status)

        if not current.can_transition_to(QuoteStatus.REJECTED):
            raise BusinessRuleError(
                f"Quote cannot be rejected: current status is {quote.status!r}. "
                "Only SENT quotes can be rejected.",
                details={"current_status": quote.status, "required_status": "sent"},
            )

        now = datetime.now(tz=timezone.utc)
        quote.status = QuoteStatus.REJECTED
        quote.rejected_at = now
        quote.rejection_reason = reason
        quote = await self._quotes.save(quote)

        await self._audit.log(
            action="quote.rejected",
            entity_type="quote",
            entity_id=str(quote_id),
            actor_user_id=actor.user_uuid,
            actor_role=str(actor.role),
            organization_id=quote.organization_id,
            description=f"Quote {quote.reference_number} REJECTED by customer. Reason: {reason or 'not given'}",
            before_state={"status": QuoteStatus.SENT},
            after_state={"status": QuoteStatus.REJECTED, "rejection_reason": reason},
        )

        log.info("quote_rejected", quote_id=str(quote_id), actor_id=actor.user_id)
        return quote

    # ------------------------------------------------------------------ #
    # Expire (IDS internal or scheduled)
    # ------------------------------------------------------------------ #

    async def expire(
        self,
        *,
        actor: CurrentUser,
        quote_id: uuid.UUID,
    ) -> Quote:
        """Mark a SENT quote as EXPIRED (IDS internal or Celery)."""
        actor.require(Permission.QUOTE_SEND)
        if actor.is_customer:
            raise PermissionDeniedError("Customers cannot expire quotes")

        quote = await self._quotes.get_with_items(quote_id)
        current = QuoteStatus(quote.status)
        if not current.can_transition_to(QuoteStatus.EXPIRED):
            raise BusinessRuleError(
                f"Cannot expire: quote is in status {quote.status!r}",
                details={"current_status": quote.status},
            )

        quote.status = QuoteStatus.EXPIRED
        quote = await self._quotes.save(quote)

        await self._audit.log(
            action="quote.expired",
            entity_type="quote",
            entity_id=str(quote_id),
            actor_user_id=actor.user_uuid,
            actor_role=str(actor.role),
            organization_id=quote.organization_id,
            description=f"Quote {quote.reference_number} expired",
            before_state={"status": QuoteStatus.SENT},
            after_state={"status": QuoteStatus.EXPIRED},
        )

        log.info("quote_expired", quote_id=str(quote_id))
        return quote

    # ------------------------------------------------------------------ #
    # Cancel (IDS internal)
    # ------------------------------------------------------------------ #

    async def cancel(
        self,
        *,
        actor: CurrentUser,
        quote_id: uuid.UUID,
        reason: str | None = None,
    ) -> Quote:
        """Cancel a non-terminal quote (IDS internal only)."""
        if actor.is_customer:
            raise PermissionDeniedError("Customers cannot cancel quotes")
        actor.require(Permission.QUOTE_CREATE)

        quote = await self._quotes.get_with_items(quote_id)
        current = QuoteStatus(quote.status)
        if not current.can_transition_to(QuoteStatus.CANCELLED):
            raise BusinessRuleError(
                f"Cannot cancel: quote is in status {quote.status!r}",
                details={"current_status": quote.status},
            )

        before_status = quote.status
        quote.status = QuoteStatus.CANCELLED
        quote = await self._quotes.save(quote)

        await self._audit.log(
            action="quote.cancelled",
            entity_type="quote",
            entity_id=str(quote_id),
            actor_user_id=actor.user_uuid,
            actor_role=str(actor.role),
            organization_id=quote.organization_id,
            description=f"Quote {quote.reference_number} cancelled. Reason: {reason or 'not given'}",
            before_state={"status": before_status},
            after_state={"status": QuoteStatus.CANCELLED, "reason": reason},
        )

        log.info("quote_cancelled", quote_id=str(quote_id))
        return quote

    # ------------------------------------------------------------------ #
    # Get / List
    # ------------------------------------------------------------------ #

    async def get_quote(
        self,
        *,
        actor: CurrentUser,
        quote_id: uuid.UUID,
    ) -> Quote:
        """Fetch a Quote with items and documents, enforcing access rules."""
        if actor.is_customer:
            actor.require(Permission.QUOTE_READ_OWN)
            org_id = actor.organization_uuid
            if org_id is None:
                raise PermissionDeniedError("Customer user has no organisation")
            return await self._quotes.get_with_items_for_org(quote_id, org_id)
        else:
            actor.require(Permission.QUOTE_READ_ALL)
            return await self._quotes.get_with_items(quote_id)

    async def list_quotes(
        self,
        *,
        actor: CurrentUser,
        status: str | None = None,
        organization_id: uuid.UUID | None = None,
        rfq_id: uuid.UUID | None = None,
        limit: int = 25,
        offset: int = 0,
    ) -> tuple[list[Quote], int]:
        """List quotes with pagination and optional filters."""
        if actor.is_customer:
            actor.require(Permission.QUOTE_READ_OWN)
            org_id = actor.organization_uuid
            if org_id is None:
                raise PermissionDeniedError("Customer user has no organisation")
            return await self._quotes.list_for_org(org_id, status=status, limit=limit, offset=offset)
        else:
            actor.require(Permission.QUOTE_READ_ALL)
            return await self._quotes.list_all_internal(
                status=status,
                organization_id=organization_id,
                rfq_id=rfq_id,
                limit=limit,
                offset=offset,
            )


# ------------------------------------------------------------------ #
# Validation helpers
# ------------------------------------------------------------------ #

def _validate_lines(lines: list[QuoteLineInput]) -> None:
    """Raise BusinessRuleError if any line fails validation."""
    if not lines:
        raise BusinessRuleError("At least one line item is required")

    for i, line in enumerate(lines, start=1):
        if not line.product_description or not line.product_description.strip():
            raise BusinessRuleError(
                f"Line {i}: product_description must not be empty",
                details={"line_index": i},
            )
        if line.quantity <= Decimal("0"):
            raise BusinessRuleError(
                f"Line {i}: quantity must be greater than 0 (got {line.quantity})",
                details={"line_index": i, "quantity": str(line.quantity)},
            )
        if line.unit_price < Decimal("0"):
            raise BusinessRuleError(
                f"Line {i}: unit_price must be ≥ 0 (got {line.unit_price})",
                details={"line_index": i, "unit_price": str(line.unit_price)},
            )
        if not (Decimal("0") <= line.discount_pct <= Decimal("1")):
            raise BusinessRuleError(
                f"Line {i}: discount_pct must be between 0 and 1 (got {line.discount_pct})",
                details={"line_index": i},
            )
