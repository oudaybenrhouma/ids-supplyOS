"""
IDS SupplyOS — FastAPI application factory.

Architecture:
  - `create_app()` builds and configures the FastAPI instance.
  - All middleware is registered here in dependency order.
  - Routers are imported inside `create_app()` to avoid circular imports.
  - No business logic lives in this module.

Usage:
  uvicorn app.main:app --reload           # development
  uvicorn app.main:app --workers 4        # production
"""
from __future__ import annotations

import uuid
from contextlib import asynccontextmanager
from typing import AsyncGenerator

import structlog
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from app.core.config import get_settings
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging

# Configure structured logging before anything else so that all
# subsequent imports and module-level code use the correct config.
configure_logging()

log = structlog.get_logger(__name__)
settings = get_settings()


# ------------------------------------------------------------------ #
# Lifespan context manager
# ------------------------------------------------------------------ #

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Startup and shutdown lifecycle hook.
    Database connection pool is managed by SQLAlchemy engine lifecycle.
    Heavy initialisation (AI model warm-up, cache pre-fill) goes here in V2.
    """
    log.info(
        "startup",
        app="IDS SupplyOS API",
        version="0.1.0",
        env=settings.app_env,
        ai_enabled=settings.feature_ai_enabled,
        managed_inventory=settings.feature_managed_inventory,
    )
    yield
    log.info("shutdown", app="IDS SupplyOS API")


# ------------------------------------------------------------------ #
# Application factory
# ------------------------------------------------------------------ #

def create_app() -> FastAPI:
    """
    Build and configure the FastAPI application.

    Called once at module level (`app = create_app()`).
    In tests, import `create_app` and call it with overridden settings.
    """
    app = FastAPI(
        title="IDS SupplyOS API",
        description=(
            "Enterprise B2B industrial procurement and operations platform for IDS Tunisia. "
            "Provides RFQ, quoting, order management, compliance documents, and CRM. "
            "All endpoints require authentication unless noted. "
            "Internal cost and margin data is never returned to customer-role callers."
        ),
        version="0.1.0",
        openapi_url="/api/v1/openapi.json",
        docs_url="/api/v1/docs",
        redoc_url="/api/v1/redoc",
        lifespan=lifespan,
        # Deterministic operation IDs for OpenAPI client generation.
        # Pattern: {first_tag}-{function_name}
        generate_unique_id_function=lambda route: (
            f"{route.tags[0].lower().replace(' ', '-') if route.tags else 'api'}"
            f"-{route.name}"
        ),
    )

    # ---------------------------------------------------------------- #
    # Middleware — order matters: outermost = first to run on request,
    #              last to run on response.
    # ---------------------------------------------------------------- #

    # Rate limiting strategy (see docs/SECURITY.md §8.2):
    #   Production: Nginx enforces rate limits before requests reach the API
    #     - POST /api/v1/auth/login  → 10 req/min per IP (nginx.prod.conf)
    #     - POST /api/v1/auth/refresh → 20 req/min per IP
    #     - /api/v1/ai/*             → 20 req/min per user
    #     - /api/v1/files/upload     → 10 uploads per 5 min per user
    #     - All other /api/          → 300 req/min per user
    #   V2 addition: in-process rate limiting via slowapi + Redis for
    #   environments where Nginx is not the entry point (e.g. direct
    #   container-to-container calls in test environments).
    #   The middleware position is reserved here — adding slowapi will not
    #   require a structural change to this file.

    # CORS — must be before any auth middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID"],
    )

    # GZip — compress responses larger than 1 KB
    app.add_middleware(GZipMiddleware, minimum_size=1000)

    # Request ID — must be the innermost middleware so that request_id
    # is available to all exception handlers via request.state.request_id
    @app.middleware("http")
    async def request_id_middleware(request: Request, call_next):
        """
        Inject a unique request_id into every request.

        Priority:
          1. Use the X-Request-ID header if the client provided one.
          2. Otherwise generate a fresh UUID v4.

        The request_id is:
          - Stored on request.state.request_id
          - Bound to structlog context vars (available in all log entries)
          - Returned as the X-Request-ID response header
          - Included in all error envelopes
        """
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = request_id

        # Reset any context vars from previous requests in the same coroutine
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(request_id=request_id)

        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response

    # ---------------------------------------------------------------- #
    # Exception handlers
    # ---------------------------------------------------------------- #

    register_exception_handlers(app)

    # ---------------------------------------------------------------- #
    # Routers
    # Imported here to avoid circular imports at module level.
    # ---------------------------------------------------------------- #

    from app.interfaces.routers.health import root_router, router as health_router
    from app.interfaces.routers.auth import router as auth_router
    from app.interfaces.routers.organizations import router as org_router
    from app.interfaces.routers.users import router as user_router
    from app.interfaces.routers.crm import router as crm_router
    from app.interfaces.routers.catalogue import router as catalogue_router
    from app.interfaces.routers.documents import router as documents_router
    from app.interfaces.routers.rfq import router as rfq_router
    from app.interfaces.routers.quote import router as quote_router
    from app.interfaces.routers.order import router as order_router
    from app.interfaces.routers.compliance import router as compliance_router
    from app.interfaces.routers.inventory import router as inventory_router
    from app.interfaces.routers.notifications import router as notifications_router
    from app.interfaces.routers.dashboard import router as dashboard_router

    # Root-level health endpoints (/health, /ready) — no version prefix
    app.include_router(root_router)

    # Versioned API routes under /api/v1
    app.include_router(health_router, prefix="/api/v1")
    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(org_router, prefix="/api/v1")
    app.include_router(user_router, prefix="/api/v1")
    app.include_router(crm_router, prefix="/api/v1")
    app.include_router(catalogue_router, prefix="/api/v1")
    app.include_router(documents_router, prefix="/api/v1")
    app.include_router(rfq_router, prefix="/api/v1")
    app.include_router(quote_router, prefix="/api/v1")
    app.include_router(order_router, prefix="/api/v1")
    app.include_router(compliance_router, prefix="/api/v1")
    app.include_router(inventory_router, prefix="/api/v1")
    app.include_router(notifications_router, prefix="/api/v1")
    app.include_router(dashboard_router, prefix="/api/v1")

    # ---------------------------------------------------------------- #
    # Future routers — uncomment as each module is implemented:
    # ---------------------------------------------------------------- #
    # from app.interfaces.routers.catalogue import router as catalogue_router
    # from app.interfaces.routers.rfqs import router as rfq_router
    # from app.interfaces.routers.quotes import router as quote_router
    # from app.interfaces.routers.orders import router as order_router
    # from app.interfaces.routers.compliance import router as compliance_router
    # from app.interfaces.routers.notifications import router as notification_router
    # from app.interfaces.routers.dashboard import router as dashboard_router
    # from app.interfaces.routers.audit import router as audit_router

    registered_routes = []
    for route in app.routes:
        if hasattr(route, "methods") and hasattr(route, "path"):
            for method in getattr(route, "methods", []):
                registered_routes.append(f"{method} {route.path}")

    log.info(
        "routers_registered",
        router_count=len(app.routes),
        registered=registered_routes,
    )
    return app


# Module-level app instance — used by uvicorn directly.
app = create_app()
