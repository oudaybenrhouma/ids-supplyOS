"""
User and UserSession repository.
"""
from __future__ import annotations

import hashlib
import uuid
from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import NotFoundError
from app.infrastructure.database.models.user import User, UserSession
from app.infrastructure.database.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    model_class = User

    async def get_by_email(self, email: str) -> User | None:
        result = await self.session.execute(
            select(User).where(User.email == email.lower().strip())
        )
        return result.scalar_one_or_none()

    async def get_by_email_or_raise(self, email: str) -> User:
        user = await self.get_by_email(email)
        if not user:
            raise NotFoundError(f"User with email {email} not found")
        return user

    async def list_by_organization(
        self,
        organization_id: uuid.UUID,
        limit: int = 100,
        offset: int = 0,
        active_only: bool = True,
    ) -> tuple[list[User], int]:
        from sqlalchemy import func

        query = select(User).where(User.organization_id == organization_id)
        count_query = select(func.count()).select_from(User).where(
            User.organization_id == organization_id
        )
        if active_only:
            query = query.where(User.is_active == True)  # noqa: E712
            count_query = count_query.where(User.is_active == True)  # noqa: E712

        total = (await self.session.execute(count_query)).scalar_one()
        users = (
            await self.session.execute(query.offset(offset).limit(limit))
        ).scalars().all()
        return list(users), total

    async def update_last_login(self, user_id: uuid.UUID) -> None:
        await self.session.execute(
            update(User)
            .where(User.id == user_id)
            .values(last_login_at=datetime.now(timezone.utc))
        )

    async def update_password(
        self, user_id: uuid.UUID, hashed_password: str
    ) -> None:
        """
        Update the stored password hash.
        Must only be called after verifying the current password.
        The raw password is never accepted here — only the pre-computed hash.
        """
        await self.session.execute(
            update(User)
            .where(User.id == user_id)
            .values(
                hashed_password=hashed_password,
                password_changed_at=datetime.now(timezone.utc),
            )
        )


class UserSessionRepository(BaseRepository[UserSession]):
    model_class = UserSession

    @staticmethod
    def _hash_token(token: str) -> str:
        return hashlib.sha256(token.encode()).hexdigest()

    async def create_session(
        self,
        user_id: uuid.UUID,
        refresh_token: str,
        expires_at: datetime,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> UserSession:
        token_hash = self._hash_token(refresh_token)
        return await self.create(
            user_id=user_id,
            refresh_token_hash=token_hash,
            expires_at=expires_at,
            ip_address=ip_address,
            user_agent=user_agent,
        )

    async def get_valid_session(
        self, refresh_token: str
    ) -> UserSession | None:
        token_hash = self._hash_token(refresh_token)
        now = datetime.now(timezone.utc)
        result = await self.session.execute(
            select(UserSession).where(
                UserSession.refresh_token_hash == token_hash,
                UserSession.is_revoked == False,  # noqa: E712
                UserSession.expires_at > now,
            )
        )
        return result.scalar_one_or_none()

    async def revoke_session(self, refresh_token: str) -> None:
        token_hash = self._hash_token(refresh_token)
        now = datetime.now(timezone.utc)
        await self.session.execute(
            update(UserSession)
            .where(UserSession.refresh_token_hash == token_hash)
            .values(is_revoked=True, revoked_at=now)
        )

    async def revoke_all_user_sessions(self, user_id: uuid.UUID) -> None:
        now = datetime.now(timezone.utc)
        await self.session.execute(
            update(UserSession)
            .where(UserSession.user_id == user_id, UserSession.is_revoked == False)  # noqa: E712
            .values(is_revoked=True, revoked_at=now)
        )
