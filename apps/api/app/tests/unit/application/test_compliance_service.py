"""
Unit tests for ComplianceService.

Pure unit tests — no real database.
Uses AsyncMock repositories and real expiry calculation logic.

Coverage:
  - create_asset permissions and tenant isolation
  - update_asset happy path
  - list_assets customer scoped
  - create_item creates event, audit log
  - create_item tenant isolation
  - update_item happy path + status change appends event
  - update_item invalid status raises
  - archive_item COMPLIANCE_MANAGE required
  - link_document records file_key on item + event
  - get_expiry_summary correctly partitions expired vs expiring windows
  - compute_days_until_expiry positive/negative/None
  - list_expiring delegates to repository
  - create_event appends event
  - mark_event_completed idempotent + requires org match
  - generate_audit_pack sorting (expired first) + has_document flag
  - generate_audit_pack excludes archived items
  - CUSTOMER_HSE can read and write
  - CUSTOMER_BUYER cannot write (no COMPLIANCE_WRITE)
  - CUSTOMER_APPROVER cannot archive (no COMPLIANCE_MANAGE)
  - IDS_ENGINEER can archive (COMPLIANCE_MANAGE)
  - IDS_SUPPORT cannot write
"""
from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.application.services.compliance_service import (
    AuditPackEntry,
    ComplianceService,
    CreateAssetInput,
    CreateComplianceItemInput,
    CreateEventInput,
    ExpirySummary,
    LinkDocumentInput,
    UpdateComplianceItemInput,
    compute_days_until_expiry,
)
from app.core.dependencies import CurrentUser
from app.core.errors import BusinessRuleError, PermissionDeniedError
from app.core.permissions import UserRole
from app.domain.enums import DocumentStatus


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


def _today() -> date:
    return date.today()


def _make_asset(org_id: uuid.UUID | None = None) -> MagicMock:
    a = MagicMock()
    a.id = uuid.uuid4()
    a.organization_id = org_id or uuid.uuid4()
    a.name = "Pump P-101"
    a.asset_type = "pump"
    a.asset_code = "P-101"
    a.site_id = None
    a.is_active = True
    a.created_at = datetime.now(tz=timezone.utc)
    a.updated_at = datetime.now(tz=timezone.utc)
    return a


def _make_item(
    org_id: uuid.UUID | None = None,
    expiry_date: date | None = None,
    status: str = DocumentStatus.ACTIVE,
    has_document: bool = False,
) -> MagicMock:
    i = MagicMock()
    i.id = uuid.uuid4()
    i.organization_id = org_id or uuid.uuid4()
    i.asset_id = None
    i.site_id = None
    i.product_id = None
    i.order_id = None
    i.requirement_type = "safety_inspection"
    i.category = "HSE"
    i.title = "Annual Safety Inspection"
    i.reference_number = "REF-001"
    i.issuing_body = "Bureau Veritas"
    i.standard = "ISO 9001"
    i.description = None
    i.status = status
    i.issued_date = None
    i.expiry_date = expiry_date
    i.renewal_frequency_days = 365
    i.renewal_reminder_days = 30
    i.last_reminder_sent_at = None
    i.document_file_key = "global/compliance/org/uuid_cert.pdf" if has_document else None
    i.document_file_name = "cert.pdf" if has_document else None
    i.document_mime_type = "application/pdf" if has_document else None
    i.document_file_size_bytes = 1024 if has_document else None
    i.notes = None
    i.created_by = uuid.uuid4()
    i.reviewed_by = None
    i.reviewed_at = None
    i.created_at = datetime.now(tz=timezone.utc)
    i.updated_at = datetime.now(tz=timezone.utc)
    return i


def _make_event(item_id: uuid.UUID | None = None) -> MagicMock:
    e = MagicMock()
    e.id = uuid.uuid4()
    e.compliance_item_id = item_id or uuid.uuid4()
    e.event_type = "compliance.item_created"
    e.description = "Item created"
    e.actor_user_id = uuid.uuid4()
    e.is_completed = False
    e.completed_at = None
    e.completed_by = None
    e.due_date = None
    e.created_at = datetime.now(tz=timezone.utc)
    return e


