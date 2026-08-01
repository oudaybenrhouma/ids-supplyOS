"""
Celery tasks — Email dispatch.

All email sending is asynchronous: the HTTP request enqueues a task and
returns immediately. The Celery worker picks it up and calls the SMTP
adapter. Failed sends are retried up to 3 times with exponential backoff.

Task: send_notification_email
  Resolves the user's email from the DB.
  Renders the HTML/text template for the notification type.
  Sends via the configured SMTPEmailAdapter.

Task: send_raw_email
  Direct send with pre-rendered content (for system emails like password reset).

Retry policy:
  max_retries=3, countdown doubles on each retry (60s, 120s, 240s).
"""
from __future__ import annotations

import structlog
from celery import shared_task

log = structlog.get_logger(__name__)


@shared_task(
    bind=True,
    max_retries=3,
    name="tasks.email.send_notification_email",
    queue="email",
)
def send_notification_email(
    self,
    user_id: str,
    notification_type: str,
    email_payload: dict,
    title: str,
    to_email: str | None = None,
    request_id: str | None = None,
) -> None:
    """
    Resolve recipient email, render template, and send email.

    If to_email is not provided, the task queries the DB for user.email.
    Retries on any SMTP error.
    """
    import asyncio
    from app.infrastructure.email.templates import render_email

    with structlog.contextvars.bound_contextvars(
        request_id=request_id or "celery",
        task_name="tasks.email.send_notification_email",
        user_id=user_id,
        notification_type=notification_type,
    ):
        try:
            log.info("email_task_started")
            recipient = to_email

            # Resolve email from DB if not supplied
            if not recipient:
                recipient = _resolve_user_email(user_id)
                if not recipient:
                    log.warning("email_task_no_recipient", user_id=user_id)
                    return

            html_body, text_body = render_email(notification_type, email_payload)
            adapter = _get_email_adapter()

            asyncio.get_event_loop().run_until_complete(
                adapter.send(
                    to=[recipient],
                    subject=title,
                    html_body=html_body,
                    text_body=text_body,
                )
            )

            log.info("email_task_completed", recipient=recipient)

        except Exception as exc:
            log.error(
                "email_task_failed",
                error=str(exc),
                retry=self.request.retries,
                max_retries=self.max_retries,
            )
            raise self.retry(
                exc=exc,
                countdown=60 * (2 ** self.request.retries),
            )


@shared_task(
    bind=True,
    max_retries=3,
    name="tasks.email.send_raw_email",
    queue="email",
)
def send_raw_email(
    self,
    to: list[str],
    subject: str,
    html_body: str,
    text_body: str,
    request_id: str | None = None,
) -> None:
    """
    Send a pre-rendered email directly.
    Used for: password reset, welcome emails, system alerts.
    """
    import asyncio

    with structlog.contextvars.bound_contextvars(
        request_id=request_id or "celery",
        task_name="tasks.email.send_raw_email",
    ):
        try:
            log.info("raw_email_task_started", to=to, subject=subject)
            adapter = _get_email_adapter()
            asyncio.get_event_loop().run_until_complete(
                adapter.send(to=to, subject=subject, html_body=html_body, text_body=text_body)
            )
            log.info("raw_email_task_completed")
        except Exception as exc:
            log.error("raw_email_task_failed", error=str(exc))
            raise self.retry(exc=exc, countdown=60 * (2 ** self.request.retries))


# ------------------------------------------------------------------ #
# Helpers (synchronous — Celery tasks are not async)
# ------------------------------------------------------------------ #

def _get_email_adapter():
    """Build the configured email adapter from Settings."""
    from app.core.config import get_settings
    from app.infrastructure.email.smtp import SMTPEmailAdapter
    settings = get_settings()
    return SMTPEmailAdapter(
        host=settings.smtp_host,
        port=settings.smtp_port,
        username=settings.smtp_user,
        password=settings.smtp_password,
        use_tls=settings.smtp_tls,
        from_address=settings.email_from_address,
        from_name=settings.email_from_name,
    )


def _resolve_user_email(user_id: str) -> str | None:
    """
    Synchronously look up user email from DB.
    Uses a fresh sync connection (Celery tasks run in their own thread/process).
    """
    try:
        import asyncio
        from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
        from sqlalchemy.orm import sessionmaker
        from sqlalchemy import select
        from sqlalchemy.pool import NullPool
        from app.core.config import get_settings
        from app.infrastructure.database.models.user import User

        settings = get_settings()

        async def _fetch() -> str | None:
            engine = create_async_engine(settings.database_url, poolclass=NullPool)
            async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
            async with async_session() as session:
                result = await session.execute(
                    select(User.email).where(User.id == user_id)
                )
                return result.scalar_one_or_none()

        return asyncio.get_event_loop().run_until_complete(_fetch())

    except Exception as exc:  # noqa: BLE001
        log.error("resolve_user_email_failed", user_id=user_id, error=str(exc))
        return None
