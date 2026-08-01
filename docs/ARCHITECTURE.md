# IDS SupplyOS — Technical Architecture

> **Version:** 2.0 (supersedes the initial scaffold in v1.0)
> **Status:** Active — reference for all engineering decisions
> **Created:** 2026-07-28
> **Last Updated:** 2026-07-28
> **Owner:** IDS Engineering

---

## Table of Contents

1. [Architecture Overview](#1-architecture-overview)
2. [Context Diagram](#2-context-diagram)
3. [Container & Component Architecture](#3-container--component-architecture)
4. [Backend Layer Architecture](#4-backend-layer-architecture)
5. [Frontend Architecture](#5-frontend-architecture)
6. [Data Architecture](#6-data-architecture)
7. [Integration Architecture](#7-integration-architecture)
8. [AI Architecture](#8-ai-architecture)
9. [Background Job Architecture](#9-background-job-architecture)
10. [File Storage Architecture](#10-file-storage-architecture)
11. [Security Architecture](#11-security-architecture)
12. [Observability Architecture](#12-observability-architecture)
13. [Deployment Architecture](#13-deployment-architecture)
14. [Scaling Strategy](#14-scaling-strategy)
15. [Key Architectural Decisions](#15-key-architectural-decisions)
16. [Architecture Risks & Mitigations](#16-architecture-risks--mitigations)

---

## 1. Architecture Overview

### 1.1 System Classification

IDS SupplyOS is a **multi-tenant B2B SaaS platform** implemented as a **modular monolith** in a **monorepo**. It is not a microservices system. All backend business logic runs within a single deployable Python process. This is a deliberate choice for the current scale and team size (see ADR-003).

### 1.2 Guiding Principles

| Principle | Expression in this architecture |
|---|---|
| **Clean Architecture** | Domain → Application → Infrastructure → Interfaces. No layer depends on a higher layer. |
| **Tenant isolation** | `organization_id` filters every customer data query. Enforced at service layer, tested in integration tests. |
| **Security by design** | Auth, CSRF, RBAC, audit logs, and cost-data protection are structural features — not bolt-ons. |
| **Human-in-the-loop AI** | AI assists but never finalises commercial or safety decisions. Every AI output requires human confirmation. |
| **Background for heavy work** | File processing, AI inference, email delivery, and scheduled alerts run in Celery workers — never in HTTP request handlers. |
| **Observable by default** | Structured logging with correlation IDs, health endpoints, error tracking, and audit trails from day one. |
| **Evolvability** | The modular monolith can be decomposed into services along module boundaries if load demands it. AI and managed inventory are designed as pluggable extensions. |

### 1.3 High-Level Architecture

```
┌──────────────────────────────────────────────────────────────────────────┐
│                        EXTERNAL ACTORS                                   │
│  Customer Browser  │  IDS Staff Browser  │  Future API Clients           │
└────────┬───────────┴──────────┬──────────┴──────────┬────────────────────┘
         │                      │                      │
         ▼                      ▼                      ▼
┌──────────────────────────────────────────────────────────────────────────┐
│                         NGINX (Reverse Proxy / TLS Termination)          │
│   /api/v1/*  →  FastAPI     /*  →  Next.js     Rate Limiting + Security  │
└─────────────────────────────────────────────────────────────────────────┘
         │                                    │
         ▼                                    ▼
┌──────────────────┐                ┌────────────────────┐
│   FastAPI API    │                │  Next.js Web App   │
│   (Python 3.12)  │                │  (React / TS)      │
│                  │                │  App Router        │
│  ┌────────────┐  │                │  TanStack Query    │
│  │ interfaces │  │                │  React Hook Form   │
│  │ application│  │                │  Zod + shadcn/ui   │
│  │ domain     │  │                └────────────────────┘
│  │ infra      │  │
│  │ core       │  │
│  └────────────┘  │
└────────┬─────────┘
         │
    ┌────┴──────────────────────────────────┐
    │                                       │
    ▼                                       ▼
┌──────────────┐    ┌──────────┐    ┌──────────────────┐
│  PostgreSQL  │    │  Redis   │    │  MinIO / S3      │
│  (Primary DB)│    │ (Cache + │    │  (Object Storage)│
│  16-alpine   │    │  Queue)  │    │                  │
└──────────────┘    └────┬─────┘    └──────────────────┘
                         │
                    ┌────▼──────────────────────────┐
                    │  Celery Workers               │
                    │  ┌──────┐ ┌──────┐ ┌───────┐ │
                    │  │ mail │ │  ai  │ │alerts │ │
                    │  └──────┘ └──────┘ └───────┘ │
                    └───────────────────────────────┘
                                    │
                              ┌─────▼────────────────┐
                              │  External Services   │
                              │  AI Provider (OpenAI)│
                              │  SMTP / Mailgun      │
                              │  Future: ERP / WhatsApp│
                              └──────────────────────┘
```

---

## 2. Context Diagram

### 2.1 System Actors

```
┌─────────────────────────────────────────────────────────────────────────┐
│                        IDS SupplyOS Platform                            │
│                                                                         │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │                    Customer Portal (Web)                          │  │
│  │  Karim (CUSTOMER_BUYER)  ──────────────► RFQ submission           │  │
│  │  Mehdi (CUSTOMER_APPROVER) ────────────► Quote acceptance         │  │
│  │  Sana  (CUSTOMER_HSE) ─────────────────► Compliance library       │  │
│  │  Riadh (CUSTOMER_MAINTENANCE) ─────────► Technical RFQs           │  │
│  └──────────────────────────────────────────────────────────────────┘  │
│                                                                         │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │                    IDS Internal Portal (Web)                      │  │
│  │  Mohamed (IDS_SALES)    ────────────────► Quote creation + CRM    │  │
│  │  Yasmine (IDS_ENGINEER) ────────────────► Catalogue + Compliance  │  │
│  │  Amine   (IDS_WAREHOUSE)────────────────► Order status updates    │  │
│  │  Leila   (IDS_MANAGER)  ────────────────► Dashboard + Approval    │  │
│  │  IDS_ADMIN              ────────────────► User + system config    │  │
│  └──────────────────────────────────────────────────────────────────┘  │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
         │                              │
         ▼                              ▼
┌─────────────────┐          ┌──────────────────────┐
│  Email Provider  │          │  AI Provider         │
│  (SMTP/Mailgun) │          │  (OpenAI / local LLM)│
│                 │          │                      │
│  Notifications  │          │  RFQ extraction (V2) │
│  Alerts         │          │  Quote copilot (V2)  │
│  Invitations    │          │  RAG search (V2)     │
└─────────────────┘          └──────────────────────┘
         │
         ▼
┌─────────────────┐          ┌──────────────────────┐
│  Object Storage  │          │  Future Integrations │
│  (MinIO / S3)   │          │                      │
│                 │          │  Odoo ERP (V2)       │
│  Documents      │          │  WhatsApp Business   │
│  Certificates   │          │  Carrier APIs (V3)   │
│  Product images │          │  Supplier Portal (V2)│
└─────────────────┘          └──────────────────────┘
```

### 2.2 Trust Boundaries

```
INTERNET (untrusted)
    │
    ▼  TLS termination, rate limiting, CORS
NGINX (DMZ)
    │
    ▼  Authentication, RBAC, tenant isolation
API LAYER (FastAPI)
    │
    ▼  Parameterised queries, no raw SQL
DATABASE (PostgreSQL)

INTERNAL NETWORK ONLY (not reachable from internet):
  - Redis
  - MinIO
  - Celery workers
  - PostgreSQL admin ports
```

---

## 3. Container & Component Architecture

### 3.1 Runtime Containers

| Container | Image | Role | Scaling Unit |
|---|---|---|---|
| `nginx` | `nginx:alpine` | TLS termination, reverse proxy, rate limiting, static file serving | Horizontal (load balancer in front) |
| `api` | Custom Python 3.12 | FastAPI application server — handles all HTTP requests | Horizontal (stateless — session in cookie + DB) |
| `worker` | Same as `api` | Celery task workers — email, AI, file processing, scheduled alerts | Horizontal (add workers per queue) |
| `web` | Custom Node 20 | Next.js SSR/SSG server — renders customer and IDS portals | Horizontal (stateless) |
| `postgres` | `postgres:16-alpine` | Primary relational database — all persistent business data | Vertical primary + read replicas (V2) |
| `redis` | `redis:7-alpine` | Celery broker + result backend + session cache + rate-limit counters | Vertical → cluster (V3) |
| `minio` | `minio/minio` | S3-compatible object storage — documents, images, exports | Vertical → distributed mode (V3) |
| `mailhog` | `mailhog/mailhog` | SMTP trap for development only — replaced by real provider in staging/prod | N/A (dev only) |

### 3.2 Internal Port Map

| Service | Internal Port | External (Dev) | Notes |
|---|---|---|---|
| nginx | 80, 443 | 80 | TLS in production |
| api | 8000 | 8000 | Behind nginx in all envs |
| web | 3000 | 3000 | Behind nginx in all envs |
| postgres | 5432 | 5432 | Not exposed in production |
| redis | 6379 | 6379 | Not exposed in production |
| minio API | 9000 | 9000 | Not exposed in production |
| minio Console | 9001 | 9001 | Dev only |
| mailhog SMTP | 1025 | 1025 | Dev only |
| mailhog UI | 8025 | 8025 | Dev only |

### 3.3 Celery Queue Architecture

```
Redis Broker
├── Queue: default     — General low-priority tasks
├── Queue: email       — All email notification dispatch
├── Queue: ai          — AI inference tasks (long-running, isolated)
├── Queue: files       — File processing, virus scanning (future)
└── Queue: scheduled   — Periodic jobs (compliance alerts, expiry checks)

Worker Groups:
├── Worker A (concurrency=4)  — default + email queues
├── Worker B (concurrency=2)  — ai queue (GPU-adjacent if local LLM)
└── Worker C (concurrency=2)  — files + scheduled queues
```

---

## 4. Backend Layer Architecture

### 4.1 Clean Architecture Layer Map

```
┌──────────────────────────────────────────────────────────────────────┐
│  interfaces/          FastAPI layer — HTTP in, HTTP out only         │
│  ├── routers/         Thin route handlers, dependency injection      │
│  ├── schemas/         Pydantic v2 request / response schemas         │
│  └── dependencies.py  Auth, DB session, permissions — FastAPI Depends│
├──────────────────────────────────────────────────────────────────────┤
│  application/         Business logic — no framework imports          │
│  ├── services/        Orchestrate domain + infrastructure            │
│  ├── use_cases/       Single-purpose actions (alternative to service)│
│  └── dtos/            Data Transfer Objects between layers           │
├──────────────────────────────────────────────────────────────────────┤
│  domain/              Pure Python — no ORM, no FastAPI, no DB        │
│  ├── enums/           Status lifecycles with transition rules        │
│  ├── models/          Domain entities (dataclasses / value objects)  │
│  └── value_objects/   Immutable primitives (Money, Email, TaxID)     │
├──────────────────────────────────────────────────────────────────────┤
│  infrastructure/      Framework-dependent implementations            │
│  ├── database/        SQLAlchemy 2.0 ORM models + repositories       │
│  ├── storage/         S3/MinIO file storage adapter                  │
│  ├── email/           SMTP / Mailgun email sender adapter            │
│  ├── ai/              AI provider abstraction (OpenAI / local)       │
│  └── celery/          Celery app + task definitions                  │
├──────────────────────────────────────────────────────────────────────┤
│  core/                Shared infrastructure — used by all layers     │
│  ├── config.py        Pydantic Settings — all env vars               │
│  ├── security.py      JWT, bcrypt, CSRF tokens                       │
│  ├── permissions.py   RBAC roles + permissions map                   │
│  ├── errors.py        Domain exceptions + FastAPI exception handlers  │
│  ├── logging.py       structlog config, sensitive field redaction    │
│  ├── pagination.py    Page[T] generic, PaginationParams              │
│  └── dependencies.py  FastAPI dependency factories                   │
└──────────────────────────────────────────────────────────────────────┘
```

### 4.2 Dependency Rule (Enforced)

```
interfaces   ──► application ──► domain
     │               │
     └──► core ◄─────┘
               ▲
          infrastructure
               │
     (infrastructure implements ports defined in application)
```

**Violations that must never occur:**
- `domain/` imports from `infrastructure/`, `interfaces/`, or `application/`
- `application/` imports `FastAPI`, `Request`, `Response`, `Depends`
- `interfaces/routers/` contains business logic (conditionals on business state)
- `infrastructure/` queries bypass the repository abstraction

### 4.3 Module Breakdown by Backend Service

Each product module maps to a service + router + schema bundle:

| Module | Service Class | Router Prefix | Key Models |
|---|---|---|---|
| Auth | `AuthService` | `/api/v1/auth` | `User`, `UserSession` |
| Organizations | `OrganizationService` | `/api/v1/organizations` | `Organization`, `OrganizationSite` |
| Users | `UserService` | `/api/v1/users` | `User` |
| Catalogue | `ProductService`, `CategoryService` | `/api/v1/products`, `/api/v1/categories` | `Product`, `ProductCategory`, `ProductDocument` |
| RFQ | `RFQService` | `/api/v1/rfqs` | `RFQ`, `RFQItem`, `RFQDocument` |
| Quote | `QuoteService` | `/api/v1/quotes` | `Quote`, `QuoteItem`, `QuoteDocument` |
| Order | `OrderService` | `/api/v1/orders` | `Order`, `OrderItem`, `OrderEvent` |
| Compliance | `ComplianceService` | `/api/v1/compliance` | `ComplianceDocument` |
| CRM | `CRMService` | `/api/v1/crm` | `CRMActivity` |
| Notifications | `NotificationService` | `/api/v1/notifications` | `Notification` |
| Dashboard | `DashboardService` | `/api/v1/dashboard` | (read from multiple models) |
| Audit | `AuditService` | `/api/v1/audit` (IDS_ADMIN only) | `AuditLog` |
| AI (V2) | `AIService` (abstraction) | `/api/v1/ai` | `AIInteractionLog` (future) |
| Inventory (V2) | `InventoryService` | `/api/v1/inventory` | `ManagedInventory` (future) |

### 4.4 Request Lifecycle

```
HTTP Request
  │
  ▼ Nginx (rate limit, TLS, routing)
  │
  ▼ FastAPI middleware stack
  │  ├── request_id_middleware   (inject/read X-Request-ID)
  │  ├── GZipMiddleware          (compress responses > 1KB)
  │  └── CORSMiddleware          (validate Origin header)
  │
  ▼ Router function
  │  ├── Depends(get_current_user)      → validate JWT, build CurrentUser
  │  ├── Depends(get_db_session)        → open AsyncSession
  │  ├── Depends(require_permission())  → RBAC check
  │  └── Body validation (Pydantic)     → 422 on failure
  │
  ▼ Service call (application layer)
  │  ├── Business rules validation
  │  ├── Domain state transition check
  │  ├── Repository calls (infrastructure)
  │  └── Async background task dispatch (Celery)
  │
  ▼ Response serialization (Pydantic schema)
  │  └── Customer schemas EXCLUDE: cost_price, margin, internal_notes
  │
  ▼ HTTP Response + X-Request-ID header
```

### 4.5 API Conventions

All APIs follow these conventions without exception:

**Base path:** `/api/v1/`

**Pagination (list endpoints):**
```json
{
  "items": [...],
  "page": 1,
  "page_size": 25,
  "total": 142
}
```

**Error envelope:**
```json
{
  "error": {
    "code": "PERMISSION_DENIED",
    "message": "Vous n'avez pas accès à cette ressource.",
    "details": {},
    "request_id": "550e8400-e29b-41d4-a716-446655440000"
  }
}
```

**Standard error codes:**

| Code | HTTP | Trigger |
|---|---|---|
| `AUTHENTICATION_FAILED` | 401 | No token, expired token, bad credentials |
| `PERMISSION_DENIED` | 403 | Role lacks required permission |
| `TENANT_ISOLATION_VIOLATION` | 403 | Cross-tenant access attempt |
| `NOT_FOUND` | 404 | Record does not exist (or hidden by tenant scope) |
| `ALREADY_EXISTS` | 409 | Duplicate unique field |
| `CONFLICT` | 409 | Invalid lifecycle state transition |
| `VALIDATION_ERROR` | 422 | Pydantic body validation failure |
| `BUSINESS_RULE_VIOLATION` | 422 | Business constraint violated |
| `RATE_LIMIT_EXCEEDED` | 429 | Rate limiter triggered |
| `INTERNAL_ERROR` | 500 | Unhandled exception |

**Idempotency:** Quote and Order creation endpoints accept `Idempotency-Key` header. If a key is reused within 24 hours, the original response is returned without creating a duplicate.

**Timestamps:** ISO 8601 with timezone (`2026-07-28T14:32:00+01:00`). All stored as `timestamptz` in PostgreSQL.

**IDs:** UUID v4, lowercase hyphenated string in JSON.

**HTTP methods:** `GET` (read), `POST` (create), `PUT` (full replace — rarely used), `PATCH` (partial update), `DELETE` (hard delete — restricted to admin on non-business records).

**Status transitions:** Triggered via dedicated sub-resource endpoints:
```
POST /api/v1/rfqs/{id}/submit
POST /api/v1/rfqs/{id}/cancel
POST /api/v1/quotes/{id}/submit-for-approval
POST /api/v1/quotes/{id}/approve
POST /api/v1/quotes/{id}/send
POST /api/v1/quotes/{id}/accept
POST /api/v1/quotes/{id}/reject
POST /api/v1/orders/{id}/confirm
POST /api/v1/orders/{id}/ship
POST /api/v1/orders/{id}/deliver
```

This avoids PATCH-based status changes and makes permissions and audit logging unambiguous.

---

## 5. Frontend Architecture

### 5.1 Application Structure

```
apps/web/src/
├── app/                        Next.js App Router
│   ├── (auth)/                 Unauthenticated layout group
│   │   └── auth/login/         Login page
│   ├── (portal)/               Authenticated layout group
│   │   ├── layout.tsx          Portal shell: sidebar + topnav + auth guard
│   │   ├── dashboard/          Role-aware dashboard
│   │   ├── rfqs/               RFQ list + detail + create
│   │   ├── quotes/             Quote list + detail + approve/accept flow
│   │   ├── orders/             Order list + detail + tracking
│   │   ├── catalogue/          Product browse + search + detail
│   │   ├── compliance/         Compliance library + upload
│   │   ├── crm/                CRM activity (IDS internal only)
│   │   └── admin/              User management, org management (IDS_ADMIN)
│   └── api/                    Next.js API routes (health check only)
│
├── components/                 Shared, reusable, role-agnostic UI
│   ├── ui/                     Primitives: Button, Input, Badge, Modal, Table
│   ├── layout/                 Sidebar, TopNav, PageHeader, Providers
│   ├── shared/                 StatusBadge, FileUpload, DatePicker, EmptyState
│   └── data/                   DataTable, Pagination, FilterBar, SearchInput
│
├── features/                   Domain-specific feature modules
│   ├── auth/                   Login form, auth hooks, password change
│   ├── rfq/                    RFQ form, line item editor, status timeline
│   ├── quotes/                 Quote viewer, acceptance flow, line items
│   ├── orders/                 Order list, event timeline, tracking
│   ├── catalogue/              Product grid, product detail, document tab
│   ├── compliance/             Document library, upload form, expiry alerts
│   ├── crm/                    Activity form, activity feed (IDS only)
│   ├── dashboard/              Widget components per role
│   └── admin/                  User table, org editor (admin only)
│
├── lib/
│   ├── api/
│   │   ├── client.ts           Axios instance: CSRF, X-Request-ID, 401 retry
│   │   └── endpoints/          Per-module typed API call functions
│   ├── auth/
│   │   ├── auth-context.tsx    AuthProvider, useAuth, usePermission
│   │   └── types.ts            User, Role, Permission TypeScript types
│   ├── validation/             Shared Zod schemas
│   └── constants.ts            QUERY_KEYS, labels, limits, routes
│
├── hooks/
│   ├── useCurrentUser.ts       Access current user from AuthContext
│   ├── usePermission.ts        Boolean permission check
│   ├── usePagination.ts        Page/page_size query params management
│   ├── useToast.ts             Imperative toast notification
│   └── useFileUpload.ts        File drag-drop, progress, validation
│
└── types/
    ├── api.d.ts                Generated from OpenAPI spec (pnpm generate:api)
    └── index.ts                Re-exports + manual augmentations
```

### 5.2 Portal Routing Strategy

```
/auth/login                    → Public, redirect to /dashboard if authenticated
/auth/change-password          → Authenticated, any role

/dashboard                     → Role-aware: IDS dashboard OR customer dashboard

/rfqs                          → Customer: own RFQs | IDS: all RFQs
/rfqs/new                      → Customer only (rfq:create permission)
/rfqs/[id]                     → Scoped by role (customer sees own only)

/quotes                        → Customer: received quotes | IDS: all quotes
/quotes/[id]                   → Customer: no cost/margin | IDS: full view
/quotes/[id]/approve           → IDS_MANAGER / IDS_ADMIN only
/quotes/[id]/accept            → CUSTOMER_APPROVER / CUSTOMER_ADMIN only

/orders                        → Customer: own orders | IDS: all orders
/orders/[id]                   → Customer: no internal notes | IDS: full

/catalogue                     → All authenticated users
/catalogue/[id]                → All authenticated users (visibility filtered at API)

/compliance                    → CUSTOMER_HSE, CUSTOMER_ADMIN, IDS users
/compliance/upload             → IDS_ENGINEER, IDS_ADMIN only

/crm                           → IDS internal only (403 for customer roles)

/admin                         → IDS_ADMIN, IDS_MANAGER only
/admin/users                   → IDS_ADMIN only
/admin/organizations           → IDS_ADMIN, IDS_MANAGER only
```

### 5.3 Auth Guard Pattern

All portal pages use a layout-level auth guard (not per-page):

```typescript
// app/(portal)/layout.tsx
// Server Component: reads cookie server-side
// If no valid session → redirect("/auth/login")
// If insufficient role → redirect("/dashboard") with toast
```

Client-side permission gates use the `usePermission()` hook to conditionally render sensitive UI elements. API-level enforcement is always the true security boundary.

### 5.4 State Management

| Concern | Solution | Rationale |
|---|---|---|
| Server state (API data) | TanStack Query | Caching, refetching, background updates, optimistic mutations |
| Form state | React Hook Form + Zod | Typed, validated, performant |
| UI-only state | React `useState` / `useReducer` | Simple, co-located |
| Global UI state | Zustand (sparingly) | Toast queue, sidebar open/closed, global notification count |
| Auth state | Custom context + TanStack Query `/me` | Single source — no duplication |

**Prohibited patterns:**
- Redux (unnecessary complexity)
- Storing API data in Zustand (use TanStack Query instead)
- Prop drilling beyond 2 levels (use context or co-location)

### 5.5 Dual Portal Strategy

The same Next.js application serves both the **IDS internal portal** and the **customer portal**. There is no separate deployment. Portal identity is determined by the authenticated user's role:

```
IDS_* roles       → IDS portal navigation + IDS dashboard
CUSTOMER_* roles  → Customer portal navigation + customer dashboard
```

Route-level access is controlled by:
1. Server-side auth check in `(portal)/layout.tsx`
2. Permission-gate components (`<PermissionGate permission="rfq:read:all">`)
3. API-level RBAC (true enforcement — UI gating is UX, not security)

---

## 6. Data Architecture

### 6.1 Schema Design Principles

| Convention | Rule |
|---|---|
| Primary keys | UUID v4 — `gen_random_uuid()` server default |
| Timestamps | `timestamptz` — all stored in UTC, displayed in Africa/Tunis |
| Money | `NUMERIC(18,4)` — never FLOAT or REAL |
| Percentages | `NUMERIC(5,4)` — e.g., `0.1900` = 19% TVA |
| String IDs | `VARCHAR` with explicit lengths |
| Unstructured data | `JSONB` only when schema is genuinely variable (AI data, product attributes) |
| Table names | `snake_case` plural |
| Column names | `snake_case` |
| Foreign keys | Always explicit with `ON DELETE` behaviour defined |
| Indexes | Every FK column indexed; composite indexes for common query patterns |
| Soft delete | Status field for business records; `is_active` for reference data |

### 6.2 Tenant Isolation Enforcement

```
Every table that holds customer data has organization_id.

Query pattern (repository layer):
  SELECT * FROM rfqs
  WHERE organization_id = :current_user.organization_id  ← ALWAYS
  AND status = :status
  AND id = :id

IDS internal users:
  May query across organization_id with appropriate permission.
  Still cannot see cost/margin data for customer schemas.

Cross-tenant violation:
  Raises TenantIsolationError → 403 response.
  Logged to audit_log with severity HIGH.
```

### 6.3 Entity Relationship Overview

```
organizations
  └─► organization_sites
  └─► users (organization_id)
        └─► user_sessions
  └─► rfqs (organization_id)
        └─► rfq_items (product_id? → products)
        └─► rfq_documents
  └─► quotes (organization_id)
        └─► quote_items (product_id? → products)
        └─► quote_documents
        └── linked to rfq (rfq_id)
  └─► orders (organization_id)
        └─► order_items (product_id? → products)
        └─► order_events
        └── linked to quote (quote_id)
  └─► compliance_documents (organization_id)
        └── optionally linked to: site, product, order
  └─► crm_activities (organization_id)
  └─► notifications (user_id ∈ organization)

products (global, not tenant-scoped)
  └─► product_documents
  └─► product_categories (hierarchical, self-referential)

audit_logs (append-only, system-wide)
```

### 6.4 Sensitive Field Registry

Fields that must never appear in customer-facing API responses, logs, or AI prompts sent to customer-facing endpoints:

| Field | Table | Protection Mechanism |
|---|---|---|
| `cost_price` | `products` | Excluded from `ProductPublicSchema`; `quote:read:internal` permission required |
| `supplier_id`, `supplier_sku` | `products` | Same as above |
| `total_cost`, `gross_margin` | `quotes` | Excluded from `QuoteCustomerSchema`; internal schema only |
| `unit_cost`, `line_margin` | `quote_items` | Excluded from `QuoteItemCustomerSchema` |
| `internal_notes` | `quotes`, `rfqs`, `orders` | Excluded from all customer-facing schemas |
| `hashed_password` | `users` | Never serialised; excluded from all response schemas |
| `mfa_secret` | `users` | Never serialised; write-only field |
| `refresh_token_hash` | `user_sessions` | Write-only; never returned via API |

**Testing requirement:** Integration tests verify that calling the quote detail endpoint as a `CUSTOMER_APPROVER` never returns any of the internal fields, even if the underlying ORM model contains them.

### 6.5 Database Migration Strategy

- **Tool:** Alembic with async-compatible environment
- **Driver:** `asyncpg` for application; `psycopg2` for Alembic sync operations
- **Naming:** `{sequence}_{description}.py` — e.g., `0002_add_managed_inventory.py`
- **Policy:** Never edit a migration that has been applied to production. Create a new migration.
- **CI:** Migrations are validated in CI against a clean PostgreSQL container before merge.
- **Schema in code:** SQLAlchemy ORM models are the source of truth. Never alter the schema via raw SQL in production.

---

## 7. Integration Architecture

### 7.1 Email Integration

**MVP:**
- Transport: SMTP via `aiosmtplib` (async)
- Provider: Any SMTP-compatible service (Mailhog dev → Mailgun/Postmark staging/prod)
- Configuration: `EMAIL_BACKEND`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD` environment variables
- Templates: Jinja2 HTML + plain-text fallback, IDS-branded
- Delivery: Always async via Celery `email` queue — never blocks HTTP response
- Bounce/delivery tracking: Planned via Mailgun webhooks (V2)

**Events that trigger email:**

| Trigger | Recipients |
|---|---|
| RFQ submitted | Assigned IDS_SALES + IDS_MANAGER |
| RFQ status changed | CUSTOMER_BUYER, CUSTOMER_ADMIN |
| Quote sent to customer | CUSTOMER_APPROVER, CUSTOMER_ADMIN |
| Quote accepted | IDS_SALES, IDS_MANAGER |
| Quote rejected | IDS_SALES |
| Quote expired | Customer + IDS_SALES |
| Order status changed | CUSTOMER_BUYER, CUSTOMER_ADMIN |
| Order delivered | Customer |
| Compliance doc expiring | CUSTOMER_HSE + org's IDS_SALES |
| Compliance doc expired | Same |

**Adapter interface (in `infrastructure/email/`):**
```python
class EmailAdapter(Protocol):
    async def send(self, to: list[str], subject: str,
                   html_body: str, text_body: str) -> None: ...
```

Implementations: `SMTPEmailAdapter`, `MailgunEmailAdapter` (V2). Swap via config without changing callers.

### 7.2 Object Storage Integration

**Adapter interface:**
```python
class StorageAdapter(Protocol):
    async def upload(self, key: str, data: bytes, content_type: str) -> str: ...
    async def get_presigned_url(self, key: str, expiry_seconds: int) -> str: ...
    async def delete(self, key: str) -> None: ...
```

**Bucket strategy:**

| Bucket | Content | Access Policy |
|---|---|---|
| `ids-documents` | Product documents, compliance files, RFQ attachments | Private — signed URLs only |
| `ids-products` | Product images | Private — signed URLs (public product images via CDN in V2) |
| `ids-exports` | Customer data exports, generated reports | Private — time-limited signed URLs |

**Key structure:** `{bucket}/{organization_id}/{entity_type}/{entity_id}/{uuid}_{filename}`

Example: `ids-documents/a3f2.../compliance/c9b1.../e4d0_cert-ce-helmet.pdf`

**File validation (before storage):**
1. MIME type verification via `python-magic` (checks file content, not extension)
2. Maximum size: 25 MB per file
3. Filename sanitization: strip path components, replace special chars
4. Allowed types: PDF, JPG, PNG, WEBP, DOCX, XLSX (configurable per upload context)

### 7.3 Future: Odoo / ERP Integration

**Target phase:** V2

**Pattern:** Event-driven outbound push from IDS SupplyOS to ERP when orders are confirmed.

```
Order confirmed
  → Celery task: POST /odoo/api/create_sale_order (or XML-RPC)
  → Map IDS order fields → Odoo sale order fields
  → Store Odoo order ID on IDS Order record (external_id field)
```

**Avoiding tight coupling:**
- ERP integration is implemented in `infrastructure/erp/` as a replaceable adapter
- IDS SupplyOS is the system of record for procurement workflow; Odoo is the financial system of record
- Failed ERP sync does not roll back the IDS order — it retries with exponential backoff and alerts IDS_ADMIN

### 7.4 Future: WhatsApp Business Integration

**Target phase:** V2 (notifications only) / V3 (RFQ submission via WhatsApp)

**V2 pattern (outbound notifications only):**
```
Order shipped event
  → Celery task
  → WhatsApp Business API: send template message to customer phone
```

**V3 pattern (inbound RFQ from WhatsApp):**
```
Customer sends WhatsApp message with product list
  → WhatsApp webhook → IDS SupplyOS webhook endpoint
  → AI extraction (US-AI-01) parses message
  → Draft RFQ created for IDS_SALES to review
  → IDS_SALES confirms and submits
```

This pattern respects the human-in-the-loop requirement — WhatsApp messages never auto-create submitted RFQs.

### 7.5 Future: Carrier / Logistics API Integration

**Target phase:** V3

**Pattern:** Outbound polling or webhook subscription per carrier:
```
Order shipped (tracking number set by IDS_WAREHOUSE)
  → Celery periodic task: query carrier API for status update
  → Create OrderEvent if status changed
  → Customer notified automatically
```

Carriers likely relevant to Tunisia: TNT, DHL, Aramex, local services.

---

## 8. AI Architecture

### 8.1 Design Philosophy

AI is an **opt-in enhancement layer**, not a core dependency. All MVP workflows operate correctly with AI disabled (`FEATURE_AI_ENABLED=false`). The AI layer is introduced in V2 and must respect:

1. **Human-in-the-loop:** Every AI output that affects a business record requires explicit human confirmation before persistence.
2. **Tenant isolation:** Customer A's data never appears in AI context for Customer B.
3. **No cost/margin exposure:** Internal pricing fields are never included in prompts visible to customer users.
4. **Auditability:** All AI interactions stored with input, output, confidence, and human acceptance/rejection.
5. **Provider abstraction:** No hardcoded OpenAI calls in business logic. All calls via `AIService`.

### 8.2 AI Service Abstraction

```
application/services/ai_service.py
  class AIService:
    def __init__(self, provider: AIProvider): ...
    async def extract_rfq_items(self, text: str, org_id: UUID) -> RFQExtractionResult: ...
    async def draft_quote(self, rfq: RFQ, history: list[Quote]) -> QuoteDraftResult: ...
    async def search_compliance(self, query: str, org_id: UUID) -> ComplianceSearchResult: ...
    async def recommend_products(self, customer_history: list[Order]) -> list[Product]: ...

infrastructure/ai/
  protocols.py     — AIProvider Protocol (abstract interface)
  openai.py        — OpenAIProvider (implements AIProvider)
  local.py         — LocalLLMProvider (implements AIProvider, uses Ollama in dev)
  mock.py          — MockAIProvider (for tests)
```

Provider is injected via dependency injection — swapped via `AI_PROVIDER` env variable.

### 8.3 RAG Pipeline Architecture (V2)

```
Document Ingestion (background job):
  New ProductDocument or ComplianceDocument uploaded
    → Celery task: extract text (PDF → pypdf, DOCX → python-docx)
    → Chunk text (512 token chunks, 50 token overlap)
    → Embed each chunk (text-embedding-3-small via OpenAI or local)
    → Store in vector store with metadata:
        { org_id, document_id, document_type, chunk_index, text }

Query (compliance assistant):
  User question + org_id
    → Embed question
    → Vector similarity search (pgvector or Chroma)
        WHERE org_id = :org_id  ← TENANT ISOLATION ENFORCED
    → Retrieve top-K chunks
    → Build prompt: system + retrieved chunks + user question
    → LLM generates response
    → Response + citations returned to user
    → Interaction logged to ai_interaction_logs table
```

**Vector store options:**
- MVP AI: `pgvector` extension on existing PostgreSQL (simplest, no new service)
- Scale: Chroma or Weaviate as separate service (V3)

### 8.4 AI Interaction Audit Log

```sql
CREATE TABLE ai_interaction_logs (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id UUID NOT NULL,
  user_id         UUID NOT NULL,
  feature         VARCHAR(50) NOT NULL,  -- rfq_extraction, quote_draft, compliance_search
  input_hash      TEXT NOT NULL,         -- SHA-256 of input (not raw input for privacy)
  output_summary  TEXT,                  -- Truncated output for audit
  confidence      NUMERIC(5,4),
  documents_used  JSONB,                 -- List of source document IDs
  human_action    VARCHAR(20),           -- accepted | rejected | modified | pending
  human_action_at TIMESTAMPTZ,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

**Note:** Raw AI prompt content is NOT stored (privacy + cost). Only the input hash, output summary, and document citations are stored.

---

## 9. Background Job Architecture

### 9.1 Celery Configuration

```
Broker:  Redis (db=1) — celery_broker_url
Backend: Redis (db=2) — celery_result_backend

Task serialisation: JSON
Task routing: explicit queue per task type
Retry policy:     max_retries=3, countdown=60 * 2 ** attempt (exponential)
Task time limit:  300s (email), 600s (AI), 60s (default)
```

### 9.2 Task Catalogue

| Task | Queue | Trigger | Retry |
|---|---|---|---|
| `send_notification_email` | email | Any business event (RFQ, quote, order, compliance) | Yes — 3× |
| `send_in_app_notification` | default | Same as above | Yes — 3× |
| `process_file_upload` | files | Document uploaded (MIME validation, thumbnail) | Yes — 2× |
| `generate_presigned_url_cache` | default | File download requested | No |
| `check_compliance_expiry` | scheduled | Daily at 07:00 Tunisia time | Yes — 2× |
| `expire_stale_quotes` | scheduled | Daily at 01:00 Tunisia time | Yes — 2× |
| `extract_rfq_from_text` | ai | IDS_SALES triggers AI extraction (V2) | Yes — 2× |
| `draft_quote_with_ai` | ai | IDS_SALES triggers quote copilot (V2) | Yes — 2× |
| `generate_embeddings` | ai | Document uploaded and marked AI-indexable (V2) | Yes — 2× |
| `predict_reorders` | ai | Weekly scheduled job (V2) | Yes — 2× |
| `export_customer_data` | default | IDS_ADMIN triggers data export | Yes — 1× |
| `sync_order_to_erp` | default | Order confirmed (V2) | Yes — 5× |

### 9.3 Scheduled Tasks (Celery Beat)

```python
CELERY_BEAT_SCHEDULE = {
    "check-compliance-expiry-daily": {
        "task": "app.infrastructure.celery.tasks.compliance.check_expiry",
        "schedule": crontab(hour=7, minute=0),  # 07:00 Tunisia time
    },
    "expire-stale-quotes-daily": {
        "task": "app.infrastructure.celery.tasks.quotes.expire_stale",
        "schedule": crontab(hour=1, minute=0),  # 01:00 nightly
    },
    "predict-reorders-weekly": {  # V2
        "task": "app.infrastructure.celery.tasks.ai.predict_reorders",
        "schedule": crontab(day_of_week=1, hour=6, minute=0),  # Monday 06:00
    },
}
```

### 9.4 Task Failure Handling

```
Task fails:
  → Retry with exponential backoff (60s, 120s, 240s)
  → After max_retries: mark as FAILURE, log to structured log + Sentry
  → Critical tasks (ERP sync): alert IDS_ADMIN via in-app notification
  → Non-critical tasks (email): log failure; platform continues operating

Dead letter queue:
  → Failed tasks stored in Redis for 24h
  → IDS_ADMIN can view and retry from admin panel (V2 feature)
```

---

## 10. File Storage Architecture

### 10.1 Upload Flow

```
Browser (multipart/form-data)
  │
  ▼ FastAPI endpoint (max 25MB enforced by Nginx + FastAPI)
  │
  ▼ MIME validation (python-magic checks file content bytes)
  │
  ▼ Filename sanitization
  │
  ▼ Upload to MinIO/S3 via boto3 (async-compatible wrapper)
  │  Key: {bucket}/{org_id}/{entity_type}/{entity_id}/{uuid}_{safe_filename}
  │
  ▼ Store file metadata in database (file_key, file_name, mime_type, file_size_bytes)
  │
  ▼ Return document record (no URL — URL is generated on demand)
```

### 10.2 Download Flow

```
Browser requests document download
  │
  ▼ API: GET /api/v1/compliance/{doc_id}/download
  │
  ▼ Auth + permission check + tenant isolation check
  │
  ▼ Generate pre-signed URL (15-minute expiry default)
  │  MinIO: presigned_url = client.presigned_get_object(bucket, key, expires=900)
  │
  ▼ Return { url: "https://...", expires_at: "..." }
  │
  ▼ Browser fetches from MinIO/S3 directly (reduces API server load)
  │
  ▼ Download logged to audit_log
```

### 10.3 Storage Key Conventions

```
{bucket}/{organization_id or "global"}/{entity_type}/{entity_id}/{uuid}_{sanitized_filename}

Examples:
  ids-documents/f4a2.../compliance/c9b1.../a3d0_cert-ce-harness-2026.pdf
  ids-documents/global/products/p8e2.../c0a1_datasheet-gloves-fr.pdf
  ids-products/global/products/p8e2.../thumb_glove-image.jpg
  ids-exports/f4a2.../exports/req_20260728/customer_data_export.zip
```

`organization_id = global` for IDS-owned resources (product documents) accessible to all authenticated users.

---

## 11. Security Architecture

### 11.1 Authentication Flow

```
Login (POST /api/v1/auth/login):
  ├── Validate email + password against bcrypt hash (cost=12)
  ├── Check is_active = true
  ├── Create access_token (JWT, HS256, 30min) with claims: sub, role, org_id, jti
  ├── Create refresh_token (JWT, HS256, 7d)
  ├── Hash refresh_token (SHA-256) → store in user_sessions
  ├── Generate CSRF token (secrets.token_urlsafe(32))
  ├── Set httpOnly cookies: ids_access, ids_refresh
  ├── Set JS-readable cookie: ids_csrf (not httpOnly)
  └── Return { access_token, expires_in } in response body (for API clients)

Token refresh (POST /api/v1/auth/refresh):
  ├── Read refresh_token from cookie or body
  ├── Hash and look up in user_sessions (must be non-revoked + non-expired)
  ├── Revoke old session (rotation)
  ├── Issue new token pair
  └── Set new cookies + return new access_token

Logout (POST /api/v1/auth/logout):
  ├── Revoke current session in user_sessions
  ├── Clear all auth cookies
  └── Log to audit_log

Request authentication:
  ├── Read JWT from ids_access cookie OR Authorization: Bearer header
  ├── Verify signature + expiry + type claim
  ├── Extract user_id, role, org_id
  └── Build CurrentUser (injected via Depends)
```

### 11.2 CSRF Protection

```
Write requests with cookie-based auth:
  ├── Client reads ids_csrf cookie value (JS-accessible)
  ├── Client includes X-CSRF-Token: {value} header
  ├── API compares header vs cookie using secrets.compare_digest()
  └── Mismatch → 401 CSRF_TOKEN_MISMATCH

Not enforced when:
  └── Authorization: Bearer header is present (API clients manage their own CSRF)
```

### 11.3 RBAC Enforcement Chain

```
Router:
  @router.post("/quotes/{id}/accept")
  async def accept_quote(
    id: UUID,
    user: CurrentUser = Depends(get_current_user),
    _: None = Depends(require_permission(Permission.QUOTE_ACCEPT)),
    session: AsyncSession = Depends(get_db_session),
  ):
    ...

require_permission factory:
  → Checks user.role against ROLE_PERMISSIONS map
  → If missing: raises PermissionDeniedError → 403

Service layer (secondary check):
  → QuoteService.accept_quote():
    if quote.organization_id != user.organization_id and not user.is_ids_internal:
      raise TenantIsolationError()
    → This catches any router-level bypass
```

### 11.4 Rate Limiting

Implemented at Nginx level (primary) and FastAPI middleware (secondary):

| Endpoint | Limit | Window |
|---|---|---|
| `POST /auth/login` | 10 requests | 1 minute per IP |
| `POST /auth/refresh` | 20 requests | 1 minute per IP |
| `POST /api/v1/ai/*` | 20 requests | 1 minute per user |
| `GET/POST /api/v1/*` | 300 requests | 1 minute per user |
| File uploads | 10 uploads | 5 minutes per user |

### 11.5 Audit Trail

```
audit_logs table (append-only):
  actor_user_id       — who did it
  actor_role          — their role at the time
  organization_id     — tenant scope
  entity_type         — "rfq" | "quote" | "order" | "user" | ...
  entity_id           — UUID of the affected record
  action              — "created" | "submitted" | "accepted" | "login_failed" | ...
  before_state        — JSONB snapshot (for state transitions)
  after_state         — JSONB snapshot
  request_id          — correlation ID from X-Request-ID
  ip_address          — client IP (from X-Forwarded-For via Nginx)
  created_at          — immutable timestamp

Mandatory audit events:
  ├── auth: login_success, login_failed, logout, logout_all, password_changed
  ├── users: created, deactivated, reactivated, role_changed
  ├── rfq: created, submitted, in_review, quoted, converted, cancelled
  ├── quote: created, pending_approval, approved, sent, accepted, rejected, expired, cancelled
  ├── order: created, confirmed, processing, shipped, delivered, cancelled
  ├── compliance: uploaded, downloaded, reviewed, expired, alert_sent
  └── ai: extraction_accepted, extraction_rejected, draft_accepted, draft_modified, draft_rejected
```

### 11.6 Secrets Management

| Secret | Storage | Rotation |
|---|---|---|
| `APP_SECRET_KEY` | `.env` / secrets manager | Quarterly or on incident |
| `JWT_SECRET_KEY` | `.env` / secrets manager | Quarterly — invalidates all sessions |
| `POSTGRES_PASSWORD` | `.env` / secrets manager | Annually or on incident |
| `STORAGE_SECRET_KEY` | `.env` / secrets manager | Annually |
| `OPENAI_API_KEY` | `.env` / secrets manager | On exposure immediately |
| SMTP credentials | `.env` / secrets manager | Annually |

**Never in:**
- Source code
- Git history
- Application logs
- API responses
- AI prompts

---

## 12. Observability Architecture

### 12.1 Structured Logging

All logs are JSON-formatted via `structlog` with consistent fields:

```json
{
  "timestamp": "2026-07-28T14:32:00.123Z",
  "level": "INFO",
  "logger": "app.application.services.quote_service",
  "request_id": "550e8400-e29b-41d4-a716-446655440000",
  "user_id": "a3f29b00-...",
  "role": "IDS_SALES",
  "event": "quote_created",
  "quote_id": "c9b10000-...",
  "organization_id": "f4a20000-..."
}
```

**Sensitive field redaction processor** strips: `password`, `hashed_password`, `token`, `access_token`, `refresh_token`, `jwt`, `secret`, `api_key`, `cost`, `margin`, `supplier_price`, `credit_card`.

**Log levels:**
- `DEBUG`: detailed flow information (development only)
- `INFO`: business events (quote created, RFQ submitted, login)
- `WARNING`: degraded operation (AI service unavailable, email delivery retry)
- `ERROR`: exceptions with full context (no sensitive data)

### 12.2 Health Endpoints

| Endpoint | Purpose | Checks |
|---|---|---|
| `GET /health` | Liveness probe | Returns 200 immediately — app is running |
| `GET /ready` | Readiness probe | Checks DB connection via `SELECT 1` |
| `GET /api/v1/metrics` | (V2) Prometheus metrics | Request rate, error rate, DB pool, queue depth |

### 12.3 Error Tracking

**Sentry integration:**
- All unhandled exceptions captured with: request ID, user ID (hashed), role, endpoint, traceback
- PII scrubbing: email addresses, names, IP addresses scrubbed before sending to Sentry
- Performance monitoring: `SENTRY_TRACES_SAMPLE_RATE=0.1` in production (10% sampling)
- Celery task failures also captured in Sentry

### 12.4 Request Tracing

Every HTTP request receives a unique `request_id` (UUID):
- Generated by `request_id_middleware` if not provided
- Added to all log entries via `structlog.contextvars`
- Returned in `X-Request-ID` response header
- Included in all error responses for debugging
- Stored in `audit_logs.request_id`

Correlation across services: Celery tasks inherit `request_id` from the dispatching request (passed as task argument).

### 12.5 Business Metrics (Application-Level)

Key business events are logged with enough structure to be queryable for operational monitoring:

```
Actionable queries on structured logs:
  - Count of RFQs submitted per day
  - Average time from RFQ submitted → quote sent (per sales rep)
  - Quote acceptance rate (accepted / sent) per period
  - Compliance alerts sent vs. documents expiring
  - AI extraction acceptance rate (accepted vs. rejected)
  - Login failure rate per IP (security monitoring)
```

Full analytics dashboard (Metabase / Grafana on top of PostgreSQL) is a V2 addition.

---

## 13. Deployment Architecture

### 13.1 Environment Strategy

| Environment | Purpose | Database | AI |
|---|---|---|---|
| `development` | Local development | PostgreSQL in Docker | Mock AI provider |
| `staging` | Pre-production testing | Dedicated PostgreSQL | Real AI (limited quota) |
| `production` | Live customer traffic | Managed PostgreSQL | Real AI (full quota) |

### 13.2 Container Orchestration (Progression)

**MVP (Production v1):**
```
Single VPS or VM (8 vCPU, 16 GB RAM minimum):
  docker compose up (or systemd-managed containers)
  ├── nginx (TLS via Let's Encrypt / Certbot)
  ├── api (uvicorn, 4 workers)
  ├── worker (celery, 2 concurrency)
  ├── web (next.js standalone)
  ├── postgres (16-alpine, mounted volume)
  ├── redis (7-alpine, mounted volume)
  └── minio (mounted volume, or replace with AWS S3)
```

**V2 (Growth):**
```
Docker Swarm or managed Kubernetes (K3s on OVH/Hetzner):
  ├── api:         2+ replicas, rolling deployment
  ├── worker:      2+ replicas per queue
  ├── web:         2+ replicas
  ├── postgres:    primary + async replica (Patroni or managed)
  ├── redis:       sentinel for HA
  └── minio:       replaced by AWS S3 or distributed MinIO
```

### 13.3 CI/CD Pipeline

```
Feature branch push:
  ├── Lint (ruff, eslint)
  ├── Type check (mypy, tsc)
  ├── Unit tests (pytest -m unit — no DB required)
  └── Build Docker images (validation only)

Pull request to main:
  ├── All above
  ├── Integration tests (pytest -m integration — PostgreSQL container spun up)
  ├── Alembic migration validation (migrate up, check schema, migrate down)
  ├── Security scan (pip-audit, npm audit)
  └── Preview deployment (staging environment)

Merge to main:
  ├── Build production Docker images
  ├── Tag images with git SHA
  ├── Deploy to staging (automatic)
  └── Deploy to production (manual approval gate)
```

### 13.4 Database Migration in Production

```
Production deployment checklist:
  1. Take database backup
  2. Run: alembic upgrade head (against production DB)
  3. Verify: alembic current shows expected head revision
  4. Deploy new API containers (rolling — old code compatible with new schema)
  5. Deploy new worker containers
  6. Monitor error rate for 5 minutes
  7. Rollback: alembic downgrade -1 + redeploy previous images if needed
```

**Backward compatibility rule:** Every migration must be backward-compatible with the previous application version. No column renames in a single migration — use add → migrate data → drop old (3-step).

### 13.5 Nginx Configuration

```nginx
upstream api {
    server api:8000;
    keepalive 32;
}

server {
    listen 443 ssl http2;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;

    # Rate limiting zones
    limit_req_zone $binary_remote_addr zone=login:10m rate=10r/m;
    limit_req_zone $binary_remote_addr zone=api:10m rate=300r/m;

    location /api/v1/auth/login {
        limit_req zone=login burst=5 nodelay;
        proxy_pass http://api;
    }

    location /api/ {
        limit_req zone=api burst=50 nodelay;
        client_max_body_size 30m;
        proxy_pass http://api;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Request-ID $request_id;
    }

    location / {
        proxy_pass http://web:3000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
    }
}
```

---

## 14. Scaling Strategy

### 14.1 MVP Baseline Targets

| Metric | Target |
|---|---|
| Concurrent authenticated users | 500 |
| Active customer organizations | 200 |
| API p95 response time | ≤ 500ms |
| Dashboard initial load | ≤ 3s |
| File upload max | 25 MB |
| Database size estimate (Year 1) | < 50 GB |

### 14.2 Scaling Playbook

**Stage 1 — MVP (0–200 orgs):**
- Single server, `docker compose`
- PostgreSQL: single instance, 4 vCPU, 16 GB RAM
- Redis: single instance, 1 GB RAM
- API: `uvicorn --workers 4`
- No CDN required yet

**Stage 2 — Growth (200–1,000 orgs):**
- API: 2–4 replicas behind load balancer
- PostgreSQL: add async read replica (route dashboard queries to replica)
- Redis: Redis Sentinel for HA
- MinIO → AWS S3 (managed, no capacity concern)
- CDN (Cloudflare) in front of Nginx
- Celery: dedicated workers per queue

**Stage 3 — Scale (1,000+ orgs / multi-country):**
- PostgreSQL: read replicas per region OR move to Aurora/Cloud SQL
- Redis Cluster
- pgvector for AI search → dedicated vector DB (Weaviate/Pinecone)
- Consider decomposing AI module as a separate service (only AI traffic)
- Explore module decomposition based on actual bottleneck data

### 14.3 Statelessness Guarantees

The API and Web containers are fully stateless:
- No local file storage on container (MinIO/S3 only)
- No in-memory session state (JWT + DB-backed sessions)
- No sticky sessions required at load balancer
- Configuration via environment variables only

This guarantees horizontal scaling without coordination.

---

## 15. Key Architectural Decisions

See `docs/ADR/` for full Architecture Decision Records. Summary:

| ADR | Decision | Rationale |
|---|---|---|
| ADR-001 | Monorepo | Shared tooling, single PR, consistent versioning |
| ADR-002 | FastAPI + Next.js | Type-safe, async, OpenAPI-native, React ecosystem |
| ADR-003 | Modular monolith | Appropriate for team size; bounded by module; extractable later |
| ADR-004 | PostgreSQL as primary database | ACID, JSONB, pgvector, Alembic, mature tooling |
| ADR-005 | REST API over GraphQL | Simpler, cacheable, OpenAPI client generation, team familiarity |
| ADR-006 | Human-in-the-loop AI | Commercial and safety decisions require human confirmation |
| Internal | UUID primary keys | No enumerable IDs, distributed-safe, cleaner API surface |
| Internal | NUMERIC for money | Float arithmetic unsuitable for TND financial calculations |
| Internal | State machines in domain | Transition rules centralized and unit-tested |
| Internal | Separate internal cost columns + permission | Structural guarantee that margin never leaks to customers |
| Internal | httpOnly cookies + CSRF | Prevents XSS session theft in browser context |

---

## 16. Architecture Risks & Mitigations

| Risk | Severity | Probability | Mitigation |
|---|---|---|---|
| **Tenant isolation bug** — customer A sees customer B's data | Critical | Low | Integration tests for every cross-tenant access path; automated pen testing before go-live |
| **Cost data exposure** — internal margin returned to customer | Critical | Low | Dual protection: schema exclusion + permission; integration test asserts fields absent from customer API response |
| **Single database bottleneck** — all writes serialized | High | Medium (Year 2) | Async reads to replica; background jobs for heavy queries; connection pooling (PgBouncer V2) |
| **Redis single point of failure** — queue data lost | High | Low | Celery `acks_late=True`; Redis persistence (AOF); Redis Sentinel in V2 |
| **AI service unavailability** — OpenAI outage | Medium | Medium | `FEATURE_AI_ENABLED` flag; all AI features have non-AI fallback paths; graceful degradation in every AI story |
| **File storage fills** — MinIO disk full in local deploy | Medium | Low (Year 2) | Lifecycle policies (delete temporary files); migrate to S3 in V2; storage monitoring alert |
| **Migration failure in production** — Alembic script errors | High | Low | CI migration validation; mandatory backup before migrate; rollback runbook |
| **Celery worker memory leak** — long-running AI tasks | Medium | Medium | `worker-max-tasks-per-child=100`; memory limit per container; monitor with Sentry |
| **JWT secret rotation** — invalidates all sessions | Medium | Low | Planned rotation window; notify users; support overlapping secret for 1 hour during rotation (V2) |
| **Monolith coupling** — modules bleed into each other | Medium | Medium | Enforce Clean Architecture via linting rules (`no-cross-module-import`); module tests in isolation |
| **Email deliverability** — notifications in spam | Medium | Medium | Reputable transactional provider; SPF/DKIM/DMARC; warm-up schedule |
| **Compliance alert suppression** — repeat alerts blocked | Low | Medium | `last_reminder_sent_at` logic with 7-day cooldown; final expiry alert always sent regardless |