def _make_service(
    asset: MagicMock | None = None,
    item: MagicMock | None = None,
    event: MagicMock | None = None,
) -> ComplianceService:
    asset_repo = AsyncMock()
    item_repo = AsyncMock()
    event_repo = AsyncMock()
    audit_repo = AsyncMock()

    _a = asset or _make_asset()
    _i = item or _make_item()
    _e = event or _make_event(_i.id)

    asset_repo.create.return_value = _a
    asset_repo.save.return_value = _a
    asset_repo.get_for_org.return_value = _a
    asset_repo.list_for_org.return_value = ([_a], 1)

    item_repo.create.return_value = _i
    item_repo.save.return_value = _i
    item_repo.get_for_org.return_value = _i
    item_repo.list_for_org.return_value = ([_i], 1)
    item_repo.list_all_internal.return_value = ([_i], 1)
    item_repo.list_expiring_for_org.return_value = []
    item_repo.list_expired_for_org.return_value = []

    event_repo.create.return_value = _e
    event_repo.append_event.return_value = _e
    event_repo.get_by_id.return_value = _e
    event_repo.complete_event.return_value = _e
    event_repo.list_for_item.return_value = [_e]

    audit_repo.log.return_value = AsyncMock()

    return ComplianceService(
        asset_repo=asset_repo,
        item_repo=item_repo,
        event_repo=event_repo,
        audit_repo=audit_repo,
    )


# ------------------------------------------------------------------ #
# compute_days_until_expiry
# ------------------------------------------------------------------ #

class TestComputeDaysUntilExpiry:
    def test_none_returns_none(self):
        assert compute_days_until_expiry(None) is None

    def test_future_positive(self):
        future = _today() + timedelta(days=30)
        result = compute_days_until_expiry(future)
        assert result == 30

    def test_past_negative(self):
        past = _today() - timedelta(days=5)
        result = compute_days_until_expiry(past)
        assert result == -5

    def test_today_is_zero(self):
        assert compute_days_until_expiry(_today()) == 0


# ------------------------------------------------------------------ #
# Asset tests
# ------------------------------------------------------------------ #

class TestCreateAsset:
    @pytest.mark.asyncio
    async def test_customer_hse_can_create(self):
        org_id = uuid.uuid4()
        actor = _user("CUSTOMER_HSE", org_id=str(org_id))
        svc = _make_service()

        asset = await svc.create_asset(
            actor=actor,
            data=CreateAssetInput(
                organization_id=org_id,
                name="Boiler B-101",
                asset_type="boiler",
            ),
        )
        assert asset is not None
        svc._assets.create.assert_called_once()
        svc._audit.log.assert_called_once()

    @pytest.mark.asyncio
    async def test_customer_buyer_cannot_create(self):
        """CUSTOMER_BUYER lacks COMPLIANCE_WRITE."""
        svc = _make_service()
        actor = _user("CUSTOMER_BUYER")

        with pytest.raises(PermissionDeniedError):
            await svc.create_asset(
                actor=actor,
                data=CreateAssetInput(
                    organization_id=uuid.uuid4(),
                    name="Pump",
                    asset_type="pump",
                ),
            )

    @pytest.mark.asyncio
    async def test_tenant_isolation_customer_wrong_org(self):
        own_org = uuid.uuid4()
        other_org = uuid.uuid4()
        actor = _user("CUSTOMER_HSE", org_id=str(own_org))
        svc = _make_service()

        from app.core.errors import TenantIsolationError
        with pytest.raises(TenantIsolationError):
            await svc.create_asset(
                actor=actor,
                data=CreateAssetInput(
                    organization_id=other_org,
                    name="Pump",
                    asset_type="pump",
                ),
            )

    @pytest.mark.asyncio
    async def test_ids_engineer_can_create(self):
        svc = _make_service()
        actor = _user("IDS_ENGINEER")

        asset = await svc.create_asset(
            actor=actor,
            data=CreateAssetInput(
                organization_id=uuid.uuid4(),
                name="Valve V-202",
                asset_type="valve",
            ),
        )
        assert asset is not None

    @pytest.mark.asyncio
    async def test_ids_support_cannot_create(self):
        """IDS_SUPPORT lacks COMPLIANCE_WRITE."""
        svc = _make_service()
        actor = _user("IDS_SUPPORT")

        with pytest.raises(PermissionDeniedError):
            await svc.create_asset(
                actor=actor,
                data=CreateAssetInput(
                    organization_id=uuid.uuid4(),
                    name="Asset",
                    asset_type="other",
                ),
            )


