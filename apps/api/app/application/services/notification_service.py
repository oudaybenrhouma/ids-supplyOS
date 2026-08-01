"""
NotificationService — in-app notification management and email dispatch coordination.

Responsibilities:
  - Create in-app Notification records for specific users
  - List/mark-read notifications for authenticated users
  - Dispatch email asynchronously via Celery (enqueue tasks, never block)
  - Provide typed factory methods for each notification type

Architecture:
  - Service creates the DB record synchronously (in-request)
  - Email task is enqueued to Celery (out-of-band)
  - If email dispatch fails, in-app notification still exists
  - Celery task retries email up to 3 times (see celery tasks)

Security:
  - Users can only list/read their own notifications (enforced in repo)
  - No cross-tenant notification access possible

Dispatch patterns:
  - notify_user()         — single user, specific notification
  - notify_org_role()     — all users of a role in an org (e.g. all HSE)
  - notify_ids_sales()    — all IDS_SALES + IDS_MANAGER
  - All notify_* factory methods create DB records + enqueue email tasks

Human-in-the-loop:
  - Notifications are informational only
  - No action is automatically taken (AI doesn't auto-accept quotes, etc.)
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Any

import structlog

from app.core.dependencies import CurrentUser
from app.core.permissions import Permission
from app.domain.enums import NotificationType, NOTIFICATION_TITLES
from app.infrastructure.database.models.notification import Notification
from app.infrastructure.database.models.user import User
from app.infrastructure.database.repositories.notification_repository import NotificationRepository
from app.infrastructure.database.repositories.user_repository import UserRepository

log = structlog.get_logger(__name__)


# ------------------------------------------------------------------ #
# Notification payload builder
# ------------------------------------------------------------------ #

@dataclass
class NotificationPayload:
    """Structured payload for a notification event."""
    notification_type: str
    title: str
    body: str | None = None
    action_url: str | None = None
    entity_type: str | None = None
    entity_id: str | None = None
    email_payload: dict | None = None   # passed to template renderer
    send_email: bool = True


# ------------------------------------------------------------------ #
# NotificationService
# ------------------------------------------------------------------ #

class NotificationService:
    """
    Core notification orchestrator.

    Injected:
      notification_repo — NotificationRepository
      user_repo         — UserRepository
    """

    def __init__(
        self,
        notification_repo: NotificationRepository,
        user_repo: UserRepository,
    ) -> None:
        self._repo = notification_repo
        self._users = user_repo

    # ------------------------------------------------------------------ #
    # User-facing: list / mark read
    # ------------------------------------------------------------------ #

    async def list_notifications(
        self,
        *,
        actor: CurrentUser,
        unread_only: bool = False,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[Notification], int]:
        """
        List notifications for the authenticated user.
        Tenant isolation: user_id from JWT — cannot access other users.
        """
        return await self._repo.list_for_user(
            actor.user_uuid,
            unread_only=unread_only,
            limit=limit,
            offset=offset,
        )

    async def get_unread_count(self, *, actor: CurrentUser) -> int:
        """Return unread notification count for the authenticated user."""
        return await self._repo.count_unread(actor.user_uuid)

    async def mark_read(
        self,
        *,
        actor: CurrentUser,
        notification_id: uuid.UUID,
    ) -> Notification:
        """Mark one notification as read. Only works for the authenticated user's own notifications."""
        return await self._repo.mark_read(notification_id, actor.user_uuid)

    async def mark_all_read(self, *, actor: CurrentUser) -> int:
        """Mark all of the authenticated user's unread notifications as read."""
        return await self._repo.mark_all_read(actor.user_uuid)

    # ------------------------------------------------------------------ #
    # Internal: create notifications + trigger email
    # ------------------------------------------------------------------ #

    async def notify_user(
        self,
        *,
        user_id: uuid.UUID,
        organization_id: uuid.UUID,
        payload: NotificationPayload,
    ) -> Notification:
        """
        Create a single in-app notification and optionally dispatch email.

        The email is dispatched via Celery (non-blocking).
        If Celery is unavailable, the in-app notification still persists.
        """
        notif = await self._repo.create_notification(
            user_id=user_id,
            organization_id=organization_id,
            notification_type=payload.notification_type,
            title=payload.title,
            body=payload.body,
            action_url=payload.action_url,
            entity_type=payload.entity_type,
            entity_id=payload.entity_id,
            metadata=payload.email_payload,
        )

        if payload.send_email:
            self._enqueue_email(
                user_id=user_id,
                notification_type=payload.notification_type,
                email_payload=payload.email_payload or {},
                title=payload.title,
            )

        log.info(
            "notification_created",
            notification_id=str(notif.id),
            user_id=str(user_id),
            notification_type=payload.notification_type,
            email_dispatched=payload.send_email,
        )
        return notif

    async def notify_org_role(
        self,
        *,
        organization_id: uuid.UUID,
        role: str,
        payload: NotificationPayload,
    ) -> list[Notification]:
        """
        Create notifications for all active users with a specific role in an org.
        """
        users = await self._users.list_by_organization(
            organization_id=organization_id,
            active_only=True,
        )
        target_users = [u for u in users if u.role == role]

        notifications = []
        for user in target_users:
            notif = await self.notify_user(
                user_id=user.id,
                organization_id=organization_id,
                payload=payload,
            )
            notifications.append(notif)

        log.info(
            "notification_org_role_dispatch",
            organization_id=str(organization_id),
            role=role,
            recipient_count=len(notifications),
            notification_type=payload.notification_type,
        )
        return notifications

    async def notify_ids_internal(
        self,
        *,
        payload: NotificationPayload,
        roles: list[str] | None = None,
    ) -> list[Notification]:
        """
        Notify all IDS internal users with specified roles (default: IDS_SALES + IDS_MANAGER).
        Used for RFQ submission alerts, quote acceptance, etc.
        """
        from app.core.permissions import IDS_INTERNAL_ROLES, UserRole

        target_roles = roles or [
            UserRole.IDS_SALES.value,
            UserRole.IDS_MANAGER.value,
        ]

        # Load all IDS internal users (no org filter — IDS is one org)
        # In production: filter by IDS org ID
        users = []
        for role in target_roles:
            try:
                from sqlalchemy import select
                from app.infrastructure.database.models.user import User
                result = await self._repo.session.execute(
                    select(User).where(
                        User.role == role,
                        User.is_active.is_(True),
                    )
                )
                users.extend(result.scalars().all())
            except Exception as exc:  # noqa: BLE001
                log.warning("notify_ids_user_query_failed", error=str(exc), role=role)

        notifications = []
        for user in users:
            notif = await self._repo.create_notification(
                user_id=user.id,
                organization_id=user.organization_id,
                notification_type=payload.notification_type,
                title=payload.title,
                body=payload.body,
                action_url=payload.action_url,
                entity_type=payload.entity_type,
                entity_id=payload.entity_id,
                metadata=payload.email_payload,
            )
            if payload.send_email:
                self._enqueue_email(
                    user_id=user.id,
                    notification_type=payload.notification_type,
                    email_payload=payload.email_payload or {},
                    title=payload.title,
                    to_email=user.email,
                )
            notifications.append(notif)

        return notifications

    # ------------------------------------------------------------------ #
    # Typed factory methods (one per key event)
    # ------------------------------------------------------------------ #

    async def on_rfq_submitted(
        self,
        *,
        organization_id: uuid.UUID,
        rfq_id: uuid.UUID,
        reference_number: str,
        subject: str,
        item_count: int,
        organization_name: str = "",
        frontend_base_url: str = "",
    ) -> None:
        """Notify IDS sales team when a customer submits an RFQ."""
        action_url = f"{frontend_base_url}/rfqs/{rfq_id}" if frontend_base_url else None
        payload = NotificationPayload(
            notification_type=NotificationType.RFQ_SUBMITTED,
            title=f"Nouvelle demande: {reference_number}",
            body=f"Demande soumise par {organization_name}: {subject}",
            action_url=action_url,
            entity_type="rfq",
            entity_id=str(rfq_id),
            email_payload={
                "reference_number": reference_number,
                "subject": subject,
                "item_count": item_count,
                "organization_name": organization_name,
                "action_url": action_url,
            },
        )
        await self.notify_ids_internal(payload=payload)

    async def on_quote_sent(
        self,
        *,
        organization_id: uuid.UUID,
        quote_id: uuid.UUID,
        reference_number: str,
        total: str,
        currency: str,
        expires_at: str,
        organization_name: str = "",
        frontend_base_url: str = "",
    ) -> None:
        """Notify customer org admins and approvers when a quote is sent."""
        from app.core.permissions import UserRole
        action_url = f"{frontend_base_url}/quotes/{quote_id}" if frontend_base_url else None
        payload = NotificationPayload(
            notification_type=NotificationType.QUOTE_SENT,
            title=f"Devis disponible: {reference_number}",
            body=f"Montant: {total} {currency} — Valide jusqu'au {expires_at}",
            action_url=action_url,
            entity_type="quote",
            entity_id=str(quote_id),
            email_payload={
                "reference_number": reference_number,
                "total": total,
                "currency": currency,
                "expires_at": expires_at,
                "organization_name": organization_name,
                "action_url": action_url,
            },
        )
        for role in [UserRole.CUSTOMER_ADMIN.value, UserRole.CUSTOMER_APPROVER.value,
                     UserRole.CUSTOMER_BUYER.value]:
            await self.notify_org_role(
                organization_id=organization_id,
                role=role,
                payload=payload,
            )

    async def on_quote_accepted(
        self,
        *,
        organization_id: uuid.UUID,
        quote_id: uuid.UUID,
        reference_number: str,
        order_reference: str,
        organization_name: str = "",
        frontend_base_url: str = "",
    ) -> None:
        """Notify IDS team when a quote is accepted."""
        action_url = f"{frontend_base_url}/quotes/{quote_id}" if frontend_base_url else None
        payload = NotificationPayload(
            notification_type=NotificationType.QUOTE_ACCEPTED,
            title=f"Devis accepté: {reference_number}",
            body=f"Commande {order_reference} créée pour {organization_name}",
            action_url=action_url,
            entity_type="quote",
            entity_id=str(quote_id),
            email_payload={
                "reference_number": reference_number,
                "order_reference": order_reference,
                "organization_name": organization_name,
                "action_url": action_url,
            },
        )
        await self.notify_ids_internal(payload=payload)

    async def on_quote_rejected(
        self,
        *,
        organization_id: uuid.UUID,
        quote_id: uuid.UUID,
        reference_number: str,
        rejection_reason: str | None = None,
        organization_name: str = "",
        frontend_base_url: str = "",
    ) -> None:
        action_url = f"{frontend_base_url}/quotes/{quote_id}" if frontend_base_url else None
        payload = NotificationPayload(
            notification_type=NotificationType.QUOTE_REJECTED,
            title=f"Devis refusé: {reference_number}",
            body=f"Refusé par {organization_name}. Motif: {rejection_reason or 'Non précisé'}",
            action_url=action_url,
            entity_type="quote",
            entity_id=str(quote_id),
            email_payload={
                "reference_number": reference_number,
                "rejection_reason": rejection_reason,
                "organization_name": organization_name,
                "action_url": action_url,
            },
        )
        await self.notify_ids_internal(payload=payload)

    async def on_compliance_expiring(
        self,
        *,
        user_id: uuid.UUID,
        organization_id: uuid.UUID,
        item_id: uuid.UUID,
        item_title: str,
        requirement_type: str,
        expiry_date: str,
        days_until_expiry: int,
        site_name: str = "",
        frontend_base_url: str = "",
    ) -> None:
        action_url = f"{frontend_base_url}/compliance/{item_id}" if frontend_base_url else None
        notif_type = (
            NotificationType.COMPLIANCE_EXPIRED
            if days_until_expiry < 0
            else NotificationType.COMPLIANCE_EXPIRING
        )
        urgency = "EXPIRÉ" if days_until_expiry < 0 else f"expire dans {days_until_expiry}j"
        payload = NotificationPayload(
            notification_type=notif_type,
            title=f"Conformité {urgency}: {item_title}",
            body=f"{requirement_type} — expiration: {expiry_date}",
            action_url=action_url,
            entity_type="compliance_item",
            entity_id=str(item_id),
            email_payload={
                "item_title": item_title,
                "requirement_type": requirement_type,
                "expiry_date": expiry_date,
                "days_until_expiry": days_until_expiry,
                "site_name": site_name,
                "action_url": action_url,
            },
        )
        await self.notify_user(
            user_id=user_id,
            organization_id=organization_id,
            payload=payload,
        )

    async def on_low_stock(
        self,
        *,
        user_id: uuid.UUID,
        organization_id: uuid.UUID,
        item_id: uuid.UUID,
        product_name: str,
        location_name: str,
        current_quantity: str,
        min_quantity: str,
        reorder_quantity: str,
        unit_of_measure: str = "pcs",
        frontend_base_url: str = "",
    ) -> None:
        action_url = (
            f"{frontend_base_url}/inventory/{item_id}" if frontend_base_url else None
        )
        payload = NotificationPayload(
            notification_type=NotificationType.LOW_STOCK,
            title=f"Stock faible: {product_name}",
            body=f"{current_quantity} {unit_of_measure} restant(s) à {location_name}",
            action_url=action_url,
            entity_type="inventory_item",
            entity_id=str(item_id),
            email_payload={
                "product_name": product_name,
                "location_name": location_name,
                "current_quantity": current_quantity,
                "min_quantity": min_quantity,
                "reorder_quantity": reorder_quantity,
                "unit_of_measure": unit_of_measure,
                "action_url": action_url,
            },
        )
        await self.notify_user(
            user_id=user_id,
            organization_id=organization_id,
            payload=payload,
        )

    async def on_task_assigned(
        self,
        *,
        user_id: uuid.UUID,
        organization_id: uuid.UUID,
        task_description: str,
        entity_type: str | None = None,
        entity_id: str | None = None,
        entity_reference: str = "",
        frontend_base_url: str = "",
    ) -> None:
        action_url = (
            f"{frontend_base_url}/{entity_type}/{entity_id}"
            if frontend_base_url and entity_type and entity_id
            else None
        )
        payload = NotificationPayload(
            notification_type=NotificationType.TASK_ASSIGNED,
            title="Tâche assignée",
            body=task_description,
            action_url=action_url,
            entity_type=entity_type,
            entity_id=entity_id,
            email_payload={
                "task_description": task_description,
                "entity_reference": entity_reference,
                "action_url": action_url,
            },
        )
        await self.notify_user(
            user_id=user_id,
            organization_id=organization_id,
            payload=payload,
        )

    # ------------------------------------------------------------------ #
    # Email dispatch (non-blocking Celery enqueue)
    # ------------------------------------------------------------------ #

    def _enqueue_email(
        self,
        *,
        user_id: uuid.UUID,
        notification_type: str,
        email_payload: dict,
        title: str,
        to_email: str | None = None,
    ) -> None:
        """
        Enqueue email dispatch to Celery.
        Non-blocking: if Celery is unavailable the failure is logged but
        does NOT roll back the in-app notification.
        """
        try:
            from app.infrastructure.celery.tasks.email import send_notification_email
            send_notification_email.delay(
                user_id=str(user_id),
                notification_type=notification_type,
                email_payload=email_payload,
                title=title,
                to_email=to_email,
            )
        except Exception as exc:  # noqa: BLE001
            # Celery may not be available in unit tests or during dev
            log.warning(
                "email_enqueue_failed",
                user_id=str(user_id),
                notification_type=notification_type,
                error=str(exc),
            )
