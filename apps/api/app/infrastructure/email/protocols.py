"""
EmailAdapter protocol — email delivery abstraction.
Implementations: smtp.py (aiosmtplib).
"""
from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class EmailAdapter(Protocol):
    """
    Abstraction over transactional email delivery.
    Swap between SMTP, Mailgun, SendGrid without changing callers.
    All email delivery goes through Celery tasks — never blocks HTTP.
    """

    async def send(
        self,
        to: list[str],
        subject: str,
        html_body: str,
        text_body: str,
        from_address: str | None = None,
        reply_to: str | None = None,
    ) -> None:
        """Send a transactional email. Raises on failure (Celery retries)."""
        ...
