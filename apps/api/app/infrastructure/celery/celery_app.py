"""
Celery application factory for IDS SupplyOS.

Queues:
  default   — General low-priority tasks
  email     — All email notification dispatch
  ai        — AI inference tasks (long-running)
  files     — File processing
  scheduled — Periodic jobs (compliance alerts, expiry checks)

Worker commands (see Makefile):
  make worker  — Starts worker for default + email + ai + files + scheduled
  make beat    — Starts the periodic task scheduler
"""
from __future__ import annotations

from celery import Celery
from celery.schedules import crontab

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "ids_supplyos",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=[
        "app.infrastructure.celery.tasks.email",
        "app.infrastructure.celery.tasks.compliance",
        "app.infrastructure.celery.tasks.quotes",
        "app.infrastructure.celery.tasks.notifications",
        "app.infrastructure.celery.tasks.files",
        "app.infrastructure.celery.tasks.ai",
    ],
)

# ---- Task defaults ----
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Africa/Tunis",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,           # Re-queue if worker dies mid-task
    worker_prefetch_multiplier=1,  # Fair distribution across workers
    worker_max_tasks_per_child=100,  # Prevent memory leaks
    task_routes={
        "app.infrastructure.celery.tasks.email.*": {"queue": "email"},
        "app.infrastructure.celery.tasks.ai.*": {"queue": "ai"},
        "app.infrastructure.celery.tasks.files.*": {"queue": "files"},
        "app.infrastructure.celery.tasks.compliance.*": {"queue": "scheduled"},
        "app.infrastructure.celery.tasks.quotes.*": {"queue": "scheduled"},
    },
    task_default_queue="default",
)

# ---- Scheduled tasks (Celery Beat) ----
celery_app.conf.beat_schedule = {
    # Check compliance document expiry daily at 07:00 Tunisia time
    "check-compliance-expiry-daily": {
        "task": "tasks.notifications.check_compliance_expiry",
        "schedule": crontab(hour=7, minute=0),
    },
    # Check low-stock inventory daily at 07:30 Tunisia time
    "check-low-stock-daily": {
        "task": "tasks.notifications.check_low_stock_alerts",
        "schedule": crontab(hour=7, minute=30),
    },
    # Expire stale quotes daily at 01:00
    "expire-stale-quotes-daily": {
        "task": "app.infrastructure.celery.tasks.quotes.expire_stale",
        "schedule": crontab(hour=1, minute=0),
    },
    # V2: Reorder prediction runs Monday at 06:00
    # "predict-reorders-weekly": {
    #     "task": "app.infrastructure.celery.tasks.ai.predict_reorders",
    #     "schedule": crontab(day_of_week=1, hour=6, minute=0),
    # },
}
