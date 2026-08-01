# IDS SupplyOS — REST API Specification

> **Version:** 2.2
> **Status:** Design reference. Auth (M4), Org/Users/CRM (M5), Catalogue (M6), Documents (M7) fully implemented.
> **Created:** 2026-07-28
> **Last Updated:** 2026-07-29

### Implementation Status (Milestone 13) — Notifications

Notification endpoints implemented and tested:

| Endpoint | Method | Auth | Notes |
|---|---|---|---|
| `/api/v1/notifications` | GET | Any auth | Paginated; unread_only=true filter |
| `/api/v1/notifications/unread-count` | GET | Any auth | Fast badge count |
| `/api/v1/notifications/{id}/read` | POST | Any auth | Mark one as read; 404 if wrong user |
| `/api/v1/notifications/read-all` | POST | Any auth | Mark all as read; returns count |

**Notification types:** `rfq_submitted`, `quote_sent`, `quote_accepted`, `quote_rejected`, `compliance_expiring`, `compliance_expired`, `low_stock`, `order_confirmed`, `order_shipped`, `task_assigned`, `welcome`

**Tenant isolation:** Users can only access their own notifications (user_id from JWT — never a query parameter)

**Email dispatch:** Asynchronous via Celery `email` queue. SMTP adapter (aiosmtplib) connects to configured SMTP server. MemoryEmailAdapter for tests.

**Scheduled tasks:**
- `check_compliance_expiry` — daily 07:00 Africa/Tunis
- `check_low_stock_alerts` — daily 07:30 Africa/Tunis

### Implementation Status (Milestone 12) — Managed Inventory

Inventory endpoints implemented and tested:

| Endpoint | Method | Auth | Notes |
|---|---|---|---|
| `/api/v1/inventory/locations` | POST | INVENTORY_MANAGE | Create stock location |
| `/api/v1/inventory/locations` | GET | INVENTORY_READ | List locations (site/status filter) |
| `/api/v1/inventory/locations/{id}` | GET | INVENTORY_READ | Get location |
| `/api/v1/inventory/locations/{id}` | PATCH | INVENTORY_MANAGE | Update location |
| `/api/v1/inventory/items` | POST | INVENTORY_MANAGE | Add product; unique per location |
| `/api/v1/inventory/items` | GET | INVENTORY_READ | List items with computed fields |
| `/api/v1/inventory/items/{id}` | GET | INVENTORY_READ | Item with is_low_stock, qty_to_reorder |
| `/api/v1/inventory/items/{id}` | PATCH | INVENTORY_MANAGE | Update min/max/reorder |
| `/api/v1/inventory/items/{id}/count` | POST | INVENTORY_MANAGE | Physical stock count |
| `/api/v1/inventory/items/{id}/consume` | POST | INVENTORY_MANAGE | Record consumption/return |
| `/api/v1/inventory/items/{id}/events` | GET | INVENTORY_READ | Consumption history |
| `/api/v1/inventory/low-stock` | GET | INVENTORY_READ | All low-stock items |
| `/api/v1/inventory/replenish` | POST | INVENTORY_MANAGE | Generate restock recommendation |
| `/api/v1/inventory/replenishment-orders` | GET | INVENTORY_READ | List recommendations |
| `/api/v1/inventory/replenishment-orders/{id}` | GET | INVENTORY_READ | Get recommendation |

**Inventory rules:**
- `current_quantity >= 0` (enforced; negative stock raises 422)
- `min_quantity <= max_quantity` (enforced)
- One product per location (409 if duplicate)
- `is_low_stock = current_quantity <= reorder_point` (or min_quantity if no reorder_point)
- `quantity_to_reorder = max_quantity - current_quantity` (or reorder_quantity if set)

**Consumption event types:** `consumption` | `adjustment` | `count_correction` | `return`

**Who has INVENTORY_MANAGE:** IDS_ADMIN/MANAGER/WAREHOUSE + CUSTOMER_MAINTENANCE

### Implementation Status (Milestone 11) — Compliance Module

Compliance endpoints implemented and tested:

| Endpoint | Method | Auth | Notes |
|---|---|---|---|
| `/api/v1/compliance/assets` | POST | COMPLIANCE_WRITE | Create asset |
| `/api/v1/compliance/assets` | GET | COMPLIANCE_READ | List assets (org-scoped) |
| `/api/v1/compliance/assets/{id}` | GET | COMPLIANCE_READ | Get asset |
| `/api/v1/compliance/assets/{id}` | PATCH | COMPLIANCE_WRITE | Update asset |
| `/api/v1/compliance/items` | POST | COMPLIANCE_WRITE | Create compliance item |
| `/api/v1/compliance/items` | GET | COMPLIANCE_READ | List items (filterable) |
| `/api/v1/compliance/items/{id}` | GET | COMPLIANCE_READ | Get item with computed expiry |
| `/api/v1/compliance/items/{id}` | PATCH | COMPLIANCE_WRITE | Update item |
| `/api/v1/compliance/items/{id}/link-doc` | POST | COMPLIANCE_WRITE | Link uploaded document |
| `/api/v1/compliance/items/{id}/archive` | POST | COMPLIANCE_MANAGE | Archive item (IDS only) |
| `/api/v1/compliance/items/{id}/events` | GET | COMPLIANCE_READ | List events |
| `/api/v1/compliance/items/{id}/events` | POST | COMPLIANCE_WRITE | Create event/reminder |
| `/api/v1/compliance/events/{id}/complete` | POST | COMPLIANCE_WRITE | Mark event completed |
| `/api/v1/compliance/expiry` | GET | COMPLIANCE_READ | Expiry dashboard (30/60/90 day windows) |
| `/api/v1/compliance/expiring` | GET | COMPLIANCE_READ | Flat expiring items list |
| `/api/v1/compliance/audit-pack` | GET | COMPLIANCE_READ | Audit-pack metadata dossier |

**Who can do what:**
| Role | READ | WRITE | MANAGE |
|---|---|---|---|
| CUSTOMER_HSE | ✅ | ✅ | ❌ |
| CUSTOMER_BUYER/APPROVER/MAINTENANCE | ✅ | ❌ | ❌ |
| IDS_ENGINEER | ✅ | ✅ | ✅ |
| IDS_MANAGER/ADMIN | ✅ | ✅ | ✅ |
| IDS_SUPPORT | ✅ | ❌ | ❌ |

**Security guarantees:**
- `document_file_key` never in response (only `has_document` + `document_file_name`)
- Tenant isolation on all mutations and reads for customer roles
- Expiry windows are exclusive: item in 30-day does not appear in 60-day
- Archived items excluded from audit-pack

### Implementation Status (Milestone 10) — Order Tracking

Order endpoints implemented and tested:

| Endpoint | Method | Auth | Notes |
|---|---|---|---|
| `/api/v1/orders/from-quote` | POST | ORDER_MANAGE | IDS only; idempotent (409 if duplicate) |
| `/api/v1/orders` | GET | ORDER_READ_OWN/ALL | Customer: own org; IDS: filter by status/org/erp |
| `/api/v1/orders/{id}` | GET | ORDER_READ_OWN/ALL | Customer: safe schema (events/docs filtered) |
| `/api/v1/orders/{id}/status` | POST | ORDER_MANAGE | IDS only; state machine; appends timeline event |
| `/api/v1/orders/{id}/erp-reference` | POST | ORDER_MANAGE | IDS/Celery only; ERP sync hook |
| `/api/v1/orders/{id}/documents` | POST | ORDER_MANAGE | Delivery note/invoice attachment |

**Status machine:**
```
PENDING → CONFIRMED → PROCESSING → PARTIALLY_SHIPPED → SHIPPED → DELIVERED
  ↓           ↓           ↓                                ↓
CANCELLED  CANCELLED  CANCELLED                         DELIVERED
```

**Security guarantees:**
- `internal_notes`, `erp_order_id`, `erp_synced_at`, `erp_sync_status`, `managed_by` never in customer responses
- `OrderEvent.is_customer_visible=False` filtered from customer timeline
- `OrderDocument.is_customer_visible=False` filtered from customer document list
- Customers cannot modify orders (read-only)
- Idempotency: one quote → at most one order (409 Conflict if duplicate)

**ERP integration (future-ready):**
- `erp_order_id` — external Odoo/SAP reference (nullable)
- `erp_synced_at` — last successful sync timestamp
- `erp_sync_status` — pending | synced | failed
- Set via `POST /orders/{id}/erp-reference` by Celery tasks or IDS admin

### Implementation Status (Milestone 9) — Quote Workflow

Quote endpoints implemented and tested:

| Endpoint | Method | Auth | Notes |
|---|---|---|---|
| `/api/v1/quotes` | POST | QUOTE_CREATE | IDS only; optional lines at creation |
| `/api/v1/quotes` | GET | QUOTE_READ_OWN/ALL | Customer: own org; IDS: filter by status/org/rfq |
| `/api/v1/quotes/{id}` | GET | QUOTE_READ_OWN/ALL | IDS: gets internal fields; customer: safe schema |
| `/api/v1/quotes/{id}` | PATCH | QUOTE_CREATE | IDS only; DRAFT metadata only |
| `/api/v1/quotes/{id}/lines` | PUT | QUOTE_CREATE | Full-replace items; recalculates totals |
| `/api/v1/quotes/{id}/submit-approval` | POST | QUOTE_CREATE | DRAFT → PENDING_INTERNAL_APPROVAL |
| `/api/v1/quotes/{id}/approve` | POST | QUOTE_APPROVE | IDS_MANAGER+ only |
| `/api/v1/quotes/{id}/send` | POST | QUOTE_SEND | Generates PDF; sets expires_at |
| `/api/v1/quotes/{id}/accept` | POST | QUOTE_ACCEPT | Customer only (human-in-the-loop); creates Order |
| `/api/v1/quotes/{id}/reject` | POST | QUOTE_ACCEPT | Customer only; stores rejection_reason |
| `/api/v1/quotes/{id}/expire` | POST | QUOTE_SEND | IDS only; SENT → EXPIRED |
| `/api/v1/quotes/{id}/cancel` | POST | QUOTE_CREATE | IDS only; any non-terminal → CANCELLED |

**Status machine:**
```
DRAFT → PENDING_INTERNAL_APPROVAL ←→ DRAFT
  ↓                 ↓
CANCELLED        APPROVED → CANCELLED
                    ↓
                  SENT → ACCEPTED (→ Order created)
                    ↓      ↓         ↓
                REJECTED EXPIRED CANCELLED
```

**Security guarantees:**
- `total_cost`, `gross_margin`, `unit_cost`, `line_margin` never in customer responses (structural)
- `internal_notes`, `ai_draft_data`, `acceptance_ip` never in customer responses
- IDS cannot accept quotes on behalf of customer (human-in-the-loop enforced in service)
- Cost/margin never in audit log after_state

### Implementation Status (Milestone 8) — RFQ Workflow

RFQ endpoints implemented and tested:

| Endpoint | Method | Auth | Notes |
|---|---|---|---|
| `/api/v1/rfqs` | POST | RFQ_CREATE | Create draft; optional items at creation |
| `/api/v1/rfqs` | GET | RFQ_READ_OWN / RFQ_READ_ALL | Paginated; IDS: filter by status/org/assignee |
| `/api/v1/rfqs/{id}` | GET | RFQ_READ_OWN / RFQ_READ_ALL | Full detail; IDS gets internal_notes |
| `/api/v1/rfqs/{id}` | PATCH | RFQ_CREATE | Update DRAFT metadata only |
| `/api/v1/rfqs/{id}/items` | PUT | RFQ_CREATE | Full-replace items (DRAFT only) |
| `/api/v1/rfqs/{id}/submit` | POST | RFQ_CREATE | Validates ≥1 item; sets submitted_at |
| `/api/v1/rfqs/{id}/cancel` | POST | RFQ_CREATE / RFQ_MANAGE | Customer: DRAFT only; IDS: any non-terminal |
| `/api/v1/rfqs/{id}/assign` | POST | RFQ_REVIEW | IDS only; assign/unassign sales rep |
| `/api/v1/rfqs/{id}/status` | POST | RFQ_REVIEW | IDS only; validated state machine transitions |
| `/api/v1/rfqs/{id}/documents` | POST | RFQ_CREATE / RFQ_REVIEW | Attach document metadata to RFQ |

**Security guarantees verified by tests:**
- `internal_notes` and `ai_extraction_data` never in customer responses
- Customers can only access their own org's RFQs
- Status machine rejects invalid transitions with 422
- Customers cannot assign RFQs or update status
- Customers can only cancel DRAFT RFQs

**Status machine:**
```
DRAFT → SUBMITTED → IN_REVIEW → QUOTED → CONVERTED
  ↓          ↓           ↓         ↓
CANCELLED  CANCELLED   CANCELLED  CANCELLED
```

### Implementation Status (Milestone 7) — Documents

File/document management endpoints implemented and tested:

