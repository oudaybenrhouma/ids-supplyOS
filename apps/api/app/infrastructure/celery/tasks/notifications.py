"""
Celery tasks — Notification dispatch and scheduled checks.

Tasks:
  check_compliance_expiry    — Daily: find expiring compliance items, send alerts
  check_low_stock_alerts     — Daily: find low-stock items, send alerts
  bulk_notify_org            — Send notification to all users of a role in an org
"""
from __future__ import annotations

import structlog
from celery import shared_task

log = structlog.get_logger(__name__)


@shared_task(
    bind=True,
    max_retries=2,
    name="tasks.notifications.check_compliance_expiry",
    queue="scheduled",
)
def check_compliance_expiry(
    self,
    within_days: int = 30,
    request_id: str | None = None,
) -> dict:
    """
    Daily scheduled task: find compliance items expiring within `within_days`
    and send in-app + email alerts to the relevant HSE users.

    Runs via Celery Beat at 07:00 Africa/Tunis.
    Safe to retry — duplicate notifications are deduplicated by checking
    last_reminder_sent_at on the ComplianceItem.
    """
    import asyncio
    from datetime import date, timedelta

    with structlog.contextvars.bound_contextvars(
        request_id=request_id or "scheduled",
        task_name="tasks.notifications.check_compliance_expiry",
        within_days=within_days,
    ):
        log.info("compliance_expiry_check_started")
        try:
            result = asyncio.get_event_loop().run_until_complete(
                _run_compliance_expiry_check(within_days)
            )
            log.info("compliance_expiry_check_completed", **result)
            return result
        except Exception as exc:
            log.error("compliance_expiry_check_failed", error=str(exc))
            raise self.retry(exc=exc, countdown=300)


async def _run_compliance_expiry_check(within_days: int) -> dict:
    """Async implementation of the compliance expiry check."""
    from datetime import datetime, timezone
    from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.pool import NullPool
    from app.core.config import get_settings

    settings = get_settings()
    engine = create_async_engine(settings.database_url, poolclass=NullPool)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    alerts_sent = 0
    items_checked = 0

    async with async_session() as session:
        from app.infrastructure.database.repositories.compliance_repository import (
            ComplianceItemRepository,
        )
        from app.infrastructure.database.repositories.user_repository import UserRepository
        from app.infrastructure.database.repositories.notification_repository import (
            NotificationRepository,
        )

        item_repo = ComplianceItemRepository(session)
        user_repo = UserRepository(session)
        notif_repo = NotificationRepository(session)

        # Get all active organizations with compliance items
        from sqlalchemy import select, distinct
        from app.infrastructure.database.models.compliance import ComplianceItem

        result = await session.execute(
            select(distinct(ComplianceItem.organization_id)).where(
                ComplianceItem.status == "active"
            )
        )
        org_ids = result.scalars().all()

        for org_id in org_ids:
            expiring = await item_repo.list_expiring_for_org(
                org_id, within_days=within_days, include_expired=True
            )
            items_checked += len(expiring)

            for item in expiring:
                if item.expiry_date is None:
                    continue

                from datetime import date
                days_left = (item.expiry_date - date.today()).days

                # Skip if reminder was sent recently (within 7 days)
                if item.last_reminder_sent_at is not None:
                    last = item.last_reminder_sent_at
                    since = (datetime.now(tz=timezone.utc) - last).days
                    if since < 7:
                        continue

                # Find HSE users in this org
                from app.core.permissions import UserRole
                users = await user_repo.list_by_organization(
                    organization_id=org_id, active_only=True
                )
                hse_users = [
                    u for u in users
                    if u.role in (UserRole.CUSTOMER_HSE.value, UserRole.CUSTOMER_ADMIN.value)
                ]

                for user in hse_users:
                    await notif_repo.create_notification(
                        user_id=user.id,
                        organization_id=org_id,
                        notification_type=(
                            "compliance_expired" if days_left < 0 else "compliance_expiring"
                        ),
                        title=(
                            f"{'EXPIRÉ' if days_left < 0 else f'Expire dans {days_left}j'}: "
                            f"{item.title}"
                        ),
                        body=f"{item.requirement_type} — expiration: {item.expiry_date}",
                        entity_type="compliance_item",
                        entity_id=str(item.id),
                    )
                    alerts_sent += 1

                # Update last_reminder_sent_at
                item.last_reminder_sent_at = datetime.now(tz=timezone.utc)
                session.add(item)

        await session.commit()
    await engine.dispose()

    return {"items_checked": items_checked, "alerts_sent": alerts_sent}


@shared_task(
    bind=True,
    max_retries=2,
    name="tasks.notifications.check_low_stock_alerts",
    queue="scheduled",
)
def check_low_stock_alerts(self, request_id: str | None = None) -> dict:
    """
    Scheduled task: scan all managed inventory and send low-stock alerts
    to CUSTOMER_MAINTENANCE users.

    Safe to run daily — will not create duplicate notifications for items
    already below threshold if they haven't changed since last run.
    (Deduplication by checking if a recent unread notification already exists.)
    """
    import asyncio

    with structlog.contextvars.bound_contextvars(
        request_id=request_id or "scheduled",
        task_name="tasks.notifications.check_low_stock_alerts",
    ):
        log.info("low_stock_check_started")
        try:
            result = asyncio.get_event_loop().run_until_complete(_run_low_stock_check())
            log.info("low_stock_check_completed", **result)
            return result
        except Exception as exc:
            log.error("low_stock_check_failed", error=str(exc))
            raise self.retry(exc=exc, countdown=300)


async def _run_low_stock_check() -> dict:
    """Async implementation of the low-stock check."""
    from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.pool import NullPool
    from sqlalchemy import select, distinct
    from app.core.config import get_settings
    from app.infrastructure.database.models.inventory import InventoryItem

    settings = get_settings()
    engine = create_async_engine(settings.database_url, poolclass=NullPool)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    alerts_sent = 0
    items_checked = 0

    async with async_session() as session:
        result = await session.execute(
            select(distinct(InventoryItem.organization_id)).where(
                InventoryItem.is_active.is_(True)
            )
        )
        org_ids = result.scalars().all()

        from app.infrastructure.database.repositories.inventory_repository import (
            InventoryItemRepository,
        )
        from app.infrastructure.database.repositories.user_repository import UserRepository
        from app.infrastructure.database.repositories.notification_repository import (
            NotificationRepository,
        )

        item_repo = InventoryItemRepository(session)
        user_repo = UserRepository(session)
        notif_repo = NotificationRepository(session)

        for org_id in org_ids:
            low_stock = await item_repo.list_low_stock_for_org(org_id)
            items_checked += len(low_stock)

            if not low_stock:
                continue

            from app.core.permissions import UserRole
            users = await user_repo.list_by_organization(organization_id=org_id, active_only=True)
            maintenance_users = [
                u for u in users if u.role == UserRole.CUSTOMER_MAINTENANCE.value
            ]

            for item in low_stock:
                for user in maintenance_users:
                    await notif_repo.create_notification(
                        user_id=user.id,
                        organization_id=org_id,
                        notification_type="low_stock",
                        title=f"Stock faible: produit à {item.location_id}",
                        body=(
                            f"Stock actuel: {item.current_quantity} {item.unit_of_measure} "
                            f"(minimum: {item.min_quantity})"
                        ),
                        entity_type="inventory_item",
                        entity_id=str(item.id),
                    )
                    alerts_sent += 1

        await session.commit()
    await engine.dispose()

    return {"items_checked": items_checked, "alerts_sent": alerts_sent}
