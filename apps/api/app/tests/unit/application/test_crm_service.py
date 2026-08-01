"""
Unit tests — CRMService.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.application.services.crm_service import CRMService
from app.core.errors import BusinessRuleError

pytestmark = [pytest.mark.unit]


def _make_activity(**kwargs):
    a = MagicMock()
    a.id = uuid.uuid4()
    a.organization_id = kwargs.get("org_id", uuid.uuid4())
    a.activity_type = kwargs.get("activity_type", "call")
    a.subject = kwargs.get("subject", "Test call")
    a.follow_up_date = kwargs.get("follow_up_date", None)
    return a


def _make_service(activity=None):
    crm_repo = AsyncMock()
    audit_repo = AsyncMock()
    crm_repo.create.return_value = activity or _make_activity()
    crm_repo.get_by_id_for_org.return_value = activity or _make_activity()
    crm_repo.save.side_effect = lambda x: x
    return CRMService(crm_repo, audit_repo), crm_repo, audit_repo


class TestCreateActivity:
    async def test_valid_type_succeeds(self):
        service, crm_repo, audit = _make_service()
        await service.create_activity(
            organization_id=uuid.uuid4(),
            actor_id=uuid.uuid4(),
            actor_role="IDS_SALES",
            activity_type="call",
            subject="Follow-up call",
            activity_date=datetime.now(timezone.utc),
        )
        crm_repo.create.assert_called_once()
        assert audit.log.call_args.kwargs["action"] == "crm_activity_created"

    async def test_invalid_type_raises(self):
        service, _, _ = _make_service()
        with pytest.raises(BusinessRuleError):
            await service.create_activity(
                organization_id=uuid.uuid4(),
                actor_id=uuid.uuid4(),
                actor_role="IDS_SALES",
                activity_type="invalid_type",
                subject="Test",
                activity_date=datetime.now(timezone.utc),
            )

    async def test_all_valid_types_accepted(self):
        from app.application.services.crm_service import VALID_ACTIVITY_TYPES
        service, crm_repo, _ = _make_service()
        for t in VALID_ACTIVITY_TYPES:
            crm_repo.create.return_value = _make_activity(activity_type=t)
            await service.create_activity(
                organization_id=uuid.uuid4(),
                actor_id=uuid.uuid4(),
                actor_role="IDS_SALES",
                activity_type=t,
                subject="Test",
                activity_date=datetime.now(timezone.utc),
            )


class TestMarkFollowUpComplete:
    async def test_complete_with_follow_up(self):
        activity = _make_activity(
            follow_up_date=datetime(2026, 1, 1, tzinfo=timezone.utc)
        )
        service, crm_repo, audit = _make_service(activity=activity)

        await service.mark_follow_up_complete(
            activity_id=activity.id,
            organization_id=activity.organization_id,
            actor_id=uuid.uuid4(),
            actor_role="IDS_SALES",
            outcome="Resolved",
        )
        # follow_up_date should be cleared
        assert activity.follow_up_date is None
        assert audit.log.call_args.kwargs["action"] == "crm_follow_up_completed"

    async def test_no_follow_up_date_raises(self):
        activity = _make_activity(follow_up_date=None)
        service, _, _ = _make_service(activity=activity)

        with pytest.raises(BusinessRuleError):
            await service.mark_follow_up_complete(
                activity_id=activity.id,
                organization_id=activity.organization_id,
                actor_id=uuid.uuid4(),
                actor_role="IDS_SALES",
            )