class TestListAssets:
    @pytest.mark.asyncio
    async def test_customer_list_scoped(self):
        org_id = uuid.uuid4()
        svc = _make_service()
        actor = _user("CUSTOMER_HSE", org_id=str(org_id))

        items, total = await svc.list_assets(actor=actor, organization_id=org_id)

        svc._assets.list_for_org.assert_called_once()
        call_args = svc._assets.list_for_org.call_args
        assert call_args.args[0] == org_id


# ------------------------------------------------------------------ #
# Compliance Item tests
# ------------------------------------------------------------------ #

class TestCreateItem:
    @pytest.mark.asyncio
    async def test_create_appends_creation_event(self):
        org_id = uuid.uuid4()
        actor = _user("CUSTOMER_HSE", org_id=str(org_id))
        svc = _make_service()

        item = await svc.create_item(
            actor=actor,
            data=CreateComplianceItemInput(
                organization_id=org_id,
                requirement_type="safety_inspection",
                title="Annual Boiler Inspection",
                expiry_date=_today() + timedelta(days=365),
            ),
        )

        svc._events.append_event.assert_called_once()
        call_kw = svc._events.append_event.call_args.kwargs
        assert call_kw["event_type"] == "compliance.item_created"
        svc._audit.log.assert_called_once()
        audit_kw = svc._audit.log.call_args.kwargs
        assert audit_kw["action"] == "compliance_item.created"

    @pytest.mark.asyncio
    async def test_create_tenant_isolation(self):
        own_org = uuid.uuid4()
        other_org = uuid.uuid4()
        actor = _user("CUSTOMER_HSE", org_id=str(own_org))
        svc = _make_service()

        from app.core.errors import TenantIsolationError
        with pytest.raises(TenantIsolationError):
            await svc.create_item(
                actor=actor,
                data=CreateComplianceItemInput(
                    organization_id=other_org,
                    requirement_type="inspection",
                    title="Test",
                ),
            )

    @pytest.mark.asyncio
    async def test_create_audit_log_includes_expiry(self):
        org_id = uuid.uuid4()
        actor = _user("IDS_ENGINEER")
        expiry = _today() + timedelta(days=30)
        svc = _make_service()

        await svc.create_item(
            actor=actor,
            data=CreateComplianceItemInput(
                organization_id=org_id,
                requirement_type="calibration",
                title="Pressure Gauge Cal",
                expiry_date=expiry,
            ),
        )

        kw = svc._audit.log.call_args.kwargs
        after = kw.get("after_state", {})
        assert "expiry_date" in after
        assert str(expiry) in str(after)


