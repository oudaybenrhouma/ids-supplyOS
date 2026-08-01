"""
Notification repository — CRUD for in-app notifications.

Security rules:
  - list_for_user() filters by user_id (users can only see their own)
  - mark_read() verifies the notification belongs to the user
  - No cross-user access is possible through this repository

All writes create immutable notification records.
Mark-as-read is the only mutation allowed.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import and_, func, select, update

from app.core.errors import NotFoundError
from app.infrastructure.database.models.notification import Notification
from app.infrastructure.database.repositories.base import BaseRepository


class NotificationRepository(BaseRepository[Notification]):
    model_class = Notification

    async def create_notification(
        self,
        *,
        user_id: uuid.UUID,
        organization_id: uuid.UUID,
        notification_type: str,
        title: str,
        body: str | None = None,
        action_url: str | None = None,
        entity_type: str | None = None,
        entity_id: str | None = None,
        metadata: dict | None = None,
    ) -> Notification:
        """Create and persist an in-app notification."""
        return await self.create(
            user_id=user_id,
            organization_id=organization_id,
            notification_type=notification_type,
            title=title,
            body=body,
            action_url=action_url,
            entity_type=entity_type,
            entity_id=entity_id,
            is_read=False,
            metadata_=metadata,
        )

    async def list_for_user(
        self,
        user_id: uuid.UUID,
        *,
        unread_only: bool = False,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[Notification], int]:
        """
        List notifications for a single user.
        Tenant isolation is implicit — user_id is always the filter anchor.
        """
        filters: list[Any] = [Notification.user_id == user_id]
        if unread_only:
            filters.append(Notification.is_read.is_(False))

        count_result = await self.session.execute(
            select(func.count()).select_from(Notification).where(and_(*filters))
        )
        total = count_result.scalar_one()

        result = await self.session.execute(
            select(Notification)
            .where(and_(*filters))
            .order_by(Notification.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(result.scalars().all()), total

    async def get_for_user(self, notification_id: uuid.UUID, user_id: uuid.UUID) -> Notification:
        """Fetch a notification, verifying it belongs to the given user."""
        result = await self.session.execute(
            select(Notification).where(
                Notification.id == notification_id,
                Notification.user_id == user_id,
            )
        )
        notif = result.scalar_one_or_none()
        if notif is None:
            raise NotFoundError(f"Notification {notification_id} not found")
        return notif

    async def mark_read(
        self, notification_id: uuid.UUID, user_id: uuid.UUID
    ) -> Notification:
        """Mark a notification as read. Verifies ownership first."""
        notif = await self.get_for_user(notification_id, user_id)
        if not notif.is_read:
            notif.is_read = True
            notif.read_at = datetime.now(tz=timezone.utc)
            notif = await self.save(notif)
        return notif

    async def mark_all_read(self, user_id: uuid.UUID) -> int:
        """Mark all unread notifications as read for a user. Returns count updated."""
        now = datetime.now(tz=timezone.utc)
        result = await self.session.execute(
            update(Notification)
            .where(
                Notification.user_id == user_id,
                Notification.is_read.is_(False),
            )
            .values(is_read=True, read_at=now)
        )
        await self.session.flush()
        return result.rowcount

    async def count_unread(self, user_id: uuid.UUID) -> int:
        """Count unread notifications for a user."""
        result = await self.session.execute(
            select(func.count())
            .select_from(Notification)
            .where(
                Notification.user_id == user_id,
                Notification.is_read.is_(False),
            )
        )
        return result.scalar_one()
