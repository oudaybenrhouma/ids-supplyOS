"""
Celery tasks — Compliance.
Implements scheduled expiry checks and alert dispatch.
"""
from __future__ import annotations

import structlog
from celery import shared_task

log = structlog.get_logger(__name__)


@shared_task(bind=True, max_retries=2, name="tasks.compliance.check_expiry")
def check_expiry(self) -> None:
    """
    Daily job (07:00 Africa/Tunis): check all compliance documents for
    approaching expiry and send email alerts.

    Implementation: Milestone 4 (feat/compliance-expiry-alerts).

    Logic (to implement):
      1. Query compliance_documents WHERE
           expiry_date - today() <= renewal_reminder_days
           AND status = 'active'
           AND (last_reminder_sent_at IS NULL OR last_reminder_sent_at < now() - '7 days')
      2. For each document:
           a. Dispatch email task to CUSTOMER_HSE users + assigned IDS_SALES
           b. Update last_reminder_sent_at
      3. Mark documents as 'expired' if expiry_date < today()
    """
    log.info("compliance_expiry_check_started")
    # TODO (Milestone 4): implement compliance expiry logic
    log.info("compliance_expiry_check_completed", documents_checked=0, alerts_sent=0)
