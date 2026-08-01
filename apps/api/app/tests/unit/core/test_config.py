"""
Unit tests — Settings / configuration.

Verifies that the Settings class correctly reads, validates, and exposes
environment variables. All tests manipulate a fresh Settings instance
(not the cached singleton) to avoid test ordering issues.

Markers: unit (no external dependencies).
"""
from __future__ import annotations

import os

import pytest

pytestmark = [pytest.mark.unit]


def _make_settings(**overrides) -> "Settings":
    """Build a Settings instance with test defaults and optional overrides."""
    from app.core.config import Settings

    base = {
        "APP_SECRET_KEY": "test-secret-key-32-chars-minimum-x",
        "JWT_SECRET_KEY": "test-jwt-secret-key-64-chars-for-tests-padding-padding-xx",
        "DATABASE_URL": "postgresql+asyncpg://user:pass@localhost/db",
    }
    base.update(overrides)

    # Temporarily set env vars so Settings can read them
    old_vals = {}
    for k, v in base.items():
        old_vals[k] = os.environ.get(k)
        os.environ[k] = str(v)

    try:
        return Settings()  # type: ignore[call-arg]
    finally:
        for k, old in old_vals.items():
            if old is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = old


class TestSettingsDefaults:
    def test_default_app_env_is_development(self) -> None:
        s = _make_settings()
        assert s.app_env == "development"

    def test_default_log_level_is_info(self) -> None:
        s = _make_settings()
        assert s.log_level == "INFO"

    def test_default_log_format_is_json(self) -> None:
        s = _make_settings()
        assert s.log_format == "json"

    def test_default_cookie_secure_is_false(self) -> None:
        s = _make_settings()
        assert s.cookie_secure is False

    def test_default_port_is_8000(self) -> None:
        s = _make_settings()
        assert s.app_port == 8000

    def test_default_jwt_algorithm(self) -> None:
        s = _make_settings()
        assert s.jwt_algorithm == "HS256"

    def test_default_access_token_expire(self) -> None:
        s = _make_settings()
        assert s.access_token_expire_minutes == 30

    def test_default_refresh_token_expire(self) -> None:
        s = _make_settings()
        assert s.refresh_token_expire_days == 7

    def test_default_feature_flags(self) -> None:
        s = _make_settings()
        assert s.feature_ai_enabled is True
        assert s.feature_managed_inventory is False
        assert s.feature_supplier_portal is False
        assert s.feature_marketplace is False


class TestDerivedProperties:
    def test_is_development_true_in_dev(self) -> None:
        s = _make_settings(APP_ENV="development")
        assert s.is_development is True
        assert s.is_production is False

    def test_is_production_true_in_prod(self) -> None:
        # Production validation requires cookie_secure=true
        s = _make_settings(
            APP_ENV="production",
            COOKIE_SECURE="true",
        )
        assert s.is_production is True
        assert s.is_development is False


class TestAllowedOriginsParser:
    def test_string_origins_parsed_as_list(self) -> None:
        """
        Comma-separated ALLOWED_ORIGINS string is parsed by the field_validator
        into a Python list. pydantic-settings v2 tries JSON first for list fields,
        but our field_validator handles the comma-separated fallback correctly.
        """
        # Use the field_validator directly since pydantic-settings JSON-parses
        # env vars for list fields, and commas-separated is handled by our validator
        from app.core.config import Settings
        validator = Settings.parse_origins
        result = validator("http://localhost:3000,https://supplyos.ids.tn")
        assert isinstance(result, list)
        assert "http://localhost:3000" in result
        assert "https://supplyos.ids.tn" in result

    def test_single_origin_is_list(self) -> None:
        from app.core.config import Settings
        validator = Settings.parse_origins
        result = validator("http://localhost:3000")
        assert isinstance(result, list)
        assert len(result) == 1

    def test_whitespace_stripped_from_origins(self) -> None:
        from app.core.config import Settings
        validator = Settings.parse_origins
        result = validator("  http://localhost:3000 ,  https://example.com  ")
        assert "http://localhost:3000" in result
        assert "https://example.com" in result

    def test_list_input_is_passed_through(self) -> None:
        from app.core.config import Settings
        validator = Settings.parse_origins
        # When pydantic passes a pre-parsed list, the validator returns it as-is
        result = validator(["http://localhost:3000", "https://example.com"])
        assert isinstance(result, list)
        assert "http://localhost:3000" in result


class TestProductionValidation:
    def test_production_requires_cookie_secure(self) -> None:
        """Production mode with cookie_secure=False must raise a ValueError."""
        from pydantic import ValidationError
        with pytest.raises((ValidationError, ValueError)):
            _make_settings(APP_ENV="production", COOKIE_SECURE="false")

    def test_production_allows_valid_config(self) -> None:
        """Valid production config must not raise."""
        s = _make_settings(
            APP_ENV="production",
            COOKIE_SECURE="true",
        )
        assert s.is_production is True
        assert s.cookie_secure is True


class TestGetSettingsSingleton:
    def test_get_settings_returns_same_instance(self) -> None:
        """get_settings() must return the same cached instance each call."""
        from app.core.config import get_settings
        s1 = get_settings()
        s2 = get_settings()
        assert s1 is s2
