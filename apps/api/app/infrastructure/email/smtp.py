"""
Email adapter implementations for IDS SupplyOS.

SMTPEmailAdapter  — production: aiosmtplib against real SMTP / Mailhog
MemoryEmailAdapter — unit tests: captures sent messages, no I/O

Usage pattern:
  1. Celery tasks call adapter.send(to, subject, html, text)
  2. The adapter is injected from Settings — never hardcoded
  3. Credentials come from env vars (smtp_user, smtp_password)
  4. smtp_password is NEVER logged (structlog sensitive field filter)
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import structlog

log = structlog.get_logger(__name__)


# ------------------------------------------------------------------ #
# SMTP adapter (production)
# ------------------------------------------------------------------ #

class SMTPEmailAdapter:
    """
    Async SMTP adapter using aiosmtplib.

    Configuration comes from Settings — see app/core/config.py.
    STARTTLS is used when smtp_tls=True.
    Mailhog (port 1025) is used in dev/test (no auth, no TLS).
    """

    def __init__(
        self,
        host: str,
        port: int,
        username: str = "",
        password: str = "",
        use_tls: bool = False,
        from_address: str = "no-reply@ids-supplyos.tn",
        from_name: str = "IDS SupplyOS",
    ) -> None:
        self.host = host
        self.port = port
        self.username = username
        self._password = password  # Leading underscore: never logged
        self.use_tls = use_tls
        self.from_address = from_address
        self.from_name = from_name

    async def send(
        self,
        to: list[str],
        subject: str,
        html_body: str,
        text_body: str,
        from_address: str | None = None,
        reply_to: str | None = None,
    ) -> None:
        """Send a transactional email via SMTP."""
        try:
            import aiosmtplib  # type: ignore[import-not-found]
            from email.mime.multipart import MIMEMultipart
            from email.mime.text import MIMEText
        except ImportError as exc:
            raise RuntimeError(
                "aiosmtplib is required for SMTP email. "
                "Install it with: pip install aiosmtplib"
            ) from exc

        sender = from_address or f"{self.from_name} <{self.from_address}>"

        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = sender
        msg["To"] = ", ".join(to)
        if reply_to:
            msg["Reply-To"] = reply_to

        msg.attach(MIMEText(text_body, "plain", "utf-8"))
        msg.attach(MIMEText(html_body, "html", "utf-8"))

        smtp_kwargs: dict[str, Any] = {
            "hostname": self.host,
            "port": self.port,
        }
        if self.username:
            smtp_kwargs["username"] = self.username
            smtp_kwargs["password"] = self._password  # not in logs
        if self.use_tls:
            smtp_kwargs["use_tls"] = True

        await aiosmtplib.send(msg, **smtp_kwargs)

        log.info(
            "email_sent",
            to=to,
            subject=subject,
            host=self.host,
            port=self.port,
        )


# ------------------------------------------------------------------ #
# In-memory adapter (tests)
# ------------------------------------------------------------------ #

@dataclass
class SentEmail:
    to: list[str]
    subject: str
    html_body: str
    text_body: str
    from_address: str | None = None
    reply_to: str | None = None


class MemoryEmailAdapter:
    """
    In-memory email adapter for unit and integration tests.
    Captures sent messages without any I/O.
    Thread-safe for pytest-asyncio (same event loop, sequential).
    """

    def __init__(self) -> None:
        self._sent: list[SentEmail] = []

    async def send(
        self,
        to: list[str],
        subject: str,
        html_body: str,
        text_body: str,
        from_address: str | None = None,
        reply_to: str | None = None,
    ) -> None:
        self._sent.append(
            SentEmail(
                to=list(to),
                subject=subject,
                html_body=html_body,
                text_body=text_body,
                from_address=from_address,
                reply_to=reply_to,
            )
        )
        log.debug("memory_email_sent", to=to, subject=subject)

    @property
    def sent(self) -> list[SentEmail]:
        """Return all captured sent emails (read-only copy)."""
        return list(self._sent)

    @property
    def last(self) -> SentEmail | None:
        """Return the most recently sent email, or None."""
        return self._sent[-1] if self._sent else None

    def clear(self) -> None:
        """Reset the captured email log."""
        self._sent.clear()

    def count_to(self, address: str) -> int:
        """Count emails sent to a specific address."""
        return sum(1 for e in self._sent if address in e.to)

    def find_by_subject(self, substring: str) -> list[SentEmail]:
        """Find all emails whose subject contains the given substring."""
        return [e for e in self._sent if substring in e.subject]
