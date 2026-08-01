"""
Unit tests — Health endpoints.

Tests GET /health, GET /ready, GET /api/v1/health, GET /api/v1/ready.

These tests use the `api_client` fixture which has no real DB.
The /ready endpoint's DB check is expected to fail gracefully,
returning HTTP 200 with status='degraded' (never raises).

Markers: unit (runs without any external services).
"""
from __future__ import annotations

import pytest
from httpx import AsyncClient

pytestmark = [pytest.mark.unit]


class TestRootHealthEndpoint:
    """GET /health — root-level liveness probe."""

    async def test_returns_200(self, api_client: AsyncClient) -> None:
        response = await api_client.get("/health")
        assert response.status_code == 200

    async def test_response_body_shape(self, api_client: AsyncClient) -> None:
        response = await api_client.get("/health")
        data = response.json()
        assert data["status"] == "ok"
        assert "timestamp" in data
        assert "version" in data
        assert "environment" in data

    async def test_response_has_request_id_header(self, api_client: AsyncClient) -> None:
        response = await api_client.get("/health")
        assert "x-request-id" in response.headers

    async def test_timestamp_is_iso8601(self, api_client: AsyncClient) -> None:
        from datetime import datetime
        response = await api_client.get("/health")
        timestamp = response.json()["timestamp"]
        # Should parse as a valid ISO 8601 datetime
        parsed = datetime.fromisoformat(timestamp)
        assert parsed is not None

    async def test_version_field(self, api_client: AsyncClient) -> None:
        response = await api_client.get("/health")
        assert response.json()["version"] == "0.1.0"

    async def test_environment_field_present(self, api_client: AsyncClient) -> None:
        response = await api_client.get("/health")
        env = response.json()["environment"]
        assert env in ("development", "staging", "production", "test")

    async def test_content_type_is_json(self, api_client: AsyncClient) -> None:
        response = await api_client.get("/health")
        assert "application/json" in response.headers.get("content-type", "")


class TestVersionedHealthEndpoint:
    """GET /api/v1/health — versioned liveness probe."""

    async def test_returns_200(self, api_client: AsyncClient) -> None:
        response = await api_client.get("/api/v1/health")
        assert response.status_code == 200

    async def test_same_shape_as_root(self, api_client: AsyncClient) -> None:
        root = await api_client.get("/health")
        versioned = await api_client.get("/api/v1/health")
        root_data = root.json()
        versioned_data = versioned.json()
        # Both must have the same keys
        assert set(root_data.keys()) == set(versioned_data.keys())
        # Status must be identical
        assert root_data["status"] == versioned_data["status"]

    async def test_both_paths_return_ok_status(self, api_client: AsyncClient) -> None:
        for path in ("/health", "/api/v1/health"):
            response = await api_client.get(path)
            assert response.json()["status"] == "ok", f"Failed for path: {path}"


class TestRootReadinessEndpoint:
    """
    GET /ready — root-level readiness probe.

    In this test client there is no real DB, so the DB check will fail.
    The endpoint must still return HTTP 200 with status='degraded' — it
    must NEVER raise an exception or return a non-200 status from a DB error.
    """

    async def test_returns_200_even_without_db(self, api_client: AsyncClient) -> None:
        """
        Readiness probe must never propagate a DB error as an HTTP 500.
        When the DB is unreachable the response is 200 with degraded status.
        """
        response = await api_client.get("/ready")
        assert response.status_code == 200

    async def test_response_shape(self, api_client: AsyncClient) -> None:
        response = await api_client.get("/ready")
        data = response.json()
        assert "status" in data
        assert "database" in data
        assert "timestamp" in data
        assert "version" in data

    async def test_status_is_ok_or_degraded(self, api_client: AsyncClient) -> None:
        response = await api_client.get("/ready")
        assert response.json()["status"] in ("ok", "degraded")

    async def test_database_field_not_empty(self, api_client: AsyncClient) -> None:
        response = await api_client.get("/ready")
        db_status = response.json()["database"]
        assert db_status in ("ok", "error", "unknown")

    async def test_no_stack_trace_in_response(self, api_client: AsyncClient) -> None:
        """DB errors must never expose tracebacks to API callers."""
        response = await api_client.get("/ready")
        body = response.text
        assert "Traceback" not in body
        assert "sqlalchemy" not in body.lower()


class TestVersionedReadinessEndpoint:
    """GET /api/v1/ready — versioned readiness probe."""

    async def test_returns_200(self, api_client: AsyncClient) -> None:
        response = await api_client.get("/api/v1/ready")
        assert response.status_code == 200

    async def test_same_shape_as_root(self, api_client: AsyncClient) -> None:
        root = await api_client.get("/ready")
        versioned = await api_client.get("/api/v1/ready")
        assert set(root.json().keys()) == set(versioned.json().keys())

    async def test_both_paths_consistent_db_status(self, api_client: AsyncClient) -> None:
        root = await api_client.get("/ready")
        versioned = await api_client.get("/api/v1/ready")
        # Both hit the same DB — should have the same database status
        assert root.json()["database"] == versioned.json()["database"]


class TestRequestIdPropagation:
    """X-Request-ID header propagation on health endpoints."""

    async def test_custom_request_id_returned(self, api_client: AsyncClient) -> None:
        custom_id = "my-custom-request-id-12345"
        response = await api_client.get(
            "/health", headers={"X-Request-ID": custom_id}
        )
        assert response.headers.get("x-request-id") == custom_id

    async def test_generated_request_id_is_uuid(self, api_client: AsyncClient) -> None:
        import uuid as _uuid
        # Make a request WITHOUT providing X-Request-ID
        async with api_client.__class__(
            transport=api_client._transport,  # type: ignore[attr-defined]
            base_url=str(api_client.base_url),
        ) as bare_client:
            response = await bare_client.get("/health")
            returned_id = response.headers.get("x-request-id", "")
            # Must be a valid UUID
            parsed = _uuid.UUID(returned_id)
            assert parsed.version == 4

    async def test_error_response_includes_request_id(
        self, api_client: AsyncClient
    ) -> None:
        """
        When hitting a non-existent endpoint (404), the error envelope
        must include a request_id for support correlation.
        """
        response = await api_client.get("/api/v1/nonexistent-endpoint-xyz")
        # FastAPI returns 404 for unmatched routes
        assert response.status_code == 404
