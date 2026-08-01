"""
Unit tests — UserManagementService.
"""
from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.application.services.user_management_service import UserManagementService
from app.core.errors import AlreadyExistsError, BusinessRuleError, PermissionDeniedError
from app.core.permissions import UserRole
from app.core.security import hash_password

pytestmark = [pytest.mark.unit]


def _make_user(**kwargs):
    u = MagicMock()
    u.id = uuid.uuid4()
    u.email = kwargs.get("email", "test@demo.tn")
    u.role = kwargs.get("role", "CUSTOMER_BUYER")
    u.is_active = kwargs.get("is_active", True)
    u.organization_id = kwargs.get("organization_id", uuid.uuid4())
    u.hashed_password = kwargs.get("hashed_password", hash_password("Pass1!"))
    return u


def _make_service(existing_user=None):
    user_repo = AsyncMock()
    session_repo = AsyncMock()
    audit_repo = AsyncMock()

    user_repo.get_by_email.return_value = existing_user
    user_repo.get_by_id.return_value = existing_user or _make_user()
    user_repo.create.return_value = existing_user or _make_user()
    user_repo.save.side_effect = lambda x: x

    return (
        UserManagementService(user_repo, session_repo, audit_repo),
        user_repo,
        session_repo,
        audit_repo,
    )


class TestCreateUser:
    async def test_ids_admin_can_create_any_role(self):
        service, user_repo, _, audit = _make_service(existing_user=None)
        new_user = _make_user()
        user_repo.create.return_value = new_user

        await service.create_user(
            email="new@demo.tn",
            password="Pass1!A",
            first_name="A",
            last_name="B",
            role=UserRole.IDS_SALES,
            organization_id=uuid.uuid4(),
            actor_id=uuid.uuid4(),
            actor_role=UserRole.IDS_ADMIN,
        )
        user_repo.create.assert_called_once()

    async def test_customer_admin_can_create_customer_role(self):
        service, user_repo, _, _ = _make_service(existing_user=None)
        user_repo.create.return_value = _make_user()

        await service.create_user(
            email="buyer@demo.tn",
            password="Pass1!A",
            first_name="A",
            last_name="B",
            role=UserRole.CUSTOMER_BUYER,
            organization_id=uuid.uuid4(),
            actor_id=uuid.uuid4(),
            actor_role=UserRole.CUSTOMER_ADMIN,
        )
        user_repo.create.assert_called_once()

    async def test_customer_admin_cannot_create_ids_role(self):
        service, _, _, _ = _make_service(existing_user=None)
        with pytest.raises(PermissionDeniedError):
            await service.create_user(
                email="ids@demo.tn",
                password="Pass1!A",
                first_name="A",
                last_name="B",
                role=UserRole.IDS_SALES,  # IDS role — forbidden
                organization_id=uuid.uuid4(),
                actor_id=uuid.uuid4(),
                actor_role=UserRole.CUSTOMER_ADMIN,
            )

    async def test_duplicate_email_raises(self):
        existing = _make_user(email="dup@demo.tn")
        service, _, _, _ = _make_service(existing_user=existing)
        with pytest.raises(AlreadyExistsError):
            await service.create_user(
                email="dup@demo.tn",
                password="Pass1!A",
                first_name="A",
                last_name="B",
                role=UserRole.CUSTOMER_BUYER,
                organization_id=uuid.uuid4(),
                actor_id=uuid.uuid4(),
                actor_role=UserRole.IDS_ADMIN,
            )

    async def test_password_is_hashed_before_storage(self):
        service, user_repo, _, _ = _make_service(existing_user=None)
        user_repo.create.return_value = _make_user()

        plain_pw = "PlainPass1!"
        await service.create_user(
            email="new@demo.tn",
            password=plain_pw,
            first_name="A",
            last_name="B",
            role=UserRole.CUSTOMER_BUYER,
            organization_id=uuid.uuid4(),
            actor_id=uuid.uuid4(),
            actor_role=UserRole.IDS_ADMIN,
        )
        stored = user_repo.create.call_args.kwargs["hashed_password"]
        assert stored != plain_pw
        assert stored.startswith("$2b$")


class TestDeactivateUser:
    async def test_deactivate_success(self):
        user = _make_user(is_active=True)
        service, user_repo, session_repo, audit = _make_service(existing_user=user)

        await service.deactivate_user(
            user_id=user.id,
            actor_id=uuid.uuid4(),
            actor_role=UserRole.IDS_ADMIN,
            actor_org_id=None,
        )
        assert user.is_active is False
        session_repo.revoke_all_user_sessions.assert_called_once_with(user.id)
        assert audit.log.call_args.kwargs["action"] == "user_deactivated"

    async def test_cannot_deactivate_self(self):
        own_id = uuid.uuid4()
        user = _make_user(is_active=True)
        user.id = own_id
        service, _, _, _ = _make_service(existing_user=user)

        with pytest.raises(BusinessRuleError):
            await service.deactivate_user(
                user_id=own_id,
                actor_id=own_id,   # same ID
                actor_role=UserRole.IDS_ADMIN,
                actor_org_id=None,
            )

    async def test_customer_admin_cannot_deactivate_other_org(self):
        target_user = _make_user()
        target_user.organization_id = uuid.uuid4()  # org A

        service, _, _, _ = _make_service(existing_user=target_user)

        with pytest.raises(PermissionDeniedError):
            await service.deactivate_user(
                user_id=target_user.id,
                actor_id=uuid.uuid4(),
                actor_role=UserRole.CUSTOMER_ADMIN,
                actor_org_id=uuid.uuid4(),  # org B — different
            )


class TestUpdateUser:
    async def test_customer_admin_cannot_update_other_org_user(self):
        target = _make_user()
        target.organization_id = uuid.uuid4()  # org A

        service, _, _, _ = _make_service(existing_user=target)

        with pytest.raises(PermissionDeniedError):
            await service.update_user(
                user_id=target.id,
                actor_id=uuid.uuid4(),
                actor_role=UserRole.CUSTOMER_ADMIN,
                actor_org_id=uuid.uuid4(),  # org B
                updates={"first_name": "New"},
            )

    async def test_role_change_permission_checked(self):
        target = _make_user(role="CUSTOMER_BUYER")
        service, _, _, _ = _make_service(existing_user=target)

        with pytest.raises(PermissionDeniedError):
            await service.update_user(
                user_id=target.id,
                actor_id=uuid.uuid4(),
                actor_role=UserRole.CUSTOMER_ADMIN,
                actor_org_id=target.organization_id,
                updates={"role": "IDS_SALES"},  # forbidden
            )

    async def test_email_cannot_be_changed(self):
        target = _make_user()
        service, user_repo, _, _ = _make_service(existing_user=target)

        await service.update_user(
            user_id=target.id,
            actor_id=uuid.uuid4(),
            actor_role=UserRole.IDS_ADMIN,
            actor_org_id=None,
            updates={"email": "new@hacked.com", "first_name": "New"},
        )
        # email should have been stripped; only first_name applied
        call_kwargs = user_repo.save.call_args
        # The email attribute should not be 'new@hacked.com'
        assert getattr(target, "email", "test@demo.tn") != "new@hacked.com"
