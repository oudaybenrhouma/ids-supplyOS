"""
Health and readiness endpoints.
Used by Docker, load balancers, and Kubernetes probes.

Routes:
  GET /health          — Root-level liveness (Docker, Nginx)
  GET /ready           — Root-level readiness (Docker healthcheck)
  GET /api/v1/health   — Versioned liveness (API clients)
  GET /api/v1/ready    — Versioned readiness (API clients)

All four endpoints return the same payloads.
The root-level routes are registered directly (no /api/v1 prefix).
The versioned routes are registered via the include_router prefix.
"""
from __future__ import annotations

from datetime import datetime, timezone
from importlib.metadata import version as pkg_version

import structlog
from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import text

from app.core.config import get_settings
from app.infrastructure.database.session import AsyncSessionFactory

log = structlog.get_logger(__name__)
settings = get_settings()

# ------------------------------------------------------------------ #
# Response schemas
# ------------------------------------------------------------------ #

APP_VERSION = "0.1.0"


class HealthStatus(BaseModel):
    """Liveness probe response — always 200 if the process is alive."""

    status: str
    timestamp: str
    version: str = APP_VERSION
    environment: str


class ReadinessStatus(BaseModel):
    """Readiness probe response — 200 if all dependencies are healthy."""

    status: str
    database: str
    timestamp: str
    version: str = APP_VERSION


# ------------------------------------------------------------------ #
# Shared handler functions (called by both root and versioned routes)
# ------------------------------------------------------------------ #

async def _health_response() -> HealthStatus:
    """Build the liveness response. Never raises — even if DB is down."""
    return HealthStatus(
        status="ok",
        timestamp=datetime.now(timezone.utc).isoformat(),
        version=APP_VERSION,
        environment=settings.app_env,
    )


async def _readiness_response() -> ReadinessStatus:
    """
    Build the readiness response. Checks PostgreSQL connectivity.
    Returns HTTP 200 with status='degraded' if the DB is unreachable
    (so liveness and readiness can be distinguished by callers).
    """
    db_status = "unknown"
    try:
        async with AsyncSessionFactory() as session:
            await session.execute(text("SELECT 1"))
        db_status = "ok"
    except Exception as exc:
        log.error("readiness_db_check_failed", error=str(exc))
        db_status = "error"

    overall = "ok" if db_status == "ok" else "degraded"
    return ReadinessStatus(
        status=overall,
        database=db_status,
        timestamp=datetime.now(timezone.utc).isoformat(),
        version=APP_VERSION,
    )


# ------------------------------------------------------------------ #
# Root-level router (no prefix — registered at / directly)
# ------------------------------------------------------------------ #

root_router = APIRouter(tags=["Health"])


@root_router.get(
    "/health",
    response_model=HealthStatus,
    summary="Liveness probe (root)",
    description="Returns 200 immediately if the process is running. Used by Docker and Nginx.",
)
async def root_health() -> HealthStatus:
    return await _health_response()


@root_router.get(
    "/ready",
    response_model=ReadinessStatus,
    summary="Readiness probe (root)",
    description="Returns 200 when DB is reachable. Returns degraded status if DB is down.",
)
async def root_ready() -> ReadinessStatus:
    return await _readiness_response()


# ------------------------------------------------------------------ #
# Versioned router (registered under /api/v1 prefix)
# ------------------------------------------------------------------ #

router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    response_model=HealthStatus,
    summary="Liveness probe (v1)",
    description="Versioned liveness probe. Identical payload to GET /health.",
)
async def v1_health() -> HealthStatus:
    return await _health_response()


@router.get(
    "/ready",
    response_model=ReadinessStatus,
    summary="Readiness probe (v1)",
    description="Versioned readiness probe. Checks DB connectivity.",
)
async def v1_ready() -> ReadinessStatus:
    return await _readiness_response()
