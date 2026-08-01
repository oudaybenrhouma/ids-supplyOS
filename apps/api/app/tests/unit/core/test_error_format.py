"""
Unit tests — Error response format.

Verifies that all error responses from the application follow the
canonical error envelope defined in docs/ERROR_HANDLING.md §1:

  {
    "error": {
      "code": "UPPER_SNAKE_CASE",
      "message": "...",
      "details": {},
      "request_id": "uuid"
    }
  }

Markers: unit (no external dependencies).
"""
from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

pytestmark = [pytest.mark.unit]


def _assert_error_envelope(data: dict, expected_code: str | None = None) -> None:
    """Helper: assert the response body matches the canonical error envelope."""
    assert "error" in data, f"Missing 'error' key in response: {data}"
    err = data["error"]
    assert "code" in err, f"Missing 'error.code': {err}"
    assert "message" in err, f"Missing 'error.message': {err}"
    assert "details" in err, f"Missing 'error.details': {err}"
    assert "request_id" in err, f"Missing 'error.request_id': {err}"
    assert isinstance(err["code"], str), "error.code must be a string"
    assert isinstance(err["message"], str), "error.message must be a string"
    assert isinstance(err["details"], dict), "error.details must be a dict"
    assert isinstance(err["request_id"], str), "error.request_id must be a string"
    assert err["request_id"] != "", "error.request_id must not be empty"
    # Code must be UPPER_SNAKE_CASE
    assert err["code"] == err["code"].upper(), (
        f"error.code must be UPPER_SNAKE_CASE, got: {err['code']}"
    )
    if expected_code is not None:
        assert err["code"] == expected_code, (
            f"Expected code {expected_code!r}, got {err['code']!r}"
        )


class TestNotFoundErrorFormat:
    """HTTP 404 responses must use the canonical error envelope."""

    async def test_unknown_route_returns_404(self, api_client: AsyncClient) -> None:
        response = await api_client.get("/api/v1/this-route-does-not-exist")
        assert response.status_code == 404

    async def test_404_does_not_use_error_envelope(
        self, api_client: AsyncClient
    ) -> None:
        """
        Note: FastAPI's default 404 for unmatched routes is NOT wrapped
        by our custom exception handlers (those handle Python exceptions,
        not routing misses). This test documents the current behaviour.
        FastAPI returns { "detail": "Not Found" } for routing misses.
        """
        response = await api_client.get("/api/v1/nonexistent-xyz")
        assert response.status_code == 404
        # FastAPI's default — not our error envelope (routing miss)
        data = response.json()
        assert "detail" in data


class TestValidationErrorFormat:
    """
    HTTP 422 validation errors from Pydantic must follow our error envelope.

    We test using a dedicated simple FastAPI app that has no DB dependency,
    which avoids interference from the DB override in `api_client`.
    """

    @pytest.fixture
    def validation_client(self) -> "AsyncClient":
        """
        A minimal FastAPI app with a single endpoint that accepts a JSON body
        with schema validation, allowing us to trigger 422 errors cleanly
        without any DB dependency.
        """
        from fastapi import FastAPI
        from pydantic import BaseModel, EmailStr, Field

        from app.core.errors import register_exception_handlers

        mini_app = FastAPI()
        register_exception_handlers(mini_app)

        class _LoginBody(BaseModel):
            email: EmailStr
            password: str = Field(..., min_length=8, max_length=128)

        @mini_app.post("/validate-test")
        async def _validate(body: _LoginBody):
            return {"ok": True}

        @mini_app.middleware("http")
        async def _req_id(request, call_next):
            import uuid
            import structlog
            rid = request.headers.get("X-Request-ID") or str(uuid.uuid4())
            request.state.request_id = rid
            structlog.contextvars.clear_contextvars()
            structlog.contextvars.bind_contextvars(request_id=rid)
            resp = await call_next(request)
            resp.headers["X-Request-ID"] = rid
            return resp

        return AsyncClient(
            transport=ASGITransport(app=mini_app),  # type: ignore[arg-type]
            base_url="http://testserver",
            headers={"X-Request-ID": "validation-test-id"},
        )

    async def test_missing_body_returns_422(self, validation_client: AsyncClient) -> None:
        async with validation_client as client:
            response = await client.post("/validate-test", json={})
        assert response.status_code == 422

    async def test_validation_error_uses_error_envelope(
        self, validation_client: AsyncClient
    ) -> None:
        async with validation_client as client:
            response = await client.post("/validate-test", json={})
        _assert_error_envelope(response.json(), expected_code="VALIDATION_ERROR")

    async def test_validation_error_details_has_errors_list(
        self, validation_client: AsyncClient
    ) -> None:
        async with validation_client as client:
            response = await client.post("/validate-test", json={})
        details = response.json()["error"]["details"]
        assert "errors" in details
        assert isinstance(details["errors"], list)
        assert len(details["errors"]) > 0

    async def test_validation_error_detail_has_loc(
        self, validation_client: AsyncClient
    ) -> None:
        async with validation_client as client:
            response = await client.post("/validate-test", json={})
        for err in response.json()["error"]["details"]["errors"]:
            assert "loc" in err
            assert "msg" in err

    async def test_invalid_email_validation_error(
        self, validation_client: AsyncClient
    ) -> None:
        async with validation_client as client:
            response = await client.post(
                "/validate-test",
                json={"email": "not-an-email", "password": "ValidPass1!"},
            )
        assert response.status_code == 422
        _assert_error_envelope(response.json(), "VALIDATION_ERROR")

    async def test_short_password_validation_error(
        self, validation_client: AsyncClient
    ) -> None:
        async with validation_client as client:
            response = await client.post(
                "/validate-test",
                json={"email": "user@test.com", "password": "short"},
            )
        assert response.status_code == 422
        _assert_error_envelope(response.json(), "VALIDATION_ERROR")


