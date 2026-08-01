"""
Unit tests — Structured logging configuration.

Verifies that the logging setup correctly:
  - Redacts sensitive fields before emission
  - Does not crash on configure_logging()
  - Provides get_logger() correctly

Markers: unit (no external dependencies).
"""
from __future__ import annotations

import pytest

pytestmark = [pytest.mark.unit]


class TestSensitiveFieldRedaction:
    """The _drop_sensitive_fields processor must strip confidential data."""

    def _redact(self, event_dict: dict) -> dict:
        """Run the sensitive-field processor on a dict and return the result."""
        from app.core.logging import _drop_sensitive_fields
        return _drop_sensitive_fields(None, "info", event_dict)  # type: ignore[arg-type]

    def test_password_is_redacted(self) -> None:
        result = self._redact({"event": "test", "password": "super_secret"})
        assert result["password"] == "***REDACTED***"

    def test_hashed_password_is_redacted(self) -> None:
        result = self._redact({"event": "test", "hashed_password": "$2b$12$..."})
        assert result["hashed_password"] == "***REDACTED***"

    def test_token_is_redacted(self) -> None:
        result = self._redact({"event": "test", "token": "eyJhbGciOi..."})
        assert result["token"] == "***REDACTED***"

    def test_access_token_is_redacted(self) -> None:
        result = self._redact({"event": "test", "access_token": "eyJ..."})
        assert result["access_token"] == "***REDACTED***"

    def test_refresh_token_is_redacted(self) -> None:
        result = self._redact({"event": "test", "refresh_token": "eyJ..."})
        assert result["refresh_token"] == "***REDACTED***"

    def test_cost_is_redacted(self) -> None:
        result = self._redact({"event": "test", "cost": 42.5})
        assert result["cost"] == "***REDACTED***"

    def test_cost_price_is_redacted(self) -> None:
        result = self._redact({"event": "test", "cost_price": 99.99})
        assert result["cost_price"] == "***REDACTED***"

    def test_margin_is_redacted(self) -> None:
        result = self._redact({"event": "test", "margin": 0.35})
        assert result["margin"] == "***REDACTED***"

    def test_api_key_is_redacted(self) -> None:
        result = self._redact({"event": "test", "api_key": "sk-1234..."})
        assert result["api_key"] == "***REDACTED***"

    def test_credit_card_is_redacted(self) -> None:
        result = self._redact({"event": "test", "credit_card": "4111111111111111"})
        assert result["credit_card"] == "***REDACTED***"

    def test_non_sensitive_fields_are_preserved(self) -> None:
        result = self._redact({
            "event": "quote_created",
            "quote_id": "abc-123",
            "user_id": "user-456",
            "organization_id": "org-789",
        })
        assert result["event"] == "quote_created"
        assert result["quote_id"] == "abc-123"
        assert result["user_id"] == "user-456"

    def test_multiple_sensitive_fields_all_redacted(self) -> None:
        result = self._redact({
            "event": "test",
            "password": "secret",
            "token": "tok",
            "cost": 100,
            "quote_id": "q1",
        })
        assert result["password"] == "***REDACTED***"
        assert result["token"] == "***REDACTED***"
        assert result["cost"] == "***REDACTED***"
        assert result["quote_id"] == "q1"

    def test_event_field_is_never_redacted(self) -> None:
        """The 'event' key is structlog's main message — must not be stripped."""
        result = self._redact({"event": "login_failed"})
        assert result["event"] == "login_failed"

    def test_case_insensitive_key_matching(self) -> None:
        """Sensitive field matching is case-insensitive."""
        result = self._redact({"PASSWORD": "secret", "Cost": 99.0})
        assert result["PASSWORD"] == "***REDACTED***"
        assert result["Cost"] == "***REDACTED***"


class TestConfigureLogging:
    def test_configure_logging_does_not_raise(self) -> None:
        """configure_logging() must run without raising any exception."""
        from app.core.logging import configure_logging
        configure_logging()  # Should not raise

    def test_get_logger_returns_structlog_logger(self) -> None:
        """
        get_logger() returns a structlog lazy proxy that wraps a BoundLogger.
        Before configure_logging() is called, the proxy type is BoundLoggerLazyProxy.
        After configure_logging(), it resolves to BoundLogger. Either is acceptable
        as both expose the same logging interface (info, warning, error, etc.).
        """
        import structlog
        from app.core.logging import configure_logging, get_logger
        configure_logging()
        logger = get_logger("test.module")
        # The logger must expose standard log methods
        assert hasattr(logger, "info")
        assert hasattr(logger, "warning")
        assert hasattr(logger, "error")
        assert hasattr(logger, "debug")
        # It is either a BoundLogger or its lazy proxy wrapper.
        # The proxy class name may vary across structlog versions.
        logger_type_name = type(logger).__name__
        assert "BoundLogger" in logger_type_name or "LazyProxy" in logger_type_name, (
            f"Expected a structlog logger, got: {logger_type_name}"
        )

    def test_configure_logging_is_idempotent(self) -> None:
        """Calling configure_logging() multiple times must be safe."""
        from app.core.logging import configure_logging
        configure_logging()
        configure_logging()  # Second call must not raise