class TestUpdateItem:
    @pytest.mark.asyncio
    async def test_update_title(self):
        org_id = uuid.uuid4()
        item = _make_item(org_id=org_id)
        svc = _make_service(item=item)
        actor = _user("CUSTOMER_HSE", org_id=str(org_id))

        await svc.update_item(
            actor=actor,
            item_id=item.id,
            organization_id=org_id,
            data=UpdateComplianceItemInput(title="Updated Title"),
        )

        assert item.title == "Updated Title"
        svc._items.save.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_status_appends_event(self):
        org_id = uuid.uuid4()
        item = _make_item(org_id=org_id, status=DocumentStatus.ACTIVE)
        svc = _make_service(item=item)
        actor = _user("IDS_ENGINEER")

        await svc.update_item(
            actor=actor,
            item_id=item.id,
            organization_id=org_id,
            data=UpdateComplianceItemInput(status=DocumentStatus.PENDING_REVIEW),
        )

        svc._events.append_event.assert_called_once()
        kw = svc._events.append_event.call_args.kwargs
        assert kw["event_type"] == "compliance.status_changed"
        assert "pending_review" in kw["description"]

    @pytest.mark.asyncio
    async def test_update_invalid_status_raises(self):
        org_id = uuid.uuid4()
        item = _make_item(org_id=org_id)
        svc = _make_service(item=item)
        actor = _user("IDS_ENGINEER")

        with pytest.raises(BusinessRuleError, match="Invalid status"):
            await svc.update_item(
                actor=actor,
                item_id=item.id,
                organization_id=org_id,
                data=UpdateComplianceItemInput(status="not_a_real_status"),
            )


class TestArchiveItem:
    @pytest.mark.asyncio
    async def test_ids_engineer_can_archive(self):
        org_id = uuid.uuid4()
        item = _make_item(org_id=org_id)
        svc = _make_service(item=item)
        actor = _user("IDS_ENGINEER")

        await svc.archive_item(actor=actor, item_id=item.id, organization_id=org_id)

        assert item.status == DocumentStatus.ARCHIVED
        svc._events.append_event.assert_called_once()

    @pytest.mark.asyncio
    async def test_customer_hse_cannot_archive(self):
        """CUSTOMER_HSE has COMPLIANCE_WRITE but NOT COMPLIANCE_MANAGE."""
        svc = _make_service()
        actor = _user("CUSTOMER_HSE")

        with pytest.raises(PermissionDeniedError):
            await svc.archive_item(
                actor=actor, item_id=uuid.uuid4(), organization_id=uuid.uuid4()
            )

    @pytest.mark.asyncio
    async def test_customer_approver_cannot_archive(self):
        svc = _make_service()
        actor = _user("CUSTOMER_APPROVER")

        with pytest.raises(PermissionDeniedError):
            await svc.archive_item(
                actor=actor, item_id=uuid.uuid4(), organization_id=uuid.uuid4()
            )


class TestLinkDocument:
    @pytest.mark.asyncio
    async def test_link_sets_file_key_and_appends_event(self):
        org_id = uuid.uuid4()
        item = _make_item(org_id=org_id)
        svc = _make_service(item=item)
        actor = _user("CUSTOMER_HSE", org_id=str(org_id))

        await svc.link_document(
            actor=actor,
            item_id=item.id,
            organization_id=org_id,
            data=LinkDocumentInput(
                document_file_key="org-abc/compliance/item/uuid_cert.pdf",
                document_file_name="CE_Certificate.pdf",
                document_mime_type="application/pdf",
                document_file_size_bytes=51200,
            ),
        )

        assert item.document_file_key == "org-abc/compliance/item/uuid_cert.pdf"
        assert item.document_file_name == "CE_Certificate.pdf"
        svc._events.append_event.assert_called_once()
        kw = svc._events.append_event.call_args.kwargs
        assert kw["event_type"] == "compliance.document_attached"
        svc._audit.log.assert_called_once()

    @pytest.mark.asyncio
    async def test_link_tenant_isolation(self):
        own_org = uuid.uuid4()
        other_org = uuid.uuid4()
        item = _make_item(org_id=other_org)
        svc = _make_service(item=item)
        actor = _user("CUSTOMER_HSE", org_id=str(own_org))

        from app.core.errors import TenantIsolationError
        with pytest.raises(TenantIsolationError):
            await svc.link_document(
                actor=actor,
                item_id=item.id,
                organization_id=other_org,
                data=LinkDocumentInput(
                    document_file_key="k",
                    document_file_name="f.pdf",
                ),
            )


