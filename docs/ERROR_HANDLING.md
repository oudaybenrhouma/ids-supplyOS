# IDS SupplyOS — Error Handling Standards

> **Version:** 1.0
> **Status:** Authoritative — all API and frontend error handling must follow this document
> **Created:** 2026-07-28
> **Last Updated:** 2026-07-28

---

## Table of Contents

1. [Standard API Error Format](#1-standard-api-error-format)
2. [Error Code Naming Conventions](#2-error-code-naming-conventions)
3. [HTTP Status Code Conventions](#3-http-status-code-conventions)
4. [Validation Error Format](#4-validation-error-format)
5. [Domain Exception Hierarchy](#5-domain-exception-hierarchy)
6. [Domain Error to HTTP Mapping](#6-domain-error-to-http-mapping)
7. [Frontend Error Display Rules](#7-frontend-error-display-rules)
8. [Error Logging Rules](#8-error-logging-rules)
9. [Error Recovery Patterns](#9-error-recovery-patterns)

---

## 1. Standard API Error Format

Every error response — regardless of status code, layer, or cause — follows this exact JSON envelope:

```json
{
  "error": {
    "code": "BUSINESS_RULE_VIOLATION",
    "message": "Ce devis ne peut pas être accepté car il a expiré le 28/07/2026.",
    "details": {
      "quote_id": "550e8400-e29b-41d4-a716-446655440000",
      "expired_at": "2026-07-28T00:00:00Z",
      "current_status": "expired"
    },
    "request_id": "6ba7b810-9dad-11d1-80b4-00c04fd430c8"
  }
}
```

### Field Definitions

| Field | Type | Required | Description |
|---|---|---|---|
| `error.code` | `string` | Yes | `UPPER_SNAKE_CASE` machine-readable code |
| `error.message` | `string` | Yes | Human-readable message **in French** (primary language) |
| `error.details` | `object` | No | Structured debugging context — **never contains sensitive data** |
| `error.request_id` | `string` (UUID) | Yes | From `X-Request-ID` header — for log correlation |

### What Details May NOT Contain

- Passwords, tokens, hashed values
- `cost_price`, `gross_margin`, `unit_cost`, `line_margin`
- Internal supplier names or pricing
- Stack traces in production (only in development/staging)
- Other users' data
- Full database error messages

### Consistency Guarantee

This envelope is returned by:
- Domain exception handlers (`IDSBaseError` subclasses)
- Pydantic `RequestValidationError` handler
- Generic unhandled exception handler
- HTTP 404/405 (registered in FastAPI)

There is **no endpoint that returns a plain string error** or a different error shape.

---

## 2. Error Code Naming Conventions

### Format

```
UPPER_SNAKE_CASE — all caps, words separated by underscores
```

### Naming Rules

1. **Use a noun or noun phrase** describing what went wrong, not what the user should do
2. **Be specific** — `QUOTE_ALREADY_ACCEPTED` is better than `INVALID_STATE`
3. **Domain errors are prefixed** with the domain when disambiguation is needed
4. **Do not use HTTP status codes** as error codes — `ERROR_404` is meaningless

### Standard Error Codes (Complete List)

#### Authentication & Authorization

| Code | HTTP | Meaning |
|---|---|---|
| `AUTHENTICATION_FAILED` | 401 | Invalid credentials, expired token, missing token |
| `CSRF_TOKEN_MISMATCH` | 401 | CSRF header does not match cookie |
| `PERMISSION_DENIED` | 403 | Role lacks the required permission for this action |
| `TENANT_ISOLATION_VIOLATION` | 403 | Attempting to access another organization's data |

#### Resource Errors

| Code | HTTP | Meaning |
|---|---|---|
| `NOT_FOUND` | 404 | Resource does not exist, or is hidden by tenant scope |
| `ALREADY_EXISTS` | 409 | Unique constraint violated (email, SKU, reference number) |
| `CONFLICT` | 409 | General resource conflict |
| `IDEMPOTENCY_KEY_CONFLICT` | 409 | Idempotency key reused with different request body |

#### Lifecycle / Business Rules

| Code | HTTP | Meaning |
|---|---|---|
| `BUSINESS_RULE_VIOLATION` | 422 | Domain business rule prevented the action |
| `INVALID_STATUS_TRANSITION` | 422 | Attempted status change not allowed in current state |
| `QUOTE_EXPIRED` | 422 | Quote cannot be accepted because it has expired |
| `QUOTE_NOT_APPROVED` | 422 | Quote cannot be sent without prior manager approval |
| `RFQ_ALREADY_SUBMITTED` | 422 | RFQ cannot be edited after submission |

#### Validation

| Code | HTTP | Meaning |
|---|---|---|
| `VALIDATION_ERROR` | 422 | Request body or query parameter failed validation |
| `FILE_TYPE_NOT_ALLOWED` | 422 | Uploaded file MIME type is not permitted |
| `FILE_TOO_LARGE` | 422 | Uploaded file exceeds the maximum allowed size |
| `INVALID_PASSWORD` | 422 | Password does not meet strength requirements |

#### Rate Limiting

| Code | HTTP | Meaning |
|---|---|---|
| `RATE_LIMIT_EXCEEDED` | 429 | Too many requests from this IP or user |

#### External Services

| Code | HTTP | Meaning |
|---|---|---|
| `STORAGE_ERROR` | 500 | File storage operation failed (MinIO/S3 error) |
| `EMAIL_DELIVERY_FAILED` | 500 | Email could not be queued (Celery/SMTP error) |
| `AI_SERVICE_UNAVAILABLE` | 503 | AI provider is offline or `FEATURE_AI_ENABLED=false` |
| `ERP_SYNC_FAILED` | 502 | ERP integration error (V2) |

#### System

| Code | HTTP | Meaning |
|---|---|---|
| `INTERNAL_ERROR` | 500 | Unhandled server exception |

### Adding New Error Codes

When adding a new domain exception:
1. Choose a code from the above list if one fits
2. If no code fits, propose a new `UPPER_SNAKE_CASE` code in a PR
3. Add it to `app/core/errors.py` as a subclass of `IDSBaseError`
4. Add it to this document
5. The code must appear in the `docs/API.md` error tables for every endpoint that can raise it

---

## 3. HTTP Status Code Conventions

### Usage Map

| HTTP Status | Code | When to Use |
|---|---|---|
| `200 OK` | — | Successful read, successful action with response body |
| `201 Created` | — | Resource successfully created |
| `202 Accepted` | — | Request accepted for async processing (file import, AI job) |
| `204 No Content` | — | Successful action with no response body (logout, deactivate, read-all) |
| `400 Bad Request` | — | Not used — use `422` for validation errors |
| `401 Unauthorized` | `AUTHENTICATION_FAILED` | Missing or invalid authentication |
| `403 Forbidden` | `PERMISSION_DENIED`, `TENANT_ISOLATION_VIOLATION` | Authenticated but not permitted |
| `404 Not Found` | `NOT_FOUND` | Resource doesn't exist or tenant-scoped away |
| `405 Method Not Allowed` | — | FastAPI auto-generated |
| `409 Conflict` | `ALREADY_EXISTS`, `CONFLICT`, `IDEMPOTENCY_KEY_CONFLICT` | State or uniqueness conflict |
| `422 Unprocessable Content` | `VALIDATION_ERROR`, `BUSINESS_RULE_VIOLATION` | Validation or business rule failure |
| `429 Too Many Requests` | `RATE_LIMIT_EXCEEDED` | Rate limit hit |
| `500 Internal Server Error` | `INTERNAL_ERROR`, `STORAGE_ERROR` | Server-side failure |
| `502 Bad Gateway` | `ERP_SYNC_FAILED` | Upstream integration failure |
| `503 Service Unavailable` | `AI_SERVICE_UNAVAILABLE` | External service down or disabled |

### Why No 400?

FastAPI's `RequestValidationError` (Pydantic model validation failure) returns `422` — we follow that convention. `400` is reserved for cases where the request is structurally malformed (e.g. invalid JSON body) which FastAPI also surfaces as `422`. Using `422` consistently simplifies frontend error handling.

---

## 4. Validation Error Format

Pydantic validation failures (missing fields, wrong types, constraint violations) produce:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "La validation de la requête a échoué.",
    "details": {
      "errors": [
        {
          "loc": ["body", "items", 0, "quantity"],
          "msg": "Input should be greater than 0",
          "type": "greater_than",
          "input": -5,
          "ctx": { "gt": 0 }
        },
        {
          "loc": ["body", "email"],
          "msg": "value is not a valid email address",
          "type": "value_error",
          "input": "not-an-email"
        }
      ]
    },
    "request_id": "uuid"
  }
}
```

### Location Path (`loc`)

The `loc` array gives the path to the failing field:
- `["body", "email"]` — top-level body field
- `["body", "items", 2, "quantity"]` — nested: `body.items[2].quantity`
- `["query", "page_size"]` — query parameter
- `["path", "id"]` — path parameter

### Frontend Usage

The frontend Zod validation schema should produce the same field path structure for consistent inline error display. Both backend and frontend validation schemas must agree on field names.

---

## 5. Domain Exception Hierarchy

All domain exceptions inherit from `IDSBaseError`. This allows a single FastAPI exception handler to catch and format them all:

```
IDSBaseError
├── AuthenticationError         (401)  — Invalid credentials, expired token
├── PermissionDeniedError       (403)  — Role lacks permission
├── TenantIsolationError        (403)  — Cross-tenant access
├── NotFoundError               (404)  — Resource not found
├── AlreadyExistsError          (409)  — Duplicate unique field
├── ConflictError               (409)  — General conflict (status, idempotency)
├── ValidationError             (422)  — Domain validation (not Pydantic)
├── BusinessRuleError           (422)  — Domain business rule violated
├── RateLimitError              (429)  — Rate limit exceeded
├── StorageError                (500)  — Object storage failure
├── AIServiceError              (503)  — AI provider unavailable
└── (future) ERPIntegrationError (502) — ERP sync failure
```

### Exception Usage by Layer

| Layer | May Raise | Must Not Raise |
|---|---|---|
| `domain/` | `BusinessRuleError`, `ValidationError` (pure domain) | `NotFoundError` (needs DB) |
| `application/services/` | Any `IDSBaseError` subclass | `HTTPException` (FastAPI) |
| `infrastructure/repositories/` | `NotFoundError`, `AlreadyExistsError` | Application-layer errors |
| `interfaces/routers/` | Delegates to service — raises `PermissionDeniedError` via dependency | Business logic errors |
| `core/dependencies.py` | `AuthenticationError`, `PermissionDeniedError`, `TenantIsolationError` | — |

---

## 6. Domain Error to HTTP Mapping

### How It Works

```python
class IDSBaseError(Exception):
    code: str = "INTERNAL_ERROR"
    message: str = "An unexpected error occurred"
    status_code: int = 500

    def __init__(self, message: str | None = None, details: dict | None = None):
        self.message = message or self.__class__.message
        self.details = details or {}

# Registered in app/main.py:
@app.exception_handler(IDSBaseError)
async def ids_error_handler(request: Request, exc: IDSBaseError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": exc.code,
                "message": exc.message,
                "details": exc.details,
                "request_id": request.state.request_id,
            }
        }
    )
```

### Service Error Raising Examples

```python
# Not found
rfq = await self.rfq_repo.get_by_id_for_org(rfq_id, user.organization_id)
if rfq is None:
    raise NotFoundError(f"Demande de devis {rfq_id} introuvable.")

# Tenant isolation
if rfq.organization_id != user.organization_id:
    raise TenantIsolationError()

# Business rule
if not RFQStatus(rfq.status).can_transition_to(RFQStatus.SUBMITTED):
    raise BusinessRuleError(
        "Cette demande ne peut pas être soumise dans son état actuel.",
        details={"current_status": rfq.status, "attempted_transition": "submitted"}
    )

# Duplicate
existing = await self.user_repo.get_by_email(email)
if existing:
    raise AlreadyExistsError(
        f"Un compte avec l'email {email} existe déjà."
    )
```

---

## 7. Frontend Error Display Rules

### 7.1 Error Categories and Display

| Error Category | Display Method | User Action |
|---|---|---|
| `AUTHENTICATION_FAILED` | Full-page redirect to `/auth/login` with message | Re-login |
| `PERMISSION_DENIED` | Toast notification (orange) — "Accès refusé" | None — they cannot do this |
| `NOT_FOUND` | Inline "not found" state on the page | Navigate back |
| `VALIDATION_ERROR` | Inline field errors below each failing input | Fix and resubmit |
| `BUSINESS_RULE_VIOLATION` | Toast notification (red) with message | Read message and adjust |
| `ALREADY_EXISTS` | Inline error on the conflicting field | Change the value |
| `RATE_LIMIT_EXCEEDED` | Toast notification (orange) — "Trop de requêtes, réessayez dans quelques secondes" | Wait |
| `STORAGE_ERROR` | Toast notification (red) — "Erreur lors de l'envoi du fichier" | Retry |
| `AI_SERVICE_UNAVAILABLE` | Inline fallback message — "Service IA temporairement indisponible, veuillez procéder manuellement" | Use manual flow |
| `INTERNAL_ERROR` | Toast notification (red) with request_id — "Erreur interne [request_id]" | Contact support |

### 7.2 Toast Notification Rules

- **Red toast (error):** For failures that block the user's action. Displayed for 6 seconds or until dismissed.
- **Orange toast (warning):** For rate limits and degraded service. Displayed for 8 seconds.
- **Request ID in error toasts:** Always shown for `INTERNAL_ERROR` so users can quote it to support.

### 7.3 Form Validation Error Rules

1. Validation errors appear **below the failing field** — not in a general alert at the top
2. `loc` array from the API response is mapped to the corresponding React Hook Form field path
3. On first submit failure: all field errors shown simultaneously
4. On subsequent changes: error clears on blur (user has corrected the field)
5. Submit button is disabled during submission — not re-enabled until response received

```typescript
// Example: mapping API validation error to RHF
function handleApiError(error: APIError, form: UseFormReturn) {
  if (error.error.code === 'VALIDATION_ERROR') {
    error.error.details.errors.forEach((err) => {
      const fieldPath = err.loc.slice(1).join('.'); // Remove "body"
      form.setError(fieldPath, { message: err.msg });
    });
  }
}
```

### 7.4 Messages Are Always in French

All `error.message` values in API responses are in French. The frontend displays them directly without translation. This applies to:
- Toast notifications
- Inline field errors (for API-level validation failures)
- Business rule violation messages

Frontend Zod validation messages are also defined in French:
```typescript
const schema = z.object({
  quantity: z.number({ message: "La quantité est requise" }).positive("La quantité doit être positive"),
});
```

### 7.5 Never Display to Users

- Raw stack traces
- Database error messages
- SQL errors
- Internal field names (e.g. `hashed_password`, `organization_id` in error context)
- `details` object contents unless specifically designed for display
- The full `details` object from API errors — only `message` and `code` are shown

### 7.6 Network Error Handling

When the API is unreachable (timeout, network failure):

```typescript
try {
  const result = await apiPost('/rfqs', data);
} catch (error) {
  if (axios.isAxiosError(error) && !error.response) {
    // Network error — no server response
    showToast({
      type: 'error',
      message: 'Impossible de contacter le serveur. Vérifiez votre connexion internet.',
    });
  }
}
```

### 7.7 401 Auto-Refresh Flow

Axios interceptor handles token refresh transparently:

```typescript
// In lib/api/client.ts
interceptors.response.use(
  (response) => response,
  async (error) => {
    if (error.response?.status === 401 && !error.config._retry) {
      error.config._retry = true;
      try {
        await apiPost('/auth/refresh'); // Refresh silently
        return client(error.config);   // Retry original request
      } catch {
        window.location.href = '/auth/login'; // Refresh failed
      }
    }
    return Promise.reject(error);
  }
);
```

---

## 8. Error Logging Rules

### 8.1 What to Log at Each Level

| Level | When | Example |
|---|---|---|
| `DEBUG` | Detailed flow (dev only) | Repository query params |
| `INFO` | Successful business events | `quote_created`, `rfq_submitted` |
| `WARNING` | Expected errors that degrade service | `ai_service_unavailable`, `email_delivery_retry` |
| `ERROR` | Unhandled exceptions, unexpected failures | Unhandled exception in handler |
| `CRITICAL` | Severe failures requiring immediate attention | Database connection lost |

### 8.2 Security-Critical Events

These are logged at `WARNING` with extra context for security monitoring:

```python
log.warning(
    "login_failed",
    email=email,   # OK to log email on failure (not password)
    ip_address=ip,
    attempt_count=attempts,
)

log.warning(
    "tenant_isolation_violation_attempt",
    user_id=user.user_id,
    user_org=user.organization_id,
    requested_entity=rfq_id,
)
```

### 8.3 `INTERNAL_ERROR` Logging

When an unhandled exception is caught:

```python
log.error(
    "unhandled_exception",
    exc_type=type(exc).__name__,
    exc_message=str(exc),      # Message only — not full repr
    request_id=request_id,
    endpoint=request.url.path,
    method=request.method,
    # NO: request body (may contain sensitive data)
    # NO: full traceback as a string field (use Sentry for that)
)
```

### 8.4 What Is Never Logged

The `_drop_sensitive_fields` structlog processor automatically strips these keys from all log output:

```python
SENSITIVE_KEYS = {
    "password", "hashed_password", "token", "access_token",
    "refresh_token", "jwt", "secret", "api_key", "cost",
    "margin", "supplier_price", "internal_price", "cost_price",
    "credit_card", "cvv",
}
```

Manual code review must also ensure:
- Request bodies with sensitive fields are not logged wholesale
- SQL query results are not logged (contain all columns including internal ones)
- AI prompt content is not logged (use `input_hash` instead)

---

## 9. Error Recovery Patterns

### 9.1 Idempotent Retries

For `POST` endpoints that support idempotency keys, the frontend should:
1. Generate a UUID before the request
2. Store it locally (React state or localStorage for forms)
3. Include it in the `Idempotency-Key` header
4. On network failure: retry with the same key — the server deduplicates

### 9.2 Celery Task Failures

Background tasks that fail are retried with exponential backoff:
```
Attempt 1: immediate
Attempt 2: 60 seconds
Attempt 3: 120 seconds
Attempt 4: 240 seconds → marked FAILURE, logged, Sentry alert
```

Tasks that fail all retries:
- Email delivery failure: logged, `WARNING` level, not surfaced to user
- ERP sync failure: logged, `ERROR` level, in-app notification to `IDS_ADMIN`
- AI task failure: logged, `WARNING` level, fallback to manual flow

### 9.3 Graceful Degradation

Services that are optional (AI, email, ERP) must not cause API failures when unavailable:

```python
# AI service — graceful degradation
try:
    result = await ai_service.extract_rfq_items(text)
    return result
except AIServiceError:
    log.warning("ai_extraction_unavailable", feature="rfq_extraction")
    return None  # Caller shows manual form instead
```

### 9.4 Database Connection Errors

If the database is unreachable:
- `GET /health` → 200 (process is alive)
- `GET /ready` → 200 with `{ "database": "error" }` (readiness probe fails)
- All other endpoints → 503 with `INTERNAL_ERROR` after connection timeout
- Load balancer routes traffic away from unhealthy instances
