"""
Shared pytest fixtures for the IDS SupplyOS test suite.

Fixture tiers
─────────────
1. Unit fixtures (no I/O)
   - Settings overrides via os.environ
   - Simple data dicts for CurrentUser, etc.
   - No database, no network

2. HTTP client fixtures (in-process, no real DB)
   - Uses HTTPX AsyncClient against the FastAPI ASGI app
   - DB dependency overridden to raise (unit-level HTTP tests)
   - DB dependency overridden to use a test session (integration tests)

3. Database fixtures (require PostgreSQL)
   - `db_session` — rolled-back transaction per test
   - `api_client_with_db` — HTTP client backed by a real DB session

All unit HTTP tests (test_health.py, etc.) use `api_client` which
does NOT require a running database.
"""
from __future__ import annotations

import os
import uuid
from collections.abc import AsyncGenerator
from typing import Any

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

# ------------------------------------------------------------------ #
# Environment — must be set BEFORE importing app modules that call
# get_settings() at module level.
# ------------------------------------------------------------------ #

os.environ.setdefault("APP_SECRET_KEY", "test-secret-key-32-chars-minimum-x")
os.environ.setdefault(
    "JWT_SECRET_KEY",
    "test-jwt-secret-key-64-chars-minimum-for-tests-padding-padding-xx",
)
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+asyncpg://ids_user:ids_local_dev_password@localhost:5432/ids_supplyos_test",
)

TEST_DB_URL = os.environ["DATABASE_URL"]


# ------------------------------------------------------------------ #
# Unit-level data fixtures (no I/O at all)
# ------------------------------------------------------------------ #

@pytest.fixture
def ids_admin_user_data() -> dict[str, Any]:
    """Minimal payload for an IDS_ADMIN user — used in unit tests."""
    return {
        "user_id": str(uuid.uuid4()),
        "role": "IDS_ADMIN",
        "organization_id": str(uuid.uuid4()),
        "email": "admin@ids.tn",
    }


@pytest.fixture
def customer_buyer_user_data() -> dict[str, Any]:
    """Minimal payload for a CUSTOMER_BUYER — used in unit tests."""
    org_id = str(uuid.uuid4())
    return {
        "user_id": str(uuid.uuid4()),
        "role": "CUSTOMER_BUYER",
        "organization_id": org_id,
        "email": "buyer@demo.tn",
    }


@pytest.fixture
def customer_hse_user_data() -> dict[str, Any]:
    """Minimal payload for a CUSTOMER_HSE — used in unit tests."""
    return {
        "user_id": str(uuid.uuid4()),
        "role": "CUSTOMER_HSE",
        "organization_id": str(uuid.uuid4()),
        "email": "hse@demo.tn",
    }


# ------------------------------------------------------------------ #
# HTTP client — NO real database
# Used for health checks and any endpoint that doesn't hit the DB.
# ------------------------------------------------------------------ #

@pytest_asyncio.fixture
async def api_client() -> AsyncGenerator[AsyncClient, None]:
    """
    HTTPX async client wired directly to the FastAPI ASGI app.

    The database dependency is overridden to raise NotImplementedError
    so that tests are forced to be explicit about DB usage.

    Use this fixture for:
      - Health endpoint tests
      - Error format tests
      - Any endpoint whose handler doesn't call the DB
    """
    from app.core.dependencies import get_db_session
    from app.main import create_app

    async def _no_db():
        raise NotImplementedError(
            "This test client has no DB. "
            "Use `api_client_with_db` for endpoints that require a database session."
        )

    test_app = create_app()
    test_app.dependency_overrides[get_db_session] = _no_db

    async with AsyncClient(
        transport=ASGITransport(app=test_app),  # type: ignore[arg-type]
        base_url="http://testserver",
        headers={"X-Request-ID": "test-request-id-fixture"},
    ) as client:
        yield client


# ------------------------------------------------------------------ #
# Database fixtures (require PostgreSQL)
# ------------------------------------------------------------------ #

@pytest_asyncio.fixture(scope="session")
async def db_engine():
    """
    Session-scoped async engine for integration tests.
    Uses NullPool so each test request gets a fresh connection.
    """
    _engine = create_async_engine(TEST_DB_URL, echo=False, poolclass=NullPool)
    yield _engine
    await _engine.dispose()


@pytest_asyncio.fixture
async def db_session(db_engine) -> AsyncGenerator[AsyncSession, None]:
    """
    Transaction-scoped DB session — rolls back after each test.

    No data is committed to the database; every test starts clean.
    """
    factory = async_sessionmaker(
        bind=db_engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autocommit=False,
        autoflush=False,
    )
    async with factory() as session:
        async with session.begin():
            yield session
            await session.rollback()


@pytest_asyncio.fixture
async def api_client_with_db(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """
    HTTPX client backed by a real (rolled-back) DB session.
    Use this fixture for integration tests that exercise DB-touching endpoints.
    """
    from app.core.dependencies import get_db_session
    from app.main import create_app

    async def _override_db():
        yield db_session

    test_app = create_app()
    test_app.dependency_overrides[get_db_session] = _override_db

    async with AsyncClient(
        transport=ASGITransport(app=test_app),  # type: ignore[arg-type]
        base_url="http://testserver",
        headers={"X-Request-ID": "test-request-id-with-db"},
    ) as client:
        yield client