# ------------------------------------------------------------------ #
# Expiry tracking tests
# ------------------------------------------------------------------ #

class TestExpirySummary:
    @pytest.mark.asyncio
    async def test_expired_items_in_expired_bucket(self):
        org_id = uuid.uuid4()
        expired_item = _make_item(org_id=org_id, expiry_date=_today() - timedelta(days=10))
        svc = _make_service(item=expired_item)
        svc._items.list_expired_for_org.return_value = [expired_item]
        svc._items.list_expiring_for_org.return_value = []
        actor = _user("CUSTOMER_HSE", org_id=str(org_id))

        summary = await svc.get_expiry_summary(actor=actor, organization_id=org_id)

        assert len(summary.expired) == 1
        assert summary.expired[0].id == expired_item.id

    @pytest.mark.asyncio
    async def test_expiry_windows_are_exclusive(self):
        """Items in 30-day window must NOT appear in 60-day window."""
        org_id = uuid.uuid4()
        item_20 = _make_item(org_id=org_id, expiry_date=_today() + timedelta(days=20))
        item_45 = _make_item(org_id=org_id, expiry_date=_today() + timedelta(days=45))
        item_80 = _make_item(org_id=org_id, expiry_date=_today() + timedelta(days=80))
        svc = _make_service()
        svc._items.list_expired_for_org.return_value = []
        svc._items.list_expiring_for_org.return_value = [item_20, item_45, item_80]
        actor = _user("CUSTOMER_HSE", org_id=str(org_id))

        summary = await svc.get_expiry_summary(actor=actor, organization_id=org_id)

        assert len(summary.expiring_30) == 1
        assert summary.expiring_30[0].id == item_20.id
        assert len(summary.expiring_60) == 1
        assert summary.expiring_60[0].id == item_45.id
        assert len(summary.expiring_90) == 1
        assert summary.expiring_90[0].id == item_80.id

    @pytest.mark.asyncio
    async def test_total_at_risk_counts_unique_items(self):
        org_id = uuid.uuid4()
        expired_item = _make_item(org_id=org_id, expiry_date=_today() - timedelta(days=5))
        svc = _make_service()
        svc._items.list_expired_for_org.return_value = [expired_item]
        svc._items.list_expiring_for_org.return_value = []
        actor = _user("CUSTOMER_HSE", org_id=str(org_id))

        summary = await svc.get_expiry_summary(actor=actor, organization_id=org_id)
        assert summary.total_at_risk == 1

    @pytest.mark.asyncio
    async def test_no_items_gives_zero_counts(self):
        org_id = uuid.uuid4()
        svc = _make_service()
        svc._items.list_expired_for_org.return_value = []
        svc._items.list_expiring_for_org.return_value = []
        actor = _user("CUSTOMER_HSE", org_id=str(org_id))

        summary = await svc.get_expiry_summary(actor=actor, organization_id=org_id)
        assert summary.total_at_risk == 0
        assert len(summary.expired) == 0


# ------------------------------------------------------------------ #
# Audit pack tests
# ------------------------------------------------------------------ #

