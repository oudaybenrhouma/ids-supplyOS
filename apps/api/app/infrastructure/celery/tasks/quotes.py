"""
Celery tasks — Quotes.
Implements scheduled quote expiry.
"""
from __future__ import annotations

import structlog
from celery import shared_task

log = structlog.get_logger(__name__)


@shared_task(bind=True, max_retries=2, name="tasks.quotes.expire_stale")
def expire_stale(self) -> None:
    """
    Daily job (01:00 Africa/Tunis): expire quotes past their validity period.

    Implementation: Milestone 3 (feat/quote-expiry).

    Logic (to implement):
      1. UPDATE quotes SET status = 'expired'
         WHERE status = 'sent' AND expires_at < now()
      2. For each expired quote:
           a. Log to audit_logs (action = 'quote_expired')
           b. Dispatch email notification to customer and IDS_SALES
    """
    log.info("quote_expiry_check_started")
    # TODO (Milestone 3): implement quote expiry logic
    log.info("quote_expiry_check_completed", quotes_expired=0)
