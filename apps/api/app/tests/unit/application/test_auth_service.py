"""
Unit tests — AuthService.

Tests the authentication service logic with mocked repositories.
No database or HTTP required.

Markers: unit
"""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.application.services.auth_service import AuthService, TokenPair
from app.core.errors import AlreadyExistsError, AuthenticationError
from app.core.permissions import UserRole
from app.core.security import hash_password

pytestmark = [pytest.mark.unit]


# ------------------------------------------------------------------ #
# Helpers
# ------------------------------------------------------------------ #

def _make_mock_user(
    *,
    email: str = "test@ids.tn",
    role: str = "IDS_SALES",
    is_active: bool = True,
    hashed_pw: str | None = None,
) -> MagicMock:
    """Return a MagicMock that looks like a User ORM instance."""
    user = MagicMock()
    user.id = uuid.uuid4()
    user.email = email
    user.role = role
    user.is_active = is_active
    user.organization_id = uuid.uuid4()
    user.hashed_password = hashed_pw or hash_password("ValidPass1!")
    return user


def _make_service(
    *,
    user: MagicMock | None = None,
    session_valid: bool = True,
) -> tuple[AuthService, MagicMock, MagicMock, MagicMock]:
    """
    Build an AuthService with mocked repositories.
    Returns (service, user_repo, session_repo, audit_repo).
    """
    user_repo = AsyncMock()
    session_repo = AsyncMock()
    audit_repo = AsyncMock()

    user_repo.get_by_email.return_value = user
    user_repo.get_by_id.return_value = user

    mock_session = MagicMock() if session_valid else None
    session_repo.get_valid_session.return_value = mock_session

    service = AuthService(
        user_repo=user_repo,
        session_repo=session_repo,
        audit_repo=audit_repo,
    )
    return service, user_repo, session_repo, audit_repo


# ------------------------------------------------------------------ #
# Login
# ------------------------------------------------------------------ #

class TestLogin:
    async def test_login_success_returns_token_pair(self) -> None:
        user = _make_mock_user(hashed_pw=hash_password("ValidPass1!"))
        service, _, _, _ = _make_service(user=user)

        result = await service.login(email="test@ids.tn", password="ValidPass1!")

        assert isinstance(result, TokenPair)
        assert result.access_token
        assert result.refresh_token
        assert result.csrf_token
        assert result.user is user

    async def test_login_wrong_password_raises(self) -> None:
        user = _make_mock_user(hashed_pw=hash_password("ValidPass1!"))
        service, _, _, audit = _make_service(user=user)

        with pytest.raises(AuthenticationError):
            await service.login(email="test@ids.tn", password="WrongPass1!")

        audit.log.assert_called_once()
        call_kwargs = audit.log.call_args.kwargs
        assert call_kwargs["action"] == "login_failed"

    async def test_login_user_not_found_raises(self) -> None:
        service, _, _, audit = _make_service(user=None)

        with pytest.raises(AuthenticationError):
            await service.login(email="nobody@ids.tn", password="ValidPass1!")

        audit.log.assert_called_once()
        assert audit.log.call_args.kwargs["action"] == "login_failed"

    async def test_login_deactivated_user_raises(self) -> None:
        user = _make_mock_user(is_active=False, hashed_pw=hash_password("ValidPass1!"))
        service, _, _, audit = _make_service(user=user)

        with pytest.raises(AuthenticationError, match="deactivated"):
            await service.login(email="test@ids.tn", password="ValidPass1!")

    async def test_login_success_logs_audit(self) -> None:
        user = _make_mock_user(hashed_pw=hash_password("ValidPass1!"))
        service, _, _, audit = _make_service(user=user)

        await service.login(email="test@ids.tn", password="ValidPass1!")

        audit.log.assert_called()
        # Last call should be login_success
        last_call = audit.log.call_args.kwargs
        assert last_call["action"] == "login_success"

    async def test_login_creates_session(self) -> None:
        user = _make_mock_user(hashed_pw=hash_password("ValidPass1!"))
        service, _, session_repo, _ = _make_service(user=user)

        await service.login(email="test@ids.tn", password="ValidPass1!")

        session_repo.create_session.assert_called_once()

    async def test_login_updates_last_login(self) -> None:
        user = _make_mock_user(hashed_pw=hash_password("ValidPass1!"))
        service, user_repo, _, _ = _make_service(user=user)

        await service.login(email="test@ids.tn", password="ValidPass1!")

        user_repo.update_last_login.assert_called_once_with(user.id)

    async def test_login_error_message_is_generic(self) -> None:
        """Error message must not reveal whether email or password was wrong."""
        service, _, _, _ = _make_service(user=None)

        with pytest.raises(AuthenticationError) as exc_info:
            await service.login(email="x@x.com", password="ValidPass1!")

        assert "email or password" in str(exc_info.value).lower()

    async def test_login_passes_ip_to_audit(self) -> None:
        user = _make_mock_user(hashed_pw=hash_password("ValidPass1!"))
        service, _, _, audit = _make_service(user=user)

        await service.login(
            email="test@ids.tn",
            password="ValidPass1!",
            ip_address="196.200.1.1",
        )

        # The last audit call (login_success) should carry ip_address
        last_ip = audit.log.call_args.kwargs.get("ip_address")
        assert last_ip == "196.200.1.1"


# ------------------------------------------------------------------ #
# Refresh
# ------------------------------------------------------------------ #