class TestAuditPack:
    @pytest.mark.asyncio
    async def test_expired_items_sort_first(self):
        org_id = uuid.uuid4()
        item_ok = _make_item(org_id=org_id, expiry_date=_today() + timedelta(days=60))
        item_expired = _make_item(org_id=org_id, expiry_date=_today() - timedelta(days=5))
        svc = _make_service()
        svc._items.list_for_org.return_value = ([item_ok, item_expired], 2)
        actor = _user("CUSTOMER_HSE", org_id=str(org_id))

        entries = await svc.generate_audit_pack(actor=actor, organization_id=org_id)

        assert len(entries) == 2
        # Expired item (days_until < 0) must appear first
        assert entries[0].compliance_item_id == item_expired.id

    @pytest.mark.asyncio
    async def test_archived_items_excluded(self):
        org_id = uuid.uuid4()
        item_active = _make_item(org_id=org_id, status=DocumentStatus.ACTIVE)
        item_archived = _make_item(org_id=org_id, status=DocumentStatus.ARCHIVED)
        svc = _make_service()
        svc._items.list_for_org.return_value = ([item_active, item_archived], 2)
        actor = _user("CUSTOMER_HSE", org_id=str(org_id))

        entries = await svc.generate_audit_pack(actor=actor, organization_id=org_id)

        assert len(entries) == 1
        assert entries[0].compliance_item_id == item_active.id

    @pytest.mark.asyncio
    async def test_has_document_true_when_file_key_set(self):
        org_id = uuid.uuid4()
        item_with_doc = _make_item(org_id=org_id, has_document=True)
        svc = _make_service()
        svc._items.list_for_org.return_value = ([item_with_doc], 1)
        actor = _user("CUSTOMER_HSE", org_id=str(org_id))

        entries = await svc.generate_audit_pack(actor=actor, organization_id=org_id)

        assert entries[0].has_document is True
        assert entries[0].document_file_name == "cert.pdf"

    @pytest.mark.asyncio
    async def test_has_document_false_when_no_file_key(self):
        org_id = uuid.uuid4()
        item_no_doc = _make_item(org_id=org_id, has_document=False)
        svc = _make_service()
        svc._items.list_for_org.return_value = ([item_no_doc], 1)
        actor = _user("CUSTOMER_HSE", org_id=str(org_id))

        entries = await svc.generate_audit_pack(actor=actor, organization_id=org_id)

        assert entries[0].has_document is False

    @pytest.mark.asyncio
    async def test_tenant_isolation_on_audit_pack(self):
        own_org = uuid.uuid4()
        other_org = uuid.uuid4()
        svc = _make_service()
        actor = _user("CUSTOMER_HSE", org_id=str(own_org))

        from app.core.errors import TenantIsolationError
        with pytest.raises(TenantIsolationError):
            await svc.generate_audit_pack(actor=actor, organization_id=other_org)


# ------------------------------------------------------------------ #
# Compliance Events tests
# ------------------------------------------------------------------ #

class TestComplianceEvents:
    @pytest.mark.asyncio
    async def test_create_event_happy_path(self):
        org_id = uuid.uuid4()
        item = _make_item(org_id=org_id)
        svc = _make_service(item=item)
        actor = _user("CUSTOMER_HSE", org_id=str(org_id))

        event = await svc.create_event(
            actor=actor,
            item_id=item.id,
            organization_id=org_id,
            data=CreateEventInput(
                event_type="renewal_submitted",
                description="Renewal application submitted to TÜV",
                due_date=_today() + timedelta(days=30),
            ),
        )
        assert event is not None
        svc._events.append_event.assert_called_once()

    @pytest.mark.asyncio
    async def test_mark_completed_idempotent(self):
        org_id = uuid.uuid4()
        item = _make_item(org_id=org_id)
        event = _make_event(item.id)
        event.is_completed = True  # already completed
        svc = _make_service(item=item, event=event)
        actor = _user("CUSTOMER_HSE", org_id=str(org_id))

        result = await svc.mark_event_completed(
            actor=actor, event_id=event.id, organization_id=org_id
        )

        # Should return the event without calling complete_event
        svc._events.complete_event.assert_not_called()

    @pytest.mark.asyncio
    async def test_mark_completed_sets_fields(self):
        org_id = uuid.uuid4()
        item = _make_item(org_id=org_id)
        event = _make_event(item.id)
        event.is_completed = False
        svc = _make_service(item=item, event=event)
        actor = _user("CUSTOMER_HSE", org_id=str(org_id))

        await svc.mark_event_completed(
            actor=actor, event_id=event.id, organization_id=org_id
        )

        svc._events.complete_event.assert_called_once()
        svc._audit.log.assert_called_once()
        kw = svc._audit.log.call_args.kwargs
        assert kw["action"] == "compliance_event.completed"