| Endpoint | Method | Status | Permissions | Notes |
|---|---|---|---|---|
| `/api/v1/documents/upload` | POST | ✅ | DOCUMENTS_WRITE | Multipart; 25 MB max; MIME allowlist |
| `/api/v1/documents/product/{id}` | GET | ✅ | DOCUMENTS_READ | Customer: no internal docs |
| `/api/v1/documents/org/{id}` | GET | ✅ | DOCUMENTS_READ | Tenant-scoped for customers |
| `/api/v1/documents/` | GET | ✅ | DOCUMENTS_MANAGE | IDS internal: all docs with filters |
| `/api/v1/documents/{id}` | GET | ✅ | DOCUMENTS_READ | is_internal check + tenant check |
| `/api/v1/documents/{id}/download-url` | GET | ✅ | DOCUMENTS_READ | Pre-signed URL, 15 min TTL |
| `/api/v1/documents/{id}/archive` | POST | ✅ | DOCUMENTS_MANAGE | IDS only; soft-delete record |
| `/api/v1/documents/files/{file_id}` | DELETE | ✅ | DOCUMENTS_MANAGE | Purge bytes from storage |

**Security guarantees verified by tests:**
- Raw `bucket` + `storage_key` never in any API response
- Cross-tenant access returns 403
- `is_internal=True` documents inaccessible to customer roles
- Customers cannot archive or purge

### Implementation Status (Milestone 5)

Account management endpoints implemented and tested:

| Endpoint Group | Status | Notes |
|---|---|---|
| `GET/POST /api/v1/organizations` | ✅ | IDS internal; CUSTOMER_ADMIN reads own org via `GET /{id}` |
| `GET/PATCH /api/v1/organizations/{id}` | ✅ | Customer role: tenant check via `verify_org_access` |
| `POST /api/v1/organizations/{id}/deactivate|reactivate` | ✅ | org:manage only |
| `GET/POST /api/v1/organizations/{id}/sites` | ✅ | Tenant-scoped for customers |
| `GET/PATCH /api/v1/organizations/{id}/sites/{sid}` | ✅ | |
| `POST .../sites/{sid}/deactivate` | ✅ | |
| `GET/POST /api/v1/users` | ✅ | Role-assignment permission enforced |
| `GET/PATCH /api/v1/users/{id}` | ✅ | Tenant-scoped for customers |
| `POST /api/v1/users/{id}/deactivate|reactivate` | ✅ | Revokes sessions on deactivate |
| `GET/POST /api/v1/crm/activities` | ✅ | IDS internal only (crm:read/write) |
| `GET/PATCH /api/v1/crm/activities/{id}` | ✅ | |
| `POST /api/v1/crm/activities/{id}/complete-follow-up` | ✅ | |
| `GET /api/v1/crm/follow-ups/overdue` | ✅ | |

### Implementation Status (Milestone 4)

Auth endpoints implemented and tested:

| Endpoint | Status | Notes |
|---|---|---|
| `POST /api/v1/auth/login` | ✅ Implemented | Sets httpOnly cookies + returns body token |
| `POST /api/v1/auth/refresh` | ✅ Implemented | Rotates session (old token revoked) |
| `POST /api/v1/auth/logout` | ✅ Implemented | Revokes current session, clears cookies |
| `POST /api/v1/auth/logout-all` | ✅ Implemented | Revokes all sessions |
| `GET /api/v1/auth/me` | ✅ Implemented | Returns UserPublicSchema + permissions list |
| `POST /api/v1/auth/change-password` | ✅ Implemented | Revokes all sessions after success |
| `POST /api/v1/auth/register` | ✅ Implemented | IDS_ADMIN only; hashes password |

Auth dependency usage in other endpoints (Milestone 4+):

```python
from app.core.dependencies import AuthUser, require_permission, require_ids_internal, verify_org_access
from app.core.permissions import Permission

@router.get("/rfqs/{id}")
async def get_rfq(
    id: UUID,
    user: AuthUser,   # ensures authenticated
    _: None = Depends(require_permission(Permission.RFQ_READ_OWN)),
    session: DbSession,
) -> RFQResponse:
    rfq = await rfq_repo.get_by_id(id)
    verify_org_access(user, rfq.organization_id)  # tenant isolation
    return RFQResponse.model_validate(rfq)
```
> **Base URL (dev):** `http://localhost:8000`
> **Base URL (prod):** `https://api.ids-supplyos.tn`

---

## Table of Contents

