# IDS SupplyOS — Logging & Observability

> **Version:** 1.0
> **Status:** Authoritative
> **Created:** 2026-07-28
> **Last Updated:** 2026-07-28

---

## Table of Contents

1. [Structured Logging](#1-structured-logging)
2. [Request IDs & Correlation](#2-request-ids--correlation)
3. [Audit Logs](#3-audit-logs)
4. [Health Checks](#4-health-checks)
5. [Metrics](#5-metrics)
6. [Alerting](#6-alerting)
7. [Sentry Integration](#7-sentry-integration)
8. [OpenTelemetry Readiness](#8-opentelemetry-readiness)
9. [Log Retention & Storage](#9-log-retention--storage)
10. [Celery Task Observability](#10-celery-task-observability)

---

## 1. Structured Logging

### 1.1 Library & Configuration

**Library:** `structlog` — produces JSON-formatted log entries in production, coloured console output in development.

**Configuration:** `app/core/logging.py` — `configure_logging()` called once at application startup in `app/main.py` before any other initialisation.

**Log format:**
- Production: `LOG_FORMAT=json` → newline-delimited JSON
- Development: `LOG_FORMAT=text` → coloured human-readable console output

### 1.2 Standard Log Entry Fields

Every log entry contains these fields:

```json
{
  "timestamp": "2026-07-28T14:32:00.123456Z",
  "level": "INFO",
  "logger": "app.application.services.quote_service",
  "event": "quote_accepted",
  "request_id": "550e8400-e29b-41d4-a716-446655440000",
  "user_id": "a3f29b00-1234-5678-abcd-ef0123456789",
  "role": "CUSTOMER_APPROVER",
  "organization_id": "f4a20000-aaaa-bbbb-cccc-111111111111",
  "quote_id": "c9b10000-dddd-eeee-ffff-222222222222"
}
```

### 1.3 Mandatory Context Fields

These fields are bound via `structlog.contextvars` in the `request_id_middleware` and are automatically included in every log entry for the duration of a request:

| Field | Set By | Value |
|---|---|---|
| `request_id` | `request_id_middleware` | UUID v4 from `X-Request-ID` header or generated |
| `user_id` | `get_current_user` dependency | UUID of authenticated user |
| `role` | `get_current_user` dependency | UserRole string |
| `organization_id` | `get_current_user` dependency | UUID of user's org |

For Celery tasks, these are passed as task arguments and re-bound at task entry.

### 1.4 Sensitive Field Redaction

The `_drop_sensitive_fields` processor runs on every log entry before output:

```python
SENSITIVE_KEYS = {
    "password", "hashed_password", "token", "access_token",
    "refresh_token", "jwt", "secret", "api_key", "cost",
    "margin", "supplier_price", "internal_price", "cost_price",
    "credit_card", "cvv",
}

# Any matching key → value replaced with "***REDACTED***"
```

**Additionally never log (enforced by code review):**
- Request bodies containing user passwords or file content
- SQL query results (contain all columns including internal pricing)
- AI prompt text (use `input_hash` SHA-256 digest instead)
- Full HTTP response bodies

### 1.5 Log Levels

| Level | Use | Examples |
|---|---|---|
| `DEBUG` | Development only — detailed flow | Repository query params, cache hits |
| `INFO` | Significant business events | `quote_created`, `rfq_submitted`, `login_success`, `compliance_alert_sent` |
| `WARNING` | Expected degradations, security events | `login_failed`, `ai_service_unavailable`, `email_delivery_retry`, `tenant_isolation_violation_attempt` |
| `ERROR` | Unexpected failures | Unhandled exception in handler, database query failure |
| `CRITICAL` | Severe — immediate attention | Database unreachable, storage unreachable |

### 1.6 How to Log in Application Code

```python
# In any module — do not use print()
import structlog
log = structlog.get_logger(__name__)

# Info — business event
log.info(
    "quote_accepted",
    quote_id=str(quote.id),
    accepted_by=str(user.user_id),
)

# Warning — security event
log.warning(
    "login_failed",
    email=email,  # OK to log email on failure
    ip_address=ip_address,
)

# Error — unexpected failure
log.error(
    "storage_upload_failed",
    error_type=type(exc).__name__,
    error_message=str(exc),
    file_size_bytes=file_size,
    bucket=bucket_name,
)
```

### 1.7 Library Noise Suppression

These noisy libraries are silenced at `WARNING` level:
```python
for lib in ("uvicorn.access", "sqlalchemy.engine", "httpx", "boto3", "botocore"):
    logging.getLogger(lib).setLevel(logging.WARNING)
```

`sqlalchemy.engine` is particularly important — at `INFO` it logs all SQL queries including values, which may contain internal pricing data.

---

## 2. Request IDs & Correlation

### 2.1 Request ID Middleware

Every HTTP request has a `request_id` UUID:

```python
@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    request.state.request_id = request_id
    structlog.contextvars.clear_contextvars()
    structlog.contextvars.bind_contextvars(request_id=request_id)
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response
```

### 2.2 Request ID Flow

```
Client sends:  X-Request-ID: client-generated-uuid (optional)
               ↓
Middleware:     reads or generates request_id
               binds to structlog context
               ↓
All log entries: automatically include request_id
               ↓
Error responses: include request_id in error envelope
               ↓
Response:      X-Request-ID: same-uuid header returned
               ↓
Audit logs:    audit_logs.request_id = same-uuid
```

This allows a support engineer to trace: client error → API log entries → audit log entry → Sentry event — all by searching for the same `request_id`.

### 2.3 Celery Task Correlation

When an HTTP handler dispatches a Celery task, the `request_id` is passed as a task argument:

```python
# In service layer
celery.send_task(
    "tasks.email.notify_quote_sent",
    args=[str(quote.id)],
    kwargs={"request_id": current_request_id}
)

# In Celery task
@celery_app.task
def notify_quote_sent(quote_id: str, request_id: str = None):
    with structlog.contextvars.bound_contextvars(
        request_id=request_id,
        task="notify_quote_sent",
        quote_id=quote_id,
    ):
        # All log entries in this task include request_id
        log.info("sending_quote_notification", quote_id=quote_id)
```

---

## 3. Audit Logs

Audit logging is covered in detail in `docs/SECURITY.md §11`. Here is the observability perspective:

### 3.1 Audit Log Query Patterns

The `audit_logs` table is the primary source for operational and security investigations:

```sql
-- All events for a specific quote
SELECT * FROM audit_logs
WHERE entity_type = 'quote' AND entity_id = :quote_id
ORDER BY created_at DESC;

-- Login failures from a specific IP in the last hour
SELECT * FROM audit_logs
WHERE action = 'login_failed'
  AND ip_address = :ip
  AND created_at > now() - interval '1 hour';

-- All actions by a specific user today
SELECT * FROM audit_logs
WHERE actor_user_id = :user_id
  AND created_at > current_date
ORDER BY created_at DESC;

-- Compliance documents expiring alerts sent this week
SELECT * FROM audit_logs
WHERE action = 'compliance_expiry_alert_sent'
  AND created_at > now() - interval '7 days';

-- Tenant isolation violations (security alert trigger)
SELECT * FROM audit_logs
WHERE action = 'tenant_isolation_violation_attempt'
ORDER BY created_at DESC;
```

### 3.2 Audit Log Monitoring

A Celery Beat job runs weekly to produce a summary of suspicious audit events:
- Login failures per IP > 50 in 24 hours → alert
- Tenant isolation violations > 0 → alert (any violation is suspicious)
- AI rejection rate > 80% → review AI model quality

---

## 4. Health Checks

### 4.1 Endpoints

| Endpoint | Purpose | Returns |
|---|---|---|
| `GET /health` | Liveness probe — is the process running? | Always `200` if the process is alive |
| `GET /ready` | Readiness probe — can the process serve traffic? | `200` if DB healthy, `503` if degraded |

### 4.2 Liveness Response

```json
{
  "status": "ok",
  "timestamp": "2026-07-28T14:32:00Z",
  "version": "0.1.0",
  "environment": "production"
}
```

**Never returns 500** — if the process is running, liveness returns 200. A 500 would cause container restarts when the issue may be transient (brief DB hiccup).

### 4.3 Readiness Response

```json
{
  "status": "ok",
  "database": "ok",
  "timestamp": "2026-07-28T14:32:00Z"
}
```

Or when degraded:
```json
{
  "status": "degraded",
  "database": "error",
  "timestamp": "2026-07-28T14:32:00Z"
}
```

The readiness probe executes `SELECT 1` against PostgreSQL. If this fails, `status = "degraded"` and HTTP 503 is returned. The load balancer removes the instance from rotation.

### 4.4 Docker Health Check Configuration

```dockerfile
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1
```

### 4.5 Additional Component Health (V2)

When more components are added, the readiness probe expands:
```json
{
  "status": "degraded",
  "database": "ok",
  "redis": "ok",
  "storage": "error",
  "timestamp": "2026-07-28T14:32:00Z"
}
```

---

## 5. Metrics

### 5.1 MVP Approach — Structured Log Queries

In MVP, business metrics are derived from structured log queries (no separate metrics stack required):

```
# Quote turnaround time (from structured logs)
events WHERE event='rfq_submitted' JOIN event='quote_sent' ON request_id window

# Login failure rate
COUNT WHERE event='login_failed' GROUP BY ip_address, hour

# AI acceptance rate
COUNT WHERE event='ai_extraction_accepted' / COUNT WHERE event IN ('ai_extraction_accepted','ai_extraction_rejected')

# Compliance alert coverage
COUNT WHERE event='compliance_expiry_alert_sent' / COUNT WHERE action='compliance_doc_expired'
```

### 5.2 Application-Level Counters (Key Metrics)

These business events are logged at `INFO` level with consistent field names, enabling count-based metrics from log aggregation:

| Event | Fields | Purpose |
|---|---|---|
| `rfq_submitted` | `rfq_id`, `org_id`, `line_count` | RFQ volume tracking |
| `quote_sent` | `quote_id`, `org_id`, `total` | Quote pipeline |
| `quote_accepted` | `quote_id`, `org_id`, `total`, `days_to_accept` | Conversion rate |
| `quote_rejected` | `quote_id`, `org_id` | Rejection tracking |
| `order_delivered` | `order_id`, `org_id`, `days_to_deliver` | Delivery performance |
| `login_failed` | `ip_address` | Brute force monitoring |
| `compliance_expiry_alert_sent` | `document_id`, `org_id`, `days_until_expiry` | Alert coverage |
| `ai_extraction_accepted` | `interaction_id`, `item_count`, `avg_confidence` | AI quality |
| `storage_upload_failed` | `error_type`, `file_size` | Storage health |

### 5.3 V2 Prometheus Metrics

In V2, a Prometheus endpoint is added at `GET /api/v1/metrics` with:

```
# HTTP request metrics
ids_http_requests_total{method, endpoint, status_code}
ids_http_request_duration_seconds{method, endpoint, quantile}

# Business metrics
ids_rfqs_created_total{organization_id}
ids_quotes_conversion_rate
ids_orders_in_transit_total

# Infrastructure
ids_db_pool_size
ids_db_pool_checked_out
ids_celery_queue_depth{queue_name}
ids_celery_task_duration_seconds{task_name}
```

Prometheus scrapes this endpoint; Grafana provides dashboards.

---

## 6. Alerting

### 6.1 MVP Alerting (Sentry + Log Monitoring)

In MVP, alerting is handled through:
1. **Sentry** — automatic alerts on unhandled exceptions and error rate spikes
2. **Structured log queries** — manual or scheduled queries against application logs
3. **Docker health checks** — container restart on liveness failure

### 6.2 Critical Alerts (Immediate Response Required)

| Condition | Detection | Action |
|---|---|---|
| API returns 500 rate > 5% in 5 minutes | Sentry alert | Check Sentry for exception details, check DB connectivity |
| Login failure rate > 50/minute from single IP | Log query | Block IP at Nginx, investigate |
| Tenant isolation violation detected | `audit_logs` query | Immediate security review — may indicate bug |
| Database readiness probe failing | `/ready` returning degraded | Check PostgreSQL logs, check disk space |
| Celery worker not processing tasks (queue depth growing) | Log query | Restart worker container |
| Compliance expiry alert job not running | `audit_logs` check | Check Celery Beat status |

### 6.3 Warning Alerts (Review Within Business Hours)

| Condition | Detection | Action |
|---|---|---|
| AI rejection rate > 60% | Log query | Review AI model quality, check input quality |
| Quote expiry rate > 40% | Log query | Notify IDS_MANAGER — follow-up with customers |
| Storage errors > 0 in 1 hour | Sentry | Check MinIO status, disk space |
| Email delivery failures > 5 in 1 hour | Log query | Check SMTP provider, queue status |
| API p95 response time > 2 seconds | Sentry performance | Database query optimisation needed |

### 6.4 Alert Routing

| Severity | Who is Notified | Channel |
|---|---|---|
| Critical | IDS Engineering + IDS_ADMIN | PagerDuty / SMS (V2) |
| Warning | IDS Engineering | Email / Slack (V2) |
| Info | IDS_ADMIN in-app | Platform notification |

---

## 7. Sentry Integration

### 7.1 Configuration

```python
# app/main.py — before app creation
import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration
from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration
from sentry_sdk.integrations.celery import CeleryIntegration

if settings.sentry_dsn:
    sentry_sdk.init(
        dsn=settings.sentry_dsn,
        environment=settings.app_env,
        traces_sample_rate=settings.sentry_traces_sample_rate,  # 0.1 in production
        integrations=[
            FastApiIntegration(transaction_style="endpoint"),
            SqlalchemyIntegration(),
            CeleryIntegration(),
        ],
        before_send=_scrub_sensitive_sentry_data,
    )
```

### 7.2 PII Scrubbing Before Sentry

```python
def _scrub_sensitive_sentry_data(event: dict, hint: dict) -> dict:
    """Strip sensitive fields before sending to Sentry."""
    SENSITIVE_PATTERNS = [
        "password", "token", "secret", "api_key",
        "cost", "margin", "hashed_password",
    ]
    # Walk event dict and replace matching keys
    return _recursive_scrub(event, SENSITIVE_PATTERNS)
```

**Sentry data minimisation:**
- `send_default_pii = False` — disables automatic PII capture (IP, email in traces)
- Request body is captured but scrubbed before sending
- User context includes only `user_id` (UUID) and `role` — not email or name

### 7.3 What Sentry Captures

- All unhandled exceptions with stack traces
- HTTP 5xx errors with request context (scrubbed)
- Celery task failures
- Performance traces (10% sample rate in production)
- Custom breadcrumbs at key business events (quote created, RFQ submitted)

### 7.4 Sentry Alerts

Configure Sentry to alert on:
- Any `CRITICAL` level event → immediate
- `INTERNAL_ERROR` rate > 10/minute → immediate
- New issue detected → within 1 hour

---

## 8. OpenTelemetry Readiness

### 8.1 Current State

MVP uses Sentry for error tracking and structured logs for tracing. Full OpenTelemetry (OTel) distributed tracing is deferred to V2.

### 8.2 V2 Implementation Plan

```python
# app/main.py — OTel setup (V2)
from opentelemetry import trace
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter

tracer_provider = TracerProvider()
tracer_provider.add_span_processor(
    BatchSpanProcessor(OTLPSpanExporter(endpoint="http://otel-collector:4317"))
)
trace.set_tracer_provider(tracer_provider)

FastAPIInstrumentor.instrument_app(app)
SQLAlchemyInstrumentor().instrument(engine=engine)
```

### 8.3 Design Choices That Support OTel

The following decisions made in MVP make OTel adoption straightforward in V2:
- `request_id` middleware already propagates trace context across layers
- Celery tasks already receive `request_id` as a parameter (maps to span ID)
- Structured log fields align with OTel semantic conventions (`user_id`, `organization_id`, `request_id`)
- `structlog` is compatible with OTel processors as an additional renderer

---

## 9. Log Retention & Storage

### 9.1 Log Storage (MVP)

Application logs are written to `stdout` by the Docker container. Docker collects them using the `json-file` logging driver:

```json
{
  "log-driver": "json-file",
  "log-opts": {
    "max-size": "100m",
    "max-file": "5"
  }
}
```

This provides rolling 500 MB of logs per container.

### 9.2 Log Aggregation (V2)

A log aggregation stack is added in V2:

```
Docker stdout → Promtail → Loki → Grafana

OR

Docker stdout → Filebeat → Elasticsearch → Kibana
```

The structured JSON format is already compatible with both stacks — no changes to application logging code are needed.

### 9.3 Retention Policy

| Log Type | Retention | Location |
|---|---|---|
| Application logs (Docker) | 7 days rolling | Local disk |
| Application logs (aggregated) | 90 days | Log aggregation service (V2) |
| Audit logs | 5 years | PostgreSQL `audit_logs` table |
| Sentry events | 90 days | Sentry cloud |

### 9.4 Log Access Control

- Application logs readable only by the `ids` service user and root
- Audit logs readable only via `GET /api/v1/audit-logs` (requires `audit:read` permission)
- Sentry access restricted to engineering team
- Log aggregation access (V2) restricted to engineering team

---

## 10. Celery Task Observability

### 10.1 Task Logging

Each Celery task uses structlog with task-specific context:

```python
@celery_app.task(bind=True, max_retries=3)
def notify_quote_sent(self, quote_id: str, request_id: str = None):
    with structlog.contextvars.bound_contextvars(
        request_id=request_id,
        task_name="notify_quote_sent",
        quote_id=quote_id,
        attempt=self.request.retries + 1,
    ):
        log = structlog.get_logger(__name__)
        try:
            log.info("task_started")
            # ... task logic
            log.info("task_completed")
        except Exception as exc:
            log.error("task_failed", error=str(exc), will_retry=self.request.retries < self.max_retries)
            raise self.retry(exc=exc, countdown=60 * (2 ** self.request.retries))
```

### 10.2 Queue Depth Monitoring

Queue depth can be checked via Redis:
```bash
redis-cli llen celery   # default queue
redis-cli llen email    # email queue
redis-cli llen ai       # AI queue
```

A growing queue with no consumption indicates a stuck or crashed worker.

### 10.3 Celery Flower (V2)

Celery Flower provides a web UI for task monitoring:
```bash
celery -A app.infrastructure.celery.celery_app flower --port=5555
```

Access restricted to IDS engineering team (not exposed to internet).

### 10.4 Task Failure Notifications

When a task exhausts all retries:
- Error logged at `ERROR` level with full context
- Sentry captures the exception
- For critical tasks (ERP sync, compliance alerts): in-app notification created for `IDS_ADMIN`

```python
@celery_app.task(...)
def sync_order_to_erp(order_id: str, ...):
    try:
        # ... sync logic
    except Exception as exc:
        if self.request.retries >= self.max_retries:
            # Final failure — alert admin
            notification_service.create_system_notification(
                notification_type="erp_sync_failed",
                title=f"Échec de synchronisation ERP — Commande {order_id}",
                body=str(exc),
                recipients=[IDS_ADMIN_USERS],
            )
        raise self.retry(exc=exc, countdown=60 * (2 ** self.request.retries))
```
