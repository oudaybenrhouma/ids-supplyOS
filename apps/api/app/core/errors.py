"""
Unified error types and FastAPI exception handlers.
All errors follow the standard API error envelope.
"""
from __future__ import annotations

import uuid
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel


# ------------------------------------------------------------------ #
# Error envelope schema
# ------------------------------------------------------------------ #

class ErrorDetail(BaseModel):
    code: str
    message: str
    details: dict[str, Any] = {}
    request_id: str = ""


class ErrorResponse(BaseModel):
    error: ErrorDetail


def _error_response(
    code: str,
    message: str,
    status_code: int,
    details: dict[str, Any] | None = None,
    request_id: str | None = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": code,
                "message": message,
                "details": details or {},
                "request_id": request_id or str(uuid.uuid4()),
            }
        },
    )


# ------------------------------------------------------------------ #
# Domain exceptions
# ------------------------------------------------------------------ #

class IDSBaseError(Exception):
    """Base for all IDS SupplyOS domain exceptions."""
    code: str = "INTERNAL_ERROR"
    message: str = "An unexpected error occurred"
    status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR
    details: dict[str, Any] = {}

    def __init__(self, message: str | None = None, details: dict[str, Any] | None = None) -> None:
        self.message = message or self.__class__.message
        self.details = details or {}
        super().__init__(self.message)


class NotFoundError(IDSBaseError):
    code = "NOT_FOUND"
    message = "Resource not found"
    status_code = status.HTTP_404_NOT_FOUND


class AlreadyExistsError(IDSBaseError):
    code = "ALREADY_EXISTS"
    message = "Resource already exists"
    status_code = status.HTTP_409_CONFLICT


class PermissionDeniedError(IDSBaseError):
    code = "PERMISSION_DENIED"
    message = "You do not have permission to perform this action"
    status_code = status.HTTP_403_FORBIDDEN


class AuthenticationError(IDSBaseError):
    code = "AUTHENTICATION_FAILED"
    message = "Authentication failed"
    status_code = status.HTTP_401_UNAUTHORIZED


class ValidationError(IDSBaseError):
    code = "VALIDATION_ERROR"
    message = "Validation failed"
    status_code = 422  # HTTP_422_UNPROCESSABLE_CONTENT


class TenantIsolationError(IDSBaseError):
    """Raised when a tenant isolation rule is violated."""
    code = "TENANT_ISOLATION_VIOLATION"
    message = "Access to this resource is not allowed"
    status_code = status.HTTP_403_FORBIDDEN


class BusinessRuleError(IDSBaseError):
    """Raised when a business rule is violated."""
    code = "BUSINESS_RULE_VIOLATION"
    message = "This action violates a business rule"
    status_code = 422  # HTTP_422_UNPROCESSABLE_CONTENT


class RateLimitError(IDSBaseError):
    code = "RATE_LIMIT_EXCEEDED"
    message = "Too many requests. Please try again later."
    status_code = status.HTTP_429_TOO_MANY_REQUESTS


class StorageError(IDSBaseError):
    code = "STORAGE_ERROR"
    message = "File storage operation failed"
    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR


class AIServiceError(IDSBaseError):
    code = "AI_SERVICE_ERROR"
    message = "AI service is unavailable or returned an error"
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE


class ConflictError(IDSBaseError):
    code = "CONFLICT"
    message = "Resource conflict"
    status_code = status.HTTP_409_CONFLICT


# ------------------------------------------------------------------ #
# FastAPI exception handlers
# ------------------------------------------------------------------ #

def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(IDSBaseError)
    async def ids_error_handler(request: Request, exc: IDSBaseError) -> JSONResponse:
        request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
        return _error_response(
            code=exc.code,
            message=exc.message,
            status_code=exc.status_code,
            details=exc.details,
            request_id=request_id,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
        details = {"errors": exc.errors()}
        return _error_response(
            code="VALIDATION_ERROR",
            message="Request validation failed",
            status_code=422,  # HTTP_422_UNPROCESSABLE_CONTENT
            details=details,
            request_id=request_id,
        )

    @app.exception_handler(Exception)
    async def generic_error_handler(request: Request, exc: Exception) -> JSONResponse:
        import structlog
        log = structlog.get_logger("error_handler")
        request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
        log.error(
            "unhandled_exception",
            exc_type=type(exc).__name__,
            exc_msg=str(exc),
            request_id=request_id,
        )
        return _error_response(
            code="INTERNAL_ERROR",
            message="An internal server error occurred",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            request_id=request_id,
        )