1. [API Conventions](#1-api-conventions)
2. [Authentication Endpoints](#2-authentication-endpoints)
3. [Current User & Session Endpoints](#3-current-user--session-endpoints)
4. [Organization & Site Endpoints](#4-organization--site-endpoints)
5. [User Management Endpoints](#5-user-management-endpoints)
6. [Product Catalogue Endpoints](#6-product-catalogue-endpoints)
7. [Product Document Endpoints](#7-product-document-endpoints)
8. [File Upload & Download Endpoints](#8-file-upload--download-endpoints)
9. [RFQ Endpoints](#9-rfq-endpoints)
10. [Quote Endpoints](#10-quote-endpoints)
11. [Order Endpoints](#11-order-endpoints)
12. [CRM Activity Endpoints](#12-crm-activity-endpoints)
13. [Compliance Endpoints](#13-compliance-endpoints)
14. [Managed Inventory Endpoints](#14-managed-inventory-endpoints)
15. [Notification Endpoints](#15-notification-endpoints)
16. [Dashboard & Analytics Endpoints](#16-dashboard--analytics-endpoints)
17. [AI Endpoints (V2)](#17-ai-endpoints-v2)
18. [Audit Log Endpoints](#18-audit-log-endpoints)
19. [Webhook & Integration Placeholders](#19-webhook--integration-placeholders)
20. [Error Codes Reference](#20-error-codes-reference)
21. [Pagination, Filtering & Search](#21-pagination-filtering--search)
22. [Authorization Matrix](#22-authorization-matrix)
23. [Idempotency Rules](#23-idempotency-rules)

---

## 1. API Conventions

### Base Path
All API endpoints are under `/api/v1/`. Health endpoints are at root.

```
Health:   GET /health
          GET /ready
API:      GET /api/v1/rfqs
          POST /api/v1/rfqs/{id}/submit
OpenAPI:  GET /api/v1/openapi.json
Docs:     GET /api/v1/docs
```

### HTTP Methods

| Method | Semantics |
|---|---|
| `GET` | Read-only. Safe, idempotent. No request body. |
| `POST` | Create a new resource, or trigger a state-changing action. |
| `PATCH` | Partial update of a resource's mutable non-status fields. |
| `DELETE` | Hard-delete (restricted to admin, non-business records only). |
| `PUT` | Not used except where explicitly noted. |

**Status lifecycle transitions use dedicated action endpoints** — never `PATCH { "status": "..." }`:

```
POST /api/v1/rfqs/{id}/submit
POST /api/v1/rfqs/{id}/cancel
POST /api/v1/quotes/{id}/submit-for-approval
POST /api/v1/quotes/{id}/approve
POST /api/v1/quotes/{id}/return-to-draft
POST /api/v1/quotes/{id}/send
POST /api/v1/quotes/{id}/accept
POST /api/v1/quotes/{id}/reject
POST /api/v1/orders/{id}/confirm
POST /api/v1/orders/{id}/process
POST /api/v1/orders/{id}/ship
POST /api/v1/orders/{id}/mark-partial
POST /api/v1/orders/{id}/deliver
POST /api/v1/orders/{id}/cancel
```

### Authentication

**Option A — Cookie-based (browsers):**
httpOnly cookies are set automatically on login:
- `ids_access` — JWT access token (30 min)
- `ids_refresh` — refresh token (7 days)
- `ids_csrf` — CSRF token (JS-readable)

Write operations require the `X-CSRF-Token` header matching the `ids_csrf` cookie value.

**Option B — Bearer token (API clients, mobile):**
```
Authorization: Bearer <access_token>
```
Bearer auth does not require CSRF.

### Request Headers

| Header | When Required | Value |
|---|---|---|
| `Content-Type` | All POST/PATCH bodies | `application/json` |
| `X-CSRF-Token` | Cookie-auth write requests | Value from `ids_csrf` cookie |
| `X-Request-ID` | Optional (generated if absent) | UUID v4 — for client-side correlation |
| `Idempotency-Key` | Quote/Order creation | UUID v4 — see §23 |

### Response Headers

| Header | Always Present | Value |
|---|---|---|
| `X-Request-ID` | Yes | UUID v4 for this request |
| `Content-Type` | Yes | `application/json` |

### Timestamps

All timestamps are ISO 8601 with UTC timezone:
```
"2026-07-28T14:32:00Z"
```

Displayed in Africa/Tunis (UTC+1) on the frontend.

### IDs

UUIDs as lowercase hyphenated strings:
```
"id": "550e8400-e29b-41d4-a716-446655440000"
```

### Pagination Response Shape

All list endpoints return:
```json
{
  "items": [...],
  "page": 1,
  "page_size": 25,
  "total": 142
}
```

### Error Response Shape

```json
{
  "error": {
    "code": "BUSINESS_RULE_VIOLATION",
    "message": "Ce devis ne peut pas être soumis dans son état actuel.",
    "details": {
      "current_status": "accepted",
      "attempted_transition": "submit"
    },
    "request_id": "550e8400-e29b-41d4-a716-446655440000"
  }
}
```

### Schema Variants — Internal vs Customer

Endpoints return different schema variants based on the caller's role:

| Schema Variant | Used When | Excluded Fields |
|---|---|---|
| `*CustomerSchema` | Caller has customer role | `cost_price`, `gross_margin`, `unit_cost`, `line_margin`, `internal_notes`, `supplier_id`, `supplier_sku`, `total_cost` |
| `*InternalSchema` | Caller has IDS internal role + `quote:read:internal` | All fields included |

This is enforced at the Pydantic serializer layer AND verified in integration tests.

---

## 2. Authentication Endpoints

### `POST /api/v1/auth/login`

**Purpose:** Authenticate with email and password. Returns access token and sets httpOnly cookies.

**Auth required:** No

**Rate limit:** 10 requests/minute per IP

**Request body:**
```json
{
  "email": "mohamed.ayari@ids.tn",
  "password": "SecurePass1!"
}
```

**Response `200`:**
```json
{
  "token_type": "bearer",
  "access_token": "eyJ...",
  "expires_in": 1800
}
```

**Cookies set:** `ids_access`, `ids_refresh`, `ids_csrf`

**Errors:**
| Code | HTTP | Condition |
|---|---|---|
| `AUTHENTICATION_FAILED` | 401 | Wrong email or password (no hint which) |
| `AUTHENTICATION_FAILED` | 401 | Account is deactivated |
| `RATE_LIMIT_EXCEEDED` | 429 | Too many attempts |
| `VALIDATION_ERROR` | 422 | Malformed request body |

---

### `POST /api/v1/auth/refresh`

**Purpose:** Exchange a valid refresh token for a new access token. Refresh token rotates on each call.

**Auth required:** No (refresh token from cookie or body)

**Rate limit:** 20 requests/minute per IP

**Request body (optional — for API clients):**
```json
{ "refresh_token": "eyJ..." }
```

**Cookies used:** `ids_refresh` (preferred over body)

**Response `200`:** Same as login.

**Errors:**
| Code | HTTP | Condition |
|---|---|---|
| `AUTHENTICATION_FAILED` | 401 | Refresh token invalid, expired, or revoked |

---

### `POST /api/v1/auth/logout`

**Purpose:** Revoke the current session. Clears all auth cookies.

**Auth required:** Yes (any authenticated user)

**Request body:** None

**Response `204`:** No content.

**Side effects:** Refresh token hash is revoked in `user_sessions`. Subsequent refresh attempts with the same token return 401.

---

### `POST /api/v1/auth/logout-all`

**Purpose:** Revoke all active sessions for the current user (e.g. after password change).

**Auth required:** Yes

**Response `204`:** No content.

---

### `POST /api/v1/auth/change-password`

**Purpose:** Change own password. Revokes all sessions after success.

**Auth required:** Yes

**Request body:**
```json
{
  "current_password": "OldPass1!",
  "new_password": "NewSecure2!"
}
```

**Response `204`:** No content.

**Errors:**
| Code | HTTP | Condition |
|---|---|---|
| `AUTHENTICATION_FAILED` | 401 | Current password incorrect |
| `VALIDATION_ERROR` | 422 | New password too weak (< 8 chars, no uppercase, no digit) |

---

## 3. Current User & Session Endpoints

### `GET /api/v1/auth/me`

**Purpose:** Return the authenticated user's profile and permission set.

**Auth required:** Yes

**Response `200`:**
```json
{
  "user": {
    "id": "uuid",
    "email": "sana.belhaj@sfax-petro.tn",
    "first_name": "Sana",
    "last_name": "Belhaj",
    "full_name": "Sana Belhaj",
    "role": "CUSTOMER_HSE",
    "organization_id": "uuid",
    "organization_name": "Sfax Petrochemical",
    "site_id": null,
    "job_title": "HSE Officer",
    "phone": "+216 74 ...",
    "is_active": true,
    "is_email_verified": true,
    "preferred_language": "fr",
    "avatar_url": null,
    "last_login_at": "2026-07-28T08:00:00Z",
    "created_at": "2026-01-15T09:00:00Z"
  },
  "permissions": [
    "catalogue:read",
    "compliance:read",
    "order:read:own",
    "rfq:read:own",
    "dashboard:read"
  ]
}
```

**Never returned:** `hashed_password`, `mfa_secret`, `refresh_token_hash`

---

### `PATCH /api/v1/auth/me`

**Purpose:** Update own profile (name, phone, job title, preferred language).

**Auth required:** Yes

**Request body (all fields optional):**
```json
{
  "first_name": "Sana",
  "last_name": "Belhaj",
  "phone": "+216 74 000000",
  "job_title": "Responsable HSE",
  "preferred_language": "fr"
}
```

**Fields user cannot self-update:** `email`, `role`, `organization_id`, `is_active`

**Response `200`:** Updated `UserPublicSchema`

---

## 4. Organization & Site Endpoints

### `GET /api/v1/organizations`

**Purpose:** List all customer organizations.

**Auth required:** Yes | **Permission:** `org:read`

**IDS internal:** Returns all organizations with pagination.
**Customer users:** Returns only their own organization (single-item list).

**Query params:** `page`, `page_size`, `q` (name search), `is_active`, `industry`

**Response `200`:**
```json
{
  "items": [
    {
      "id": "uuid",
      "name": "Sfax Petrochemical",
      "slug": "sfax-petrochemical",
      "tax_id": "1234567A/P/M/000",
      "industry": "Pétrochimie",
      "country": "TN",
      "city": "Sfax",
      "address": "Zone industrielle Thyna, Sfax",
      "phone": "+216 74 000000",
      "website": "https://sfax-petro.tn",
      "is_active": true,
      "assigned_sales_rep": {
        "id": "uuid",
        "full_name": "Mohamed Ayari",
        "email": "m.ayari@ids.tn"
      },
      "site_count": 2,
      "created_at": "2026-01-15T09:00:00Z"
    }
  ],
  "page": 1,
  "page_size": 25,
  "total": 47
}
```

**Note:** `notes` field excluded from response (IDS internal only — visible in detail endpoint for IDS roles).

---

### `POST /api/v1/organizations`

**Purpose:** Create a new customer organization.

**Auth required:** Yes | **Permission:** `org:manage`

**Request body:**
```json
{
  "name": "Sfax Petrochemical",
  "tax_id": "1234567A/P/M/000",
  "industry": "Pétrochimie",
  "country": "TN",
  "city": "Sfax",
  "address": "Zone industrielle Thyna",
  "postal_code": "3000",
  "phone": "+216 74 000000",
  "website": "https://sfax-petro.tn",
  "assigned_sales_rep_id": "uuid",
  "notes": "Grand compte — secteur pétrolier"
}
```

**Response `201`:** Full organization object (IDS internal schema including `notes`).

**Errors:**
| Code | HTTP | Condition |
|---|---|---|
| `ALREADY_EXISTS` | 409 | Slug or tax_id already used |
| `NOT_FOUND` | 404 | `assigned_sales_rep_id` does not exist or is not an IDS user |

---

### `GET /api/v1/organizations/{id}`

**Purpose:** Get a single organization's full details.

**Auth required:** Yes | **Permission:** `org:read`

**Tenant check:** Customer users → only their own `organization_id` permitted.

**Response `200`:** Full organization detail including `sites` array and `assigned_sales_rep`. IDS roles also see `notes`.

---

### `PATCH /api/v1/organizations/{id}`

**Purpose:** Update organization details.

**Auth required:** Yes | **Permission:** `org:manage`

**Request body:** Any subset of organization fields (all optional).

**Response `200`:** Updated organization.

---

### `GET /api/v1/organizations/{id}/sites`

**Purpose:** List all sites for an organization.

**Auth required:** Yes | **Permission:** `org:read`

**Tenant check:** Customer users → only their own organization.

**Response `200`:** Paginated list of `OrganizationSiteSchema`.

---

### `POST /api/v1/organizations/{id}/sites`

**Purpose:** Add a factory/delivery site to an organization.

**Auth required:** Yes | **Permission:** `org:manage`

**Request body:**
```json
{
  "name": "Usine Monastir — Site Principal",
  "site_code": "MON-01",
  "address": "Zone industrielle El Fejja, Monastir",
  "city": "Monastir",
  "postal_code": "5000",
  "contact_name": "Riadh Trabelsi",
  "contact_email": "r.trabelsi@textile.tn",
  "contact_phone": "+216 73 000000"
}
```

**Response `201`:** Created `OrganizationSiteSchema`.

---

### `GET /api/v1/organizations/{id}/sites/{site_id}`

**Auth required:** Yes | **Permission:** `org:read`
**Tenant check:** Customer → own org only.
**Response `200`:** Single site detail.

---

### `PATCH /api/v1/organizations/{id}/sites/{site_id}`

**Auth required:** Yes | **Permission:** `org:manage`
**Response `200`:** Updated site.

---

## 5. User Management Endpoints

### `GET /api/v1/users`

**Purpose:** List users.

**Auth required:** Yes | **Permission:** `user:read`

**IDS internal:** Can list users across all organizations (filter by `organization_id`).
**CUSTOMER_ADMIN:** Returns only users in their own organization.

**Query params:** `page`, `page_size`, `organization_id` (IDS only), `role`, `is_active`, `q` (name/email search)

**Response `200`:** Paginated `UserPublicSchema` list. **Never includes** `hashed_password`, `mfa_secret`.

---

### `POST /api/v1/users`

**Purpose:** Create a new user. IDS_ADMIN creates IDS or customer users. CUSTOMER_ADMIN can only create customer-role users within their own org.

**Auth required:** Yes | **Permission:** `user:manage`

**Request body:**
```json
{
  "email": "karim.mansouri@usine-tunis.tn",
  "password": "TempPass1!",
  "first_name": "Karim",
  "last_name": "Mansouri",
  "role": "CUSTOMER_BUYER",
  "organization_id": "uuid",
  "job_title": "Responsable Achats",
  "phone": "+216 71 000000",
  "site_id": null
}
```

**Business rules:**
- Only `IDS_ADMIN` can assign IDS-internal roles.
- `CUSTOMER_ADMIN` can only assign customer roles within their own `organization_id`.
- `organization_id` must match the admin's own org (for CUSTOMER_ADMIN) or any org (for IDS_ADMIN).

**Response `201`:** `UserPublicSchema`.

**Errors:**
| Code | HTTP | Condition |
|---|---|---|
| `ALREADY_EXISTS` | 409 | Email already in use |
| `PERMISSION_DENIED` | 403 | Attempting to assign IDS role as non-admin |

---

### `GET /api/v1/users/{id}`

**Auth required:** Yes | **Permission:** `user:read`
**Tenant check:** Customer users → only users in their own org.
**Response `200`:** `UserPublicSchema`.

---

### `PATCH /api/v1/users/{id}`

**Purpose:** Update user profile, role, or status.

**Auth required:** Yes | **Permission:** `user:manage`

**Request body (all optional):**
```json
{
  "first_name": "Karim",
  "last_name": "Mansouri",
  "job_title": "Directeur Achats",
  "phone": "+216 71 000001",
  "role": "CUSTOMER_ADMIN",
  "site_id": "uuid",
  "preferred_language": "fr"
}
```

**Business rules:**
- `IDS_ADMIN` can change any user's role.
- `CUSTOMER_ADMIN` can change roles only within allowed customer roles.
- Cannot change `email` or `organization_id` via this endpoint.

**Response `200`:** Updated `UserPublicSchema`.

---

### `POST /api/v1/users/{id}/deactivate`

**Purpose:** Soft-deactivate a user account. All sessions revoked immediately.

**Auth required:** Yes | **Permission:** `user:manage`

**Request body:** None

**Response `204`:** No content.

---

### `POST /api/v1/users/{id}/reactivate`

**Auth required:** Yes | **Permission:** `user:manage`
**Response `204`:** No content.

---

### `POST /api/v1/users/{id}/reset-password`

**Purpose:** Admin resets a user's password (sends email with temporary password link — V1; direct set in MVP).

**Auth required:** Yes | **Permission:** `user:manage` (IDS_ADMIN only for IDS users)

**Request body:**
```json
{ "new_password": "TempReset1!" }
```

**Response `204`:** No content. All user sessions revoked.

---

## 6. Product Catalogue Endpoints

### `GET /api/v1/products`

**Purpose:** Browse and search the product catalogue.

**Auth required:** Yes | **Permission:** `catalogue:read`

**Visibility filtering (automatic — enforced at API layer):**
- Customer roles → only `public` and `customer_visible` products with status `active`
- IDS internal → all visibility/status combinations

**Query params:**

| Param | Type | Description |
|---|---|---|
| `page` | int | Page number |
| `page_size` | int | Items per page (default 25) |
| `q` | string | Full-text search on name, SKU, description, tags |
| `category_id` | uuid | Filter by category (includes descendants) |
| `brand_id` | uuid | Filter by brand |
| `status` | string | IDS internal only: `draft`, `active`, `archived` |
| `visibility` | string | IDS internal only: filter by visibility enum |
| `is_quote_based` | bool | Filter quote-based vs. list-priced |
| `tags` | string | Comma-separated tag filter |

**Response `200` (customer view — `ProductPublicSchema`):**
```json
{
  "items": [
    {
      "id": "uuid",
      "sku": "PPE-HLM-3M-H700",
      "name": "Casque de protection 3M H-700",
      "slug": "casque-protection-3m-h700",
      "short_description": "Casque de chantier conforme EN 397",
      "category": { "id": "uuid", "name": "Casques", "slug": "casques" },
      "brand": { "id": "uuid", "name": "3M" },
      "unit_of_measure": "pcs",
      "is_quote_based": false,
      "list_price": 24.5000,
      "currency": "TND",
      "primary_image_url": "https://...",
      "tags": ["EPI", "casque", "EN397"],
      "status": "active",
      "visibility": "customer_visible"
    }
  ],
  "page": 1,
  "page_size": 25,
  "total": 312
}
```

**Internal fields NEVER in customer response:** `cost_price`, `supplier_id`, `supplier_sku`, `lead_time_days`

---

### `POST /api/v1/products`

**Auth required:** Yes | **Permission:** `catalogue:write`

**Request body:**
```json
{
  "sku": "PPE-HLM-3M-H700",
  "name": "Casque de protection 3M H-700",
  "short_description": "Casque de chantier conforme EN 397",
  "description": "## Description\n...",
  "category_id": "uuid",
  "brand_id": "uuid",
  "manufacturer_part_number": "H-700",
  "tags": ["EPI", "casque", "EN397"],
  "status": "draft",
  "visibility": "internal_only",
  "unit_of_measure": "pcs",
  "min_order_quantity": 1,
  "weight_kg": 0.35,
  "is_quote_based": false,
  "list_price": 24.5000,
  "currency": "TND",
  "cost_price": 16.8000,
  "supplier_id": "uuid",
  "supplier_sku": "3M-H700-N",
  "lead_time_days": 7,
  "attributes": { "couleur": "jaune", "taille": "universel" }
}
```

**Response `201`:** `ProductInternalSchema` (includes cost fields for IDS roles).

**Errors:**
| Code | HTTP | Condition |
|---|---|---|
| `ALREADY_EXISTS` | 409 | SKU already exists |

---

### `GET /api/v1/products/{id}`

**Auth required:** Yes | **Permission:** `catalogue:read`

**Response `200`:** `ProductPublicSchema` (customer) or `ProductInternalSchema` (IDS with `catalogue:read`).

**Includes:** `specs` array, `documents` array (metadata only), `category` tree.

---

### `PATCH /api/v1/products/{id}`

**Auth required:** Yes | **Permission:** `catalogue:write`

**Request body:** Any subset of product fields. All optional.

**Business rules:**
- Cannot set `status = active` while `visibility = inactive`.
- Changing `status = archived` hides the product from all searches but preserves historical quotes/orders.

**Response `200`:** Updated `ProductInternalSchema`.

---

### `GET /api/v1/products/categories`

**Purpose:** Get the full hierarchical category tree.

**Auth required:** Yes | **Permission:** `catalogue:read`

**Response `200`:**
```json
[
  {
    "id": "uuid",
    "name": "Sécurité",
    "slug": "securite",
    "sort_order": 1,
    "children": [
      {
        "id": "uuid",
        "name": "EPI",
        "slug": "epi",
        "sort_order": 1,
        "children": [
          { "id": "uuid", "name": "Casques", "slug": "casques", "children": [] }
        ]
      }
    ]
  }
]
```

---

### `POST /api/v1/products/categories`

**Auth required:** Yes | **Permission:** `catalogue:manage`

**Request body:**
```json
{
  "parent_id": "uuid",
  "name": "Gants",
  "slug": "gants",
  "description": "Gants de protection industrielle",
  "sort_order": 3
}
```

**Response `201`:** Created category.

---

### `PATCH /api/v1/products/categories/{id}`

**Auth required:** Yes | **Permission:** `catalogue:manage`
**Response `200`:** Updated category.

---

### `GET /api/v1/products/brands`

**Auth required:** Yes | **Permission:** `catalogue:read`

**Response `200`:** Paginated brand list with `id`, `name`, `slug`, `logo_url`, `country_of_origin`.

---

### `POST /api/v1/products/brands`

**Auth required:** Yes | **Permission:** `catalogue:manage`

**Request body:** `name`, `slug`, `logo_url`, `website`, `country_of_origin`

**Response `201`:** Created brand.

---

### `POST /api/v1/products/import`

**Purpose:** Bulk import products from CSV.

**Auth required:** Yes | **Permission:** `catalogue:manage`

**Request:** `multipart/form-data` with field `file` (CSV, max 10 MB).

**Response `202`:** Accepted — processing runs asynchronously.
```json
{
  "job_id": "uuid",
  "status": "processing",
  "message": "Import en cours. Vous recevrez une notification à la fin."
}
```

**Result available via:** `GET /api/v1/products/import/{job_id}`

---

### `GET /api/v1/products/import/{job_id}`

**Purpose:** Poll import job result.

**Auth required:** Yes | **Permission:** `catalogue:manage`

**Response `200`:**
```json
{
  "job_id": "uuid",
  "status": "completed",
  "rows_processed": 248,
  "rows_created": 230,
  "rows_failed": 18,
  "error_report_url": "https://..."
}
```

---

## 7. Product Document Endpoints

### `GET /api/v1/products/{id}/documents`

**Purpose:** List documents attached to a product.

**Auth required:** Yes | **Permission:** `catalogue:read`

**Visibility:** `is_public = false` documents returned only to authenticated users. No unauthenticated access.

**Response `200`:**
```json
{
  "items": [
    {
      "id": "uuid",
      "document_type": "datasheet",
      "title": "Fiche technique — Casque H-700",
      "language": "fr",
      "version": "Rev. 3",
      "is_public": true,
      "file_size_bytes": 245000,
      "content_type": "application/pdf",
      "uploaded_at": "2026-03-01T10:00:00Z"
    }
  ],
  "page": 1,
  "page_size": 25,
  "total": 4
}
```

---

### `POST /api/v1/products/{id}/documents`

**Purpose:** Upload a document to a product.

**Auth required:** Yes | **Permission:** `catalogue:write`

**Request:** `multipart/form-data`

| Field | Type | Required | Description |
|---|---|---|---|
| `file` | binary | Yes | PDF, JPG, PNG, DOCX, XLSX — max 25 MB |
| `document_type` | string | Yes | DocumentType enum |
| `title` | string | Yes | Display title |
| `language` | string | No | Default `fr` |
| `version` | string | No | |
| `is_public` | bool | No | Default `false` |
| `is_ai_indexable` | bool | No | IDS_ADMIN/ENGINEER only |

**Response `201`:**
```json
{
  "id": "uuid",
  "product_id": "uuid",
  "document_type": "safety_data_sheet",
  "title": "FDS — Huile hydraulique ISO 46",
  "language": "fr",
  "version": null,
  "is_public": false,
  "file_size_bytes": 180000,
  "content_type": "application/pdf",
  "download_url": null,
  "uploaded_at": "2026-07-28T14:00:00Z"
}
```

**Note:** `download_url` is not returned here — use the download endpoint.

---

### `GET /api/v1/products/{id}/documents/{doc_id}/download`

**Purpose:** Get a time-limited presigned URL to download a product document.

**Auth required:** Yes (unauthenticated for `is_public = true` documents — V2 consideration)

**Response `200`:**
```json
{
  "url": "https://minio.ids-supplyos.tn/ids-documents/global/products/.../datasheet.pdf?X-Amz-Signature=...",
  "expires_at": "2026-07-28T14:15:00Z",
  "content_type": "application/pdf",
  "file_size_bytes": 245000,
  "filename": "Fiche-technique-Casque-H700.pdf"
}
```

**Audit:** Download event logged to `audit_logs`.

---

### `DELETE /api/v1/products/{id}/documents/{doc_id}`

**Auth required:** Yes | **Permission:** `catalogue:manage`

**Response `204`:** Soft-deletes the file_object record. File remains in storage until purge.

---

## 8. File Upload & Download Endpoints

### `POST /api/v1/files/upload`

**Purpose:** General-purpose file upload for use in RFQ/compliance/quote document attachment flows. Returns a `file_object_id` that is then referenced in the domain resource.

**Auth required:** Yes

**Request:** `multipart/form-data`

| Field | Type | Required | Description |
|---|---|---|---|
| `file` | binary | Yes | Max 25 MB |
| `purpose` | string | Yes | `rfq_attachment` \| `compliance` \| `quote_document` \| `avatar` |

**Server-side validation:**
- MIME type verified via `python-magic` (not from user-provided `Content-Type`)
- Filename sanitized (path components stripped, special chars replaced)
- Size enforced at Nginx (30 MB) and FastAPI (25 MB) layers

**Response `201`:**
```json
{
  "file_object_id": "uuid",
  "original_filename": "drawing-valve-assembly.pdf",
  "content_type": "application/pdf",
  "file_size_bytes": 512000
}
```

**The `file_object_id` is then used as `file_object_id` when creating/attaching the document.**

**Errors:**
| Code | HTTP | Condition |
|---|---|---|
| `VALIDATION_ERROR` | 422 | File type not allowed |
| `VALIDATION_ERROR` | 422 | File exceeds 25 MB limit |
| `STORAGE_ERROR` | 500 | Upload to object storage failed |

---

### `GET /api/v1/files/{file_object_id}/download`

**Purpose:** Get a presigned URL for any file the current user has permission to access.

**Auth required:** Yes

**Permission check:**
- File's `organization_id` matches current user's org, OR
- File's `organization_id` is null (global/IDS-owned), OR
- IDS internal user

**Response `200`:**
```json
{
  "url": "https://...",
  "expires_at": "2026-07-28T14:15:00Z",
  "content_type": "application/pdf",
  "file_size_bytes": 512000,
  "filename": "drawing-valve-assembly.pdf"
}
```

**URL expiry:** 15 minutes default. Non-renewable — client must re-request.

---

## 9. RFQ Endpoints

### `GET /api/v1/rfqs`

**Purpose:** List RFQs. Customer sees their org's RFQs; IDS sees all.

**Auth required:** Yes | **Permission:** `rfq:read:own` (customers) or `rfq:read:all` (IDS)

**Tenant check:** Customer roles → automatic `organization_id` filter from JWT.

**Query params:**

| Param | Type | Description |
|---|---|---|
| `page` | int | |
| `page_size` | int | |
| `status` | string | RFQStatus enum value(s) — comma-separated |
| `organization_id` | uuid | IDS internal only |
| `assigned_to` | uuid | IDS internal — filter by sales rep |
| `q` | string | Search on reference number or subject |
| `from_date` | ISO8601 | `submitted_at ≥ from_date` |
| `to_date` | ISO8601 | `submitted_at ≤ to_date` |
| `site_id` | uuid | Filter by site |

**Response `200` (`RFQListSchema`):**
```json
{
  "items": [
    {
      "id": "uuid",
      "reference_number": "RFQ-2026-001847",
      "customer_reference": "PURCH-2026-0041",
      "status": "in_review",
      "subject": "Commande EPI Q3 2026",
      "organization": { "id": "uuid", "name": "Sfax Petrochemical" },
      "site": { "id": "uuid", "name": "Site Principal" },
      "line_count": 12,
      "required_delivery_date": "2026-08-15T00:00:00Z",
      "assigned_to": { "id": "uuid", "full_name": "Mohamed Ayari" },
      "submitted_at": "2026-07-25T09:00:00Z",
      "created_at": "2026-07-24T16:00:00Z"
    }
  ],
  "page": 1,
  "page_size": 25,
  "total": 83
}
```

**Internal fields NEVER in customer response:** `internal_notes`, `assigned_to` details visible only to IDS.

---

### `POST /api/v1/rfqs`

**Purpose:** Create a new RFQ in `draft` status.

**Auth required:** Yes | **Permission:** `rfq:create`

**Request body:**
```json
{
  "subject": "Commande EPI Q3 2026 — Site Monastir",
  "description": "Renouvellement stock EPI trimestriel",
  "site_id": "uuid",
  "customer_reference": "PURCH-2026-0041",
  "required_delivery_date": "2026-08-15T00:00:00Z",
  "delivery_address": "Zone industrielle El Fejja, Monastir 5000",
  "special_requirements": "Certification EN 397 obligatoire",
  "items": [
    {
      "product_description": "Casque de protection jaune",
      "catalogue_product_id": "uuid",
      "manufacturer_part_number": "3M-H700",
      "quantity": 50,
      "unit_of_measure": "pcs",
      "target_price": 22.00,
      "notes": "Taille universelle"
    },
    {
      "product_description": "Gants résistants huile mécanicien — taille L",
      "quantity": 100,
      "unit_of_measure": "paires"
    }
  ]
}
```

**Business rules:**
- `organization_id` set from JWT — never from request body.
- At least 1 item required.
- Reference number auto-generated.

**Response `201`:** Full `RFQDetailSchema`.

---

### `GET /api/v1/rfqs/{id}`

**Auth required:** Yes | **Permission:** `rfq:read:own` or `rfq:read:all`

**Tenant check:** Customer → must own the RFQ.

**Response `200` (`RFQDetailSchema`):**
```json
{
  "id": "uuid",
  "reference_number": "RFQ-2026-001847",
  "status": "in_review",
  "subject": "Commande EPI Q3 2026",
  "description": "...",
  "organization": { "id": "uuid", "name": "Sfax Petrochemical" },
  "site": { "id": "uuid", "name": "Site Principal" },
  "customer_reference": "PURCH-2026-0041",
  "required_delivery_date": "2026-08-15T00:00:00Z",
  "delivery_address": "...",
  "special_requirements": "...",
  "items": [
    {
      "id": "uuid",
      "product_description": "Casque de protection jaune",
      "product": { "id": "uuid", "name": "Casque 3M H-700", "sku": "PPE-HLM-3M-H700" },
      "quantity": 50,
      "unit_of_measure": "pcs",
      "target_price": 22.00,
      "notes": "Taille universelle",
      "sort_order": 1
    }
  ],
  "documents": [
    {
      "id": "uuid",
      "title": "Plan d'implantation site",
      "document_type": "other",
      "file_size_bytes": 512000
    }
  ],
  "status_history": [
    { "status": "draft", "at": "2026-07-24T16:00:00Z" },
    { "status": "submitted", "at": "2026-07-25T09:00:00Z" },
    { "status": "in_review", "at": "2026-07-26T10:00:00Z" }
  ],
  "submitted_at": "2026-07-25T09:00:00Z",
  "created_by": { "id": "uuid", "full_name": "Karim Mansouri" },
  "created_at": "2026-07-24T16:00:00Z"
}
```

**Customer response NEVER includes:** `internal_notes`, full `assigned_to` detail.

---

### `PATCH /api/v1/rfqs/{id}`

**Purpose:** Update an RFQ in `draft` status only (items, subject, delivery details).

**Auth required:** Yes | **Permission:** `rfq:create` (customer) or `rfq:review` (IDS)

**Business rule:** Only `draft` RFQs can be edited by customers. IDS can edit `internal_notes` in any pre-converted status.

**Request body (all optional):**
```json
{
  "subject": "Updated subject",
  "description": "...",
  "required_delivery_date": "2026-09-01T00:00:00Z",
  "delivery_address": "...",
  "special_requirements": "...",
  "items": [...],
  "internal_notes": "Fournisseur 3M disponible — délai 5j"
}
```

**Note:** `internal_notes` in request only processed if caller has `rfq:review` permission.

**Response `200`:** Updated `RFQDetailSchema`.

---

### `POST /api/v1/rfqs/{id}/submit`

**Purpose:** Transition RFQ from `draft` → `submitted`.

**Auth required:** Yes | **Permission:** `rfq:create`

**Tenant check:** Must own the RFQ.

**Business rules:**
- RFQ must be in `draft` status.
- Must have at least 1 line item.

**Request body:** None

**Response `200`:** Updated `RFQDetailSchema` with `status: "submitted"` and `submitted_at` timestamp.

**Side effects:** In-app + email notification dispatched to assigned IDS_SALES rep.

---

### `POST /api/v1/rfqs/{id}/cancel`

**Purpose:** Cancel an RFQ.

**Auth required:** Yes

**Who can cancel:**
- Customer (`rfq:create`) when status is `draft` or `submitted`
- IDS (`rfq:manage`) when status is any non-terminal status

**Request body (IDS only — reason required for IDS cancellation):**
```json
{ "reason": "Produit hors catalogue — rediriger vers fournisseur direct" }
```

**Response `200`:** Updated RFQ with `status: "cancelled"`.

**Side effects:** Customer notified of cancellation.

---

### `POST /api/v1/rfqs/{id}/assign`

**Purpose:** Assign or reassign an RFQ to an IDS team member.

**Auth required:** Yes | **Permission:** `rfq:review`

**Request body:**
```json
{ "assigned_to": "uuid" }
```

**Business rules:** Assignee must be an IDS internal user.

**Response `200`:** Updated RFQ. Status transitions to `in_review` if was `submitted`.

---

### `POST /api/v1/rfqs/{id}/documents`

**Purpose:** Attach a file to an RFQ. File must be uploaded via `/api/v1/files/upload` first.

**Auth required:** Yes | **Permission:** `rfq:create` (customer) or `rfq:review` (IDS)

**Tenant check:** Must own the RFQ.

**Request body:**
```json
{
  "file_object_id": "uuid",
  "document_type": "other",
  "title": "Plan de l'installation valve principale"
}
```

**Response `201`:** Document metadata object.

---

### `GET /api/v1/rfqs/{id}/documents/{doc_id}/download`

**Auth required:** Yes | **Tenant check:** Must own the RFQ.
**Response `200`:** Presigned URL (same shape as §8).

---

## 10. Quote Endpoints

### `GET /api/v1/quotes`

**Purpose:** List quotes.

**Auth required:** Yes | **Permission:** `quote:read:own` (customers) or `quote:read:all` (IDS)

**Query params:**

| Param | Type | Description |
|---|---|---|
| `page` | int | |
| `page_size` | int | |
| `status` | string | QuoteStatus enum — comma-separated |
| `organization_id` | uuid | IDS internal only |
| `rfq_id` | uuid | Filter quotes linked to an RFQ |
| `q` | string | Search on reference number |
| `from_date` / `to_date` | ISO8601 | Filter by `sent_at` |
| `pending_approval` | bool | IDS only — returns quotes awaiting manager approval |
| `expiring_soon` | bool | Returns quotes expiring within 7 days |

**Response `200` (`QuoteListSchema`):**
```json
{
  "items": [
    {
      "id": "uuid",
      "reference_number": "QT-2026-004231",
      "status": "sent",
      "organization": { "id": "uuid", "name": "Sfax Petrochemical" },
      "rfq_reference": "RFQ-2026-001847",
      "currency": "TND",
      "total": 12450.0000,
      "tax_rate": 0.1900,
      "validity_days": 30,
      "expires_at": "2026-08-28T14:00:00Z",
      "sent_at": "2026-07-29T14:00:00Z",
      "created_at": "2026-07-28T16:00:00Z"
    }
  ],
  "page": 1,
  "page_size": 25,
  "total": 15
}
```

**Customer response NEVER includes:** `total_cost`, `gross_margin`, `internal_notes`.

---

### `POST /api/v1/quotes`

**Purpose:** Create a new quote (IDS internal only).

**Auth required:** Yes | **Permission:** `quote:create`

**Idempotency-Key header:** Required. See §23.

**Request body:**
```json
{
  "organization_id": "uuid",
  "rfq_id": "uuid",
  "customer_reference": "PURCH-2026-0041",
  "currency": "TND",
  "validity_days": 30,
  "payment_terms": "30 jours fin de mois",
  "delivery_terms": "DAP Sfax",
  "delivery_days": 7,
  "notes_to_customer": "Livraison possible dès réception du bon de commande.",
  "items": [
    {
      "rfq_line_id": "uuid",
      "product_id": "uuid",
      "product_description": "Casque de protection 3M H-700",
      "quantity": 50,
      "unit_of_measure": "pcs",
      "unit_price": 24.5000,
      "discount_pct": 0.05,
      "notes": null,
      "unit_cost": 16.8000
    }
  ],
  "internal_notes": "Marge 31% — négociable si >100 unités",
  "total_cost": 840.00,
  "gross_margin": 0.3122
}
```

**Business rules:**
- `organization_id` verified to exist.
- `rfq_id` if provided must belong to the same `organization_id`.
- Subtotal, tax, and total are calculated server-side from items.
- `unit_cost`, `gross_margin`, `total_cost` stored but never returned to customers.

**Response `201`:** `QuoteInternalSchema` (IDS callers see all fields).

---

### `GET /api/v1/quotes/{id}`

**Auth required:** Yes | **Permission:** `quote:read:own` or `quote:read:all`

**Tenant check:** Customer → must own the quote.

**Response `200`:** `QuoteCustomerSchema` (customer) or `QuoteInternalSchema` (IDS with `quote:read:internal`).

**`QuoteCustomerSchema`** includes:
- Reference number, status, currency, line items (description, qty, unit price, discount, line total)
- Subtotal, tax rate, tax amount, total
- Payment terms, delivery terms, delivery days, validity, expiry
- Notes to customer

**`QuoteCustomerSchema` NEVER includes:** `total_cost`, `gross_margin`, `unit_cost`, `line_margin`, `internal_notes`

**`QuoteInternalSchema`** additionally includes all 🔴 fields.

---

### `PATCH /api/v1/quotes/{id}`

**Purpose:** Update a quote in `draft` or `pending_internal_approval` status (IDS only).

**Auth required:** Yes | **Permission:** `quote:create`

**Business rule:** Cannot edit `sent`, `accepted`, `rejected`, or `expired` quotes.

**Request body:** Any subset of quote fields. Items can be replaced entirely.

**Response `200`:** Updated quote schema.

---

### `POST /api/v1/quotes/{id}/submit-for-approval`

**Purpose:** Submit a draft quote for IDS manager approval.

**Auth required:** Yes | **Permission:** `quote:create`

**Business rule:** Quote must be in `draft` status and have at least 1 line item.

**Request body:** None

**Response `200`:** Quote with `status: "pending_internal_approval"`.

**Side effects:** All `IDS_MANAGER` and `IDS_ADMIN` users receive in-app + email notification.

---

### `POST /api/v1/quotes/{id}/approve`

**Purpose:** IDS manager approves a quote for sending.

**Auth required:** Yes | **Permission:** `quote:approve`

**Business rule:** Quote must be in `pending_internal_approval` status.

**Request body:** None

**Response `200`:** Quote with `status: "approved"`, `approved_by`, `approved_at`.

---

### `POST /api/v1/quotes/{id}/return-to-draft`

**Purpose:** Return a pending-approval quote to draft for revision.

**Auth required:** Yes | **Permission:** `quote:approve`

**Request body:**
```json
{ "reason": "Réviser la marge sur la ligne 3 — minimum 25%" }
```

**Response `200`:** Quote with `status: "draft"`.

---

### `POST /api/v1/quotes/{id}/send`

**Purpose:** Send an approved quote to the customer.

**Auth required:** Yes | **Permission:** `quote:send`

**Business rule:** Quote must be in `approved` status.

**Request body:** None

**Response `200`:** Quote with `status: "sent"`, `sent_at`, `expires_at` (= sent_at + validity_days).

**Side effects:** In-app + email notification sent to `CUSTOMER_APPROVER` and `CUSTOMER_ADMIN` users of the organization.

---

### `POST /api/v1/quotes/{id}/accept`

**Purpose:** Customer accepts a sent quote. Creates an order automatically.

**Auth required:** Yes | **Permission:** `quote:accept`

**Tenant check:** Must own the quote.

**Business rules:**
- Quote must be in `sent` status.
- `expires_at` must be in the future.

**Request body:** None

**Response `200`:**
```json
{
  "quote": { "id": "uuid", "status": "accepted", "accepted_at": "2026-07-29T16:00:00Z" },
  "order": {
    "id": "uuid",
    "reference_number": "ORD-2026-007341",
    "status": "pending"
  }
}
```

**Side effects:**
- Acceptance logged with timestamp, user ID, and client IP.
- Order automatically created from quote line items.
- IDS_SALES + IDS_MANAGER notified.

---

### `POST /api/v1/quotes/{id}/reject`

**Purpose:** Customer rejects a sent quote.

**Auth required:** Yes | **Permission:** `quote:accept`

**Tenant check:** Must own the quote.

**Business rule:** Quote must be in `sent` status.

**Request body:**
```json
{
  "reason": "Prix trop élevé. Budget max: 10,000 TND. Merci de revoir votre offre."
}
```

**Response `200`:** Quote with `status: "rejected"`, `rejected_at`, `rejection_reason`.

**Side effects:** IDS_SALES notified of rejection with reason.

---

### `POST /api/v1/quotes/{id}/cancel`

**Purpose:** IDS cancels a quote (before acceptance).

**Auth required:** Yes | **Permission:** `quote:create`

**Business rule:** Cannot cancel `accepted` quotes.

**Request body:**
```json
{ "reason": "Devis remplacé par version révisée QT-2026-004232" }
```

**Response `200`:** Quote with `status: "cancelled"`.

---

### `POST /api/v1/quotes/{id}/reorder`

**Purpose:** Create a new draft RFQ pre-filled from an accepted quote (customer "reorder" flow — US-QUOT-07).

**Auth required:** Yes | **Permission:** `rfq:create`

**Tenant check:** Must own the quote (status must be `accepted`).

**Request body:** None

**Response `201`:** New `RFQDetailSchema` in `draft` status, pre-filled with quote line items.

---

### `GET /api/v1/quotes/{id}/documents`

**Auth required:** Yes | **Permission:** `quote:read:own` or `quote:read:all`

**Visibility:** `is_customer_visible = false` documents excluded from customer responses.

**Response `200`:** Document list.

---

### `POST /api/v1/quotes/{id}/documents`

**Auth required:** Yes | **Permission:** `quote:create`

**Request body:**
```json
{
  "file_object_id": "uuid",
  "document_type": "quote_document",
  "title": "Devis signé QT-2026-004231",
  "is_customer_visible": true
}
```

**Response `201`:** Document metadata.

---

## 11. Order Endpoints

### `GET /api/v1/orders`

**Auth required:** Yes | **Permission:** `order:read:own` (customer) or `order:read:all` (IDS)

**Tenant check:** Customer → automatic org filter.

**Query params:** `page`, `page_size`, `status` (comma-separated), `organization_id` (IDS only), `q` (reference or PO), `from_date`, `to_date`, `site_id`

**Response `200` (`OrderListSchema`):**
```json
{
  "items": [
    {
      "id": "uuid",
      "reference_number": "ORD-2026-007341",
      "customer_po_number": "PO-0041",
      "status": "processing",
      "organization": { "id": "uuid", "name": "Sfax Petrochemical" },
      "quote_reference": "QT-2026-004231",
      "currency": "TND",
      "total": 12450.0000,
      "confirmed_delivery_date": "2026-08-08T00:00:00Z",
      "created_at": "2026-07-29T16:00:00Z"
    }
  ],
  "page": 1,
  "page_size": 25,
  "total": 28
}
```

---

### `GET /api/v1/orders/{id}`

**Auth required:** Yes | **Permission:** `order:read:own` or `order:read:all`

**Tenant check:** Customer → must own order.

**Response `200` (`OrderDetailSchema`):**
```json
{
  "id": "uuid",
  "reference_number": "ORD-2026-007341",
  "customer_po_number": "PO-0041",
  "status": "shipped",
  "quote_id": "uuid",
  "quote_reference": "QT-2026-004231",
  "organization": { "id": "uuid", "name": "Sfax Petrochemical" },
  "site": { "id": "uuid", "name": "Site Principal" },
  "currency": "TND",
  "subtotal": 10462.5000,
  "tax_amount": 1987.8750,
  "total": 12450.3750,
  "delivery_address": "Zone industrielle Thyna, Sfax",
  "requested_delivery_date": "2026-08-15T00:00:00Z",
  "confirmed_delivery_date": "2026-08-08T00:00:00Z",
  "tracking_number": "DHL-1234567890",
  "carrier": "DHL",
  "items": [
    {
      "id": "uuid",
      "product": { "id": "uuid", "name": "Casque 3M H-700", "sku": "PPE-HLM-3M-H700" },
      "product_description": "Casque de protection 3M H-700",
      "quantity": 50,
      "quantity_shipped": 50,
      "unit_of_measure": "pcs",
      "unit_price": 24.5000,
      "line_total": 1166.2500,
      "sort_order": 1
    }
  ],
  "events": [
    {
      "id": "uuid",
      "event_type": "order_confirmed",
      "description": "Commande confirmée par IDS",
      "created_at": "2026-07-30T09:00:00Z"
    },
    {
      "id": "uuid",
      "event_type": "order_shipped",
      "description": "Expédiée — DHL 1234567890",
      "created_at": "2026-08-05T14:00:00Z"
    }
  ],
  "confirmed_at": "2026-07-30T09:00:00Z",
  "shipped_at": "2026-08-05T14:00:00Z",
  "created_at": "2026-07-29T16:00:00Z"
}
```

**Customer response NEVER includes:** `internal_notes`, `managed_by` user detail.

---

### `PATCH /api/v1/orders/{id}`

**Purpose:** Update mutable order fields (delivery details, customer PO number). IDS only after creation.

**Auth required:** Yes | **Permission:** `order:manage`

**Business rule:** Cannot update `confirmed`, `shipped`, or `delivered` orders except `internal_notes`.

**Response `200`:** Updated `OrderDetailSchema`.

---

### `POST /api/v1/orders/{id}/confirm`

**Auth required:** Yes | **Permission:** `order:manage`

**Request body (optional):**
```json
{ "confirmed_delivery_date": "2026-08-08T00:00:00Z" }
```

**Response `200`:** Order with `status: "confirmed"`.

**Side effects:** Customer notified.

---

### `POST /api/v1/orders/{id}/process`

**Auth required:** Yes | **Permission:** `order:manage`

**Response `200`:** Order with `status: "processing"`.

---

### `POST /api/v1/orders/{id}/mark-partial`

**Purpose:** Mark order as partially shipped. Updates `quantity_shipped` on lines.

**Auth required:** Yes | **Permission:** `order:manage`

**Request body:**
```json
{
  "tracking_number": "DHL-1234567890",
  "carrier": "DHL",
  "shipped_items": [
    { "order_line_id": "uuid", "quantity_shipped": 30 }
  ],
  "note": "Premier envoi — 30 casques sur 50"
}
```

**Response `200`:** Order with `status: "partially_shipped"`.

---

### `POST /api/v1/orders/{id}/ship`

**Auth required:** Yes | **Permission:** `order:manage`

**Request body:**
```json
{
  "tracking_number": "DHL-1234567890",
  "carrier": "DHL",
  "note": "Commande complète expédiée"
}
```

**Response `200`:** Order with `status: "shipped"`, `shipped_at`.

**Side effects:** Customer notified with tracking number.

---

### `POST /api/v1/orders/{id}/deliver`

**Auth required:** Yes | **Permission:** `order:manage`

**Request body:**
```json
{ "actual_delivery_date": "2026-08-08T10:30:00Z" }
```

**Response `200`:** Order with `status: "delivered"`, `delivered_at`.

---

### `POST /api/v1/orders/{id}/cancel`

**Auth required:** Yes | **Permission:** `order:manage`

**Request body:**
```json
{ "reason": "Client a annulé la commande — produit déjà en stock" }
```

**Response `200`:** Order with `status: "cancelled"`.

---

### `POST /api/v1/orders/{id}/events`

**Purpose:** Add a custom tracking event to an order.

**Auth required:** Yes | **Permission:** `order:manage`

**Request body:**
```json
{
  "event_type": "order_at_customs",
  "description": "Commande en attente de dédouanement — Tunis port",
  "is_customer_visible": true
}
```

**Response `201`:** Created event.

---

## 12. CRM Activity Endpoints

**All CRM endpoints are IDS internal only.** Customer roles receive 403 on all CRM endpoints.

### `GET /api/v1/crm/activities`

**Auth required:** Yes | **Permission:** `crm:read`

**Query params:** `organization_id`, `created_by`, `activity_type`, `from_date`, `to_date`, `follow_up_overdue` (bool), `page`, `page_size`

**Response `200`:**
```json
{
  "items": [
    {
      "id": "uuid",
      "organization": { "id": "uuid", "name": "Sfax Petrochemical" },
      "activity_type": "call",
      "subject": "Suivi devis QT-2026-004231",
      "description": "Client veut réduire délai livraison à 5 jours",
      "outcome": "Accordé — livraison J+5 confirmée",
      "created_by": { "id": "uuid", "full_name": "Mohamed Ayari" },
      "contact_user": { "id": "uuid", "full_name": "Karim Mansouri" },
      "rfq_reference": null,
      "quote_reference": "QT-2026-004231",
      "order_reference": null,
      "activity_date": "2026-07-28T11:00:00Z",
      "follow_up_date": "2026-08-04T09:00:00Z",
      "follow_up_completed": false,
      "created_at": "2026-07-28T11:30:00Z"
    }
  ],
  "page": 1,
  "page_size": 25,
  "total": 12
}
```

---

### `POST /api/v1/crm/activities`

**Auth required:** Yes | **Permission:** `crm:write`

**Request body:**
```json
{
  "organization_id": "uuid",
  "activity_type": "call",
  "contact_user_id": "uuid",
  "subject": "Suivi devis QT-2026-004231",
  "description": "Client veut réduire délai livraison à 5 jours",
  "outcome": "Accordé — livraison J+5 confirmée",
  "activity_date": "2026-07-28T11:00:00Z",
  "follow_up_date": "2026-08-04T09:00:00Z",
  "rfq_id": null,
  "quote_id": "uuid",
  "order_id": null
}
```

**Response `201`:** Created CRM activity.

---

### `GET /api/v1/crm/activities/{id}`

**Auth required:** Yes | **Permission:** `crm:read`
**Response `200`:** Full activity detail.

---

### `PATCH /api/v1/crm/activities/{id}`

**Auth required:** Yes | **Permission:** `crm:write`

**Request body (all optional):** Any subset of activity fields.

**Response `200`:** Updated activity.

---

### `POST /api/v1/crm/activities/{id}/complete-follow-up`

**Purpose:** Mark a follow-up as completed.

**Auth required:** Yes | **Permission:** `crm:write`

**Request body:**
```json
{ "outcome": "Relance effectuée — client confirme réception devis" }
```

**Response `200`:** Activity with `follow_up_completed: true`.

---

### `GET /api/v1/crm/follow-ups/overdue`

**Purpose:** List activities with overdue follow-up dates.

**Auth required:** Yes | **Permission:** `crm:read`

**Behavior:** IDS_MANAGER sees all; IDS_SALES sees only their own.

**Response `200`:** Paginated activity list filtered to `follow_up_date < now AND follow_up_completed = false`.

---

## 13. Compliance Endpoints

### `GET /api/v1/compliance`

**Purpose:** Browse the compliance document library.

**Auth required:** Yes | **Permission:** `compliance:read`

**Tenant check:** Customer → automatic org filter.

**Query params:**

| Param | Type | Description |
|---|---|---|
| `page` | int | |
| `page_size` | int | |
| `organization_id` | uuid | IDS only |
| `document_type` | string | DocumentType enum |
| `status` | string | DocumentStatus enum |
| `site_id` | uuid | Filter by site |
| `product_id` | uuid | Filter by product |
| `expiring_within_days` | int | e.g. `30` — returns docs expiring within N days |
| `q` | string | Search on title, reference number |

**Response `200`:**
```json
{
  "items": [
    {
      "id": "uuid",
      "document_type": "calibration_certificate",
      "status": "active",
      "title": "Certificat d'étalonnage — Sangle de levage 5T",
      "reference_number": "CERT-BV-2024-0047",
      "issuing_body": "Bureau Veritas",
      "standard": "EN 1492-1",
      "language": "fr",
      "issued_date": "2024-03-15",
      "expiry_date": "2026-09-15",
      "renewal_reminder_days": 30,
      "days_until_expiry": 49,
      "is_expiring_soon": true,
      "organization": { "id": "uuid", "name": "Sfax Petrochemical" },
      "site": { "id": "uuid", "name": "Zone levage A" },
      "product": { "id": "uuid", "name": "Sangle de levage polyester 5T" },
      "reviewed_by": { "id": "uuid", "full_name": "Yasmine Khelifi" },
      "reviewed_at": "2024-03-20T09:00:00Z",
      "file_size_bytes": 280000,
      "content_type": "application/pdf",
      "created_at": "2024-03-20T10:00:00Z"
    }
  ],
  "page": 1,
  "page_size": 25,
  "total": 147
}
```

---

### `POST /api/v1/compliance`

**Purpose:** Upload a new compliance document.

**Auth required:** Yes | **Permission:** `compliance:write`

**Request body:**
```json
{
  "organization_id": "uuid",
  "site_id": "uuid",
  "product_id": "uuid",
  "order_id": null,
  "customer_asset_id": null,
  "document_type": "calibration_certificate",
  "title": "Certificat d'étalonnage — Sangle de levage 5T",
  "reference_number": "CERT-BV-2024-0047",
  "issuing_body": "Bureau Veritas",
  "standard": "EN 1492-1",
  "language": "fr",
  "file_object_id": "uuid",
  "issued_date": "2024-03-15",
  "expiry_date": "2026-09-15",
  "renewal_reminder_days": 30,
  "notes": "Renouvellement prévu T2 2026",
  "is_ai_indexable": false
}
```

**Response `201`:** Full compliance document record.

---

### `GET /api/v1/compliance/{id}`

**Auth required:** Yes | **Permission:** `compliance:read`

**Tenant check:** Customer → must own the document.

**Response `200`:** Full document detail including audit events.

---

### `PATCH /api/v1/compliance/{id}`

**Auth required:** Yes | **Permission:** `compliance:write`

**Response `200`:** Updated document.

---

### `POST /api/v1/compliance/{id}/review`

**Purpose:** IDS engineer marks a compliance document as reviewed and verified.

**Auth required:** Yes | **Permission:** `compliance:write`

**Business rule:** Sets `reviewed_by`, `reviewed_at`, and optionally transitions `status` from `pending_review` to `active`.

**Request body:**
```json
{ "notes": "Document vérifié conforme EN 1492-1 — valide jusqu'au 15/09/2026" }
```

**Response `200`:** Updated document with `reviewed_by` and `reviewed_at`.

---

### `POST /api/v1/compliance/{id}/archive`

**Auth required:** Yes | **Permission:** `compliance:manage`

**Response `200`:** Document with `status: "archived"`.

---

### `GET /api/v1/compliance/{id}/download`

**Auth required:** Yes | **Tenant check:** Must own or have access to the document.

**Response `200`:** Presigned URL (same shape as §8).

**Audit:** `compliance_doc_downloaded` event logged.

---

### `GET /api/v1/compliance/{id}/events`

**Purpose:** Get the event history for a compliance document.

**Auth required:** Yes | **Permission:** `compliance:read`

**Response `200`:** Paginated list of `ComplianceEventSchema` (uploaded, downloaded, reviewed, alert sent, expired).

---

### `GET /api/v1/compliance/expiring`

**Purpose:** Dashboard shortcut — documents expiring within N days for the current user's org.

**Auth required:** Yes | **Permission:** `compliance:read`

**Query params:** `within_days` (default 30), `organization_id` (IDS only)

**Response `200`:** Paginated compliance documents sorted by `expiry_date` ascending.

---

### `GET /api/v1/compliance/assets`

**Purpose:** List customer assets (physical equipment).

**Auth required:** Yes | **Permission:** `compliance:read`

**Query params:** `organization_id`, `site_id`, `status`, `q`

**Response `200`:** Paginated `CustomerAssetSchema` list.

---

### `POST /api/v1/compliance/assets`

**Auth required:** Yes | **Permission:** `compliance:write`

**Request body:**
```json
{
  "organization_id": "uuid",
  "site_id": "uuid",
  "product_id": "uuid",
  "name": "Élingue chaîne 10T — Zone levage A",
  "asset_tag": "EL-CHN-001",
  "manufacturer": "Pewag",
  "serial_number": "PWG-2024-0047",
  "purchase_date": "2024-01-15",
  "next_inspection_date": "2026-07-15"
}
```

**Response `201`:** Created asset.

---

### `PATCH /api/v1/compliance/assets/{id}`

**Auth required:** Yes | **Permission:** `compliance:write`
**Response `200`:** Updated asset.

---

## 14. Managed Inventory Endpoints

> **V2 scope.** Endpoints are defined here for design completeness. Implementation follows after MVP launch.

### `GET /api/v1/inventory/contracts`

**Auth required:** Yes | **Permission:** `inventory:read`

**Tenant check:** Customer → own org; IDS → all orgs.

**Response `200`:** Paginated `ManagedInventoryContractSchema` list.

---

### `POST /api/v1/inventory/contracts`

**Auth required:** Yes | **Permission:** `inventory:manage`

**Request body:**
```json
{
  "organization_id": "uuid",
  "site_id": "uuid",
  "pricing_model": "standard",
  "review_frequency_days": 30,
  "contract_start_date": "2026-09-01",
  "notes": "Contrat pilot — 5 produits MRO critiques",
  "lines": [
    {
      "product_id": "uuid",
      "minimum_threshold": 20,
      "target_level": 100,
      "unit_of_measure": "pcs"
    }
  ]
}
```

**Response `201`:** Contract in `proposed` status.

---

### `GET /api/v1/inventory/contracts/{id}`

**Auth required:** Yes | **Permission:** `inventory:read`
**Response `200`:** Full contract with lines and current stock levels.

---

### `POST /api/v1/inventory/contracts/{id}/approve`

**Purpose:** Customer approves a proposed managed inventory contract.

**Auth required:** Yes | **Permission:** `inventory:read` (CUSTOMER_APPROVER / CUSTOMER_ADMIN)

**Response `200`:** Contract with `status: "active"`.

---

### `POST /api/v1/inventory/contracts/{id}/pause`

**Auth required:** Yes | **Permission:** `inventory:manage`
**Response `200`:** Contract with `status: "paused"`.

---

### `POST /api/v1/inventory/contracts/{id}/cancel`

**Auth required:** Yes | **Permission:** `inventory:manage`
**Response `200`:** Contract with `status: "cancelled"`.

---

### `POST /api/v1/inventory/contracts/{id}/lines/{line_id}/report-stock`

**Purpose:** Customer reports current stock level for a managed inventory line (US-INV-03).

**Auth required:** Yes | **Permission:** `inventory:read`

**Request body:**
```json
{
  "quantity_on_hand": 18,
  "notes": "Stock bas — 2 commandes en cours"
}
```

**Response `200`:** Updated line. If `quantity_on_hand ≤ minimum_threshold`, a replenishment suggestion is triggered.

---

### `GET /api/v1/inventory/contracts/{id}/replenishments`

**Purpose:** List replenishment orders linked to a contract.

**Auth required:** Yes | **Permission:** `inventory:read`

**Response `200`:** List of `ReplenishmentOrderSchema` with linked RFQ/order status.

---

## 15. Notification Endpoints

### `GET /api/v1/notifications`

**Auth required:** Yes (own notifications only — no cross-user access)

**Query params:** `page`, `page_size`, `is_read`, `notification_type`

**Response `200`:**
```json
{
  "items": [
    {
      "id": "uuid",
      "notification_type": "quote_sent",
      "title": "Votre devis QT-2026-004231 est disponible",
      "body": "IDS a préparé un devis pour votre demande RFQ-2026-001847.",
      "action_url": "/quotes/uuid",
      "entity_type": "quote",
      "entity_id": "uuid",
      "is_read": false,
      "read_at": null,
      "created_at": "2026-07-28T14:00:00Z"
    }
  ],
  "page": 1,
  "page_size": 25,
  "total": 7,
  "unread_count": 5
}
```

---

### `GET /api/v1/notifications/unread-count`

**Purpose:** Lightweight endpoint for the notification badge in the navigation bar.

**Auth required:** Yes

**Response `200`:**
```json
{ "unread_count": 5 }
```

---

### `POST /api/v1/notifications/{id}/read`

**Purpose:** Mark a single notification as read.

**Auth required:** Yes

**Response `204`:** No content.

---

### `POST /api/v1/notifications/read-all`

**Purpose:** Mark all unread notifications as read.

**Auth required:** Yes

**Response `204`:** No content.

---

## 16. Dashboard & Analytics Endpoints

Dashboard endpoints return **aggregated data optimised for display**. They use the caller's role to determine which data to include.

### `GET /api/v1/dashboard`

**Auth required:** Yes | **Permission:** `dashboard:read`

**Response varies by role:**

**Customer roles (`CUSTOMER_BUYER`, `CUSTOMER_ADMIN`):**
```json
{
  "open_rfqs": {
    "count": 3,
    "items": [{ "id": "uuid", "reference_number": "RFQ-2026-001847", "status": "in_review", "submitted_at": "..." }]
  },
  "pending_quotes": {
    "count": 1,
    "items": [{ "id": "uuid", "reference_number": "QT-2026-004231", "total": 12450.00, "expires_at": "..." }]
  },
  "recent_orders": {
    "count": 2,
    "items": [{ "id": "uuid", "reference_number": "ORD-2026-007341", "status": "shipped", "total": 12450.00 }]
  },
  "expiring_compliance": {
    "count": 2,
    "items": [{ "id": "uuid", "title": "Certificat étalonnage élingue", "expiry_date": "2026-09-15", "days_until_expiry": 49 }]
  }
}
```

**`CUSTOMER_HSE`:**
```json
{
  "compliance_summary": {
    "total_active": 147,
    "expiring_30_days": 4,
    "expiring_60_days": 9,
    "expired": 1
  },
  "expiring_soon": [...],
  "recently_uploaded": [...]
}
```

**IDS_SALES:**
```json
{
  "my_open_rfqs": { "count": 8, "items": [...] },
  "quotes_pending_my_action": { "count": 3, "items": [...] },
  "quotes_sent_no_response": { "count": 5, "oldest_days": 14, "items": [...] },
  "orders_in_transit": { "count": 12, "items": [...] },
  "overdue_follow_ups": { "count": 2, "items": [...] },
  "compliance_expiring_my_accounts": { "count": 3, "items": [...] }
}
```

**IDS_MANAGER / IDS_ADMIN (`dashboard:internal` permission):**
All IDS_SALES data PLUS:
```json
{
  "quotes_pending_approval": { "count": 4, "items": [...] },
  "pipeline_this_month": {
    "rfqs_received": 23,
    "quotes_sent": 18,
    "quotes_accepted": 9,
    "conversion_rate": 0.50
  },
  "team_activity": [
    { "user": { "full_name": "Mohamed Ayari" }, "open_rfqs": 8, "sent_quotes": 5, "crm_activities_this_week": 3 }
  ],
  "customer_activity_segments": {
    "active_30d": 34,
    "needs_attention_30_60d": 8,
    "at_risk_60d_plus": 5
  }
}
```

**Internal-only fields NEVER in customer dashboard:** Margins, costs, team pipeline, conversion rates.

---

### `GET /api/v1/dashboard/pipeline`

**Purpose:** Detailed pipeline metrics for IDS managers.

**Auth required:** Yes | **Permission:** `dashboard:internal`

**Query params:** `from_date`, `to_date`, `sales_rep_id` (filter by rep), `organization_id`

**Response `200`:**
```json
{
  "period": { "from": "2026-07-01", "to": "2026-07-28" },
  "rfqs_received": 23,
  "rfqs_by_status": { "draft": 2, "submitted": 5, "in_review": 6, "quoted": 7, "converted": 2, "cancelled": 1 },
  "quotes_created": 18,
  "quotes_sent": 15,
  "quotes_accepted": 9,
  "quotes_rejected": 3,
  "quotes_expired": 2,
  "conversion_rate": 0.60,
  "avg_rfq_to_quote_hours": 18.4,
  "avg_quote_to_acceptance_days": 1.8
}
```

---

### `GET /api/v1/dashboard/inactive-customers`

**Purpose:** IDS manager view of customer accounts with no activity.

**Auth required:** Yes | **Permission:** `dashboard:internal`

**Query params:** `inactive_days` (default 60), `page`, `page_size`

**Response `200`:** Paginated list of organizations with `last_activity_at` and `days_inactive`.

---

## 17. AI Endpoints (V2)

> All AI endpoints require `FEATURE_AI_ENABLED=true`. All return 503 with `AI_SERVICE_UNAVAILABLE` if AI is disabled or unavailable. All AI responses require human confirmation before affecting any business record.

### `POST /api/v1/ai/rfq/extract`

**Purpose:** Extract structured RFQ line items from pasted text or uploaded document (US-AI-01).

**Auth required:** Yes | **Permission:** `ai:use` (IDS internal only)

**Rate limit:** 20 requests/minute per user

**Request body:**
```json
{
  "input_type": "text",
  "text": "Besoin urgent:\n- 50 casques 3M H700\n- 100 paires gants nitrile T-L\n- 20 combinaisons protection chimique M"
}
```

OR:
```json
{
  "input_type": "file",
  "file_object_id": "uuid"
}
```

**Response `200`:**
```json
{
  "interaction_id": "uuid",
  "extracted_items": [
    {
      "line_number": 1,
      "product_description": "Casque de protection 3M H-700",
      "matched_product": { "id": "uuid", "sku": "PPE-HLM-3M-H700", "name": "Casque 3M H-700" },
      "confidence": 0.94,
      "quantity": 50,
      "unit_of_measure": "pcs"
    },
    {
      "line_number": 2,
      "product_description": "Gants nitrile taille L",
      "matched_product": null,
      "confidence": 0.62,
      "quantity": 100,
      "unit_of_measure": "paires"
    }
  ],
  "requires_review": true,
  "message": "Vérifiez et confirmez les articles extraits avant de créer la demande."
}
```

**Human confirmation required:** Caller must explicitly call `/api/v1/ai/rfq/extract/{interaction_id}/accept` before an RFQ is created.

---

### `POST /api/v1/ai/rfq/extract/{interaction_id}/accept`

**Purpose:** Accept AI-extracted items to create a draft RFQ.

**Auth required:** Yes | **Permission:** `ai:use`

**Request body:**
```json
{
  "organization_id": "uuid",
  "items": [
    { "line_number": 1, "accepted": true, "quantity": 50, "product_id": "uuid" },
    { "line_number": 2, "accepted": true, "quantity": 100, "product_id": null, "product_description": "Gants nitrile résistant aux huiles — Taille L" }
  ]
}
```

**Response `201`:** Draft `RFQDetailSchema`. Audit: `ai_extraction_accepted` logged.

---

### `POST /api/v1/ai/rfq/extract/{interaction_id}/reject`

**Auth required:** Yes | **Permission:** `ai:use`
**Response `204`:** Audit: `ai_extraction_rejected` logged.

---

### `POST /api/v1/ai/quotes/{rfq_id}/draft`

**Purpose:** Generate an AI quote draft for an RFQ (US-AI-02).

**Auth required:** Yes | **Permission:** `ai:use` (IDS internal only)

**Response `200`:**
```json
{
  "interaction_id": "uuid",
  "draft_items": [
    {
      "rfq_line_id": "uuid",
      "product_id": "uuid",
      "product_description": "Casque de protection 3M H-700",
      "quantity": 50,
      "unit_price": 24.5000,
      "confidence": 0.88,
      "price_source": "customer_history_QT-2025-003201"
    }
  ],
  "suggested_payment_terms": "30 jours fin de mois",
  "suggested_delivery_days": 7,
  "requires_review": true,
  "ai_draft_label": "Brouillon généré par IA — À vérifier avant envoi",
  "message": "Vérifiez toutes les lignes et les prix avant soumission."
}
```

---

### `POST /api/v1/ai/quotes/{rfq_id}/draft/{interaction_id}/accept`

**Purpose:** Accept AI draft to create a quote in `draft` status.

**Auth required:** Yes | **Permission:** `ai:use`

**Request body:** Modified draft items (user edits).

**Response `201`:** Draft `QuoteInternalSchema` with `ai_draft: true`.

---

### `POST /api/v1/ai/compliance/search`

**Purpose:** Natural language query over the compliance library (US-AI-03).

**Auth required:** Yes | **Permission:** `ai:use`

**Rate limit:** 20 requests/minute per user

**Tenant isolation:** Search scoped to caller's `organization_id` automatically.

**Request body:**
```json
{
  "query": "Nos harnais de sécurité sont-ils certifiés EN 361 ?"
}
```

**Response `200`:**
```json
{
  "interaction_id": "uuid",
  "answer": "D'après vos documents, vos harnais de sécurité modèle Petzl Falcon Ascent sont certifiés EN 361:2002 (voir certificat CERT-BV-2024-0047, valable jusqu'au 15/09/2026).",
  "sources": [
    {
      "document_id": "uuid",
      "title": "Certificat CE — Harnais Petzl Falcon",
      "expiry_date": "2026-09-15",
      "download_url_valid_for_seconds": 900
    }
  ],
  "disclaimer": "Cette réponse est générée automatiquement à partir de vos documents. Vérifiez toujours les documents originaux pour les décisions réglementaires.",
  "confidence": 0.91
}
```

---

### `GET /api/v1/ai/recommendations/reorder`

**Purpose:** AI reorder predictions for the current user's organization (US-AI-04).

**Auth required:** Yes | **Permission:** `ai:use`

**Response `200`:**
```json
{
  "items": [
    {
      "recommendation_id": "uuid",
      "product": { "id": "uuid", "name": "Gants nitrile T-L", "sku": "PPE-GLV-NIL-L" },
      "suggested_quantity": 200,
      "confidence": 0.82,
      "reason": "Commandé en moyenne toutes les 6 semaines — dernière commande il y a 5 semaines.",
      "last_order_date": "2026-06-17",
      "avg_order_interval_days": 42
    }
  ]
}
```

---

### `POST /api/v1/ai/recommendations/{recommendation_id}/act`

**Purpose:** Create a draft RFQ from a reorder suggestion.

**Auth required:** Yes | **Permission:** `rfq:create`

**Response `201`:** Draft `RFQDetailSchema`. Audit: AI recommendation acted on.

---

### `POST /api/v1/ai/recommendations/{recommendation_id}/dismiss`

**Auth required:** Yes | **Permission:** `rfq:create`
**Response `204`:** Recommendation dismissed and not shown again.

---

## 18. Audit Log Endpoints

### `GET /api/v1/audit-logs`

**Auth required:** Yes | **Permission:** `audit:read` (IDS_ADMIN, IDS_MANAGER only)

**Query params:** `entity_type`, `entity_id`, `actor_user_id`, `organization_id`, `action`, `from_date`, `to_date`, `page`, `page_size`

**Response `200`:**
```json
{
  "items": [
    {
      "id": "uuid",
      "actor": { "id": "uuid", "full_name": "Karim Mansouri", "role": "CUSTOMER_APPROVER" },
      "organization": { "id": "uuid", "name": "Sfax Petrochemical" },
      "entity_type": "quote",
      "entity_id": "uuid",
      "action": "quote_accepted",
      "description": "Devis QT-2026-004231 accepté",
      "after_state": { "status": "accepted", "accepted_at": "2026-07-29T16:00:00Z" },
      "request_id": "uuid",
      "ip_address": "196.200.x.x",
      "created_at": "2026-07-29T16:00:00Z"
    }
  ],
  "page": 1,
  "page_size": 25,
  "total": 1847
}
```

**Never returned in any context:** `before_state` or `after_state` containing passwords, tokens, or cost/margin data.

---

### `GET /api/v1/audit-logs/{entity_type}/{entity_id}`

**Purpose:** Get audit trail for a specific entity (e.g. all events on a quote).

**Auth required:** Yes | **Permission:** `audit:read`

**Response `200`:** Audit events for that entity in descending chronological order.

---

## 19. Webhook & Integration Placeholders

These endpoints are **planned for V2/V3** and are defined here as structural placeholders.

### `POST /api/v1/webhooks/whatsapp`

**Purpose:** Receive inbound WhatsApp Business API messages (V3 — RFQ via WhatsApp).

**Auth:** HMAC signature verification (WhatsApp webhook secret).

**Not user-authenticated.** Internal endpoint only.

---

### `GET /api/v1/webhooks/whatsapp` (Challenge Verification)

**Purpose:** WhatsApp webhook challenge verification (GET with `hub.challenge` param).

---

### `POST /api/v1/integrations/erp/sync-order/{id}`

**Purpose:** Manual trigger for IDS_ADMIN to sync a specific order to ERP (Odoo).

**Auth required:** Yes | **Permission:** `org:manage` (IDS_ADMIN only)

**Response `202`:** Accepted — sync runs asynchronously via Celery.

---

### `GET /api/v1/integrations/events`

**Purpose:** List outbound integration events and their status.

**Auth required:** Yes | **Permission:** `org:manage` (IDS_ADMIN only)

**Query params:** `status`, `target_system`, `entity_type`, `from_date`

**Response `200`:** Paginated `IntegrationEventSchema` list with attempt counts, error messages.

---

### `POST /api/v1/integrations/events/{id}/retry`

**Purpose:** Manually retry a failed integration event.

**Auth required:** Yes | **Permission:** `org:manage` (IDS_ADMIN only)

**Response `202`:** Retry enqueued.

---

## 20. Error Codes Reference

| Code | HTTP Status | Meaning | Common Trigger |
|---|---|---|---|
| `AUTHENTICATION_FAILED` | 401 | No credentials, invalid credentials, expired token | Login failure, cookie expired |
| `CSRF_TOKEN_MISMATCH` | 401 | CSRF token in header does not match cookie | Missing or wrong `X-CSRF-Token` |
| `PERMISSION_DENIED` | 403 | Role lacks required permission | Wrong role for endpoint |
| `TENANT_ISOLATION_VIOLATION` | 403 | Accessing another org's resource | Cross-org data access attempt |
| `NOT_FOUND` | 404 | Resource does not exist or is invisible due to tenant scope | Wrong ID, or resource belongs to other org |
| `ALREADY_EXISTS` | 409 | Unique constraint violation | Duplicate email, SKU, reference number |
| `CONFLICT` | 409 | Invalid lifecycle state transition | Submitting an already-submitted RFQ |
| `VALIDATION_ERROR` | 422 | Request body failed Pydantic validation | Missing required field, wrong type |
| `BUSINESS_RULE_VIOLATION` | 422 | Domain business rule violated | Accepting an expired quote |
| `RATE_LIMIT_EXCEEDED` | 429 | Too many requests | Auth endpoints, AI endpoints |
| `AI_SERVICE_UNAVAILABLE` | 503 | AI provider offline or feature disabled | `FEATURE_AI_ENABLED=false` |
| `STORAGE_ERROR` | 500 | File storage operation failed | MinIO/S3 unreachable |
| `INTERNAL_ERROR` | 500 | Unhandled server exception | Any unhandled exception |

---

## 21. Pagination, Filtering & Search

### Standard Parameters

| Parameter | Type | Default | Max | Description |
|---|---|---|---|---|
| `page` | integer | 1 | — | 1-indexed page number |
| `page_size` | integer | 25 | 200 | Items per page |
| `q` | string | — | 200 chars | Full-text search (trigram on PostgreSQL) |
| `status` | string | — | — | Lifecycle status — comma-separated for multi-value |
| `from_date` | ISO8601 | — | — | Start of date range (inclusive) |
| `to_date` | ISO8601 | — | — | End of date range (inclusive) |
| `organization_id` | UUID | — | — | IDS internal only — ignored for customer callers |

### Sorting

List endpoints support `sort` and `sort_dir` parameters where noted:

```
GET /api/v1/compliance?sort=expiry_date&sort_dir=asc
GET /api/v1/crm/activities?sort=activity_date&sort_dir=desc
```

Default sort is `created_at DESC` (most recent first) unless otherwise specified.

### Multi-value Filtering

Comma-separated values for `status`:
```
GET /api/v1/quotes?status=sent,pending_internal_approval
GET /api/v1/rfqs?status=submitted,in_review
```

### Search Behavior

The `q` parameter triggers a PostgreSQL trigram (`pg_trgm`) search on relevant text columns:

| Endpoint | Searched Columns |
|---|---|
| `GET /api/v1/products` | `name`, `sku`, `short_description`, `tags` |
| `GET /api/v1/rfqs` | `reference_number`, `subject`, `customer_reference` |
| `GET /api/v1/quotes` | `reference_number`, `customer_reference` |
| `GET /api/v1/orders` | `reference_number`, `customer_po_number` |
| `GET /api/v1/compliance` | `title`, `reference_number`, `issuing_body` |
| `GET /api/v1/organizations` | `name`, `tax_id`, `city` |

Minimum query length: 2 characters. Results ordered by trigram similarity score.

---

## 22. Authorization Matrix

Key: ✅ Permitted | ❌ Denied | ⚠️ Scoped (own org/resource only) | 🔴 Returns without internal fields

| Endpoint | `IDS_ADMIN` | `IDS_MANAGER` | `IDS_SALES` | `IDS_ENGINEER` | `IDS_WAREHOUSE` | `IDS_SUPPORT` | `CUSTOMER_ADMIN` | `CUSTOMER_BUYER` | `CUSTOMER_APPROVER` | `CUSTOMER_HSE` | `CUSTOMER_MAINTENANCE` |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **AUTH** | | | | | | | | | | | |
| `POST /auth/login` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| `GET /auth/me` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| `POST /auth/change-password` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| **ORGANIZATIONS** | | | | | | | | | | | |
| `GET /organizations` | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ | ⚠️ | ❌ | ❌ | ❌ | ❌ |
| `POST /organizations` | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `PATCH /organizations/{id}` | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `POST /organizations/{id}/sites` | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| **USERS** | | | | | | | | | | | |
| `GET /users` | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ | ⚠️ | ❌ | ❌ | ❌ | ❌ |
| `POST /users` | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ⚠️ | ❌ | ❌ | ❌ | ❌ |
| `POST /users/{id}/deactivate` | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ⚠️ | ❌ | ❌ | ❌ | ❌ |
| **PRODUCTS** | | | | | | | | | | | |
| `GET /products` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 🔴 | 🔴 | 🔴 | 🔴 | 🔴 |
| `POST /products` | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `PATCH /products/{id}` | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `POST /products/import` | ✅ | ✅ | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| **RFQ** | | | | | | | | | | | |
| `GET /rfqs` (all orgs) | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `GET /rfqs` (own org only) | — | — | — | — | — | — | ⚠️ | ⚠️ | ⚠️ | ⚠️ | ⚠️ |
| `POST /rfqs` | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ✅ | ❌ | ❌ | ✅ |
| `POST /rfqs/{id}/submit` | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ✅ | ❌ | ❌ | ✅ |
| `POST /rfqs/{id}/assign` | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `POST /rfqs/{id}/cancel` | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ⚠️ | ⚠️ | ❌ | ❌ | ❌ |
| **QUOTES** | | | | | | | | | | | |
| `POST /quotes` | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `GET /quotes` (IDS full schema) | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `GET /quotes` (customer schema) | — | — | — | — | — | — | 🔴 | 🔴 | 🔴 | ❌ | ❌ |
| `POST /quotes/{id}/approve` | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `POST /quotes/{id}/send` | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `POST /quotes/{id}/accept` | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ | ✅ | ❌ | ❌ |
| `POST /quotes/{id}/reject` | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ | ✅ | ❌ | ❌ |
| **ORDERS** | | | | | | | | | | | |
| `GET /orders` (all orgs) | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `GET /orders` (own org) | — | — | — | — | — | — | 🔴 | 🔴 | 🔴 | ❌ | 🔴 |
| `POST /orders/{id}/confirm` | ✅ | ✅ | ✅ | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `POST /orders/{id}/ship` | ✅ | ✅ | ✅ | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `POST /orders/{id}/deliver` | ✅ | ✅ | ✅ | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| **COMPLIANCE** | | | | | | | | | | | |
| `GET /compliance` | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ | ⚠️ | ❌ | ❌ | ⚠️ | ❌ |
| `POST /compliance` | ✅ | ✅ | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `POST /compliance/{id}/review` | ✅ | ✅ | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `GET /compliance/{id}/download` | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ | ⚠️ | ❌ | ❌ | ⚠️ | ❌ |
| **CRM** | | | | | | | | | | | |
| `GET /crm/activities` | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `POST /crm/activities` | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| **DASHBOARD** | | | | | | | | | | | |
| `GET /dashboard` (internal) | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `GET /dashboard` (customer) | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ |
| `GET /dashboard/pipeline` | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| **AI (V2)** | | | | | | | | | | | |
| `POST /ai/rfq/extract` | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `POST /ai/quotes/{rfq_id}/draft` | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `POST /ai/compliance/search` | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ | ✅ | ❌ | ❌ | ✅ | ❌ |
| `GET /ai/recommendations/reorder` | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ✅ | ✅ | ❌ | ❌ | ❌ |
| **AUDIT** | | | | | | | | | | | |
| `GET /audit-logs` | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |

---

## 23. Idempotency Rules

### Which Endpoints Require Idempotency

| Endpoint | Required? | Rationale |
|---|---|---|
| `POST /api/v1/quotes` | **Required** | Network retry on quote creation would create duplicate quotes |
| `POST /api/v1/orders` | **Required** | Orders auto-created from quote acceptance — second trigger must be caught |
| `POST /api/v1/quotes/{id}/accept` | **Required** | Double-click or retry must not create two orders |
| `POST /api/v1/files/upload` | Recommended | File re-upload on retry may be safely deduplicated |
| All other POST endpoints | Optional | Supported if header provided; no-op if key reused |

### Header

```
Idempotency-Key: 550e8400-e29b-41d4-a716-446655440000
```

Must be a UUID v4 generated by the client.

### Behavior

```
First request with key K:
  → Request is processed normally
  → Key K is stored with the response (24-hour TTL)
  → Response is returned

Second request with same key K (within 24 hours):
  → Original response is returned immediately
  → No business logic is executed
  → No duplicate record is created
  → Response header: Idempotent-Replayed: true

After 24 hours:
  → Key K expires
  → A new request with the same key creates a new resource
```

### Error on Idempotency Conflict

If the same key is used for a **different request body**:
```json
{
  "error": {
    "code": "IDEMPOTENCY_KEY_CONFLICT",
    "message": "Cette clé d'idempotence a déjà été utilisée pour une requête différente.",
    "details": {},
    "request_id": "uuid"
  }
}
```
HTTP `409 Conflict`.

### Quote-Specific Rule

When `POST /api/v1/quotes/{id}/accept` is called, the resulting `order_id` is stored on the quote. A second call with or without the idempotency key:
- Checks if `quote.status == "accepted"` → returns the existing order reference
- Does not create a second order
- This is a business-level idempotency rule, separate from the header mechanism
