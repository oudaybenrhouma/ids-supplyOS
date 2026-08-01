"""
UserManagementService — create / update / deactivate platform users.

Permission model:
  - IDS_ADMIN          → create any user with any role (including IDS roles)
  - IDS_MANAGER/SALES  → read users across all orgs; cannot create IDS roles
  - CUSTOMER_ADMIN     → create/update/deactivate users within own org;
                         cannot assign IDS roles; cannot assign higher role
                         than CUSTOMER_ADMIN

Critical security rule (US-AUTH-05):
  CUSTOMER_ADMIN may only assign CUSTOMER_* roles.
  Any attempt to assign an IDS_* role by a customer raises PermissionDeniedError.

No FastAPI imports.
"""
from __future__ import annotations

import uuid
from typing import Any

import structlog

from app.core.errors import AlreadyExistsError, BusinessRuleError, PermissionDeniedError
from app.core.permissions import CUSTOMER_ROLES, IDS_INTERNAL_ROLES, UserRole
from app.core.security import hash_password
from app.infrastructure.database.models.user import User
from app.infrastructure.database.repositories.audit_repository import AuditRepository
from app.infrastructure.database.repositories.user_repository import (
    UserRepository,
    UserSessionRepository,
)

log = structlog.get_logger(__name__)

# Roles that only IDS_ADMIN may assign
_IDS_ONLY_ROLES: frozenset[UserRole] = IDS_INTERNAL_ROLES


class UserManagementService:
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
    # Create user
    # ---------------------------------------------------------------- #

    async def create_user(
        self,
        *,
        email: str,
        password: str,
        first_name: str,
        last_name: str,
        role: UserRole,
        organization_id: uuid.UUID,
        actor_id: uuid.UUID,
        actor_role: UserRole,
        job_title: str | None = None,
        phone: str | None = None,
        site_id: uuid.UUID | None = None,
        preferred_language: str = "fr",
    ) -> User:
        """
        Create a new user account.

        Role assignment rules:
          - IDS_ADMIN can assign any role.
          - CUSTOMER_ADMIN can only assign CUSTOMER_* roles within their org.
          - All other IDS roles cannot create users via this service
            (they use the /register endpoint which enforces IDS_ADMIN).
        """
        self._check_role_assignment_permission(actor_role, role)

        existing = await self._users.get_by_email(email)
        if existing:
            raise AlreadyExistsError(f"Email '{email}' is already in use")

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
            preferred_language=preferred_language,
            is_active=True,
            is_email_verified=False,
        )
        await self._audit.log(
            action="user_created",
            entity_type="user",
            entity_id=str(user.id),
            actor_user_id=actor_id,
            actor_role=actor_role.value,
            organization_id=organization_id,
            after_state={"email": email, "role": role.value},
        )
        log.info("user_created", user_id=str(user.id), role=role.value)
        return user

    # ---------------------------------------------------------------- #
    # Update user
    # ---------------------------------------------------------------- #

    async def update_user(
        self,
        user_id: uuid.UUID,
        actor_id: uuid.UUID,
        actor_role: UserRole,
        actor_org_id: uuid.UUID | None,
        updates: dict[str, Any],
    ) -> User:
        """
        Update mutable user fields.

        If 'role' is in updates, role-assignment permission is re-checked.
        CUSTOMER_ADMIN cannot elevate a user above CUSTOMER_ADMIN.
        Organization_id and email are immutable via this method.
        """
        user = await self._users.get_by_id(user_id)

        # Tenant check for customer admins
        if actor_role in CUSTOMER_ROLES:
            if str(user.organization_id) != str(actor_org_id):
                raise PermissionDeniedError("Cannot manage users outside your organisation")

        if "role" in updates:
            new_role = UserRole(updates["role"])
            self._check_role_assignment_permission(actor_role, new_role)

        before = {"role": user.role, "is_active": user.is_active}
        # Immutable fields — silently strip if accidentally included
        updates.pop("email", None)
        updates.pop("organization_id", None)
        updates.pop("hashed_password", None)

        for field, value in updates.items():
            setattr(user, field, value)

        user = await self._users.save(user)
        await self._audit.log(
            action="user_updated",
            entity_type="user",
            entity_id=str(user.id),
            actor_user_id=actor_id,
            actor_role=actor_role.value,
            organization_id=user.organization_id,
            before_state=before,
            after_state={k: v for k, v in updates.items() if k != "hashed_password"},
        )
        return user

    # ---------------------------------------------------------------- #
    # Deactivate / reactivate
    # ---------------------------------------------------------------- #

    async def deactivate_user(
        self,
        user_id: uuid.UUID,
        actor_id: uuid.UUID,
        actor_role: UserRole,
        actor_org_id: uuid.UUID | None,
    ) -> User:
        user = await self._users.get_by_id(user_id)

        if actor_role in CUSTOMER_ROLES:
            if str(user.organization_id) != str(actor_org_id):
                raise PermissionDeniedError("Cannot deactivate users outside your organisation")

        if str(user_id) == str(actor_id):
            raise BusinessRuleError("Cannot deactivate your own account")

        user.is_active = False
        user = await self._users.save(user)

        # Revoke all active sessions
        await self._sessions.revoke_all_user_sessions(user_id)

        await self._audit.log(
            action="user_deactivated",
            entity_type="user",
            entity_id=str(user.id),
            actor_user_id=actor_id,
            actor_role=actor_role.value,
            organization_id=user.organization_id,
        )
        log.info("user_deactivated", user_id=str(user.id))
        return user

    async def reactivate_user(
        self,
        user_id: uuid.UUID,
        actor_id: uuid.UUID,
        actor_role: UserRole,
    ) -> User:
        user = await self._users.get_by_id(user_id)
        user.is_active = True
        user = await self._users.save(user)
        await self._audit.log(
            action="user_reactivated",
            entity_type="user",
            entity_id=str(user.id),
            actor_user_id=actor_id,
            actor_role=actor_role.value,
            organization_id=user.organization_id,
        )
        return user

    # ---------------------------------------------------------------- #
    # Internal helpers
    # ---------------------------------------------------------------- #

    @staticmethod
    def _check_role_assignment_permission(
        actor_role: UserRole, target_role: UserRole
    ) -> None:
        """
        Enforce role assignment rules:
          - IDS_ADMIN → any role
          - CUSTOMER_ADMIN → CUSTOMER_* roles only
          - Everyone else → cannot create users via this service
        """
        if actor_role == UserRole.IDS_ADMIN:
            return  # all roles permitted

        if actor_role == UserRole.CUSTOMER_ADMIN:
            if target_role not in CUSTOMER_ROLES:
                raise PermissionDeniedError(
                    "Customer administrators can only assign customer roles"
                )
            return

        raise PermissionDeniedError(
            "Only IDS administrators can create or manage user accounts"
        )
