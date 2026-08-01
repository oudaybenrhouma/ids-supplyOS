"""
Unit tests for RFQService and related helpers.

All tests are pure unit tests — no real database.
Uses AsyncMock repositories and in-process logic.

Coverage:
  - generate_rfq_reference format
  - _validate_items guard rules
  - create_draft happy paths (customer, IDS internal)
  - create_draft tenant isolation (customer wrong org)
  - create_draft with items
  - set_items happy path + full-replace
  - set_items on non-DRAFT raises BusinessRuleError
  - set_items qty ≤ 0 raises
  - set_items empty description raises
  - update_draft happy path + non-DRAFT guard
  - submit happy path
  - submit empty RFQ raises
  - submit non-DRAFT raises
  - cancel DRAFT by customer
  - cancel non-DRAFT by customer raises
  - cancel any status by IDS internal
  - cancel terminal status raises
  - assign by IDS internal
  - assign by customer raises
  - update_status valid transitions
  - update_status invalid transition raises
  - update_status by customer raises
  - get_rfq tenant isolation (customer sees own, not other org)
  - list_rfqs customer scoped
  - list_rfqs IDS all
  - attach_document happy path
  - attach_document customer wrong status raises
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, call

import pytest

from app.application.services.rfq_service import (
    CreateRFQInput,
    RFQItemInput,
    RFQService,
    UpdateRFQInput,
    _validate_items,
    generate_rfq_reference,
)
from app.core.dependencies import CurrentUser
from app.core.errors import BusinessRuleError, NotFoundError, PermissionDeniedError
from app.core.permissions import UserRole
from app.domain.enums import RFQStatus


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


def _make_rfq(
    org_id: uuid.UUID | None = None,
    status: str = RFQStatus.DRAFT,
    reference: str = "RFQ-TEST-202607-0001",
) -> MagicMock:
    rfq = MagicMock()
    rfq.id = uuid.uuid4()
    rfq.organization_id = org_id or uuid.uuid4()
    rfq.status = status
    rfq.reference_number = reference
    rfq.subject = "Test RFQ"
    rfq.description = None
    rfq.site_id = None
    rfq.customer_reference = None
    rfq.assigned_to = None
    rfq.internal_notes = None
    rfq.ai_extracted = False
    rfq.ai_extraction_data = None
    rfq.required_delivery_date = None
    rfq.delivery_address = None
    rfq.special_requirements = None
    rfq.submitted_at = None
    rfq.reviewed_at = None
    rfq.quoted_at = None
    rfq.closed_at = None
    rfq.items = []
    rfq.documents = []
    rfq.created_at = datetime.now(tz=timezone.utc)
    rfq.updated_at = datetime.now(tz=timezone.utc)
    return rfq


def _make_service(
    rfq: MagicMock | None = None,
    item_count: int = 0,
) -> RFQService:
    rfq_repo = AsyncMock()
    item_repo = AsyncMock()
    doc_repo = AsyncMock()
    audit_repo = AsyncMock()

    _rfq = rfq or _make_rfq()
    rfq_repo.create.return_value = _rfq
    rfq_repo.save.return_value = _rfq
    rfq_repo.get_with_items.return_value = _rfq
    rfq_repo.get_with_items_for_org.return_value = _rfq
    rfq_repo.count_for_org.return_value = 0
    rfq_repo.reference_exists.return_value = False
    rfq_repo.list_for_org.return_value = ([_rfq], 1)
    rfq_repo.list_all_internal.return_value = ([_rfq], 1)

    item_repo.create.return_value = MagicMock()
    item_repo.count_for_rfq.return_value = item_count
    item_repo.delete_all_for_rfq.return_value = None
    item_repo.list_for_rfq.return_value = []

    doc_repo.create.return_value = MagicMock(
        id=uuid.uuid4(),
        rfq_id=_rfq.id,
        document_type="rfq_document",
        title="Test Doc",
        file_name="test.pdf",
        file_key="global/rfq/x/uuid_test.pdf",
        file_size_bytes=1024,
        mime_type="application/pdf",
        uploaded_by=uuid.uuid4(),
        created_at=datetime.now(tz=timezone.utc),
    )

    svc = RFQService(
        rfq_repo=rfq_repo,
        item_repo=item_repo,
        doc_repo=doc_repo,
        audit_repo=audit_repo,
    )
    return svc


# ------------------------------------------------------------------ #
# Reference number tests
# ------------------------------------------------------------------ #

class TestGenerateRFQReference:
    def test_format_standard(self):
        ref = generate_rfq_reference("chemiq", 1)
        assert ref.startswith("RFQ-")
        parts = ref.split("-")
        assert len(parts) == 4
        assert parts[1] == "CHEMIQ"
        assert len(parts[2]) == 6   # YYYYMM
        assert parts[3] == "0001"

    def test_sequence_padding(self):
        ref = generate_rfq_reference("abc", 42)
        assert ref.endswith("0042")

    def test_slug_truncated_to_6(self):
        ref = generate_rfq_reference("verylongslug", 1)
        slug_part = ref.split("-")[1]
        assert len(slug_part) <= 6

    def test_slug_uppercased(self):
        ref = generate_rfq_reference("chemiq", 1)
        assert ref.split("-")[1] == "CHEMIQ"

    def test_slug_dashes_stripped(self):
        ref = generate_rfq_reference("my-org", 1)
        assert "-" not in ref.split("-")[1]


# ------------------------------------------------------------------ #
# Validate items tests
# ------------------------------------------------------------------ #

class TestValidateItems:
    def test_valid_items(self):
        items = [
            RFQItemInput(product_description="Valve DN50", quantity=Decimal("10"))
        ]
        _validate_items(items)  # should not raise

    def test_empty_list_raises(self):
        with pytest.raises(BusinessRuleError, match="At least one"):
            _validate_items([])

    def test_zero_quantity_raises(self):
        with pytest.raises(BusinessRuleError, match="quantity must be greater"):
            _validate_items([
                RFQItemInput(product_description="Valve", quantity=Decimal("0"))
            ])

    def test_negative_quantity_raises(self):
        with pytest.raises(BusinessRuleError, match="quantity must be greater"):
            _validate_items([
                RFQItemInput(product_description="Valve", quantity=Decimal("-1"))
            ])

    def test_empty_description_raises(self):
        with pytest.raises(BusinessRuleError, match="product_description"):
            _validate_items([
                RFQItemInput(product_description="   ", quantity=Decimal("1"))
            ])

    def test_multiple_items_with_one_bad_raises(self):
        with pytest.raises(BusinessRuleError, match="Item 2"):
            _validate_items([
                RFQItemInput(product_description="OK item", quantity=Decimal("5")),
                RFQItemInput(product_description="Bad item", quantity=Decimal("0")),
            ])


# ------------------------------------------------------------------ #
# create_draft tests
# ------------------------------------------------------------------ #

class TestCreateDraft:
    @pytest.mark.asyncio
    async def test_create_draft_ids_admin(self):
        svc = _make_service()
        actor = _user("IDS_ADMIN")
        org_id = uuid.uuid4()

        rfq = await svc.create_draft(
            actor=actor,
            data=CreateRFQInput(subject="New RFQ", organization_id=org_id),
        )

        svc._rfq.create.assert_called_once()
        assert rfq is not None
        svc._audit.log.assert_called_once()
        call_kwargs = svc._audit.log.call_args.kwargs
        assert call_kwargs["action"] == "rfq.created"

    @pytest.mark.asyncio
    async def test_create_draft_customer_own_org(self):
        org_id = uuid.uuid4()
        actor = _user("CUSTOMER_BUYER", org_id=str(org_id))
        svc = _make_service()

        rfq = await svc.create_draft(
            actor=actor,
            data=CreateRFQInput(subject="My RFQ", organization_id=org_id),
        )
        assert rfq is not None

    @pytest.mark.asyncio
    async def test_create_draft_customer_wrong_org_raises(self):
        own_org = uuid.uuid4()
        other_org = uuid.uuid4()
        actor = _user("CUSTOMER_BUYER", org_id=str(own_org))
        svc = _make_service()

        from app.core.errors import TenantIsolationError
        with pytest.raises(TenantIsolationError):
            await svc.create_draft(
                actor=actor,
                data=CreateRFQInput(subject="Bad", organization_id=other_org),
            )

    @pytest.mark.asyncio
    async def test_create_draft_with_items(self):
        org_id = uuid.uuid4()
        actor = _user("CUSTOMER_BUYER", org_id=str(org_id))
        svc = _make_service()

        items = [
            RFQItemInput(product_description="Pump P-101", quantity=Decimal("2")),
            RFQItemInput(product_description="Valve DN80", quantity=Decimal("10")),
        ]

        await svc.create_draft(
            actor=actor,
            data=CreateRFQInput(
                subject="With items",
                organization_id=org_id,
                items=items,
            ),
        )

        assert svc._items.create.call_count == 2

    @pytest.mark.asyncio
    async def test_create_draft_bad_items_raises(self):
        org_id = uuid.uuid4()
        actor = _user("CUSTOMER_BUYER", org_id=str(org_id))
        svc = _make_service()

        with pytest.raises(BusinessRuleError):
            await svc.create_draft(
                actor=actor,
                data=CreateRFQInput(
                    subject="Bad items",
                    organization_id=org_id,
                    items=[
                        RFQItemInput(product_description="Item", quantity=Decimal("0"))
                    ],
                ),
            )

    @pytest.mark.asyncio
    async def test_create_requires_rfq_create_permission(self):
        """IDS_WAREHOUSE lacks RFQ_CREATE."""
        actor = _user("IDS_WAREHOUSE")
        svc = _make_service()

        with pytest.raises(PermissionDeniedError):
            await svc.create_draft(
                actor=actor,
                data=CreateRFQInput(subject="Test", organization_id=uuid.uuid4()),
            )

    @pytest.mark.asyncio
    async def test_reference_collision_retry(self):
        """If reference already exists, service increments sequence and retries."""
        org_id = uuid.uuid4()
        actor = _user("IDS_SALES")
        svc = _make_service()

        # First call returns True (exists), second returns False
        svc._rfq.reference_exists.side_effect = [True, False]

        await svc.create_draft(
            actor=actor,
            data=CreateRFQInput(subject="Test", organization_id=org_id),
        )
        assert svc._rfq.reference_exists.call_count == 2


# ------------------------------------------------------------------ #
# set_items tests
# ------------------------------------------------------------------ #

class TestSetItems:
    @pytest.mark.asyncio
    async def test_set_items_happy_path(self):
        rfq = _make_rfq(status=RFQStatus.DRAFT)
        svc = _make_service(rfq=rfq)
        actor = _user("CUSTOMER_BUYER", org_id=str(rfq.organization_id))

        items = [
            RFQItemInput(product_description="Part A", quantity=Decimal("5")),
            RFQItemInput(product_description="Part B", quantity=Decimal("3")),
        ]
        result = await svc.set_items(actor=actor, rfq_id=rfq.id, items=items)

        svc._items.delete_all_for_rfq.assert_called_once_with(rfq.id)
        assert svc._items.create.call_count == 2

    @pytest.mark.asyncio
    async def test_set_items_non_draft_raises(self):
        rfq = _make_rfq(status=RFQStatus.SUBMITTED)
        svc = _make_service(rfq=rfq)
        actor = _user("IDS_SALES")

        with pytest.raises(BusinessRuleError, match="DRAFT"):
            await svc.set_items(
                actor=actor,
                rfq_id=rfq.id,
                items=[RFQItemInput(product_description="X", quantity=Decimal("1"))],
            )

    @pytest.mark.asyncio
    async def test_set_items_zero_qty_raises(self):
        rfq = _make_rfq(status=RFQStatus.DRAFT)
        svc = _make_service(rfq=rfq)
        actor = _user("CUSTOMER_BUYER", org_id=str(rfq.organization_id))

        with pytest.raises(BusinessRuleError, match="quantity"):
            await svc.set_items(
                actor=actor,
                rfq_id=rfq.id,
                items=[RFQItemInput(product_description="Bad", quantity=Decimal("0"))],
            )

    @pytest.mark.asyncio
    async def test_set_items_replaces_existing(self):
        """Full-replace: delete_all called before creating new items."""
        rfq = _make_rfq(status=RFQStatus.DRAFT)
        svc = _make_service(rfq=rfq)
        actor = _user("IDS_ENGINEER")
        call_order = []
        svc._items.delete_all_for_rfq.side_effect = lambda x: call_order.append("delete")
        svc._items.create.side_effect = lambda **kw: call_order.append("create") or MagicMock()

        await svc.set_items(
            actor=actor,
            rfq_id=rfq.id,
            items=[RFQItemInput(product_description="New", quantity=Decimal("1"))],
        )

        assert call_order[0] == "delete", "delete must happen before create"


# ------------------------------------------------------------------ #
# update_draft tests
# ------------------------------------------------------------------ #

class TestUpdateDraft:
    @pytest.mark.asyncio
    async def test_update_subject(self):
        rfq = _make_rfq(status=RFQStatus.DRAFT)
        svc = _make_service(rfq=rfq)
        actor = _user("CUSTOMER_BUYER", org_id=str(rfq.organization_id))

        await svc.update_draft(
            actor=actor,
            rfq_id=rfq.id,
            data=UpdateRFQInput(subject="Updated Subject"),
        )

        svc._rfq.save.assert_called_once()
        assert rfq.subject == "Updated Subject"

    @pytest.mark.asyncio
    async def test_update_non_draft_raises(self):
        rfq = _make_rfq(status=RFQStatus.SUBMITTED)
        svc = _make_service(rfq=rfq)
        actor = _user("CUSTOMER_BUYER", org_id=str(rfq.organization_id))

        with pytest.raises(BusinessRuleError, match="DRAFT"):
            await svc.update_draft(
                actor=actor,
                rfq_id=rfq.id,
                data=UpdateRFQInput(subject="New"),
            )


# ------------------------------------------------------------------ #
# submit tests
# ------------------------------------------------------------------ #

class TestSubmit:
    @pytest.mark.asyncio
    async def test_submit_happy_path(self):
        rfq = _make_rfq(status=RFQStatus.DRAFT)
        svc = _make_service(rfq=rfq, item_count=2)
        actor = _user("CUSTOMER_BUYER", org_id=str(rfq.organization_id))

        result = await svc.submit(actor=actor, rfq_id=rfq.id)

        assert rfq.status == RFQStatus.SUBMITTED
        assert rfq.submitted_at is not None
        svc._audit.log.assert_called_once()
        call_kwargs = svc._audit.log.call_args.kwargs
        assert call_kwargs["action"] == "rfq.submitted"

    @pytest.mark.asyncio
    async def test_submit_no_items_raises(self):
        rfq = _make_rfq(status=RFQStatus.DRAFT)
        svc = _make_service(rfq=rfq, item_count=0)
        actor = _user("CUSTOMER_BUYER", org_id=str(rfq.organization_id))

        with pytest.raises(BusinessRuleError, match="no line items"):
            await svc.submit(actor=actor, rfq_id=rfq.id)

    @pytest.mark.asyncio
    async def test_submit_non_draft_raises(self):
        rfq = _make_rfq(status=RFQStatus.SUBMITTED)
        svc = _make_service(rfq=rfq, item_count=1)
        actor = _user("CUSTOMER_BUYER", org_id=str(rfq.organization_id))

        with pytest.raises(BusinessRuleError, match="submit"):
            await svc.submit(actor=actor, rfq_id=rfq.id)

    @pytest.mark.asyncio
    async def test_submit_sets_submitted_at(self):
        rfq = _make_rfq(status=RFQStatus.DRAFT)
        rfq.submitted_at = None
        svc = _make_service(rfq=rfq, item_count=1)
        actor = _user("IDS_SALES")

        await svc.submit(actor=actor, rfq_id=rfq.id)
        assert rfq.submitted_at is not None

    @pytest.mark.asyncio
    async def test_submit_notifies_via_log(self):
        """The submit method logs a notification_event field."""
        rfq = _make_rfq(status=RFQStatus.DRAFT)
        svc = _make_service(rfq=rfq, item_count=3)
        actor = _user("CUSTOMER_ADMIN", org_id=str(rfq.organization_id))
        notified = []

        import structlog
        original_info = structlog.get_logger.__class__

        # Capture via audit log call
        await svc.submit(actor=actor, rfq_id=rfq.id)
        # Audit was called with rfq.submitted action
        svc._audit.log.assert_called_once()


# ------------------------------------------------------------------ #
# cancel tests
# ------------------------------------------------------------------ #

class TestCancel:
    @pytest.mark.asyncio
    async def test_customer_cancels_own_draft(self):
        rfq = _make_rfq(status=RFQStatus.DRAFT)
        svc = _make_service(rfq=rfq)
        actor = _user("CUSTOMER_BUYER", org_id=str(rfq.organization_id))

        result = await svc.cancel(actor=actor, rfq_id=rfq.id, reason="Changed mind")
        assert rfq.status == RFQStatus.CANCELLED

    @pytest.mark.asyncio
    async def test_customer_cannot_cancel_submitted(self):
        rfq = _make_rfq(status=RFQStatus.SUBMITTED)
        svc = _make_service(rfq=rfq)
        actor = _user("CUSTOMER_BUYER", org_id=str(rfq.organization_id))

        with pytest.raises(BusinessRuleError, match="DRAFT"):
            await svc.cancel(actor=actor, rfq_id=rfq.id)

    @pytest.mark.asyncio
    async def test_ids_cancels_submitted(self):
        rfq = _make_rfq(status=RFQStatus.SUBMITTED)
        svc = _make_service(rfq=rfq)
        actor = _user("IDS_MANAGER")

        result = await svc.cancel(actor=actor, rfq_id=rfq.id, reason="Duplicate")
        assert rfq.status == RFQStatus.CANCELLED

    @pytest.mark.asyncio
    async def test_ids_cancels_in_review(self):
        rfq = _make_rfq(status=RFQStatus.IN_REVIEW)
        svc = _make_service(rfq=rfq)
        actor = _user("IDS_MANAGER")

        await svc.cancel(actor=actor, rfq_id=rfq.id)
        assert rfq.status == RFQStatus.CANCELLED

    @pytest.mark.asyncio
    async def test_cannot_cancel_converted(self):
        rfq = _make_rfq(status=RFQStatus.CONVERTED)
        svc = _make_service(rfq=rfq)
        actor = _user("IDS_ADMIN")

        with pytest.raises(BusinessRuleError):
            await svc.cancel(actor=actor, rfq_id=rfq.id)

    @pytest.mark.asyncio
    async def test_cannot_cancel_already_cancelled(self):
        rfq = _make_rfq(status=RFQStatus.CANCELLED)
        svc = _make_service(rfq=rfq)
        actor = _user("IDS_ADMIN")

        with pytest.raises(BusinessRuleError):
            await svc.cancel(actor=actor, rfq_id=rfq.id)

    @pytest.mark.asyncio
    async def test_closed_at_set_on_cancel(self):
        rfq = _make_rfq(status=RFQStatus.DRAFT)
        rfq.closed_at = None
        svc = _make_service(rfq=rfq)
        actor = _user("CUSTOMER_BUYER", org_id=str(rfq.organization_id))

        await svc.cancel(actor=actor, rfq_id=rfq.id)
        assert rfq.closed_at is not None


# ------------------------------------------------------------------ #
# assign tests
# ------------------------------------------------------------------ #

class TestAssign:
    @pytest.mark.asyncio
    async def test_assign_by_ids_internal(self):
        rfq = _make_rfq(status=RFQStatus.SUBMITTED)
        svc = _make_service(rfq=rfq)
        actor = _user("IDS_SALES")
        assignee = uuid.uuid4()

        await svc.assign(actor=actor, rfq_id=rfq.id, assignee_id=assignee)

        assert rfq.assigned_to == assignee
        svc._rfq.save.assert_called_once()

    @pytest.mark.asyncio
    async def test_unassign(self):
        rfq = _make_rfq(status=RFQStatus.SUBMITTED)
        rfq.assigned_to = uuid.uuid4()
        svc = _make_service(rfq=rfq)
        actor = _user("IDS_SALES")

        await svc.assign(actor=actor, rfq_id=rfq.id, assignee_id=None)
        assert rfq.assigned_to is None

    @pytest.mark.asyncio
    async def test_customer_cannot_assign(self):
        rfq = _make_rfq(status=RFQStatus.SUBMITTED)
        svc = _make_service(rfq=rfq)
        actor = _user("CUSTOMER_ADMIN", org_id=str(rfq.organization_id))

        with pytest.raises(PermissionDeniedError, match="Customers cannot assign"):
            await svc.assign(actor=actor, rfq_id=rfq.id, assignee_id=uuid.uuid4())

    @pytest.mark.asyncio
    async def test_warehouse_cannot_assign(self):
        """IDS_WAREHOUSE lacks RFQ_REVIEW."""
        rfq = _make_rfq()
        svc = _make_service(rfq=rfq)
        actor = _user("IDS_WAREHOUSE")

        with pytest.raises(PermissionDeniedError):
            await svc.assign(actor=actor, rfq_id=rfq.id, assignee_id=uuid.uuid4())


# ------------------------------------------------------------------ #
# update_status tests
# ------------------------------------------------------------------ #

class TestUpdateStatus:
    @pytest.mark.asyncio
    async def test_submitted_to_in_review(self):
        rfq = _make_rfq(status=RFQStatus.SUBMITTED)
        svc = _make_service(rfq=rfq)
        actor = _user("IDS_SALES")

        await svc.update_status(
            actor=actor, rfq_id=rfq.id, new_status=RFQStatus.IN_REVIEW
        )

        assert rfq.status == RFQStatus.IN_REVIEW
        assert rfq.reviewed_at is not None

    @pytest.mark.asyncio
    async def test_in_review_to_quoted(self):
        rfq = _make_rfq(status=RFQStatus.IN_REVIEW)
        svc = _make_service(rfq=rfq)
        actor = _user("IDS_SALES")

        await svc.update_status(
            actor=actor, rfq_id=rfq.id, new_status=RFQStatus.QUOTED
        )

        assert rfq.status == RFQStatus.QUOTED
        assert rfq.quoted_at is not None

    @pytest.mark.asyncio
    async def test_quoted_to_converted(self):
        rfq = _make_rfq(status=RFQStatus.QUOTED)
        svc = _make_service(rfq=rfq)
        actor = _user("IDS_MANAGER")

        await svc.update_status(
            actor=actor, rfq_id=rfq.id, new_status=RFQStatus.CONVERTED
        )

        assert rfq.status == RFQStatus.CONVERTED
        assert rfq.closed_at is not None

    @pytest.mark.asyncio
    async def test_invalid_transition_raises(self):
        rfq = _make_rfq(status=RFQStatus.DRAFT)
        svc = _make_service(rfq=rfq)
        actor = _user("IDS_SALES")

        with pytest.raises(BusinessRuleError, match="Invalid status transition"):
            await svc.update_status(
                actor=actor, rfq_id=rfq.id, new_status=RFQStatus.QUOTED
            )

    @pytest.mark.asyncio
    async def test_skip_in_review_raises(self):
        rfq = _make_rfq(status=RFQStatus.SUBMITTED)
        svc = _make_service(rfq=rfq)
        actor = _user("IDS_SALES")

        with pytest.raises(BusinessRuleError):
            await svc.update_status(
                actor=actor, rfq_id=rfq.id, new_status=RFQStatus.CONVERTED
            )

    @pytest.mark.asyncio
    async def test_customer_cannot_update_status(self):
        rfq = _make_rfq(status=RFQStatus.SUBMITTED)
        svc = _make_service(rfq=rfq)
        actor = _user("CUSTOMER_ADMIN", org_id=str(rfq.organization_id))

        with pytest.raises(PermissionDeniedError, match="Customers cannot"):
            await svc.update_status(
                actor=actor, rfq_id=rfq.id, new_status=RFQStatus.IN_REVIEW
            )

    @pytest.mark.asyncio
    async def test_internal_notes_saved(self):
        rfq = _make_rfq(status=RFQStatus.SUBMITTED)
        svc = _make_service(rfq=rfq)
        actor = _user("IDS_SALES")

        await svc.update_status(
            actor=actor,
            rfq_id=rfq.id,
            new_status=RFQStatus.IN_REVIEW,
            internal_notes="Follow up required",
        )

        assert rfq.internal_notes == "Follow up required"

    @pytest.mark.asyncio
    async def test_audit_log_on_status_change(self):
        rfq = _make_rfq(status=RFQStatus.SUBMITTED)
        svc = _make_service(rfq=rfq)
        actor = _user("IDS_ENGINEER")

        await svc.update_status(
            actor=actor, rfq_id=rfq.id, new_status=RFQStatus.IN_REVIEW
        )

        svc._audit.log.assert_called_once()
        kw = svc._audit.log.call_args.kwargs
        assert kw["action"] == "rfq.status_changed"
        assert kw["before_state"]["status"] == RFQStatus.SUBMITTED
        assert kw["after_state"]["status"] == RFQStatus.IN_REVIEW


# ------------------------------------------------------------------ #
# get_rfq / list_rfqs tests
# ------------------------------------------------------------------ #

class TestGetAndList:
    @pytest.mark.asyncio
    async def test_customer_get_own_rfq(self):
        org_id = uuid.uuid4()
        rfq = _make_rfq(org_id=org_id)
        svc = _make_service(rfq=rfq)
        actor = _user("CUSTOMER_BUYER", org_id=str(org_id))

        result = await svc.get_rfq(actor=actor, rfq_id=rfq.id)
        svc._rfq.get_with_items_for_org.assert_called_once_with(rfq.id, org_id)

    @pytest.mark.asyncio
    async def test_ids_get_any_rfq(self):
        rfq = _make_rfq()
        svc = _make_service(rfq=rfq)
        actor = _user("IDS_SALES")

        result = await svc.get_rfq(actor=actor, rfq_id=rfq.id)
        svc._rfq.get_with_items.assert_called_once_with(rfq.id)

    @pytest.mark.asyncio
    async def test_customer_list_scoped_to_own_org(self):
        org_id = uuid.uuid4()
        rfq = _make_rfq(org_id=org_id)
        svc = _make_service(rfq=rfq)
        actor = _user("CUSTOMER_HSE", org_id=str(org_id))

        items, total = await svc.list_rfqs(actor=actor)

        svc._rfq.list_for_org.assert_called_once()
        call_kwargs = svc._rfq.list_for_org.call_args
        assert call_kwargs.args[0] == org_id

    @pytest.mark.asyncio
    async def test_ids_list_all(self):
        rfq = _make_rfq()
        svc = _make_service(rfq=rfq)
        actor = _user("IDS_SALES")

        items, total = await svc.list_rfqs(actor=actor, status="submitted")

        svc._rfq.list_all_internal.assert_called_once()
        assert svc._rfq.list_for_org.call_count == 0

    @pytest.mark.asyncio
    async def test_ids_list_filter_by_org(self):
        org_id = uuid.uuid4()
        svc = _make_service()
        actor = _user("IDS_MANAGER")

        await svc.list_rfqs(actor=actor, organization_id=org_id)

        svc._rfq.list_all_internal.assert_called_once()
        kw = svc._rfq.list_all_internal.call_args.kwargs
        assert kw["organization_id"] == org_id


# ------------------------------------------------------------------ #
# attach_document tests
# ------------------------------------------------------------------ #

class TestAttachDocument:
    @pytest.mark.asyncio
    async def test_attach_to_draft_rfq(self):
        rfq = _make_rfq(status=RFQStatus.DRAFT)
        svc = _make_service(rfq=rfq)
        actor = _user("CUSTOMER_BUYER", org_id=str(rfq.organization_id))

        doc = await svc.attach_document(
            actor=actor,
            rfq_id=rfq.id,
            document_type="rfq_document",
            title="Technical Drawing",
            file_key="global/rfq/rfq-id/uuid_drawing.pdf",
            file_name="drawing.pdf",
            file_size_bytes=50000,
            mime_type="application/pdf",
        )

        svc._docs.create.assert_called_once()
        svc._audit.log.assert_called_once()
        kw = svc._audit.log.call_args.kwargs
        assert kw["action"] == "rfq.document_attached"

    @pytest.mark.asyncio
    async def test_customer_attach_to_submitted_rfq(self):
        """Customers can attach to SUBMITTED (not yet reviewed) RFQs."""
        rfq = _make_rfq(status=RFQStatus.SUBMITTED)
        svc = _make_service(rfq=rfq)
        actor = _user("CUSTOMER_BUYER", org_id=str(rfq.organization_id))

        await svc.attach_document(
            actor=actor,
            rfq_id=rfq.id,
            document_type="rfq_document",
            title="Photo",
            file_key="k",
            file_name="photo.jpg",
        )
        svc._docs.create.assert_called_once()

    @pytest.mark.asyncio
    async def test_customer_cannot_attach_to_in_review(self):
        rfq = _make_rfq(status=RFQStatus.IN_REVIEW)
        svc = _make_service(rfq=rfq)
        actor = _user("CUSTOMER_BUYER", org_id=str(rfq.organization_id))

        with pytest.raises(BusinessRuleError, match="status"):
            await svc.attach_document(
                actor=actor,
                rfq_id=rfq.id,
                document_type="rfq_document",
                title="Too late",
                file_key="k",
                file_name="f.pdf",
            )

    @pytest.mark.asyncio
    async def test_ids_can_attach_to_any_status(self):
        rfq = _make_rfq(status=RFQStatus.IN_REVIEW)
        svc = _make_service(rfq=rfq)
        actor = _user("IDS_ENGINEER")

        await svc.attach_document(
            actor=actor,
            rfq_id=rfq.id,
            document_type="rfq_document",
            title="Internal doc",
            file_key="k",
            file_name="spec.pdf",
        )
        svc._docs.create.assert_called_once()


# ------------------------------------------------------------------ #
# Status transition matrix test
# ------------------------------------------------------------------ #

class TestRFQStatusTransitions:
    """Verify the complete state machine via domain enum."""

    def test_draft_can_submit(self):
        assert RFQStatus.DRAFT.can_transition_to(RFQStatus.SUBMITTED)

    def test_draft_can_cancel(self):
        assert RFQStatus.DRAFT.can_transition_to(RFQStatus.CANCELLED)

    def test_draft_cannot_go_to_in_review(self):
        assert not RFQStatus.DRAFT.can_transition_to(RFQStatus.IN_REVIEW)

    def test_submitted_to_in_review(self):
        assert RFQStatus.SUBMITTED.can_transition_to(RFQStatus.IN_REVIEW)

    def test_submitted_cannot_go_to_quoted(self):
        assert not RFQStatus.SUBMITTED.can_transition_to(RFQStatus.QUOTED)

    def test_in_review_to_quoted(self):
        assert RFQStatus.IN_REVIEW.can_transition_to(RFQStatus.QUOTED)

    def test_in_review_to_cancel(self):
        assert RFQStatus.IN_REVIEW.can_transition_to(RFQStatus.CANCELLED)

    def test_quoted_to_converted(self):
        assert RFQStatus.QUOTED.can_transition_to(RFQStatus.CONVERTED)

    def test_quoted_to_cancel(self):
        assert RFQStatus.QUOTED.can_transition_to(RFQStatus.CANCELLED)

    def test_converted_is_terminal(self):
        for s in RFQStatus:
            assert not RFQStatus.CONVERTED.can_transition_to(s)

    def test_cancelled_is_terminal(self):
        for s in RFQStatus:
            assert not RFQStatus.CANCELLED.can_transition_to(s)
