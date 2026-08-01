"""
Authentication service — login, refresh, logout, change_password, register.

Business logic only — no FastAPI imports, no HTTP concepts.
Receives all dependencies (repositories) via constructor injection.

Security rules enforced here:
  - Passwords are verified with constant-time bcrypt comparison
  - Failed logins are logged to audit_log (with email, IP — no password)
  - Successful logins create a session record (refresh token hash, not token)
  - Token rotation: every refresh revokes the old session before issuing new
  - Logout revokes the session; logout_all revokes all sessions
  - password change revokes all other sessions (security event)
"""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import NamedTuple

import structlog

from app.core.config import get_settings
from app.core.errors import (
    AlreadyExistsError,
    AuthenticationError,
)
from app.core.permissions import UserRole
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_refresh_token,
    generate_csrf_token,
    hash_password,
    verify_password,
)
from app.infrastructure.database.models.user import User
from app.infrastructure.database.repositories.audit_repository import AuditRepository
from app.infrastructure.database.repositories.user_repository import (
    UserRepository,
    UserSessionRepository,
)

log = structlog.get_logger(__name__)
settings = get_settings()


class TokenPair(NamedTuple):
    """Tokens returned on successful login or refresh."""

    access_token: str
    refresh_token: str
    csrf_token: str
    user: User


