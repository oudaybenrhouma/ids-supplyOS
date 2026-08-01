"""
Celery tasks — Files.
Implemented incrementally alongside each feature milestone.
All tasks must be idempotent and safe to retry.
"""
from __future__ import annotations

import structlog
from celery import shared_task

log = structlog.get_logger(__name__)


# Tasks will be registered here as each module is implemented.
# Example pattern:
#
# @shared_task(bind=True, max_retries=3, name="tasks.files.example")
# def example_task(self, entity_id: str, request_id: str | None = None) -> None:
#     with structlog.contextvars.bound_contextvars(
#         request_id=request_id,
#         task_name="tasks.files.example",
#         entity_id=entity_id,
#     ):
#         try:
#             log.info("task_started")
#             # ... task logic
#             log.info("task_completed")
#         except Exception as exc:
#             log.error("task_failed", error=str(exc))
#             raise self.retry(exc=exc, countdown=60 * (2 ** self.request.retries))
