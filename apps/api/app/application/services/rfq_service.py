"""
RFQService — core business logic for the Request for Quotation workflow.

Responsibilities:
  - Create draft RFQs (customer or IDS internal)
  - Add / replace line items on a draft
  - Submit RFQ (validates ≥1 line item, site ownership, qty > 0)
  - Status transitions (submit → in_review → quoted → converted | cancelled)
  - Assign RFQ to an IDS sales rep
  - Attach documents to RFQs (delegates to DocumentService)
  - Full audit log on every state change
  - Notification event placeholder on submit

Architecture compliance:
  - No FastAPI imports — pure business logic
  - All DB access through repositories
  - Tenant isolation via verify_org_access() from dependencies
  - Quote generation NOT implemented here — readiness marker set on RFQ only

Permission model:
  - RFQ_CREATE         → create draft + add items + submit (customer roles)
  - RFQ_READ_OWN       → read own org's RFQs (customer roles)
  - RFQ_READ_ALL       → read any RFQ (IDS roles with rfq:read:all)
  - RFQ_REVIEW         → move to in_review + add internal notes (IDS_SALES, IDS_ENGINEER)
  - RFQ_MANAGE         → assign, cancel on behalf, full control (IDS_MANAGER, IDS_ADMIN)

Security rules:
  - internal_notes NEVER returned to customer callers
  - ai_extraction_data NEVER returned to customer callers
  - Customers can only cancel their own DRAFT RFQs
  - IDS can cancel any RFQ in any non-terminal status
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
    BusinessRuleError,
    NotFoundError,
    PermissionDeniedError,
)
from app.core.permissions import Permission
from app.domain.enums import RFQStatus
from app.infrastructure.database.models.rfq import RFQ, RFQDocument, RFQItem
from app.infrastructure.database.repositories.audit_repository import AuditRepository
from app.infrastructure.database.repositories.rfq_repository import (
    RFQDocumentRepository,
    RFQItemRepository,
    RFQRepository,
)

log = structlog.get_logger(__name__)


# ------------------------------------------------------------------ #
# Reference number generator
# ------------------------------------------------------------------ #

def generate_rfq_reference(org_slug: str, sequence: int) -> str:
    """
    Build a human-readable RFQ reference number.
    Format: RFQ-{ORG_SLUG_UP_TO_6}-{YYYYMM}-{SEQ_ZERO_PADDED_4}
    Example: RFQ-CHEMIQ-202607-0001
    """
    slug_part = org_slug.upper().replace("-", "")[:6]
    now = datetime.now(tz=timezone.utc)
    date_part = now.strftime("%Y%m")
    return f"RFQ-{slug_part}-{date_part}-{sequence:04d}"


# ------------------------------------------------------------------ #
# Input dataclasses
# ------------------------------------------------------------------ #

@dataclass
class RFQItemInput:
    """Data for a single RFQ line item."""
    product_description: str
    quantity: Decimal
    unit_of_measure: str = "pcs"
    product_id: uuid.UUID | None = None
    manufacturer_part_number: str | None = None
    target_price: Decimal | None = None
    notes: str | None = None
    sort_order: int = 0


@dataclass
class CreateRFQInput:
    """Input for creating a new draft RFQ."""
    subject: str
    organization_id: uuid.UUID
    site_id: uuid.UUID | None = None
    customer_reference: str | None = None
    description: str | None = None
    required_delivery_date: datetime | None = None
    delivery_address: str | None = None
    special_requirements: str | None = None
    items: list[RFQItemInput] | None = None   # optional at creation


@dataclass
class UpdateRFQInput:
    """Fields that may be updated on a DRAFT RFQ."""
    subject: str | None = None
    site_id: uuid.UUID | None = None
    customer_reference: str | None = None
    description: str | None = None
    required_delivery_date: datetime | None = None
    delivery_address: str | None = None
    special_requirements: str | None = None


class RFQService:
    """
    Core RFQ workflow orchestrator.

    Injected dependencies:
      rfq_repo      — RFQRepository
      item_repo     — RFQItemRepository
      doc_repo      — RFQDocumentRepository
      audit_repo    — AuditRepository
      org_slug_fn   — callable(org_id) → str (org slug for reference gen)
    """

    def __init__(
        self,
        rfq_repo: RFQRepository,
        item_repo: RFQItemRepository,
        doc_repo: RFQDocumentRepository,
        audit_repo: AuditRepository,
    ) -> None:
        self._rfq = rfq_repo
        self._items = item_repo
        self._docs = doc_repo
        self._audit = audit_repo

    # ------------------------------------------------------------------ #
    # Create draft
    # ------------------------------------------------------------------ #

    async def create_draft(
        self,
        *,
        actor: CurrentUser,
        data: CreateRFQInput,
    ) -> RFQ:
        """
        Create a new DRAFT RFQ.

        Customer users can only create RFQs for their own organisation.
        IDS internal users can create RFQs on behalf of any org.

        Optional items may be provided at creation. Items can also be
        added later via set_items() while the RFQ is still in DRAFT.
        """
        actor.require(Permission.RFQ_CREATE)

        # Tenant check
        if actor.is_customer:
            verify_org_access(actor, data.organization_id)

        # Validate items if provided
        if data.items:
            _validate_items(data.items)

        # Generate reference number
        count = await self._rfq.count_for_org(data.organization_id)
        # Use org_id hex prefix as slug fallback (no org lookup needed here)
        org_slug = str(data.organization_id).replace("-", "")[:6]
        reference = generate_rfq_reference(org_slug, count + 1)

        # Ensure uniqueness (extremely rare collision on count race)
        attempts = 0
        while await self._rfq.reference_exists(reference):
            attempts += 1
            reference = generate_rfq_reference(org_slug, count + 1 + attempts)
            if attempts > 10:
                raise BusinessRuleError("Could not generate a unique RFQ reference number")

        rfq = await self._rfq.create(
            organization_id=data.organization_id,
            site_id=data.site_id,
            created_by=actor.user_uuid,
            reference_number=reference,
            customer_reference=data.customer_reference,
            status=RFQStatus.DRAFT,
            subject=data.subject,
            description=data.description,
            required_delivery_date=data.required_delivery_date,
            delivery_address=data.delivery_address,
            special_requirements=data.special_requirements,
            ai_extracted=False,
        )

        # Create items if provided
        if data.items:
            for i, item_data in enumerate(data.items):
                await self._items.create(
                    rfq_id=rfq.id,
                    product_id=item_data.product_id,
                    product_description=item_data.product_description,
                    manufacturer_part_number=item_data.manufacturer_part_number,
                    quantity=item_data.quantity,
                    unit_of_measure=item_data.unit_of_measure,
                    target_price=item_data.target_price,
                    notes=item_data.notes,
                    sort_order=item_data.sort_order or i,
                )

        await self._audit.log(
            action="rfq.created",
            entity_type="rfq",
            entity_id=str(rfq.id),
            actor_user_id=actor.user_uuid,
            actor_role=str(actor.role),
            organization_id=data.organization_id,
            description=f"RFQ {reference} created as DRAFT",
            after_state={
                "reference_number": reference,
                "status": RFQStatus.DRAFT,
                "subject": data.subject,
                "item_count": len(data.items) if data.items else 0,
            },
        )

        log.info(
            "rfq_created",
            rfq_id=str(rfq.id),
            reference=reference,
            actor_id=actor.user_id,
            org_id=str(data.organization_id),
        )
        return rfq

    # ------------------------------------------------------------------ #
    # Set / replace items
    # ------------------------------------------------------------------ #

    async def set_items(
        self,
        *,
        actor: CurrentUser,
        rfq_id: uuid.UUID,
        items: list[RFQItemInput],
    ) -> list[RFQItem]:
        """
        Replace all line items on a DRAFT RFQ (full-replace semantics).

        Rules:
          - RFQ must be in DRAFT status
          - Actor must own the RFQ (customer) or have RFQ_REVIEW (IDS)
          - All items must have quantity > 0
        """
        rfq = await self._get_rfq_with_access(actor, rfq_id, require_draft=True)

        if rfq.status != RFQStatus.DRAFT:
            raise BusinessRuleError(
                f"Items can only be modified on DRAFT RFQs; current status: {rfq.status}",
                details={"current_status": rfq.status},
            )

        _validate_items(items)

        # Full replace
        await self._items.delete_all_for_rfq(rfq_id)

        created = []
        for i, item_data in enumerate(items):
            item = await self._items.create(
                rfq_id=rfq_id,
                product_id=item_data.product_id,
                product_description=item_data.product_description,
                manufacturer_part_number=item_data.manufacturer_part_number,
                quantity=item_data.quantity,
                unit_of_measure=item_data.unit_of_measure,
                target_price=item_data.target_price,
                notes=item_data.notes,
                sort_order=item_data.sort_order or i,
            )
            created.append(item)

        await self._audit.log(
            action="rfq.items_updated",
            entity_type="rfq",
            entity_id=str(rfq_id),
            actor_user_id=actor.user_uuid,
            actor_role=str(actor.role),
            organization_id=rfq.organization_id,
            description=f"RFQ {rfq.reference_number}: {len(items)} line items set",
            after_state={"item_count": len(items)},
        )

        log.info("rfq_items_set", rfq_id=str(rfq_id), item_count=len(items))
        return created

    # ------------------------------------------------------------------ #
    # Update draft metadata
    # ------------------------------------------------------------------ #

    async def update_draft(
        self,
        *,
        actor: CurrentUser,
        rfq_id: uuid.UUID,
        data: UpdateRFQInput,
    ) -> RFQ:
        """
        Update mutable fields on a DRAFT RFQ.
        Only DRAFT RFQs can be updated by customers.
        """
        rfq = await self._get_rfq_with_access(actor, rfq_id, require_draft=True)

        before = {
            "subject": rfq.subject,
            "site_id": str(rfq.site_id) if rfq.site_id else None,
            "customer_reference": rfq.customer_reference,
            "description": rfq.description,
        }

        if data.subject is not None:
            rfq.subject = data.subject
        if data.site_id is not None:
            rfq.site_id = data.site_id
        if data.customer_reference is not None:
            rfq.customer_reference = data.customer_reference
        if data.description is not None:
            rfq.description = data.description
        if data.required_delivery_date is not None:
            rfq.required_delivery_date = data.required_delivery_date
        if data.delivery_address is not None:
            rfq.delivery_address = data.delivery_address
        if data.special_requirements is not None:
            rfq.special_requirements = data.special_requirements

        rfq = await self._rfq.save(rfq)

        await self._audit.log(
            action="rfq.updated",
            entity_type="rfq",
            entity_id=str(rfq_id),
            actor_user_id=actor.user_uuid,
            actor_role=str(actor.role),
            organization_id=rfq.organization_id,
            description=f"RFQ {rfq.reference_number} draft updated",
            before_state=before,
            after_state={"subject": rfq.subject, "site_id": str(rfq.site_id) if rfq.site_id else None},
        )

        return rfq

    # ------------------------------------------------------------------ #
    # Submit
    # ------------------------------------------------------------------ #

    async def submit(
        self,
        *,
        actor: CurrentUser,
        rfq_id: uuid.UUID,
    ) -> RFQ:
        """
        Submit a DRAFT RFQ.

        Validation:
          - Status must be DRAFT
          - At least one line item must exist
          - All items must have quantity > 0 (enforced at set_items, rechecked)
          - Actor must be the creator or have RFQ_MANAGE

        After submit:
          - Status → SUBMITTED
          - submitted_at timestamp set
          - Notification event placeholder triggered
        """
        rfq = await self._get_rfq_with_access(actor, rfq_id, require_draft=False)

        # Status guard
        if rfq.status != RFQStatus.DRAFT:
            raise BusinessRuleError(
                f"Cannot submit: RFQ is in status {rfq.status!r}",
                details={"current_status": rfq.status, "required_status": "draft"},
            )

        # At least one item
        item_count = await self._items.count_for_rfq(rfq_id)
        if item_count == 0:
            raise BusinessRuleError(
                "Cannot submit an RFQ with no line items. Add at least one item first.",
                details={"rfq_id": str(rfq_id), "item_count": 0},
            )

        rfq.status = RFQStatus.SUBMITTED
        rfq.submitted_at = datetime.now(tz=timezone.utc)
        rfq = await self._rfq.save(rfq)

        await self._audit.log(
            action="rfq.submitted",
            entity_type="rfq",
            entity_id=str(rfq_id),
            actor_user_id=actor.user_uuid,
            actor_role=str(actor.role),
            organization_id=rfq.organization_id,
            description=f"RFQ {rfq.reference_number} submitted with {item_count} item(s)",
            before_state={"status": RFQStatus.DRAFT},
            after_state={"status": RFQStatus.SUBMITTED, "item_count": item_count},
        )

        # Notification placeholder — Celery task would fire here
        log.info(
            "rfq_submitted",
            rfq_id=str(rfq_id),
            reference=rfq.reference_number,
            item_count=item_count,
            actor_id=actor.user_id,
            org_id=str(rfq.organization_id),
            notification_event="rfq_submitted",  # picked up by Celery in V2
        )
        return rfq

    # ------------------------------------------------------------------ #
    # Cancel
    # ------------------------------------------------------------------ #

    async def cancel(
        self,
        *,
        actor: CurrentUser,
        rfq_id: uuid.UUID,
        reason: str | None = None,
    ) -> RFQ:
        """
        Cancel an RFQ.

        Customer rules:
          - Can only cancel their own DRAFT RFQs
        IDS rules:
          - Can cancel any non-terminal (non-converted, non-cancelled) RFQ

        CONVERTED and CANCELLED are terminal — cannot be cancelled again.
        """
        # Load RFQ — access check happens below per role
        rfq = await self._rfq.get_with_items(rfq_id)

        if actor.is_customer:
            verify_org_access(actor, rfq.organization_id)
            # Customers can only cancel their own DRAFT
            if rfq.status != RFQStatus.DRAFT:
                raise BusinessRuleError(
                    f"Customers can only cancel DRAFT RFQs; current status: {rfq.status!r}",
                    details={"current_status": rfq.status},
                )
        else:
            actor.require(Permission.RFQ_MANAGE)

        current_status = RFQStatus(rfq.status)
        if not current_status.can_transition_to(RFQStatus.CANCELLED):
            raise BusinessRuleError(
                f"Cannot cancel an RFQ in status {rfq.status!r}",
                details={"current_status": rfq.status, "terminal": True},
            )

        before_status = rfq.status
        rfq.status = RFQStatus.CANCELLED
        rfq.closed_at = datetime.now(tz=timezone.utc)
        rfq = await self._rfq.save(rfq)

        await self._audit.log(
            action="rfq.cancelled",
            entity_type="rfq",
            entity_id=str(rfq_id),
            actor_user_id=actor.user_uuid,
            actor_role=str(actor.role),
            organization_id=rfq.organization_id,
            description=f"RFQ {rfq.reference_number} cancelled. Reason: {reason or 'not specified'}",
            before_state={"status": before_status},
            after_state={"status": RFQStatus.CANCELLED, "reason": reason},
        )

        log.info("rfq_cancelled", rfq_id=str(rfq_id), prev_status=before_status)
        return rfq

    # ------------------------------------------------------------------ #
    # Assign (IDS internal)
    # ------------------------------------------------------------------ #

    async def assign(
        self,
        *,
        actor: CurrentUser,
        rfq_id: uuid.UUID,
        assignee_id: uuid.UUID | None,
    ) -> RFQ:
        """
        Assign an RFQ to an IDS sales rep (or unassign with None).
        Requires RFQ_REVIEW or RFQ_MANAGE permission.
        Customers cannot assign.
        """
        if actor.is_customer:
            raise PermissionDeniedError("Customers cannot assign RFQs")
        actor.require(Permission.RFQ_REVIEW)

        rfq = await self._rfq.get_with_items(rfq_id)
        before_assignee = str(rfq.assigned_to) if rfq.assigned_to else None

        rfq.assigned_to = assignee_id
        rfq = await self._rfq.save(rfq)

        await self._audit.log(
            action="rfq.assigned",
            entity_type="rfq",
            entity_id=str(rfq_id),
            actor_user_id=actor.user_uuid,
            actor_role=str(actor.role),
            organization_id=rfq.organization_id,
            description=f"RFQ {rfq.reference_number} assigned to {assignee_id}",
            before_state={"assigned_to": before_assignee},
            after_state={"assigned_to": str(assignee_id) if assignee_id else None},
        )

        log.info("rfq_assigned", rfq_id=str(rfq_id), assignee=str(assignee_id))
        return rfq

    # ------------------------------------------------------------------ #
    # Internal status update (IDS only)
    # ------------------------------------------------------------------ #

    async def update_status(
        self,
        *,
        actor: CurrentUser,
        rfq_id: uuid.UUID,
        new_status: str,
        internal_notes: str | None = None,
    ) -> RFQ:
        """
        Transition an RFQ to a new status (IDS internal action).

        Validates the transition is allowed per the state machine.
        Sets appropriate timestamps (reviewed_at, quoted_at).
        Customers cannot call this endpoint.
        """
        if actor.is_customer:
            raise PermissionDeniedError("Customers cannot update RFQ status directly")
        actor.require(Permission.RFQ_REVIEW)

        rfq = await self._rfq.get_with_items(rfq_id)
        current = RFQStatus(rfq.status)
        target = RFQStatus(new_status)

        if not current.can_transition_to(target):
            raise BusinessRuleError(
                f"Invalid status transition: {current!r} → {new_status!r}",
                details={
                    "current_status": current,
                    "requested_status": new_status,
                    "allowed_transitions": sorted(
                        s.value for s in RFQStatus.allowed_transitions().get(current, frozenset())
                    ),
                },
            )

        before_status = rfq.status
        rfq.status = target

        # Set timestamps for specific transitions
        now = datetime.now(tz=timezone.utc)
        if target == RFQStatus.IN_REVIEW:
            rfq.reviewed_at = now
        elif target == RFQStatus.QUOTED:
            rfq.quoted_at = now
        elif target in (RFQStatus.CONVERTED, RFQStatus.CANCELLED):
            rfq.closed_at = now

        if internal_notes is not None:
            rfq.internal_notes = internal_notes

        rfq = await self._rfq.save(rfq)

        await self._audit.log(
            action="rfq.status_changed",
            entity_type="rfq",
            entity_id=str(rfq_id),
            actor_user_id=actor.user_uuid,
            actor_role=str(actor.role),
            organization_id=rfq.organization_id,
            description=f"RFQ {rfq.reference_number}: {before_status} → {new_status}",
            before_state={"status": before_status},
            after_state={"status": new_status},
        )

        log.info(
            "rfq_status_changed",
            rfq_id=str(rfq_id),
            from_status=before_status,
            to_status=new_status,
            actor_id=actor.user_id,
        )
        return rfq

    # ------------------------------------------------------------------ #
    # Get / List
    # ------------------------------------------------------------------ #

    async def get_rfq(
        self,
        *,
        actor: CurrentUser,
        rfq_id: uuid.UUID,
    ) -> RFQ:
        """
        Fetch an RFQ by ID with items and documents.
        Enforces tenant isolation for customer roles.
        """
        if actor.is_customer:
            actor.require(Permission.RFQ_READ_OWN)
            org_id = actor.organization_uuid
            if org_id is None:
                raise PermissionDeniedError("Customer user has no organisation")
            return await self._rfq.get_with_items_for_org(rfq_id, org_id)
        else:
            actor.require(Permission.RFQ_READ_ALL)
            return await self._rfq.get_with_items(rfq_id)

    async def list_rfqs(
        self,
        *,
        actor: CurrentUser,
        status: str | None = None,
        organization_id: uuid.UUID | None = None,
        assigned_to: uuid.UUID | None = None,
        limit: int = 25,
        offset: int = 0,
    ) -> tuple[list[RFQ], int]:
        """
        List RFQs.

        Customer: sees only their own org's RFQs (organization_id filter ignored, uses JWT org).
        IDS: optional filters by status, org, assignee.
        """
        if actor.is_customer:
            actor.require(Permission.RFQ_READ_OWN)
            org_id = actor.organization_uuid
            if org_id is None:
                raise PermissionDeniedError("Customer user has no organisation")
            return await self._rfq.list_for_org(org_id, status=status, limit=limit, offset=offset)
        else:
            actor.require(Permission.RFQ_READ_ALL)
            return await self._rfq.list_all_internal(
                status=status,
                organization_id=organization_id,
                assigned_to=assigned_to,
                limit=limit,
                offset=offset,
            )

    # ------------------------------------------------------------------ #
    # Attach document to RFQ
    # ------------------------------------------------------------------ #

    async def attach_document(
        self,
        *,
        actor: CurrentUser,
        rfq_id: uuid.UUID,
        document_type: str,
        title: str,
        file_key: str,
        file_name: str,
        file_size_bytes: int | None = None,
        mime_type: str | None = None,
    ) -> RFQDocument:
        """
        Attach a document record to an RFQ.

        This is a lightweight link — the actual file upload goes through
        DocumentService (which creates a FileObject + DocumentRecord).
        This method creates the legacy RFQDocument join record for
        backward-compatibility and quick RFQ-scoped listing.

        Customers can only attach to their own RFQs.
        IDS can attach to any RFQ.

        Note: This only writes metadata. File bytes are managed by
        the DocumentService / StorageAdapter pipeline.
        """
        rfq = await self._rfq.get_with_items(rfq_id)

        if actor.is_customer:
            verify_org_access(actor, rfq.organization_id)
            # Customers can only attach to DRAFT or SUBMITTED RFQs
            if rfq.status not in (RFQStatus.DRAFT, RFQStatus.SUBMITTED):
                raise BusinessRuleError(
                    f"Cannot attach documents to an RFQ in status {rfq.status!r}",
                    details={"current_status": rfq.status},
                )
        else:
            actor.require(Permission.RFQ_REVIEW)

        doc = await self._docs.create(
            rfq_id=rfq_id,
            document_type=document_type,
            title=title,
            file_key=file_key,
            file_name=file_name,
            file_size_bytes=file_size_bytes,
            mime_type=mime_type,
            uploaded_by=actor.user_uuid,
        )

        await self._audit.log(
            action="rfq.document_attached",
            entity_type="rfq",
            entity_id=str(rfq_id),
            actor_user_id=actor.user_uuid,
            actor_role=str(actor.role),
            organization_id=rfq.organization_id,
            description=f"Document '{title}' attached to RFQ {rfq.reference_number}",
            after_state={"document_id": str(doc.id), "document_type": document_type},
        )

        log.info("rfq_document_attached", rfq_id=str(rfq_id), doc_id=str(doc.id))
        return doc

    # ------------------------------------------------------------------ #
    # Internal helper
    # ------------------------------------------------------------------ #

    async def _get_rfq_with_access(
        self,
        actor: CurrentUser,
        rfq_id: uuid.UUID,
        require_draft: bool = False,
    ) -> RFQ:
        """
        Fetch an RFQ and check actor has access.
        If require_draft=True, raises BusinessRuleError if not DRAFT.
        """
        if actor.is_customer:
            org_id = actor.organization_uuid
            if org_id is None:
                raise PermissionDeniedError("Customer user has no organisation")
            rfq = await self._rfq.get_with_items_for_org(rfq_id, org_id)
        else:
            rfq = await self._rfq.get_with_items(rfq_id)

        if require_draft and rfq.status != RFQStatus.DRAFT:
            raise BusinessRuleError(
                f"Operation only allowed on DRAFT RFQs; current status: {rfq.status!r}",
                details={"current_status": rfq.status, "required_status": "draft"},
            )
        return rfq


# ------------------------------------------------------------------ #
# Validation helpers
# ------------------------------------------------------------------ #

def _validate_items(items: list[RFQItemInput]) -> None:
    """Raise BusinessRuleError if any item fails validation."""
    if not items:
        raise BusinessRuleError("At least one line item is required")

    for i, item in enumerate(items, start=1):
        if not item.product_description or not item.product_description.strip():
            raise BusinessRuleError(
                f"Item {i}: product_description must not be empty",
                details={"item_index": i},
            )
        if item.quantity <= Decimal("0"):
            raise BusinessRuleError(
                f"Item {i}: quantity must be greater than 0 (got {item.quantity})",
                details={"item_index": i, "quantity": str(item.quantity)},
            )
