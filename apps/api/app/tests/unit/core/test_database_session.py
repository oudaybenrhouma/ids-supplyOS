"""
Unit tests — Database session module.

Verifies the session factory configuration and the
create_test_session_factory helper without requiring
a real database connection.

Markers: unit (no external dependencies).
"""
from __future__ import annotations

import pytest
from sqlalchemy.pool import NullPool, QueuePool

pytestmark = [pytest.mark.unit]


class TestEngineConfiguration:
    def test_engine_is_created(self) -> None:
        from app.infrastructure.database.session import engine
        assert engine is not None

    def test_engine_url_matches_settings(self) -> None:
        from app.core.config import get_settings
        from app.infrastructure.database.session import engine
        settings = get_settings()
        engine_url = str(engine.url)
        # Should contain the database name from settings
        assert settings.postgres_db in engine_url or "test" in engine_url

    def test_development_uses_null_pool(self) -> None:
        """
        In development/test mode, the engine must use NullPool to prevent
        connection leaks across tests.
        """
        from app.core.config import get_settings
        from app.infrastructure.database.session import engine
        settings = get_settings()
        if settings.app_env in ("development", "test"):
            assert engine.pool.__class__.__name__ in ("NullPool", "StaticPool")


class TestAsyncSessionFactory:
    def test_session_factory_created(self) -> None:
        from app.infrastructure.database.session import AsyncSessionFactory
        assert AsyncSessionFactory is not None

    def test_session_factory_is_callable(self) -> None:
        from app.infrastructure.database.session import AsyncSessionFactory
        # async_sessionmaker instances are callable
        assert callable(AsyncSessionFactory)


class TestCreateTestSessionFactory:
    def test_returns_session_factory(self) -> None:
        from app.infrastructure.database.session import create_test_session_factory
        factory = create_test_session_factory(
            "postgresql+asyncpg://user:pass@localhost/testdb"
        )
        assert factory is not None
        assert callable(factory)

    def test_test_factory_uses_null_pool(self) -> None:
        """Test session factory must always use NullPool."""
        from app.infrastructure.database.session import create_test_session_factory
        factory = create_test_session_factory(
            "postgresql+asyncpg://user:pass@localhost/testdb"
        )
        # The engine is accessible on the factory
        engine = factory.kw.get("bind") or getattr(factory, "bind", None)
        if engine is not None:
            # NullPool prevents connection reuse across tests
            assert engine.pool.__class__.__name__ in ("NullPool", "StaticPool")


class TestGetDbSessionDependency:
    def test_get_db_session_is_async_generator(self) -> None:
        """get_db_session must be an async generator function for FastAPI Depends."""
        import inspect
        from app.infrastructure.database.session import get_db_session
        assert inspect.isasyncgenfunction(get_db_session)