class TestRefresh:
    def _make_refresh_setup(self, is_active: bool = True):
        user = _make_mock_user(is_active=is_active)
        service, user_repo, session_repo, audit = _make_service(
            user=user, session_valid=True
        )
        return service, user_repo, session_repo, audit, user

    async def test_refresh_with_invalid_session_raises(self) -> None:
        user = _make_mock_user()
        service, _, session_repo, _ = _make_service(user=user)
        session_repo.get_valid_session.return_value = None  # invalid

        # Need a valid JWT to get past decode_refresh_token
        from app.core.security import create_refresh_token
        token = create_refresh_token(user_id=str(user.id))

        with pytest.raises(AuthenticationError):
            await service.refresh(refresh_token=token)

    async def test_refresh_revokes_old_session(self) -> None:
        user = _make_mock_user()
        service, _, session_repo, _, _ = self._make_refresh_setup()

        from app.core.security import create_refresh_token
        token = create_refresh_token(user_id=str(user.id))

        await service.refresh(refresh_token=token)

        session_repo.revoke_session.assert_called_once_with(token)

    async def test_refresh_returns_new_token_pair(self) -> None:
        user = _make_mock_user()
        service, _, _, _, _ = self._make_refresh_setup()

        from app.core.security import create_refresh_token
        token = create_refresh_token(user_id=str(user.id))

        result = await service.refresh(refresh_token=token)

        assert isinstance(result, TokenPair)
        assert result.access_token
        assert result.refresh_token != token  # new token issued


# ------------------------------------------------------------------ #
# Logout
# ------------------------------------------------------------------ #

class TestLogout:
    async def test_logout_revokes_session(self) -> None:
        user = _make_mock_user()
        service, _, session_repo, audit = _make_service(user=user)

        token = "fake-refresh-token"
        await service.logout(
            refresh_token=token,
            user_id=user.id,
            ip_address="1.2.3.4",
        )

        session_repo.revoke_session.assert_called_once_with(token)

    async def test_logout_logs_audit(self) -> None:
        user = _make_mock_user()
        service, _, _, audit = _make_service(user=user)

        await service.logout(
            refresh_token="tok",
            user_id=user.id,
        )

        audit.log.assert_called_once()
        assert audit.log.call_args.kwargs["action"] == "logout"

    async def test_logout_all_revokes_all_sessions(self) -> None:
        user = _make_mock_user()
        service, _, session_repo, audit = _make_service(user=user)

        await service.logout_all(user_id=user.id)

        session_repo.revoke_all_user_sessions.assert_called_once_with(user.id)
        assert audit.log.call_args.kwargs["action"] == "logout_all_sessions"


# ------------------------------------------------------------------ #
# Change password
# ------------------------------------------------------------------ #

class TestChangePassword:
    async def test_change_password_success(self) -> None:
        old_pw = "OldPass1!"
        user = _make_mock_user(hashed_pw=hash_password(old_pw))
        service, user_repo, session_repo, audit = _make_service(user=user)

        await service.change_password(
            user_id=user.id,
            current_password=old_pw,
            new_password="NewPass2@",
        )

        user_repo.update_password.assert_called_once()
        session_repo.revoke_all_user_sessions.assert_called_once_with(user.id)
        assert audit.log.call_args.kwargs["action"] == "password_changed"

    async def test_change_password_wrong_current_raises(self) -> None:
        user = _make_mock_user(hashed_pw=hash_password("CorrectPass1!"))
        service, _, _, audit = _make_service(user=user)

        with pytest.raises(AuthenticationError, match="incorrect"):
            await service.change_password(
                user_id=user.id,
                current_password="WrongPass1!",
                new_password="NewPass2@",
            )

        assert audit.log.call_args.kwargs["action"] == "change_password_failed"

    async def test_change_password_revokes_all_sessions(self) -> None:
        old_pw = "OldPass1!"
        user = _make_mock_user(hashed_pw=hash_password(old_pw))
        service, _, session_repo, _ = _make_service(user=user)

        await service.change_password(
            user_id=user.id,
            current_password=old_pw,
            new_password="NewPass2@",
        )

        session_repo.revoke_all_user_sessions.assert_called_once()


# ------------------------------------------------------------------ #
# Register user
# ------------------------------------------------------------------ #

class TestRegisterUser:
    async def test_register_new_user_succeeds(self) -> None:
        service, user_repo, _, audit = _make_service(user=None)
        new_user = _make_mock_user()
        user_repo.create.return_value = new_user

        result = await service.register_user(
            email="new@demo.tn",
            password="NewPass1!",
            first_name="New",
            last_name="User",
            role=UserRole.CUSTOMER_BUYER,
            organization_id=uuid.uuid4(),
        )

        assert result is new_user
        user_repo.create.assert_called_once()
        assert audit.log.call_args.kwargs["action"] == "user_created"

    async def test_register_duplicate_email_raises(self) -> None:
        existing_user = _make_mock_user()
        service, _, _, _ = _make_service(user=existing_user)

        with pytest.raises(AlreadyExistsError):
            await service.register_user(
                email="test@ids.tn",
                password="ValidPass1!",
                first_name="Dup",
                last_name="User",
                role=UserRole.CUSTOMER_BUYER,
                organization_id=uuid.uuid4(),
            )

    async def test_register_hashes_password(self) -> None:
        """The create call must never receive the plain password."""
        service, user_repo, _, _ = _make_service(user=None)
        new_user = _make_mock_user()
        user_repo.create.return_value = new_user

        plain_pw = "ValidPass1!"
        await service.register_user(
            email="new@demo.tn",
            password=plain_pw,
            first_name="A",
            last_name="B",
            role=UserRole.CUSTOMER_BUYER,
            organization_id=uuid.uuid4(),
        )

        create_kwargs = user_repo.create.call_args.kwargs
        assert "hashed_password" in create_kwargs
        # The stored value must differ from the plain password
        assert create_kwargs["hashed_password"] != plain_pw
        # It must be a valid bcrypt hash
        assert create_kwargs["hashed_password"].startswith("$2b$")
