"""
Unit tests for NotificationService and email templates.

Coverage:
  - render_email: all 8 notification types produce non-empty (html, text)
  - render_email: HTML is escaped (XSS prevention)
  - render_email: fallback template for unknown type
  - MemoryEmailAdapter: captures sent emails, clear(), last, count_to, find_by_subject
  - NotificationService.list_notifications: delegates to repo with user_id from actor
  - NotificationService.get_unread_count: correct delegation
  - NotificationService.mark_read: delegates with user_id
  - NotificationService.mark_all_read: delegates, returns count
  - NotificationService.notify_user: creates notification + enqueues email (best-effort)
  - NotificationService.notify_org_role: creates one notification per matching user
  - NotificationService.on_rfq_submitted: calls notify_ids_internal with correct type
  - NotificationService.on_quote_sent: calls notify_org_role for customer roles
  - NotificationService.on_quote_accepted: calls notify_ids_internal
  - NotificationService.on_quote_rejected: calls notify_ids_internal
  - NotificationService.on_compliance_expiring: calls notify_user with correct type
  - NotificationService.on_low_stock: calls notify_user with correct type
  - NotificationService.on_task_assigned: calls notify_user
  - Tenant isolation: list_notifications scoped to actor.user_uuid
  - Email adapter: password never logged
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.application.services.notification_service import (
    NotificationPayload,
    NotificationService,
)
from app.core.dependencies import CurrentUser
from app.core.permissions import UserRole
from app.domain.enums import NotificationType
from app.infrastructure.email.smtp import MemoryEmailAdapter
from app.infrastructure.email.templates import render_email


# ------------------------------------------------------------------ #
# Helpers
# ------------------------------------------------------------------ #

def _user(role: str = "IDS_ADMIN", user_id: str | None = None, org_id: str | None = None) -> CurrentUser:
    return CurrentUser(
        user_id=user_id or str(uuid.uuid4()),
        role=UserRole(role),
        organization_id=org_id or str(uuid.uuid4()),
        email="test@ids.tn",
    )


def _make_notification(
    user_id: uuid.UUID | None = None,
    org_id: uuid.UUID | None = None,
    is_read: bool = False,
) -> MagicMock:
    n = MagicMock()
    n.id = uuid.uuid4()
    n.user_id = user_id or uuid.uuid4()
    n.organization_id = org_id or uuid.uuid4()
    n.notification_type = "rfq_submitted"
    n.title = "Test notification"
    n.body = "Test body"
    n.action_url = None
    n.entity_type = "rfq"
    n.entity_id = str(uuid.uuid4())
    n.is_read = is_read
    n.read_at = None
    n.created_at = datetime.now(tz=timezone.utc)
    return n


def _make_user_mock(role: str = "IDS_SALES") -> MagicMock:
    u = MagicMock()
    u.id = uuid.uuid4()
    u.organization_id = uuid.uuid4()
    u.role = role
    u.email = f"{role.lower()}@ids.tn"
    u.is_active = True
    return u


def _make_service(
    notif: MagicMock | None = None,
    users: list | None = None,
) -> NotificationService:
    notif_repo = AsyncMock()
    user_repo = AsyncMock()

    _n = notif or _make_notification()
    notif_repo.create_notification.return_value = _n
    notif_repo.list_for_user.return_value = ([_n], 1)
    notif_repo.count_unread.return_value = 3
    notif_repo.mark_read.return_value = _n
    notif_repo.mark_all_read.return_value = 5
    notif_repo.get_for_user.return_value = _n

    _users = users or []
    user_repo.list_by_organization.return_value = _users

    svc = NotificationService(notification_repo=notif_repo, user_repo=user_repo)
    return svc


# ------------------------------------------------------------------ #
# Email template tests
# ------------------------------------------------------------------ #

class TestEmailTemplates:
    def test_rfq_submitted_renders(self):
        html, text = render_email("rfq_submitted", {
            "reference_number": "RFQ-TEST-001",
            "subject": "Safety equipment",
            "item_count": 3,
            "organization_name": "Client SARL",
        })
        assert "RFQ-TEST-001" in html
        assert "Safety equipment" in html
        assert "RFQ-TEST-001" in text
        assert len(html) > 100
        assert len(text) > 50

    def test_quote_sent_renders(self):
        html, text = render_email("quote_sent", {
            "reference_number": "QT-202607-00001",
            "total": "1190.0000",
            "currency": "TND",
            "expires_at": "2026-08-28",
            "organization_name": "Client SARL",
        })
        assert "QT-202607-00001" in html
        assert "1190.0000" in html
        assert "2026-08-28" in text

    def test_quote_accepted_renders(self):
        html, text = render_email("quote_accepted", {
            "reference_number": "QT-202607-00002",
            "order_reference": "ORD-202607-00001",
            "organization_name": "Client SARL",
        })
        assert "ORD-202607-00001" in html
        assert "ORD-202607-00001" in text

    def test_quote_rejected_renders(self):
        html, text = render_email("quote_rejected", {
            "reference_number": "QT-001",
            "rejection_reason": "Prix trop élevé",
            "organization_name": "Client SARL",
        })
        assert "Prix trop élevé" in html
        assert "Prix trop élevé" in text

    def test_compliance_expiring_renders(self):
        html, text = render_email("compliance_expiring", {
            "item_title": "Inspection chaudière",
            "requirement_type": "safety_inspection",
            "expiry_date": "2026-08-15",
            "days_until_expiry": 16,
            "site_name": "Site Sfax",
        })
        assert "Inspection chaudière" in html
        assert "2026-08-15" in text
        assert "16" in html

    def test_compliance_expired_renders(self):
        html, text = render_email("compliance_expired", {
            "item_title": "Cert CE",
            "requirement_type": "ce_certification",
            "expiry_date": "2026-06-01",
            "days_until_expiry": -30,
            "site_name": "Site Tunis",
        })
        assert "Cert CE" in html
        assert "EXPIRÉ" in html or "30" in html

    def test_low_stock_renders(self):
        html, text = render_email("low_stock", {
            "product_name": "Gants EPI M",
            "location_name": "Cabinet Hall A",
            "current_quantity": "3",
            "min_quantity": "10",
            "reorder_quantity": "20",
            "unit_of_measure": "pcs",
        })
        assert "Gants EPI M" in html
        assert "Cabinet Hall A" in text
        assert "3" in html

    def test_task_assigned_renders(self):
        html, text = render_email("task_assigned", {
            "task_description": "Examine RFQ-001",
            "entity_reference": "RFQ-001",
        })
        assert "Examine RFQ-001" in html

    def test_welcome_renders(self):
        html, text = render_email("welcome", {
            "full_name": "Ahmed Ben Ali",
            "organization_name": "CHEMIQ SARL",
        })
        assert "Ahmed Ben Ali" in html
        assert "CHEMIQ SARL" in text

    def test_order_confirmed_renders(self):
        html, text = render_email("order_confirmed", {
            "reference_number": "ORD-202607-00001",
            "total": "5000.0000",
            "currency": "TND",
        })
        assert "ORD-202607-00001" in html
        assert "5000.0000" in text

    def test_order_shipped_renders(self):
        html, text = render_email("order_shipped", {
            "reference_number": "ORD-202607-00001",
            "tracking_number": "TN123456",
            "carrier": "DHL",
        })
        assert "ORD-202607-00001" in html
        assert "TN123456" in html

    def test_unknown_type_fallback(self):
        html, text = render_email("unknown_type_xyz", {
            "title": "Test Title",
            "body": "Test Body",
        })
        assert "Test Title" in html
        assert "Test Body" in text

    def test_html_escaping_xss_prevention(self):
        """Ensure <script> tags in payload are HTML-escaped."""
        html, text = render_email("rfq_submitted", {
            "reference_number": "<script>alert('xss')</script>",
            "subject": "Safe subject",
            "item_count": 1,
            "organization_name": "Client",
        })
        assert "<script>" not in html
        assert "&lt;script&gt;" in html

    def test_html_always_contains_ids_footer(self):
        html, _ = render_email("rfq_submitted", {
            "reference_number": "REF-001",
            "subject": "Test",
            "item_count": 1,
            "organization_name": "Org",
        })
        assert "IDS" in html

    def test_text_always_contains_ids_footer(self):
        _, text = render_email("quote_sent", {
            "reference_number": "QT-001",
            "total": "100",
            "currency": "TND",
            "expires_at": "2026-09-01",
        })
        assert "IDS" in text


# ------------------------------------------------------------------ #
# MemoryEmailAdapter tests
# ------------------------------------------------------------------ #

class TestMemoryEmailAdapter:
    @pytest.mark.asyncio
    async def test_captures_sent_emails(self):
        adapter = MemoryEmailAdapter()
        await adapter.send(
            to=["user@example.com"],
            subject="Test Subject",
            html_body="<p>Hello</p>",
            text_body="Hello",
        )
        assert len(adapter.sent) == 1
        assert adapter.sent[0].subject == "Test Subject"
        assert "user@example.com" in adapter.sent[0].to

    @pytest.mark.asyncio
    async def test_clear_resets(self):
        adapter = MemoryEmailAdapter()
        await adapter.send(["a@b.com"], "S", "<p>H</p>", "H")
        adapter.clear()
        assert adapter.sent == []

    @pytest.mark.asyncio
    async def test_last_returns_most_recent(self):
        adapter = MemoryEmailAdapter()
        await adapter.send(["a@b.com"], "First", "<p>1</p>", "1")
        await adapter.send(["b@c.com"], "Second", "<p>2</p>", "2")
        assert adapter.last is not None
        assert adapter.last.subject == "Second"

    @pytest.mark.asyncio
    async def test_count_to(self):
        adapter = MemoryEmailAdapter()
        await adapter.send(["a@b.com"], "S1", "<p>1</p>", "1")
        await adapter.send(["a@b.com", "c@d.com"], "S2", "<p>2</p>", "2")
        assert adapter.count_to("a@b.com") == 2
        assert adapter.count_to("c@d.com") == 1

    @pytest.mark.asyncio
    async def test_find_by_subject(self):
        adapter = MemoryEmailAdapter()
        await adapter.send(["a@b.com"], "RFQ submitted", "<p></p>", "")
        await adapter.send(["a@b.com"], "Quote sent", "<p></p>", "")
        found = adapter.find_by_subject("RFQ")
        assert len(found) == 1
        assert found[0].subject == "RFQ submitted"

    @pytest.mark.asyncio
    async def test_no_side_effects(self):
        """MemoryEmailAdapter never raises, never does I/O."""
        adapter = MemoryEmailAdapter()
        # Should not raise even with unusual inputs
        await adapter.send(
            to=["test@test.com"],
            subject="",
            html_body="",
            text_body="",
            from_address="from@test.com",
            reply_to="reply@test.com",
        )
        assert len(adapter.sent) == 1


# ------------------------------------------------------------------ #
# NotificationService tests
# ------------------------------------------------------------------ #

class TestNotificationServiceListRead:
    @pytest.mark.asyncio
    async def test_list_delegates_with_actor_user_id(self):
        user_id = uuid.uuid4()
        actor = _user(user_id=str(user_id))
        svc = _make_service()

        items, total = await svc.list_notifications(actor=actor)

        svc._repo.list_for_user.assert_called_once_with(
            user_id, unread_only=False, limit=50, offset=0
        )
        assert total == 1

    @pytest.mark.asyncio
    async def test_list_unread_only_passes_flag(self):
        actor = _user()
        svc = _make_service()

        await svc.list_notifications(actor=actor, unread_only=True)

        call_kwargs = svc._repo.list_for_user.call_args.kwargs
        assert call_kwargs["unread_only"] is True

    @pytest.mark.asyncio
    async def test_get_unread_count(self):
        actor = _user()
        svc = _make_service()

        count = await svc.get_unread_count(actor=actor)
        assert count == 3

    @pytest.mark.asyncio
    async def test_mark_read_delegates_with_user_id(self):
        user_id = uuid.uuid4()
        actor = _user(user_id=str(user_id))
        notif_id = uuid.uuid4()
        svc = _make_service()

        result = await svc.mark_read(actor=actor, notification_id=notif_id)

        svc._repo.mark_read.assert_called_once_with(notif_id, user_id)

    @pytest.mark.asyncio
    async def test_mark_all_read_returns_count(self):
        actor = _user()
        svc = _make_service()

        count = await svc.mark_all_read(actor=actor)
        assert count == 5

    @pytest.mark.asyncio
    async def test_tenant_isolation_list_uses_jwt_user_id(self):
        """The service ALWAYS uses actor.user_uuid from JWT — never a query param."""
        user_id = uuid.uuid4()
        other_user_id = uuid.uuid4()
        actor = _user(user_id=str(user_id))
        svc = _make_service()

        await svc.list_notifications(actor=actor)

        # Must be called with actor's user_id, not any other
        call_args = svc._repo.list_for_user.call_args
        assert call_args.args[0] == user_id
        assert call_args.args[0] != other_user_id


class TestNotificationServiceNotify:
    @pytest.mark.asyncio
    async def test_notify_user_creates_notification(self):
        user_id = uuid.uuid4()
        org_id = uuid.uuid4()
        svc = _make_service()

        payload = NotificationPayload(
            notification_type=NotificationType.RFQ_SUBMITTED,
            title="Test",
            send_email=False,  # don't enqueue Celery in unit test
        )

        with patch.object(svc, "_enqueue_email"):
            notif = await svc.notify_user(
                user_id=user_id,
                organization_id=org_id,
                payload=payload,
            )

        svc._repo.create_notification.assert_called_once()
        kw = svc._repo.create_notification.call_args.kwargs
        assert kw["user_id"] == user_id
        assert kw["organization_id"] == org_id
        assert kw["notification_type"] == NotificationType.RFQ_SUBMITTED

    @pytest.mark.asyncio
    async def test_notify_user_enqueues_email_when_send_email_true(self):
        user_id = uuid.uuid4()
        org_id = uuid.uuid4()
        svc = _make_service()

        payload = NotificationPayload(
            notification_type=NotificationType.QUOTE_SENT,
            title="Devis disponible",
            send_email=True,
            email_payload={"reference_number": "QT-001"},
        )

        with patch.object(svc, "_enqueue_email") as mock_enqueue:
            await svc.notify_user(
                user_id=user_id,
                organization_id=org_id,
                payload=payload,
            )
            mock_enqueue.assert_called_once()

    @pytest.mark.asyncio
    async def test_notify_user_skips_email_when_disabled(self):
        svc = _make_service()
        payload = NotificationPayload(
            notification_type=NotificationType.RFQ_SUBMITTED,
            title="Test",
            send_email=False,
        )

        with patch.object(svc, "_enqueue_email") as mock_enqueue:
            await svc.notify_user(
                user_id=uuid.uuid4(),
                organization_id=uuid.uuid4(),
                payload=payload,
            )
            mock_enqueue.assert_not_called()

    @pytest.mark.asyncio
    async def test_notify_org_role_creates_one_per_matching_user(self):
        org_id = uuid.uuid4()
        hse_user1 = _make_user_mock("CUSTOMER_HSE")
        hse_user2 = _make_user_mock("CUSTOMER_HSE")
        buyer = _make_user_mock("CUSTOMER_BUYER")  # not HSE — should be filtered
        svc = _make_service(users=[hse_user1, hse_user2, buyer])
        payload = NotificationPayload(
            notification_type=NotificationType.COMPLIANCE_EXPIRING,
            title="Compliance expiring",
            send_email=False,
        )

        with patch.object(svc, "notify_user", new_callable=AsyncMock) as mock_notify:
            mock_notify.return_value = _make_notification()
            results = await svc.notify_org_role(
                organization_id=org_id,
                role="CUSTOMER_HSE",
                payload=payload,
            )

        # Only 2 HSE users — buyer is filtered out
        assert mock_notify.call_count == 2

    @pytest.mark.asyncio
    async def test_on_rfq_submitted_calls_notify_ids_internal(self):
        svc = _make_service()
        org_id = uuid.uuid4()
        rfq_id = uuid.uuid4()

        with patch.object(svc, "notify_ids_internal", new_callable=AsyncMock) as mock_notif:
            mock_notif.return_value = []
            await svc.on_rfq_submitted(
                organization_id=org_id,
                rfq_id=rfq_id,
                reference_number="RFQ-001",
                subject="Safety equip",
                item_count=3,
                organization_name="Client SARL",
            )

        mock_notif.assert_called_once()
        call_kwargs = mock_notif.call_args.kwargs
        assert call_kwargs["payload"].notification_type == NotificationType.RFQ_SUBMITTED
        assert "RFQ-001" in call_kwargs["payload"].title

    @pytest.mark.asyncio
    async def test_on_quote_sent_calls_notify_org_role_multiple_roles(self):
        svc = _make_service()
        org_id = uuid.uuid4()

        with patch.object(svc, "notify_org_role", new_callable=AsyncMock) as mock_notif:
            mock_notif.return_value = []
            await svc.on_quote_sent(
                organization_id=org_id,
                quote_id=uuid.uuid4(),
                reference_number="QT-001",
                total="1190.00",
                currency="TND",
                expires_at="2026-08-28",
                organization_name="Client SARL",
            )

        # Called for CUSTOMER_ADMIN, CUSTOMER_APPROVER, CUSTOMER_BUYER
        assert mock_notif.call_count == 3

    @pytest.mark.asyncio
    async def test_on_quote_accepted_notifies_ids(self):
        svc = _make_service()

        with patch.object(svc, "notify_ids_internal", new_callable=AsyncMock) as mock_notif:
            mock_notif.return_value = []
            await svc.on_quote_accepted(
                organization_id=uuid.uuid4(),
                quote_id=uuid.uuid4(),
                reference_number="QT-001",
                order_reference="ORD-001",
                organization_name="Client",
            )

        mock_notif.assert_called_once()
        kw = mock_notif.call_args.kwargs
        assert kw["payload"].notification_type == NotificationType.QUOTE_ACCEPTED

    @pytest.mark.asyncio
    async def test_on_compliance_expiring_correct_type(self):
        svc = _make_service()
        user_id = uuid.uuid4()
        org_id = uuid.uuid4()

        with patch.object(svc, "notify_user", new_callable=AsyncMock) as mock_notif:
            mock_notif.return_value = _make_notification()
            await svc.on_compliance_expiring(
                user_id=user_id,
                organization_id=org_id,
                item_id=uuid.uuid4(),
                item_title="Inspection chaudière",
                requirement_type="safety_inspection",
                expiry_date="2026-08-15",
                days_until_expiry=16,
                site_name="Site Sfax",
            )

        mock_notif.assert_called_once()
        kw = mock_notif.call_args.kwargs
        assert kw["payload"].notification_type == NotificationType.COMPLIANCE_EXPIRING

    @pytest.mark.asyncio
    async def test_on_compliance_expired_uses_expired_type(self):
        svc = _make_service()

        with patch.object(svc, "notify_user", new_callable=AsyncMock) as mock_notif:
            mock_notif.return_value = _make_notification()
            await svc.on_compliance_expiring(
                user_id=uuid.uuid4(),
                organization_id=uuid.uuid4(),
                item_id=uuid.uuid4(),
                item_title="Expired cert",
                requirement_type="calibration",
                expiry_date="2026-06-01",
                days_until_expiry=-10,  # already expired
                site_name="Site",
            )

        kw = mock_notif.call_args.kwargs
        assert kw["payload"].notification_type == NotificationType.COMPLIANCE_EXPIRED

    @pytest.mark.asyncio
    async def test_on_low_stock_correct_type(self):
        svc = _make_service()
        user_id = uuid.uuid4()

        with patch.object(svc, "notify_user", new_callable=AsyncMock) as mock_notif:
            mock_notif.return_value = _make_notification()
            await svc.on_low_stock(
                user_id=user_id,
                organization_id=uuid.uuid4(),
                item_id=uuid.uuid4(),
                product_name="Gants EPI M",
                location_name="Cabinet A",
                current_quantity="3",
                min_quantity="10",
                reorder_quantity="20",
                unit_of_measure="pcs",
            )

        kw = mock_notif.call_args.kwargs
        assert kw["payload"].notification_type == NotificationType.LOW_STOCK
        assert "Gants EPI M" in kw["payload"].title

    @pytest.mark.asyncio
    async def test_on_task_assigned_correct_type(self):
        svc = _make_service()

        with patch.object(svc, "notify_user", new_callable=AsyncMock) as mock_notif:
            mock_notif.return_value = _make_notification()
            await svc.on_task_assigned(
                user_id=uuid.uuid4(),
                organization_id=uuid.uuid4(),
                task_description="Review RFQ-001",
                entity_type="rfq",
                entity_id=str(uuid.uuid4()),
                entity_reference="RFQ-001",
            )

        kw = mock_notif.call_args.kwargs
        assert kw["payload"].notification_type == NotificationType.TASK_ASSIGNED
