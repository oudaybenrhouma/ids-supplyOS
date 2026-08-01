"""
Async SQLAlchemy session factory and FastAPI dependency.

Design decisions:
  - asyncpg driver for full async operation.
  - NullPool in development and test environments to avoid connection
    leaks between tests (each test gets a fresh connection).
  - pool_pre_ping=True prevents stale connection errors after idle periods.
  - expire_on_commit=False avoids lazy-load errors after commits in async.

Usage in FastAPI routers:
    from app.core.dependencies import DbSession
    async def my_endpoint(session: DbSession) -> ...:
        ...

Usage in services (injected via dependency):
    service = MyService(repo=MyRepository(session))
"""
from __future__ import annotations

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool, QueuePool

from app.core.config import get_settings

settings = get_settings()

# ------------------------------------------------------------------ #
# Engine
# ------------------------------------------------------------------ #

def _build_engine(database_url: str | None = None) -> AsyncEngine:
    """
    Build the async SQLAlchemy engine.

    NullPool is used in development and testing to avoid connection leaks.
    QueuePool is used in production for connection reuse.

    Args:
        database_url: Override for the DATABASE_URL setting (used in tests).
    """
    url = database_url or settings.database_url

    # Use NullPool in non-production environments so that pytest and
    # other short-lived processes don't leave open connections.
    use_null_pool = settings.app_env in ("development", "test")

    pool_kwargs: dict = {}
    if use_null_pool:
        pool_kwargs["poolclass"] = NullPool
    else:
        # Production: maintain a small pool with pre-ping
        pool_kwargs["poolclass"] = QueuePool
        pool_kwargs["pool_size"] = 10
        pool_kwargs["max_overflow"] = 20
        pool_kwargs["pool_recycle"] = 3600

    return create_async_engine(
        url,
        echo=settings.is_development and settings.log_level == "DEBUG",
        pool_pre_ping=True,
        **pool_kwargs,
    )


engine = _build_engine()

# ------------------------------------------------------------------ #
# Session factory
# ------------------------------------------------------------------ #

AsyncSessionFactory = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,   # Avoid lazy-load errors in async context
    autocommit=False,
    autoflush=False,
)


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency: yields a database session scoped to the HTTP request.

    Commits on success, rolls back on any unhandled exception.
    This dependency is injected via `app/core/dependencies.py:DbSession`.

    Example:
        from app.core.dependencies import DbSession

        @router.get("/items")
        async def list_items(session: DbSession) -> list[ItemSchema]:
            repo = ItemRepository(session)
            return await repo.list_all()
    """
    async with AsyncSessionFactory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


def create_test_session_factory(database_url: str) -> async_sessionmaker[AsyncSession]:
    """
    Create a separate session factory for integration tests.

    Uses NullPool unconditionally so that each test gets a fresh
    connection and there are no connection pool interactions between tests.

    Args:
        database_url: The test database URL.

    Returns:
        A new async_sessionmaker bound to a dedicated test engine.
    """
    test_engine = create_async_engine(
        database_url,
        echo=False,
        poolclass=NullPool,
    )
    return async_sessionmaker(
        bind=test_engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autocommit=False,
        autoflush=False,
    )