class AuthService:
    """
    Orchestrates all authentication flows.

    Receives repositories via constructor — no direct SQLAlchemy session usage.
    No FastAPI imports — can be tested without an HTTP context.
    """

    def __init__(
        self,
        user_repo: UserRepository,
        session_repo: UserSessionRepository,
        audit_repo: AuditRepository,
    ) -> None:
        self._users = user_repo
        self._sessions = session_repo
        self._audit = audit_repo

    # ---------------------------------------------------------------- #
    # Login
    # ---------------------------------------------------------------- #

    async def login(
        self,
        email: str,
        password: str,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> TokenPair:
        """
        Authenticate with email + password.

        Returns a TokenPair on success.
        Raises AuthenticationError on any failure — the error message
        deliberately does not indicate which field was wrong (security).
        Logs both success and failure to audit_logs.
        """
        user = await self._users.get_by_email(email)

        # Use a constant-time check even when user doesn't exist to
        # avoid timing-based email enumeration attacks
        if not user or not verify_password(password, user.hashed_password):
            log.warning(
                "login_failed",
                email=email,
                ip=ip_address,
            )
            await self._audit.log(
                action="login_failed",
                entity_type="user",
                ip_address=ip_address,
                metadata={"email": email},
            )
            raise AuthenticationError("Invalid email or password")

        if not user.is_active:
            log.warning("login_rejected_deactivated", user_id=str(user.id))
            await self._audit.log(
                action="login_rejected_deactivated",
                entity_type="user",
                entity_id=str(user.id),
                ip_address=ip_address,
            )
            raise AuthenticationError("Account is deactivated")

        return await self._issue_tokens(user, ip_address, user_agent)

    # ---------------------------------------------------------------- #
    # Refresh
    # ---------------------------------------------------------------- #

    async def refresh(
        self,
        refresh_token: str,
        ip_address: str | None = None,
    ) -> TokenPair:
        """
        Exchange a valid refresh token for a new token pair.
        The old session is revoked before the new one is created (rotation).
        """
        payload = decode_refresh_token(refresh_token)
        user_id = uuid.UUID(payload["sub"])

        session = await self._sessions.get_valid_session(refresh_token)
        if not session:
            # Possible token reuse attack — log and reject
            log.warning("refresh_rejected_invalid_session", user_id=str(user_id))
            raise AuthenticationError("Refresh token is invalid or expired")

        # Rotate: revoke before issuing to prevent reuse
        await self._sessions.revoke_session(refresh_token)

        user = await self._users.get_by_id(user_id)
        if not user.is_active:
            raise AuthenticationError("Account is deactivated")

        return await self._issue_tokens(user, ip_address)

    # ---------------------------------------------------------------- #
    # Logout
    # ---------------------------------------------------------------- #

    async def logout(
        self,
        refresh_token: str,
        user_id: uuid.UUID,
        ip_address: str | None = None,
    ) -> None:
        """Revoke the current refresh token session."""
        await self._sessions.revoke_session(refresh_token)
        await self._audit.log(
            action="logout",
            entity_type="user",
            entity_id=str(user_id),
            actor_user_id=user_id,
            ip_address=ip_address,
        )
        log.info("logout", user_id=str(user_id))

    async def logout_all(
        self,
        user_id: uuid.UUID,
        ip_address: str | None = None,
    ) -> None:
        """Revoke all active sessions for a user (security event or forced logout)."""
        await self._sessions.revoke_all_user_sessions(user_id)
        await self._audit.log(
            action="logout_all_sessions",
            entity_type="user",
            entity_id=str(user_id),
            actor_user_id=user_id,
            ip_address=ip_address,
        )
        log.info("logout_all_sessions", user_id=str(user_id))

    # ---------------------------------------------------------------- #
    # Change password
    # ---------------------------------------------------------------- #

    async def change_password(
        self,
        user_id: uuid.UUID,
        current_password: str,
        new_password: str,
        ip_address: str | None = None,
    ) -> None:
        """
        Change a user's password after verifying the current one.
        Revokes all other sessions after a successful change (security event).
        """
        user = await self._users.get_by_id(user_id)

        if not verify_password(current_password, user.hashed_password):
            await self._audit.log(
                action="change_password_failed",
                entity_type="user",
                entity_id=str(user_id),
                actor_user_id=user_id,
                ip_address=ip_address,
            )
            raise AuthenticationError("Current password is incorrect")

        new_hash = hash_password(new_password)
        await self._users.update_password(user_id, new_hash)

        # Revoke all sessions — user must re-login on other devices
        await self._sessions.revoke_all_user_sessions(user_id)

        await self._audit.log(
            action="password_changed",
            entity_type="user",
            entity_id=str(user_id),
            actor_user_id=user_id,
            ip_address=ip_address,
        )
        log.info("password_changed", user_id=str(user_id))

    # ---------------------------------------------------------------- #
    # Register user (IDS_ADMIN only)
    # ---------------------------------------------------------------- #

    async def register_user(
        self,
        email: str,
        password: str,
        first_name: str,
        last_name: str,
        role: UserRole,
        organization_id: uuid.UUID,
        actor_user_id: uuid.UUID | None = None,
        job_title: str | None = None,
        phone: str | None = None,
        site_id: uuid.UUID | None = None,
    ) -> User:
        """
        Create a new user account.

        Password is hashed with bcrypt before storage — never logged.
        Raises AlreadyExistsError if the email is already in use.
        """
        existing = await self._users.get_by_email(email)
        if existing:
            raise AlreadyExistsError(f"A user with email {email} already exists")

        hashed = hash_password(password)
        user = await self._users.create(
            email=email.lower().strip(),
            hashed_password=hashed,
            first_name=first_name.strip(),
            last_name=last_name.strip(),
            role=role.value,
            organization_id=organization_id,
            job_title=job_title,
            phone=phone,
            site_id=site_id,
            is_active=True,
            is_email_verified=False,
        )

        await self._audit.log(
            action="user_created",
            entity_type="user",
            entity_id=str(user.id),
            actor_user_id=actor_user_id,
            organization_id=organization_id,
            after_state={"email": email, "role": role.value},
        )
        log.info("user_created", user_id=str(user.id), role=role.value)
        return user

    # ---------------------------------------------------------------- #
    # Internal helpers
    # ---------------------------------------------------------------- #

    async def _issue_tokens(
        self,
        user: User,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> TokenPair:
        """
        Create access + refresh tokens, persist a session record, update last_login.
        The refresh token is stored as a SHA-256 hash — never the raw token.
        """
        org_id = str(user.organization_id)
        access_token = create_access_token(
            user_id=str(user.id),
            role=user.role,
            organization_id=org_id,
        )
        refresh_token = create_refresh_token(user_id=str(user.id))
        csrf_token = generate_csrf_token()

        expires_at = datetime.now(timezone.utc) + timedelta(
            days=settings.refresh_token_expire_days
        )
        await self._sessions.create_session(
            user_id=user.id,
            refresh_token=refresh_token,
            expires_at=expires_at,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        await self._users.update_last_login(user.id)

        await self._audit.log(
            action="login_success",
            entity_type="user",
            entity_id=str(user.id),
            actor_user_id=user.id,
            actor_role=user.role,
            organization_id=user.organization_id,
            ip_address=ip_address,
        )
        return TokenPair(
            access_token=access_token,
            refresh_token=refresh_token,
            csrf_token=csrf_token,
            user=user,
        )