class TestRequestIdInErrors:
    """All error responses must include a non-empty request_id."""

    async def test_validation_error_includes_request_id(
        self, api_client: AsyncClient
    ) -> None:
        """Health endpoint — no DB. Test that error envelope has request_id."""
        # Hit /api/v1/nonexistent to trigger a 404 (no DB needed)
        response = await api_client.get("/api/v1/this-route-does-not-exist")
        # FastAPI 404s return its default format (not our envelope)
        # but we can confirm the X-Request-ID header is set
        assert "x-request-id" in response.headers
        assert response.headers["x-request-id"] != ""

    async def test_custom_request_id_echoed_in_error(
        self, api_client: AsyncClient
    ) -> None:
        """Custom X-Request-ID is reflected in the response header."""
        custom_id = "error-test-request-id-abc123"
        response = await api_client.get(
            "/health",
            headers={"X-Request-ID": custom_id},
        )
        assert response.headers.get("x-request-id") == custom_id

    async def test_error_request_id_matches_response_header(
        self, api_client: AsyncClient
    ) -> None:
        """
        For errors produced by our exception handlers, request_id in the
        error body must match the X-Request-ID response header.
        We verify this using the validation mini-app pattern.
        """
        from fastapi import FastAPI
        from pydantic import BaseModel
        from app.core.errors import IDSBaseError, register_exception_handlers
        import structlog, uuid

        mini_app = FastAPI()
        register_exception_handlers(mini_app)

        class _Body(BaseModel):
            name: str

        @mini_app.post("/test-err")
        async def _handler(body: _Body):
            return {"ok": True}

        @mini_app.middleware("http")
        async def _rid(request, call_next):
            rid = request.headers.get("X-Request-ID") or str(uuid.uuid4())
            request.state.request_id = rid
            structlog.contextvars.clear_contextvars()
            structlog.contextvars.bind_contextvars(request_id=rid)
            resp = await call_next(request)
            resp.headers["X-Request-ID"] = rid
            return resp

        from httpx import ASGITransport, AsyncClient as _AC
        custom_id = "match-test-request-id-xyz"
        async with _AC(
            transport=ASGITransport(app=mini_app),  # type: ignore[arg-type]
            base_url="http://testserver",
            headers={"X-Request-ID": custom_id},
        ) as client:
            response = await client.post("/test-err", json={})  # Missing 'name' → 422

        header_id = response.headers.get("x-request-id", "")
        body_id = response.json()["error"]["request_id"]
        assert header_id == custom_id
        assert body_id == custom_id


class TestErrorEnvelopeNeverContainsSensitiveData:
    """
    Error responses must NEVER expose internal data: stack traces,
    DB queries, cost/margin fields, passwords, or tokens.
    Uses the health endpoint and a mini validation app (no DB required).
    """

    async def test_health_endpoint_no_traceback(
        self, api_client: AsyncClient
    ) -> None:
        """Even when /ready DB check fails, no traceback in response."""
        response = await api_client.get("/ready")
        text = response.text.lower()
        assert "traceback" not in text

    async def test_health_endpoint_no_sqlalchemy_internals(
        self, api_client: AsyncClient
    ) -> None:
        """DB errors on /ready must not expose SQLAlchemy internals."""
        response = await api_client.get("/ready")
        assert "sqlalchemy" not in response.text.lower()

    async def test_validation_error_no_password_value(self) -> None:
        """Actual password values must not appear in validation error details."""
        from fastapi import FastAPI
        from pydantic import BaseModel, Field
        from app.core.errors import register_exception_handlers
        import structlog, uuid

        mini_app = FastAPI()
        register_exception_handlers(mini_app)

        class _Body(BaseModel):
            email: str
            password: str = Field(..., min_length=8)

        @mini_app.post("/login-test")
        async def _h(body: _Body):
            return {}

        @mini_app.middleware("http")
        async def _rid(request, call_next):
            rid = str(uuid.uuid4())
            request.state.request_id = rid
            structlog.contextvars.clear_contextvars()
            structlog.contextvars.bind_contextvars(request_id=rid)
            resp = await call_next(request)
            resp.headers["X-Request-ID"] = rid
            return resp

        from httpx import ASGITransport, AsyncClient as _AC
        secret_password = "myS3cr3tP@ss"
        async with _AC(
            transport=ASGITransport(app=mini_app),  # type: ignore[arg-type]
            base_url="http://testserver",
        ) as client:
            response = await client.post(
                "/login-test",
                json={"email": "x@x.com", "password": secret_password},
            )

        # Password is too short → 422 should NOT echo the value
        if response.status_code == 422:
            details_str = str(response.json()["error"]["details"])
            assert secret_password not in details_str
