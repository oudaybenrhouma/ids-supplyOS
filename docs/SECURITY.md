# IDS SupplyOS — Security Model

> **Version:** 2.0 (supersedes scaffold)
> **Status:** Authoritative — all implementation must follow this document
> **Created:** 2026-07-28
> **Last Updated:** 2026-07-28
> **Classification:** Internal

---

## Table of Contents

1. [Authentication Model](#1-authentication-model)
2. [Session & Token Strategy](#2-session--token-strategy)
3. [Password Policy](#3-password-policy)
4. [MFA Readiness](#4-mfa-readiness)
5. [RBAC — Roles & Permissions](#5-rbac--roles--permissions)
6. [Tenant Isolation](#6-tenant-isolation)
7. [File Upload Security](#7-file-upload-security)
8. [API Security](#8-api-security)
9. [AI Security](#9-ai-security)
10. [Secrets Management](#10-secrets-management)
11. [Audit Logging](#11-audit-logging)
12. [Data Privacy & GDPR Alignment](#12-data-privacy--gdpr-alignment)
13. [Backup & Recovery Security](#13-backup--recovery-security)
14. [Production Security Checklist](#14-production-security-checklist)

---

## 1. Authentication Model

### 1.1 Mechanism

IDS SupplyOS uses **JWT-based authentication** with two delivery modes:

| Mode | Used By | Mechanism |
|---|---|---|
| **Cookie-based** | Web browser (primary) | `httpOnly` cookies — invisible to JavaScript |
| **Bearer token** | API clients, scripts | `Authorization: Bearer <token>` header |

Both modes produce the same JWT tokens. The delivery channel determines CSRF requirements.

### 1.2 Token Types

| Token | Expiry | Storage | Purpose |
|---|---|---|---|
| **Access token** | 30 minutes | `ids_access` httpOnly cookie + JSON response body | Authorises each API request |
| **Refresh token** | 7 days | `ids_refresh` httpOnly cookie only | Obtains new access tokens silently |
| **CSRF token** | Same as refresh | `ids_csrf` cookie (JS-readable) | Protects against cross-site request forgery |

### 1.3 JWT Claims

Access token payload:
```json
{
  "sub": "user-uuid",
  "role": "IDS_SALES",
  "org_id": "organization-uuid",
  "type": "access",
  "iat": 1722168000,
  "exp": 1722169800,
  "jti": "unique-token-id"
}
```

- `sub` — user ID
- `role` — single role string (UserRole enum value)
- `org_id` — organization UUID — **tenant scope anchor**
- `type` — `"access"` or `"refresh"` — validated on decode to prevent type confusion
- `jti` — JWT ID — unique per token; enables future per-token revocation

### 1.4 Cookie Configuration (Production)

```
ids_access:
  HttpOnly: true
  Secure: true      ← HTTPS only
  SameSite: Lax
  Path: /
  Max-Age: 1800     ← 30 minutes

ids_refresh:
  HttpOnly: true
  Secure: true
  SameSite: Lax
  Path: /
  Max-Age: 604800   ← 7 days

ids_csrf:
  HttpOnly: false   ← JS must read this
  Secure: true
  SameSite: Lax
  Path: /
  Max-Age: 604800
```

**`SameSite: Lax`** chosen over `Strict` to allow links from external emails to work (quote acceptance link in notification email).

### 1.5 CSRF Protection

Write operations using cookie-based auth require the `X-CSRF-Token` header:

```
Request cookies: ids_csrf=abc123...
Request header:  X-CSRF-Token: abc123...
```

Server compares header and cookie using `secrets.compare_digest()` (constant-time comparison — prevents timing attacks).

**CSRF is skipped when:** `Authorization: Bearer` header is present (API clients manage their own CSRF).

**CSRF is enforced on:** All `POST`, `PATCH`, `PUT`, `DELETE` requests that use cookie authentication.

---

## 2. Session & Token Strategy

### 2.1 Refresh Token Storage

Refresh tokens are never stored in plaintext. The server stores a **SHA-256 hash** of the refresh token in `user_sessions.refresh_token_hash`:

```python
token_hash = hashlib.sha256(refresh_token.encode()).hexdigest()
```

**Why:** If the database is compromised, stolen hashes cannot be used as refresh tokens — the hash is not the token.

### 2.2 Token Rotation

On every refresh request:
1. Old session is **revoked** (marked `is_revoked = true`)
2. New token pair is issued
3. New session record is created

This means a stolen refresh token can only be used once. The legitimate user's next refresh will revoke it.

### 2.3 Session Revocation

Sessions are revoked:
- On explicit logout (`POST /api/v1/auth/logout`)
- On logout-all (`POST /api/v1/auth/logout-all`)
- On password change (all sessions)
- On account deactivation (all sessions)
- On detection of suspicious activity (IDS_ADMIN action)

Revoked sessions: `is_revoked = true`, `revoked_at = timestamp`. Revoked tokens are rejected at the `get_valid_session()` repository check even if not yet expired.

### 2.4 Concurrent Session Handling

Multiple sessions are allowed per user (e.g. laptop + mobile). Each has its own `user_sessions` record. Logout-all revokes all records for the user.

### 2.5 Session Expiry Purge

A nightly Celery task purges `user_sessions` where:
```sql
is_revoked = true OR expires_at < now() - interval '90 days'
```

### 2.6 Algorithm Selection

**HS256** (HMAC-SHA256) with a 64-byte random secret key. Asymmetric (RS256) is deferred to V2 when multi-service token verification becomes necessary. HS256 is appropriate for a single-service backend with controlled key access.

---

## 3. Password Policy

### 3.1 Requirements (enforced at API and frontend)

| Rule | Requirement |
|---|---|
| Minimum length | 8 characters |
| Maximum length | 128 characters |
| Uppercase | At least 1 uppercase letter |
| Digit | At least 1 digit |
| Complexity | No minimum special characters (reduces friction for industrial users) |
| Common passwords | Blocked (future V2 — common password list check) |
| Reuse | Not enforced in MVP — deferred to V2 |

### 3.2 Hashing

**bcrypt** with cost factor 12. Implementation uses the `bcrypt` library directly (not `passlib`) for Python 3.12+ compatibility:

```python
salt = bcrypt.gensalt(rounds=12)
hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
```

**Why bcrypt cost 12:** Provides ~300ms hashing time on a modern server. Balanced against user experience and brute-force resistance. Configurable upward as hardware improves.

### 3.3 Password Transmission

- Passwords are transmitted only over HTTPS
- Passwords are never logged (structlog `_drop_sensitive_fields` processor strips `password` key)
- Passwords are never returned in any API response
- `hashed_password` is excluded from all Pydantic response schemas
- On password change: current password verified before new hash is stored; all sessions revoked

### 3.4 Temporary Passwords (MVP)

New user accounts created by `IDS_ADMIN` receive a temporary password set by the admin. V1 introduces a password invite flow (time-limited, single-use link). Until then, the admin communicates the temporary password out of band and users change it on first login.

---

## 4. MFA Readiness

### 4.1 MVP State

MFA infrastructure is in place but **not enforced in MVP**:
- `users.mfa_enabled` column exists
- `users.mfa_secret` column exists (TOTP secret — never returned in API, never logged)
- `mfa_enabled` defaults to `false`

### 4.2 V2 Implementation Plan

**TOTP** (Time-based One-Time Password — RFC 6238) via any standard authenticator app (Google Authenticator, Authy, Microsoft Authenticator).

Flow:
1. User enables MFA in profile settings
2. Server generates `mfa_secret` via `pyotp.random_base32()`
3. User scans QR code in their authenticator app
4. User confirms by submitting a valid TOTP code
5. `mfa_enabled = true` is set; `mfa_secret` encrypted at rest
6. On future logins: password verified → TOTP code required

### 4.3 MFA Enforcement Policy (V2)

- **Mandatory** for all `IDS_*` internal roles (company policy)
- **Optional** for customer roles (encouraged but not forced)
- **MFA bypass codes**: 8 single-use recovery codes generated at enrollment, stored as bcrypt hashes

### 4.4 MFA Secret Storage

`mfa_secret` is stored encrypted in the database using application-level encryption (AES-256-GCM with `APP_SECRET_KEY` as the key derivation input). This is a V2 enhancement — in MVP the column is present but unused.

---

## 5. RBAC — Roles & Permissions

### 5.1 Role Definitions

#### IDS Internal Roles

| Role | Description | Key Capabilities |
|---|---|---|
| `IDS_ADMIN` | Platform superuser | All permissions — user management, system config, all data |
| `IDS_MANAGER` | Sales/ops manager | Quote approval, customer management, pipeline oversight, audit read |
| `IDS_SALES` | Sales representative | RFQ review, quote creation, CRM activities, internal data read |
| `IDS_ENGINEER` | Technical engineer | Catalogue management, compliance uploads, product documents |
| `IDS_WAREHOUSE` | Warehouse operator | Order status updates, stock management |
| `IDS_SUPPORT` | Customer support | Read-only across most modules, no write access |

#### Customer Roles

| Role | Description | Key Capabilities |
|---|---|---|
| `CUSTOMER_ADMIN` | Customer platform admin | User management within org, org profile, all customer read |
| `CUSTOMER_BUYER` | Procurement officer | RFQ creation, quote reading, order tracking |
| `CUSTOMER_APPROVER` | Commercial approver | Quote acceptance/rejection, order reading |
| `CUSTOMER_HSE` | Safety/compliance officer | Compliance library read/download only |
| `CUSTOMER_MAINTENANCE` | Maintenance engineer | RFQ creation (technical), product specs, order tracking |

### 5.2 Permission Matrix

All 35 defined permissions in `app/core/permissions.py`:

| Permission | IDS_ADMIN | IDS_MANAGER | IDS_SALES | IDS_ENGINEER | IDS_WAREHOUSE | IDS_SUPPORT | CUST_ADMIN | CUST_BUYER | CUST_APPROVER | CUST_HSE | CUST_MAINTENANCE |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `catalogue:read` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| `catalogue:write` | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `catalogue:manage` | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `rfq:create` | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ✅ | ❌ | ❌ | ✅ |
| `rfq:read:own` | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| `rfq:read:all` | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `rfq:review` | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `rfq:manage` | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `quote:create` | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `quote:read:own` | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ |
| `quote:read:all` | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `quote:approve` | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `quote:send` | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `quote:accept` | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ | ✅ | ❌ | ❌ |
| **`quote:read:internal`** | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | **❌** | **❌** | **❌** | **❌** | **❌** |
| `order:read:own` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ |
| `order:read:all` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `order:manage` | ✅ | ✅ | ✅ | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `compliance:read` | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ | ✅ | ❌ | ❌ | ✅ | ❌ |
| `compliance:write` | ✅ | ✅ | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `compliance:manage` | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `crm:read` | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `crm:write` | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `inventory:read` | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ | ❌ | ❌ | ❌ | ✅ |
| `inventory:manage` | ✅ | ✅ | ❌ | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `user:read` | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| `user:manage` | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ (own org) | ❌ | ❌ | ❌ | ❌ |
| `org:read` | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| `org:manage` | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `ai:use` | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ | ✅ | ❌ | ❌ | ✅ | ❌ |
| `ai:manage` | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `audit:read` | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `dashboard:read` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| `dashboard:internal` | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |

**`quote:read:internal`** — the most security-critical permission. Customer roles NEVER have this. It guards: `total_cost`, `gross_margin`, `unit_cost`, `line_margin`, `internal_notes` on quotes.

### 5.3 Enforcement Layers

Permission enforcement operates at multiple layers. Failure at any layer returns 403:

1. **Router layer** — `Depends(require_permission(Permission.QUOTE_APPROVE))` — checked before any business logic runs
2. **Service layer** — explicit role check for cross-module operations (e.g. quote can only be sent if caller has `quote:send`)
3. **Schema layer** — customer Pydantic schemas structurally exclude internal fields — fields are absent, not hidden
4. **Integration tests** — `test_quote_internal_data.py` asserts that calling the quote endpoint as `CUSTOMER_APPROVER` never returns any of the protected fields, even if the ORM model contains them

No single layer is trusted alone. All four must be intact.

### 5.4 Critical Data Protection Rules

| Protected Data | DB Columns | Guard Mechanism | Test |
|---|---|---|---|
| Quote cost/margin | `total_cost`, `gross_margin`, `unit_cost`, `line_margin` | `quote:read:internal` permission + `QuoteCustomerSchema` excludes | ✅ Mandatory integration test |
| Product cost | `cost_price`, `supplier_id`, `supplier_sku`, `lead_time_days` | `ProductPublicSchema` excludes | ✅ Mandatory integration test |
| Internal notes | `internal_notes` on RFQ, Quote, Order | `*CustomerSchema` excludes | ✅ Mandatory integration test |
| User credentials | `hashed_password`, `mfa_secret` | Never serialised — excluded from all schemas | ✅ Mandatory unit test |
| Session tokens | `refresh_token_hash` | Write-only — never returned via API | ✅ Mandatory unit test |
| Supplier identity | `suppliers.*`, `supplier_products.*` | IDS internal only — no customer-facing endpoints exist | ✅ Endpoint access test |

---

## 6. Tenant Isolation

### 6.1 The Fundamental Rule

> Every database query that reads or writes customer data MUST be filtered by `organization_id`. No exceptions. No workarounds.

### 6.2 How Tenant Identity is Established

1. User logs in → server validates credentials → JWT is issued with `org_id` claim
2. On each request → JWT is decoded → `CurrentUser` object is constructed with `user_id`, `role`, `organization_id`
3. `organization_id` is **never** accepted from the request body for scoping purposes
4. Services receive `CurrentUser` → extract `organization_id` → pass to repositories

```python
# ✅ Correct — org_id from JWT, not request body
async def get_rfq(rfq_id: UUID, user: CurrentUser) -> RFQ:
    return await self.rfq_repo.get_by_id_for_org(rfq_id, user.organization_id)

# ❌ Wrong — never trust body
async def get_rfq(rfq_id: UUID, body_org_id: UUID) -> RFQ:
    return await self.rfq_repo.get_by_id_for_org(rfq_id, body_org_id)
```

### 6.3 Repository Naming Convention

Repository methods encode their scoping behaviour in the name:

| Method | Scope | Use When |
|---|---|---|
| `get_by_id_for_org(id, org_id)` | Scoped | Customer-facing API — raises 403 if org mismatch |
| `list_for_org(org_id, ...)` | Scoped | Customer-facing list endpoints |
| `get_by_id(id)` | Unscoped | IDS internal only — explicitly allowed |
| `list_all(...)` | Unscoped | IDS internal only |

A service calling `get_by_id()` in a customer-facing flow is immediately recognisable as a bug.

### 6.4 Cross-Tenant Violation Response

```python
if rfq.organization_id != user.organization_id and not user.is_ids_internal:
    raise TenantIsolationError()
# → HTTP 403, code: TENANT_ISOLATION_VIOLATION
# → Logged to audit_logs: action = "tenant_isolation_violation_attempt"
```

### 6.5 Tenant Isolation in File Storage

Object storage keys include `organization_id`:
```
ids-documents/{organization_id}/{entity_type}/{entity_id}/{uuid}_{filename}
```

Global (IDS-owned) resources use `global` instead of `organization_id`:
```
ids-documents/global/products/{product_id}/{uuid}_{filename}
```

Pre-signed URL generation includes a permission check to verify the requesting user's org matches the file's org before the URL is generated.

### 6.6 Tenant Isolation in AI (Critical)

Vector similarity search for RAG must filter by `organization_id`:

```sql
-- Every compliance assistant query:
SELECT * FROM document_chunks
WHERE organization_id = :current_user_org_id
  OR organization_id IS NULL  -- global IDS catalogue documents
ORDER BY embedding <=> :query_embedding
LIMIT 5;
```

Customer A's compliance documents cannot appear in Customer B's AI context — enforced at the SQL query level, not application logic.

### 6.7 Mandatory Integration Tests

These tests must exist and pass before any feature is merged to `main`:

```
tests/integration/test_tenant_isolation.py:
  test_customer_cannot_read_other_org_rfq()
  test_customer_cannot_read_other_org_quote()
  test_customer_cannot_read_other_org_orders()
  test_customer_cannot_read_other_org_compliance()
  test_ids_user_can_read_any_org_rfq()
  test_cross_tenant_file_download_blocked()
```

---

## 7. File Upload Security

### 7.1 Upload Validation Pipeline

Every file upload goes through this sequence before storage. Any failure rejects the upload:

```
1. Size check      → reject if > 25 MB (enforced at Nginx 30 MB + FastAPI 25 MB)
2. MIME validation → python-magic reads file bytes (not extension or user header)
3. Filename sanitize → strip path components, replace special chars, limit to 255 chars
4. Extension check → derived from verified MIME type, not filename
5. Upload to storage → private bucket, org-scoped key
6. Store metadata  → file_objects table (checksum, verified MIME, storage key)
```

### 7.2 Allowed File Types

| Purpose | Allowed MIME Types | Max Size |
|---|---|---|
| Documents (RFQ, compliance, quote) | `application/pdf`, `image/jpeg`, `image/png`, `image/webp`, `application/vnd.openxmlformats-officedocument.wordprocessingml.document`, `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet` | 25 MB |
| Product images | `image/jpeg`, `image/png`, `image/webp` | 5 MB |
| CSV import | `text/csv`, `text/plain` | 10 MB |
| Avatars | `image/jpeg`, `image/png` | 2 MB |

**Blocked for all purposes:** Executables, scripts, archives, Office macros, HTML files.

### 7.3 Filename Sanitization

```python
# Applied to every uploaded filename before storage
safe_name = re.sub(r'[^\w\-. ]', '_', original_filename)  # remove special chars
safe_name = safe_name.lstrip('.')                          # no hidden files
safe_name = safe_name[:200]                               # max length
storage_key = f"{uuid4()}_{safe_name}"                    # UUID prefix prevents collisions
```

### 7.4 Storage Security

- All buckets are **private** — no public access policy
- Files are served via **pre-signed URLs with 15-minute expiry** — never streamed through the API server
- Pre-signed URL generation requires an authenticated user with correct tenant permission
- `file_objects.checksum_sha256` stored for integrity verification (V2)
- Virus scanning deferred to V2 (Celery `files` queue reserved for this)

### 7.5 Pre-Signed URL Security

```
URL expiry: 15 minutes (900 seconds)
URL is single-use in intent (MinIO enforces expiry but not single-use — acceptable)
URL is returned in API response only after permission check passes
Download event is logged to audit_logs before URL is returned
```

---

## 8. API Security

### 8.1 Transport Security

- **TLS 1.2 minimum** in production — enforced by Nginx
- **TLS 1.3 preferred** where client supports it
- HTTP → HTTPS redirect enforced by Nginx
- HSTS header: `Strict-Transport-Security: max-age=31536000; includeSubDomains`
- Certificate: Let's Encrypt auto-renewal via Certbot

### 8.2 Rate Limiting

Implemented at **Nginx** (primary) and **FastAPI middleware** (secondary defence):

| Category | Limit | Window | Scope |
|---|---|---|---|
| `POST /auth/login` | 10 requests | 1 minute | Per IP |
| `POST /auth/refresh` | 20 requests | 1 minute | Per IP |
| `POST /api/v1/ai/*` | 20 requests | 1 minute | Per authenticated user |
| `POST /api/v1/files/upload` | 10 uploads | 5 minutes | Per authenticated user |
| All other `/api/v1/*` | 300 requests | 1 minute | Per authenticated user |
| All other `/api/v1/*` | 1000 requests | 1 minute | Per IP (unauthenticated) |

Nginx configuration:
```nginx
limit_req_zone $binary_remote_addr zone=login:10m rate=10r/m;
limit_req_zone $binary_remote_addr zone=api:10m rate=300r/m;

location /api/v1/auth/login {
    limit_req zone=login burst=5 nodelay;
}
location /api/v1/ {
    limit_req zone=api burst=50 nodelay;
}
```

### 8.3 Security Headers

All responses include:
```
X-Content-Type-Options: nosniff
X-Frame-Options: DENY
X-XSS-Protection: 1; mode=block
Referrer-Policy: strict-origin-when-cross-origin
Permissions-Policy: camera=(), microphone=(), geolocation=()
Content-Security-Policy: default-src 'self'; ...  (V2)
```

### 8.4 CORS Configuration

```python
allow_origins = settings.allowed_origins   # From environment — never hardcoded
allow_credentials = True
allow_methods = ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"]
allow_headers = ["*"]
expose_headers = ["X-Request-ID"]
```

**Production `ALLOWED_ORIGINS`:** `https://supplyos.ids.tn` only — no wildcards.

### 8.5 Input Validation

- All request bodies validated by **Pydantic v2** — validation errors return 422 with field-level detail
- All query parameters validated with type annotations and range constraints
- All form inputs validated by **Zod** on the frontend (additional UX defence — API is the true security boundary)
- SQL injection: impossible via SQLAlchemy parameterised queries — raw SQL is prohibited in application code

### 8.6 Request Tracing

Every request receives a `request_id` (UUID v4):
- Read from `X-Request-ID` header if provided by client
- Generated by `request_id_middleware` if absent
- Returned in `X-Request-ID` response header
- Included in all log entries and error responses

---

## 9. AI Security

### 9.1 Human-in-the-Loop Mandate

AI assists. Humans decide. No AI feature in IDS SupplyOS creates, sends, or finalises any business record without explicit human confirmation:

| AI Feature | Creates | Without Human? |
|---|---|---|
| RFQ extraction | Draft RFQ | ❌ — user must call `/ai/rfq/extract/{id}/accept` |
| Quote copilot | Draft quote | ❌ — user edits and submits through full approval flow |
| Compliance search | No records | N/A — display only |
| Reorder prediction | Draft RFQ | ❌ — user must click "create request" |

### 9.2 Prompt Security

**Internal cost data is never included in prompts visible to customer users:**

```python
# Before building any AI prompt for customer-facing features:
product_data = {
    "name": product.name,
    "description": product.description,
    # cost_price, supplier_id, lead_time_days — EXCLUDED
}
```

**AI prompts must not contain:**
- `cost_price`, `unit_cost`, `gross_margin`, `line_margin`
- `supplier_id`, `supplier_sku`, supplier names
- `internal_notes` from any entity
- `hashed_password`, `mfa_secret`
- Other customers' data

### 9.3 Tenant Isolation in AI Context

Vector retrieval for RAG is filtered by `organization_id` at the database query level:
- Customer compliance assistant: `WHERE organization_id = :current_user_org_id OR organization_id IS NULL`
- IDS catalogue search: `WHERE organization_id IS NULL` (global documents only)
- No cross-tenant document retrieval is possible regardless of embedding similarity

### 9.4 AI Interaction Audit

Every AI call that could affect a business record is logged to `ai_interactions`:

| Field | Value | Notes |
|---|---|---|
| `input_hash` | SHA-256 of the prompt | Raw prompt not stored — privacy |
| `output_summary` | First 500 chars of response | Not full response — privacy |
| `model_used` | e.g. `gpt-4o` | For model traceability |
| `confidence` | 0.0–1.0 | Where applicable |
| `documents_used` | List of source doc IDs | For RAG citation traceability |
| `human_action` | `accepted`/`rejected`/`modified`/`pending` | Mandatory human decision field |
| `human_action_at` | Timestamp | When human decided |

### 9.5 AI Provider Isolation

- All AI calls go through `AIService` abstraction — no direct `openai.ChatCompletion.create()` in business logic
- AI provider can be swapped via `AI_PROVIDER` environment variable
- AI features degrade gracefully when `FEATURE_AI_ENABLED=false` or AI service is unavailable
- OpenAI API key stored in environment only — never logged, never in code
- AI response errors are caught, logged (without prompts), and result in a graceful fallback

---

## 10. Secrets Management

### 10.1 Secret Classification

| Secret | Minimum Length | Rotation Frequency |
|---|---|---|
| `APP_SECRET_KEY` | 32 bytes (256-bit) | Quarterly, or on incident |
| `JWT_SECRET_KEY` | 64 bytes (512-bit) | Quarterly — rotates all sessions |
| `POSTGRES_PASSWORD` | 20+ chars, complex | Annually, or on incident |
| `STORAGE_SECRET_KEY` | 20+ chars | Annually |
| `OPENAI_API_KEY` | — (provider-assigned) | Immediately on suspected exposure |
| SMTP credentials | — | Annually |

### 10.2 Where Secrets Live

| Environment | Secret Storage |
|---|---|
| Development | `.env` file (gitignored) |
| Staging | `.env` file on staging server (restricted access) |
| Production | Environment variables from secrets manager or Vault |

**Never in:**
- Source code (`git` history is permanent)
- Docker images
- `docker-compose.yml` committed to git (only `.env.example` with placeholders)
- Application logs
- API responses
- Git commits of any kind

### 10.3 `.env.example` Policy

- All variables documented with safe placeholder values
- All placeholder values start with `CHANGE_ME_` to make it obvious they are not real
- `.env` is in `.gitignore` — enforced by pre-commit hook

### 10.4 JWT Secret Rotation Procedure

Rotating `JWT_SECRET_KEY` invalidates all active sessions:

1. Notify IDS team of upcoming rotation (5-minute warning)
2. Update `JWT_SECRET_KEY` in production environment
3. Restart API container (new secret takes effect)
4. All existing sessions invalidated — users must re-login
5. V2 improvement: dual-key rotation with 1-hour overlap period

---

## 11. Audit Logging

### 11.1 Mandatory Audit Events

All of the following actions **always** create an `audit_logs` record — no exceptions:

#### Authentication
- `login_success` — user_id, role, org_id, ip_address
- `login_failed` — attempted email (not password), ip_address
- `logout` — user_id
- `logout_all` — user_id, count of revoked sessions
- `password_changed` — user_id
- `mfa_enabled` / `mfa_disabled` — user_id (V2)

#### User Management
- `user_created` — new user_id, role, org_id, creating_admin_id
- `user_deactivated` — user_id, deactivating_admin_id
- `user_reactivated` — user_id
- `user_role_changed` — user_id, old_role, new_role

#### RFQ Lifecycle (every status transition)
- `rfq_created`, `rfq_submitted`, `rfq_in_review`, `rfq_assigned`, `rfq_quoted`, `rfq_converted`, `rfq_cancelled`

#### Quote Lifecycle (every status transition)
- `quote_created`, `quote_pending_approval`, `quote_approved`, `quote_returned_to_draft`, `quote_sent`, `quote_accepted`, `quote_rejected`, `quote_expired`, `quote_cancelled`
- `quote_accepted` additionally records: `accepted_by`, `acceptance_ip` (commercial binding event)

#### Order Lifecycle (every status transition)
- `order_created`, `order_confirmed`, `order_processing`, `order_partially_shipped`, `order_shipped`, `order_delivered`, `order_cancelled`

#### Compliance
- `compliance_doc_uploaded` — document_id, org_id, uploaded_by
- `compliance_doc_downloaded` — document_id, org_id, downloaded_by, ip_address
- `compliance_doc_reviewed` — document_id, reviewed_by
- `compliance_expiry_alert_sent` — document_id, recipients
- `compliance_doc_expired` — document_id
- `compliance_doc_archived` — document_id

#### AI
- `ai_extraction_accepted`, `ai_extraction_rejected` — interaction_id, user_id
- `ai_draft_accepted`, `ai_draft_modified`, `ai_draft_rejected` — interaction_id, user_id

#### Security Events
- `tenant_isolation_violation_attempt` — user_id, org_id, attempted_entity_id — CRITICAL
- `unauthorized_access_attempt` — user_id (if authenticated), endpoint, ip_address

### 11.2 Audit Log Integrity

- `audit_logs` rows are **never modified or deleted** by application code
- No FK constraints on `actor_user_id` or `organization_id` — log persists even after entity deletion
- Application code has no `UPDATE audit_logs` or `DELETE FROM audit_logs` statements — enforced by code review
- V2: PostgreSQL row-level security to prevent even admin-level DB deletion

### 11.3 What Is Never Logged

- Passwords (plain or hashed)
- JWT tokens (access or refresh)
- `mfa_secret`
- `cost_price`, `gross_margin`, `unit_cost`, `line_margin` (financial confidentiality)
- Supplier names or pricing
- API keys
- Customer personal data beyond what is necessary for audit context

The `_drop_sensitive_fields` structlog processor automatically strips sensitive keys from all structured log output.

---

## 12. Data Privacy & GDPR Alignment

### 12.1 Principles

IDS SupplyOS handles B2B corporate data (procurement records, compliance documents). Personal data is limited to:
- User names, email addresses, phone numbers, job titles
- Login activity (last_login_at, IP addresses in audit logs)
- Document download history (in audit logs)

### 12.2 Rights Supported

| Right | Mechanism |
|---|---|
| Right to access | Customer can view all their data in the portal. IDS_ADMIN can trigger CSV export. |
| Right to portability | Data export (CSV + file archive) triggered by IDS_ADMIN. Processed as background job. |
| Right to rectification | Users can update their own profile. IDS_ADMIN can update user records. |
| Right to erasure | **Partial** — commercial records (quotes, orders) cannot be erased (legal obligation). User PII can be anonymised: `email → deleted_{uuid}@deleted.ids`, names → `[Supprimé]`. |
| Right to object | Not applicable — no marketing processing. |

### 12.3 Data Minimisation

- Only data required for the platform's purpose is collected
- `avatar_url` is optional
- `phone` is optional on user accounts
- IP addresses in audit logs retained for 5 years (security requirement)

### 12.4 Data Retention

| Data Category | Retention | Erasure |
|---|---|---|
| Commercial records (RFQs, quotes, orders) | Indefinite | Cannot erase — commercial audit |
| Compliance documents | 7 years minimum | Cannot erase — regulatory |
| Audit logs | 5 years minimum | Cannot erase — security |
| User sessions | 90 days from expiry | Nightly purge |
| Notifications | 90 days from read | Nightly purge |
| User PII (after erasure request) | Anonymised | Replace with placeholder values |

---

## 13. Backup & Recovery Security

### 13.1 Database Backups

**MVP (single server):**
```bash
# Daily backup — cron at 02:00 Africa/Tunis
pg_dump -Fc ids_supplyos | gzip > /backups/ids_supplyos_$(date +%Y%m%d).dump.gz
```

- Retention: 30 days of daily backups
- Stored on a separate volume (not on the same disk as the database)
- V2: encrypted backup with GPG and offsite storage (S3 compatible)

**Backup contains sensitive data — encryption is mandatory for offsite storage:**
```bash
gpg --recipient ids-backup-key --encrypt backup.dump.gz
```

### 13.2 Object Storage Backups

MinIO objects are backed up via `mc mirror` to a separate bucket or cloud provider:
```bash
mc mirror minio/ids-documents s3/ids-supplyos-backup/documents
```

### 13.3 Restore Procedure

```bash
# 1. Stop API and worker containers
docker compose stop api worker

# 2. Restore database
gunzip backup.dump.gz
pg_restore -d ids_supplyos -Fc backup.dump

# 3. Run any pending migrations
alembic upgrade head

# 4. Restart services
docker compose start api worker
```

### 13.4 Backup Access Control

- Backup files readable only by the `ids` service user
- Offsite backup credentials stored in secrets manager (not in scripts)
- Backup restore tested monthly (V2 — documented runbook in `infra/scripts/restore.sh`)

---

## Implementation Status (Milestone 4 — 2026-07-29)

All security controls described in this document have been implemented in the backend:

| Control | Implementation | Status |
|---|---|---|
| bcrypt password hashing (cost 12) | `app/core/security.py: hash_password()` | ✅ |
| JWT access + refresh tokens (HS256) | `app/core/security.py: create_access_token/refresh_token()` | ✅ |
| httpOnly cookie delivery | `app/interfaces/routers/auth.py: _set_auth_cookies()` | ✅ |
| CSRF double-submit | `app/core/dependencies.py: verify_csrf()` | ✅ |
| Refresh token rotation | `app/application/services/auth_service.py: refresh()` | ✅ |
| Session hashing (SHA-256) | `app/infrastructure/database/repositories/user_repository.py` | ✅ |
| Server-side session revocation | `UserSessionRepository.revoke_session() / revoke_all()` | ✅ |
| RBAC permission enforcement | `app/core/permissions.py + app/core/dependencies.py` | ✅ |
| Tenant isolation helper | `app/core/dependencies.py: verify_org_access()` | ✅ |
| Cost/margin field exclusion | `UserPublicSchema` (no internal fields) | ✅ |
| Audit logging (login/logout/password_change) | `app/application/services/auth_service.py` | ✅ |
| Login failure logging | `AuthService.login()` — logs email + IP, never password | ✅ |
| Password change: revokes all sessions | `AuthService.change_password()` | ✅ |
| Rate limiting (Nginx) | `infra/nginx/nginx.prod.conf` | ✅ |
| Rate limiting (in-process, V2) | Placeholder in `app/main.py` | 📋 V2 |
| MFA enforcement | Architecture in place; enforcement deferred | 📋 V2 |

### New Endpoints (Milestone 4)

| Endpoint | Auth | Description |
|---|---|---|
| `POST /api/v1/auth/login` | No | Email + password → tokens + cookies |
| `POST /api/v1/auth/refresh` | Refresh token | Rotate session |
| `POST /api/v1/auth/logout` | Yes | Revoke current session |
| `POST /api/v1/auth/logout-all` | Yes | Revoke all sessions |
| `GET /api/v1/auth/me` | Yes | Current user + permissions |
| `POST /api/v1/auth/change-password` | Yes | Change own password (revokes all sessions) |
| `POST /api/v1/auth/register` | Yes (IDS_ADMIN) | Create new user |

---

## 14. Production Security Checklist

Before each production release, verify:

### Secrets
- [ ] `APP_SECRET_KEY` ≥ 32 random bytes, unique to production
- [ ] `JWT_SECRET_KEY` ≥ 64 random bytes, unique to production
- [ ] `POSTGRES_PASSWORD` complex and unique
- [ ] `STORAGE_SECRET_KEY` complex and unique
- [ ] `OPENAI_API_KEY` valid and quota-monitored
- [ ] No `CHANGE_ME_` values in any environment variable
- [ ] `.env` not committed to git

### Auth & Session
- [ ] `COOKIE_SECURE=true`
- [ ] `COOKIE_SAMESITE=lax`
- [ ] `APP_DEBUG=false`
- [ ] `APP_ENV=production`

### Network
- [ ] TLS certificate valid and auto-renewing (Certbot)
- [ ] `ALLOWED_ORIGINS` restricted to production domain only
- [ ] Nginx rate limiting active on `/auth/login` and `/api/*`
- [ ] All internal services (Redis, PostgreSQL, MinIO) not exposed to internet
- [ ] Firewall: only ports 80 and 443 open to internet

### Storage
- [ ] All MinIO buckets are private (`mc anonymous set none`)
- [ ] Object storage is not publicly accessible
- [ ] Backup encryption configured

### Monitoring
- [ ] `SENTRY_DSN` configured with PII scrubbing enabled
- [ ] Health endpoints `/health` and `/ready` responding
- [ ] Log level set to `INFO` (not `DEBUG`)
- [ ] Alert on login failure rate > 50/minute from single IP

### Code
- [ ] Integration tests `test_tenant_isolation.py` passing
- [ ] Integration tests `test_quote_internal_data.py` passing
- [ ] `ruff` linting passing with no errors
- [ ] `mypy --strict` passing

### Database
- [ ] Latest migrations applied (`alembic current` shows head)
- [ ] Database backup verified (recent backup exists and restore tested)
