# IDS SupplyOS — Repository & Coding Standards

> **Version:** 1.0
> **Status:** Authoritative — all AI sessions and engineers must follow this document.
> **Created:** 2026-07-28
> **Last Updated:** 2026-07-28
> **Reference:** `docs/ARCHITECTURE.md`, Master Context Prompt

This document is the single source of truth for how IDS SupplyOS code is organized, named, written, tested, and documented. Every AI coding session must read this document before generating any code.

---

## Table of Contents

1. [Monorepo Structure](#1-monorepo-structure)
2. [Backend Folder Responsibilities](#2-backend-folder-responsibilities)
3. [Frontend Folder Responsibilities](#3-frontend-folder-responsibilities)
4. [Naming Conventions](#4-naming-conventions)
5. [File Naming Conventions](#5-file-naming-conventions)
6. [Python Standards](#6-python-standards)
7. [TypeScript Standards](#7-typescript-standards)
8. [API Standards](#8-api-standards)
9. [Database Standards](#9-database-standards)
10. [Testing Standards](#10-testing-standards)
11. [Documentation Standards](#11-documentation-standards)
12. [Environment Variable Standards](#12-environment-variable-standards)
13. [Git Branch & Commit Conventions](#13-git-branch--commit-conventions)
14. [AI Session Protocol](#14-ai-session-protocol)

---

## 1. Monorepo Structure

The complete, authoritative directory tree. Every path listed has a defined purpose. Nothing may be placed in a directory not listed here without adding it to this document first.

```
ids-supplyos/
│
├── apps/
│   │
│   ├── api/                            ← FastAPI backend (Python 3.12)
│   │   ├── alembic/                    ← Database migrations
│   │   │   ├── versions/               ← Migration files (one per schema change)
│   │   │   ├── env.py                  ← Alembic async runtime config
│   │   │   └── alembic.ini             ← Alembic configuration
│   │   │
│   │   ├── app/                        ← Application source root
│   │   │   ├── __init__.py
│   │   │   ├── main.py                 ← FastAPI app factory + lifespan
│   │   │   │
│   │   │   ├── core/                   ← Shared infrastructure (no business logic)
│   │   │   │   ├── __init__.py
│   │   │   │   ├── config.py           ← Pydantic Settings — all env vars
│   │   │   │   ├── dependencies.py     ← FastAPI Depends factories
│   │   │   │   ├── errors.py           ← Domain exceptions + exception handlers
│   │   │   │   ├── logging.py          ← structlog configuration
│   │   │   │   ├── pagination.py       ← Page[T], PaginationParams
│   │   │   │   ├── permissions.py      ← UserRole, Permission, ROLE_PERMISSIONS
│   │   │   │   └── security.py         ← JWT, bcrypt, CSRF, cookies
│   │   │   │
│   │   │   ├── domain/                 ← Pure Python domain — no framework imports
│   │   │   │   ├── __init__.py
│   │   │   │   ├── enums/              ← Business status enums with lifecycle rules
│   │   │   │   │   ├── __init__.py     ← Re-exports all enums
│   │   │   │   │   ├── common.py       ← Currency, Language, NotificationChannel
│   │   │   │   │   ├── document.py     ← DocumentType, DocumentStatus
│   │   │   │   │   ├── inventory.py    ← ManagedInventoryStatus
│   │   │   │   │   ├── order.py        ← OrderStatus
│   │   │   │   │   ├── product.py      ← ProductVisibility, ProductStatus
│   │   │   │   │   ├── quote.py        ← QuoteStatus
│   │   │   │   │   └── rfq.py          ← RFQStatus
│   │   │   │   ├── models/             ← Domain entity dataclasses (NOT ORM models)
│   │   │   │   │   └── __init__.py
│   │   │   │   └── value_objects/      ← Immutable primitives (Money, Email, etc.)
│   │   │   │       └── __init__.py
│   │   │   │
│   │   │   ├── application/            ← Business logic — no FastAPI, no ORM
│   │   │   │   ├── __init__.py
│   │   │   │   ├── services/           ← Orchestration: domain + repository calls
│   │   │   │   │   ├── __init__.py
│   │   │   │   │   ├── auth_service.py
│   │   │   │   │   ├── catalogue_service.py
│   │   │   │   │   ├── compliance_service.py
│   │   │   │   │   ├── crm_service.py
│   │   │   │   │   ├── dashboard_service.py
│   │   │   │   │   ├── notification_service.py
│   │   │   │   │   ├── order_service.py
│   │   │   │   │   ├── organization_service.py
│   │   │   │   │   ├── quote_service.py
│   │   │   │   │   ├── rfq_service.py
│   │   │   │   │   └── user_service.py
│   │   │   │   ├── use_cases/          ← Single-responsibility actions (alternative to service method)
│   │   │   │   │   └── __init__.py
│   │   │   │   └── dtos/               ← Data Transfer Objects between layers
│   │   │   │       └── __init__.py
│   │   │   │
│   │   │   ├── infrastructure/         ← Framework-dependent implementations
│   │   │   │   ├── __init__.py
│   │   │   │   ├── database/
│   │   │   │   │   ├── __init__.py
│   │   │   │   │   ├── base.py         ← DeclarativeBase, TimestampMixin, UUIDPrimaryKeyMixin
│   │   │   │   │   ├── session.py      ← Async engine + session factory + FastAPI dep
│   │   │   │   │   ├── models/         ← SQLAlchemy ORM models (one file per domain entity)
│   │   │   │   │   │   ├── __init__.py ← Imports ALL models (Alembic discovery)
│   │   │   │   │   │   ├── audit.py
│   │   │   │   │   │   ├── compliance.py
│   │   │   │   │   │   ├── crm.py
│   │   │   │   │   │   ├── notification.py
│   │   │   │   │   │   ├── order.py
│   │   │   │   │   │   ├── organization.py
│   │   │   │   │   │   ├── product.py
│   │   │   │   │   │   ├── quote.py
│   │   │   │   │   │   ├── rfq.py
│   │   │   │   │   │   └── user.py
│   │   │   │   │   └── repositories/   ← One repository class per ORM model group
│   │   │   │   │       ├── __init__.py
│   │   │   │   │       ├── base.py     ← Generic BaseRepository[T]
│   │   │   │   │       ├── audit_repository.py
│   │   │   │   │       ├── compliance_repository.py
│   │   │   │   │       ├── crm_repository.py
│   │   │   │   │       ├── order_repository.py
│   │   │   │   │       ├── organization_repository.py
│   │   │   │   │       ├── product_repository.py
│   │   │   │   │       ├── quote_repository.py
│   │   │   │   │       ├── rfq_repository.py
│   │   │   │   │       └── user_repository.py
│   │   │   │   ├── ai/                 ← AI provider abstraction (V2)
│   │   │   │   │   ├── __init__.py
│   │   │   │   │   ├── protocols.py    ← AIProvider Protocol (abstract interface)
│   │   │   │   │   ├── openai.py       ← OpenAIProvider implementation
│   │   │   │   │   ├── local.py        ← LocalLLMProvider (Ollama, dev)
│   │   │   │   │   └── mock.py         ← MockAIProvider (tests)
│   │   │   │   ├── celery/             ← Background job definitions
│   │   │   │   │   ├── __init__.py
│   │   │   │   │   ├── celery_app.py   ← Celery application factory
│   │   │   │   │   └── tasks/          ← Task modules by domain
│   │   │   │   │       ├── __init__.py
│   │   │   │   │       ├── ai.py       ← AI tasks (V2)
│   │   │   │   │       ├── compliance.py ← Expiry check, alert dispatch
│   │   │   │   │       ├── email.py    ← All email dispatch tasks
│   │   │   │   │       ├── files.py    ← File processing tasks
│   │   │   │   │       ├── notifications.py ← In-app notification tasks
│   │   │   │   │       └── quotes.py   ← Quote expiry task
│   │   │   │   ├── email/              ← Email adapter
│   │   │   │   │   ├── __init__.py
│   │   │   │   │   ├── protocols.py    ← EmailAdapter Protocol
│   │   │   │   │   ├── smtp.py         ← SMTPEmailAdapter
│   │   │   │   │   └── templates/      ← Jinja2 HTML email templates
│   │   │   │   │       ├── base.html
│   │   │   │   │       ├── rfq_submitted.html
│   │   │   │   │       ├── quote_sent.html
│   │   │   │   │       ├── quote_accepted.html
│   │   │   │   │       ├── order_shipped.html
│   │   │   │   │       └── compliance_expiring.html
│   │   │   │   ├── storage/            ← Object storage adapter
│   │   │   │   │   ├── __init__.py
│   │   │   │   │   ├── protocols.py    ← StorageAdapter Protocol
│   │   │   │   │   └── s3.py           ← S3/MinIO implementation (boto3)
│   │   │   │   └── erp/                ← ERP integration (V2)
│   │   │   │       ├── __init__.py
│   │   │   │       └── protocols.py    ← ERPAdapter Protocol
│   │   │   │
│   │   │   ├── interfaces/             ← FastAPI layer — HTTP only
│   │   │   │   ├── __init__.py
│   │   │   │   ├── routers/            ← One router per domain module
│   │   │   │   │   ├── __init__.py
│   │   │   │   │   ├── auth.py
│   │   │   │   │   ├── catalogue.py
│   │   │   │   │   ├── compliance.py
│   │   │   │   │   ├── crm.py
│   │   │   │   │   ├── dashboard.py
│   │   │   │   │   ├── health.py
│   │   │   │   │   ├── notifications.py
│   │   │   │   │   ├── orders.py
│   │   │   │   │   ├── organizations.py
│   │   │   │   │   ├── quotes.py
│   │   │   │   │   ├── rfqs.py
│   │   │   │   │   └── users.py
│   │   │   │   └── schemas/            ← Pydantic request/response schemas
│   │   │   │       ├── __init__.py
│   │   │   │       ├── auth.py
│   │   │   │       ├── catalogue.py    ← ProductPublicSchema, ProductInternalSchema
│   │   │   │       ├── compliance.py
│   │   │   │       ├── common.py       ← Shared: PaginatedResponse, ErrorResponse
│   │   │   │       ├── crm.py
│   │   │   │       ├── orders.py
│   │   │   │       ├── organizations.py
│   │   │   │       ├── quotes.py       ← QuoteCustomerSchema, QuoteInternalSchema
│   │   │   │       ├── rfqs.py
│   │   │   │       └── users.py
│   │   │   │
│   │   │   └── tests/                  ← All tests — mirroring app structure
│   │   │       ├── __init__.py
│   │   │       ├── conftest.py         ← Shared fixtures, DB setup, test client
│   │   │       ├── fixtures/           ← Factory Boy factories
│   │   │       │   ├── __init__.py
│   │   │       │   ├── organizations.py
│   │   │       │   ├── products.py
│   │   │       │   ├── quotes.py
│   │   │       │   ├── rfqs.py
│   │   │       │   └── users.py
│   │   │       ├── unit/               ← No DB, no external deps
│   │   │       │   ├── __init__.py
│   │   │       │   ├── domain/         ← Status transitions, business rules
│   │   │       │   │   ├── __init__.py
│   │   │       │   │   ├── test_permissions.py
│   │   │       │   │   ├── test_rfq_status.py
│   │   │       │   │   └── test_security.py
│   │   │       │   ├── application/    ← Service logic with mocked repos
│   │   │       │   │   └── __init__.py
│   │   │       │   └── core/           ← Config, pagination, error handling
│   │   │       │       └── __init__.py
│   │   │       └── integration/        ← Require real DB (PostgreSQL container)
│   │   │           ├── __init__.py
│   │   │           ├── test_tenant_isolation.py  ← Cross-tenant access blocked
│   │   │           ├── test_quote_internal_data.py ← Cost/margin never leaks
│   │   │           ├── test_auth_flows.py
│   │   │           ├── test_rfq_lifecycle.py
│   │   │           └── test_quote_lifecycle.py
│   │   │
│   │   ├── Dockerfile                  ← Multi-stage: development + production
│   │   └── pyproject.toml              ← Dependencies, ruff, mypy, pytest config
│   │
│   └── web/                            ← Next.js 14 frontend (TypeScript)
│       ├── public/
│       │   ├── images/                 ← Static images (logo, illustrations)
│       │   └── icons/                  ← Favicon, PWA icons
│       ├── src/
│       │   ├── app/                    ← Next.js App Router
│       │   │   ├── layout.tsx          ← Root layout — fonts, metadata, Providers
│       │   │   ├── page.tsx            ← Root redirect → /dashboard
│       │   │   ├── (auth)/             ← Unauthenticated route group
│       │   │   │   └── auth/
│       │   │   │       └── login/
│       │   │   │           └── page.tsx
│       │   │   └── (portal)/           ← Authenticated route group
│       │   │       ├── layout.tsx      ← Auth guard + portal shell
│       │   │       ├── dashboard/
│       │   │       │   └── page.tsx
│       │   │       ├── rfqs/
│       │   │       │   ├── page.tsx
│       │   │       │   ├── new/
│       │   │       │   │   └── page.tsx
│       │   │       │   └── [id]/
│       │   │       │       └── page.tsx
│       │   │       ├── quotes/
│       │   │       │   ├── page.tsx
│       │   │       │   └── [id]/
│       │   │       │       └── page.tsx
│       │   │       ├── orders/
│       │   │       │   ├── page.tsx
│       │   │       │   └── [id]/
│       │   │       │       └── page.tsx
│       │   │       ├── catalogue/
│       │   │       │   ├── page.tsx
│       │   │       │   └── [id]/
│       │   │       │       └── page.tsx
│       │   │       ├── compliance/
│       │   │       │   ├── page.tsx
│       │   │       │   └── upload/
│       │   │       │       └── page.tsx
│       │   │       ├── crm/
│       │   │       │   └── page.tsx
│       │   │       └── admin/
│       │   │           ├── page.tsx
│       │   │           ├── users/
│       │   │           │   └── page.tsx
│       │   │           └── organizations/
│       │   │               └── page.tsx
│       │   │
│       │   ├── components/             ← Reusable, role-agnostic UI primitives
│       │   │   ├── ui/                 ← shadcn/ui primitives (copied, owned)
│       │   │   │   ├── button.tsx
│       │   │   │   ├── input.tsx
│       │   │   │   ├── select.tsx
│       │   │   │   ├── dialog.tsx
│       │   │   │   ├── table.tsx
│       │   │   │   ├── badge.tsx
│       │   │   │   ├── toast.tsx
│       │   │   │   ├── tabs.tsx
│       │   │   │   └── ...
│       │   │   ├── layout/             ← Application shell components
│       │   │   │   ├── Providers.tsx   ← QueryClient + AuthProvider + Theme
│       │   │   │   ├── Sidebar.tsx
│       │   │   │   ├── TopNav.tsx
│       │   │   │   ├── PageHeader.tsx
│       │   │   │   └── PortalShell.tsx
│       │   │   └── shared/             ← Composed reusable components
│       │   │       ├── DataTable.tsx
│       │   │       ├── Pagination.tsx
│       │   │       ├── FilterBar.tsx
│       │   │       ├── SearchInput.tsx
│       │   │       ├── StatusBadge.tsx ← Color+text badge for all status enums
│       │   │       ├── EmptyState.tsx
│       │   │       ├── FileUpload.tsx
│       │   │       ├── ConfirmDialog.tsx
│       │   │       ├── PermissionGate.tsx ← Hides children if permission absent
│       │   │       └── LoadingSpinner.tsx
│       │   │
│       │   ├── features/               ← Domain-specific feature modules
│       │   │   ├── auth/
│       │   │   │   ├── LoginForm.tsx
│       │   │   │   ├── ChangePasswordForm.tsx
│       │   │   │   └── useLogin.ts
│       │   │   ├── rfq/
│       │   │   │   ├── RFQList.tsx
│       │   │   │   ├── RFQDetail.tsx
│       │   │   │   ├── RFQForm.tsx
│       │   │   │   ├── RFQLineItemEditor.tsx
│       │   │   │   ├── RFQStatusTimeline.tsx
│       │   │   │   └── useRFQs.ts
│       │   │   ├── quotes/
│       │   │   │   ├── QuoteList.tsx
│       │   │   │   ├── QuoteDetail.tsx     ← Renders customer OR internal view
│       │   │   │   ├── QuoteForm.tsx       ← IDS internal quote builder
│       │   │   │   ├── QuoteAcceptance.tsx ← Customer accept/reject flow
│       │   │   │   └── useQuotes.ts
│       │   │   ├── orders/
│       │   │   │   ├── OrderList.tsx
│       │   │   │   ├── OrderDetail.tsx
│       │   │   │   ├── OrderEventTimeline.tsx
│       │   │   │   └── useOrders.ts
│       │   │   ├── catalogue/
│       │   │   │   ├── ProductGrid.tsx
│       │   │   │   ├── ProductCard.tsx
│       │   │   │   ├── ProductDetail.tsx
│       │   │   │   ├── ProductDocuments.tsx
│       │   │   │   ├── ProductForm.tsx     ← IDS internal only
│       │   │   │   └── useProducts.ts
│       │   │   ├── compliance/
│       │   │   │   ├── ComplianceLibrary.tsx
│       │   │   │   ├── ComplianceDocumentCard.tsx
│       │   │   │   ├── ComplianceUploadForm.tsx ← IDS internal only
│       │   │   │   ├── ExpiryAlert.tsx
│       │   │   │   └── useCompliance.ts
│       │   │   ├── crm/
│       │   │   │   ├── ActivityFeed.tsx
│       │   │   │   ├── ActivityForm.tsx
│       │   │   │   ├── OverdueFollowUps.tsx
│       │   │   │   └── useCRM.ts
│       │   │   ├── dashboard/
│       │   │   │   ├── IDSDashboard.tsx
│       │   │   │   ├── CustomerDashboard.tsx
│       │   │   │   ├── HSEDashboard.tsx
│       │   │   │   └── widgets/
│       │   │   │       ├── OpenRFQsWidget.tsx
│       │   │   │       ├── PendingQuotesWidget.tsx
│       │   │   │       ├── ActiveOrdersWidget.tsx
│       │   │   │       └── ComplianceExpiryWidget.tsx
│       │   │   ├── notifications/
│       │   │   │   ├── NotificationInbox.tsx
│       │   │   │   └── useNotifications.ts
│       │   │   └── admin/
│       │   │       ├── UserTable.tsx
│       │   │       ├── UserForm.tsx
│       │   │       ├── OrganizationTable.tsx
│       │   │       └── OrganizationForm.tsx
│       │   │
│       │   ├── hooks/                  ← Reusable cross-feature hooks
│       │   │   ├── useCurrentUser.ts   ← Returns CurrentUser from AuthContext
│       │   │   ├── usePermission.ts    ← Boolean permission check
│       │   │   ├── usePagination.ts    ← Page/pageSize from URL search params
│       │   │   ├── useToast.ts         ← Imperative toast dispatch
│       │   │   ├── useFileUpload.ts    ← Drag-drop, progress, validation
│       │   │   └── useDebounce.ts      ← Input debounce for search
│       │   │
│       │   ├── lib/                    ← Non-UI utilities and API client
│       │   │   ├── api/
│       │   │   │   ├── client.ts       ← Axios instance: CSRF, X-Request-ID, retry
│       │   │   │   └── endpoints/      ← Typed API call functions per module
│       │   │   │       ├── auth.ts
│       │   │   │       ├── catalogue.ts
│       │   │   │       ├── compliance.ts
│       │   │   │       ├── crm.ts
│       │   │   │       ├── dashboard.ts
│       │   │   │       ├── notifications.ts
│       │   │   │       ├── orders.ts
│       │   │   │       ├── organizations.ts
│       │   │   │       ├── quotes.ts
│       │   │   │       ├── rfqs.ts
│       │   │   │       └── users.ts
│       │   │   ├── auth/
│       │   │   │   ├── auth-context.tsx  ← AuthProvider, useAuth
│       │   │   │   └── types.ts          ← User, Role, Permission TS types
│       │   │   ├── validation/           ← Shared Zod schemas
│       │   │   │   ├── rfq.ts
│       │   │   │   ├── quote.ts
│       │   │   │   ├── auth.ts
│       │   │   │   └── common.ts
│       │   │   └── constants.ts          ← QUERY_KEYS, labels, routes, limits
│       │   │
│       │   ├── styles/
│       │   │   └── globals.css           ← Tailwind base + design tokens
│       │   │
│       │   └── types/
│       │       ├── api.d.ts              ← AUTO-GENERATED from OpenAPI — do not edit manually
│       │       └── index.ts              ← Re-exports + manual type augmentations
│       │
│       ├── Dockerfile
│       ├── next.config.ts
│       ├── package.json
│       ├── postcss.config.js
│       ├── tailwind.config.ts
│       └── tsconfig.json
│
├── packages/
│   ├── generated-api-client/           ← OpenAPI-generated TS client (pnpm generate:api)
│   │   ├── package.json
│   │   └── src/
│   └── shared-docs/                    ← Shared documentation assets (diagrams, etc.)
│
├── infra/
│   ├── docker/
│   │   └── postgres/
│   │       └── init.sql                ← Extension setup (pgcrypto, pg_trgm, uuid-ossp)
│   ├── nginx/
│   │   ├── nginx.dev.conf              ← Development reverse proxy
│   │   └── nginx.prod.conf             ← Production config (TLS, rate limiting)
│   └── scripts/
│       ├── create_buckets.sh           ← MinIO bucket initialization
│       ├── seed_dev.py                 ← Development seed data
│       └── rotate_secrets.sh           ← Secret rotation helper
│
├── docs/
│   ├── ADR/                            ← Architecture Decision Records
│   │   ├── ADR-001-monorepo.md
│   │   ├── ADR-002-fastapi-nextjs-stack.md
│   │   ├── ADR-003-modular-monolith.md
│   │   ├── ADR-004-postgresql-primary-database.md
│   │   ├── ADR-005-rest-api.md
│   │   └── ADR-006-ai-human-in-the-loop.md
│   ├── API.md
│   ├── ARCHITECTURE.md
│   ├── CHANGELOG_AI.md
│   ├── DATABASE.md
│   ├── DEPLOYMENT.md
│   ├── PRD.md
│   ├── PROJECT_MEMORY.md
│   ├── REPO_STANDARDS.md               ← This document
│   ├── SECURITY.md
│   ├── UI_UX.md
│   └── USER_STORIES.md
│
├── docker-compose.yml
├── README.md
└── .env.example
```

---

## 2. Backend Folder Responsibilities

Each layer has one and only one responsibility. Violations are bugs, not style issues.

### `app/core/` — Shared Infrastructure

**Contains:** Configuration, security primitives, error types, permissions map, logging setup, pagination utilities, FastAPI dependency factories.

**Rules:**
- No business logic of any kind
- No ORM models, no database calls
- No domain concepts (RFQ, Quote, Product) — only primitives
- Importable by any layer including `domain/`
- Every file in this directory is framework-aware (`fastapi`, `pydantic-settings`, `structlog`)

**Files:** `config.py`, `security.py`, `permissions.py`, `errors.py`, `logging.py`, `pagination.py`, `dependencies.py`

---

### `app/domain/` — Pure Business Domain

**Contains:** Business status enums with lifecycle transition rules, domain entity dataclasses (optional), value objects.

**Rules:**
- Zero external imports — no `fastapi`, `sqlalchemy`, `pydantic`, `boto3`, or anything outside the standard library
- Enums carry their own transition logic (e.g., `RFQStatus.can_transition_to()`)
- Status enums must define `terminal_statuses()` and `allowed_transitions()`
- No I/O, no database, no HTTP

**The single most tested layer** — status transition rules are pure functions, fast to test.

---

### `app/application/` — Business Logic

**Contains:** Service classes that orchestrate domain rules + repository calls + background task dispatch.

**Rules:**
- No `fastapi` imports of any kind (`Request`, `Depends`, `APIRouter` are forbidden)
- No direct SQLAlchemy session — receives repositories via constructor injection
- Calls domain objects for business rule validation before persisting
- Dispatches Celery tasks for async work — does not `await` the work itself
- One service per domain module (e.g., `RFQService` handles all RFQ business operations)
- Receives `CurrentUser` as a plain dataclass/NamedTuple — never as a FastAPI dependency

**Correct pattern:**
```python
class RFQService:
    def __init__(
        self,
        rfq_repo: RFQRepository,
        audit_repo: AuditRepository,
        celery: Celery,
    ) -> None: ...

    async def submit_rfq(self, rfq_id: UUID, user: CurrentUser) -> RFQ:
        rfq = await self.rfq_repo.get_by_id_for_org(rfq_id, user.organization_id)
        if not RFQStatus(rfq.status).can_transition_to(RFQStatus.SUBMITTED):
            raise BusinessRuleError("Cannot submit RFQ in current state")
        rfq.status = RFQStatus.SUBMITTED
        rfq.submitted_at = datetime.now(UTC)
        await self.rfq_repo.save(rfq)
        await self.audit_repo.log(action="rfq_submitted", ...)
        self.celery.send_task("tasks.email.notify_rfq_submitted", args=[str(rfq.id)])
        return rfq
```

---

### `app/infrastructure/` — Framework Implementations

**Contains:** SQLAlchemy ORM models, repositories, Celery app + tasks, email adapter, storage adapter, AI provider adapter.

**Rules:**
- Repositories encapsulate ALL database access — services never call `session.execute()` directly
- Every repository inherits from `BaseRepository[T]`
- ORM models and domain models are **different concepts** — ORM models are for persistence, domain models are for business logic
- Adapters implement protocols defined in the same sub-package (e.g., `StorageAdapter`, `EmailAdapter`, `AIProvider`)
- Celery tasks are thin wrappers — they call service or repository methods, not business logic inline

**One repository file per domain entity group:**
`rfq_repository.py` contains `RFQRepository` (covers `RFQ`, `RFQItem`, `RFQDocument`)

---

### `app/interfaces/` — HTTP Interface

**Contains:** FastAPI routers and Pydantic request/response schemas.

**Rules:**
- Routers delegate immediately to service — no business logic
- Routers never call repositories directly
- Routers never import SQLAlchemy models
- Schemas have two variants where needed: customer-facing and internal
  - `QuoteCustomerSchema` — excludes `total_cost`, `gross_margin`, `unit_cost`, `line_margin`, `internal_notes`
  - `QuoteInternalSchema` — includes all fields (IDS internal use only)
- Customer schemas must be tested to confirm excluded fields are absent

**Correct router pattern:**
```python
@router.post("/{id}/submit", response_model=RFQResponse)
async def submit_rfq(
    id: UUID,
    user: AuthUser,
    session: DbSession,
    _: None = Depends(require_permission(Permission.RFQ_CREATE)),
) -> RFQResponse:
    service = RFQService(
        rfq_repo=RFQRepository(session),
        audit_repo=AuditRepository(session),
        celery=current_app,
    )
    rfq = await service.submit_rfq(rfq_id=id, user=user)
    return RFQResponse.model_validate(rfq)
```

---

### `app/tests/` — Test Suite

Structure mirrors the application:
- `unit/domain/` — Status transitions, permission checks, security utils. No DB. No mocks for domain logic.
- `unit/application/` — Service logic with repositories mocked via `pytest-mock`.
- `unit/core/` — Config validation, pagination, error formatting.
- `integration/` — Real PostgreSQL via pytest fixture. Tests tenant isolation, API response schemas, lifecycle flows.

---

## 3. Frontend Folder Responsibilities

### `src/app/` — Next.js App Router Pages

**Contains:** Route segments only. Each `page.tsx` is a thin page shell that composes feature components.

**Rules:**
- Pages import from `features/` or `components/` — never contain inline business logic
- Layouts handle auth guards (`(portal)/layout.tsx` checks session server-side)
- Route groups `(auth)` and `(portal)` separate authenticated and unauthenticated experiences
- `loading.tsx` files should exist for async pages
- `error.tsx` files should exist for error boundaries

---

### `src/components/` — Shared UI Components

**Contains:** Reusable components that are not domain-aware.

**Sub-directories:**

| Directory | Contents | Rules |
|---|---|---|
| `ui/` | shadcn/ui primitives (Button, Input, Badge, Dialog, Table…) | No domain concepts; no API calls; pure presentational |
| `layout/` | Portal shell, Sidebar, TopNav, Providers | Layout logic only; no feature logic |
| `shared/` | DataTable, StatusBadge, FileUpload, PermissionGate, EmptyState | May use auth context; no feature-specific API calls |

**Rules:**
- A component in `components/` must be reusable across at least 2 features
- Feature-specific components live in `features/{module}/` not here
- No direct API calls in `components/` — use hooks from `features/` or `hooks/`
- `StatusBadge` is the single source for all status-to-color-and-label mappings

---

### `src/features/` — Domain Feature Modules

**Contains:** Components, hooks, and forms that are specific to one domain module.

**Rules:**
- One directory per domain module: `rfq/`, `quotes/`, `orders/`, `catalogue/`, `compliance/`, `crm/`, `dashboard/`, `admin/`, `auth/`, `notifications/`
- Each feature directory contains its own React components AND its own `use{Module}s.ts` hook
- Feature hooks use TanStack Query and call functions from `lib/api/endpoints/{module}.ts`
- Components inside `features/{module}/` are not imported by other feature modules (cross-feature imports go via `components/shared/`)
- A feature component may import from `components/ui/`, `components/shared/`, `hooks/`, `lib/`

---

### `src/hooks/` — Cross-Feature Hooks

**Contains:** Hooks used by more than one feature module.

**Rules:**
- If a hook is only used by one feature, it lives inside that feature directory
- Hooks here must not contain feature-specific business logic
- `useCurrentUser` always reads from `AuthContext`, never from TanStack Query directly

---

### `src/lib/` — Utilities and API Client

**Contains:** API client, auth context, shared Zod validation schemas, constants.

**Rules:**
- `lib/api/client.ts` — single Axios instance; never create a second one
- `lib/api/endpoints/{module}.ts` — typed API call functions; imported by feature hooks
- `lib/validation/` — Zod schemas shared between multiple features (single-feature schemas live in the feature)
- `lib/constants.ts` — QUERY_KEYS, status label maps, route paths, file size limits
- `src/types/api.d.ts` — **auto-generated**; never manually edited; run `pnpm generate:api` to regenerate

---

### `src/types/` — TypeScript Types

**Rules:**
- `api.d.ts` is generated by `openapi-typescript` — **never edit manually**
- `index.ts` contains only re-exports from `api.d.ts` and manual augmentations for types not yet generated
- Do not duplicate Pydantic schema types manually — run `pnpm generate:api` instead
- If `api.d.ts` is missing a type, add it to the OpenAPI schema on the backend and regenerate

---

## 4. Naming Conventions

### General Principles

- Names must be **explicit and self-documenting**
- Prefer **noun-first** for data: `RFQStatus`, `QuoteCustomerSchema`, `UserRepository`
- Prefer **verb-noun** for actions: `submit_rfq`, `accept_quote`, `expire_stale_quotes`
- Never abbreviate unless the abbreviation is universal in the domain: `rfq`, `hsm`, `mfa`, `url`, `id`, `api`
- Avoid vague names: `manager`, `helper`, `utils`, `misc`, `stuff`

### Python Naming

| Construct | Convention | Example |
|---|---|---|
| Module (file) | `snake_case` | `rfq_service.py`, `quote_repository.py` |
| Class | `PascalCase` | `RFQService`, `QuoteRepository`, `UserPublicSchema` |
| Function / method | `snake_case` | `submit_rfq()`, `get_by_organization()` |
| Constant | `UPPER_SNAKE_CASE` | `ACCESS_TOKEN_EXPIRE_MINUTES`, `MAX_FILE_SIZE_MB` |
| Variable | `snake_case` | `organization_id`, `current_user`, `quote_status` |
| Enum value | `UPPER_SNAKE_CASE` | `RFQStatus.IN_REVIEW`, `QuoteStatus.PENDING_INTERNAL_APPROVAL` |
| Type alias | `PascalCase` | `UUIDStr`, `OrganizationId` |
| Private method | `_snake_case` | `_hash_token()`, `_drop_sensitive_fields()` |
| Test file | `test_{module}.py` | `test_rfq_status.py`, `test_tenant_isolation.py` |
| Test class | `Test{Subject}` | `TestRFQStatusTransitions`, `TestQuoteAcceptance` |
| Test function | `test_{description}` | `test_customer_cannot_see_internal_fields()` |

### TypeScript Naming

| Construct | Convention | Example |
|---|---|---|
| File (component) | `PascalCase.tsx` | `RFQForm.tsx`, `StatusBadge.tsx` |
| File (hook) | `camelCase.ts` | `useRFQs.ts`, `usePermission.ts` |
| File (utility) | `camelCase.ts` | `client.ts`, `constants.ts` |
| Component | `PascalCase` | `RFQDetail`, `QuoteAcceptance`, `DataTable` |
| Hook | `useCamelCase` | `useRFQs`, `useCurrentUser`, `usePagination` |
| Interface/Type | `PascalCase` | `RFQResponse`, `UserRole`, `QuoteStatus` |
| Constant | `UPPER_SNAKE_CASE` | `QUERY_KEYS`, `MAX_FILE_SIZE_MB` |
| Variable / prop | `camelCase` | `organizationId`, `isLoading`, `onAccept` |
| Enum | `PascalCase` | `QuoteStatus` (match backend enum value) |
| Route constant | `UPPER_SNAKE_CASE` | `ROUTES.RFQS`, `ROUTES.QUOTE_DETAIL` |
| Event handler prop | `onVerb` | `onSubmit`, `onAccept`, `onCancel` |

---

## 5. File Naming Conventions

### Backend Files

| File Type | Convention | Examples |
|---|---|---|
| Service | `{module}_service.py` | `rfq_service.py`, `quote_service.py` |
| Repository | `{model_group}_repository.py` | `rfq_repository.py`, `user_repository.py` |
| ORM Model | `{entity_group}.py` | `rfq.py`, `quote.py`, `organization.py` |
| Router | `{module}s.py` (plural) | `rfqs.py`, `quotes.py`, `users.py` |
| Schema | `{module}.py` | `rfqs.py`, `quotes.py`, `auth.py` |
| Domain Enum | `{domain}.py` | `rfq.py`, `quote.py`, `order.py` |
| Task | `{domain}.py` inside `tasks/` | `tasks/email.py`, `tasks/compliance.py` |
| Test | `test_{subject}.py` | `test_rfq_status.py`, `test_tenant_isolation.py` |
| Migration | `{seq:04}_{description}.py` | `0001_initial_schema.py`, `0002_add_managed_inventory.py` |

### Frontend Files

| File Type | Convention | Examples |
|---|---|---|
| React component | `PascalCase.tsx` | `RFQList.tsx`, `StatusBadge.tsx` |
| Hook | `use{Subject}.ts` | `useRFQs.ts`, `usePermission.ts` |
| API endpoint module | `{module}.ts` | `rfqs.ts`, `quotes.ts` |
| Validation schema | `{module}.ts` inside `validation/` | `rfq.ts`, `quote.ts` |
| Page | `page.tsx` | (always `page.tsx` per Next.js convention) |
| Layout | `layout.tsx` | (always `layout.tsx`) |
| Loading state | `loading.tsx` | (always `loading.tsx`) |
| Error boundary | `error.tsx` | (always `error.tsx`) |
| Global types | `api.d.ts`, `index.ts` | (fixed names — do not vary) |

### Documentation Files

| File Type | Convention | Example |
|---|---|---|
| Main docs | `UPPER_CASE.md` | `ARCHITECTURE.md`, `PRD.md` |
| ADR files | `ADR-{NNN}-{slug}.md` | `ADR-006-ai-human-in-the-loop.md` |
| Migration files | `{NNN}_{description}.py` | `0001_initial_schema.py` |

---

## 6. Python Standards

### Language Version and Setup

- **Python:** 3.12 minimum
- **Package manager:** `pip` with `pyproject.toml` (`[project]` + `[project.optional-dependencies]`)
- **Formatter + linter:** `ruff` (replaces black + isort + flake8)
- **Type checker:** `mypy` in strict mode
- **All files begin with:** `from __future__ import annotations`

### Import Order

`ruff` enforces this via `isort` rules. The order is:

```python
from __future__ import annotations

# 1. Standard library
import uuid
from datetime import datetime, timezone
from typing import Any

# 2. Third-party
import structlog
from fastapi import APIRouter, Depends
from pydantic import BaseModel

# 3. Internal — core first
from app.core.config import get_settings
from app.core.errors import NotFoundError

# 4. Internal — other layers
from app.application.services.rfq_service import RFQService
from app.domain.enums.rfq import RFQStatus
from app.infrastructure.database.repositories.rfq_repository import RFQRepository
```

### Type Annotations

All code must be fully type-annotated:

```python
# ✅ Correct
async def get_rfq(rfq_id: uuid.UUID, org_id: uuid.UUID) -> RFQ | None:
    ...

# ❌ Wrong — missing return type
async def get_rfq(rfq_id, org_id):
    ...

# ✅ Correct — use | None not Optional for Python 3.10+
def find_user(email: str) -> User | None:
    ...

# ✅ Correct — use built-in generics (Python 3.12)
def get_items(ids: list[uuid.UUID]) -> dict[uuid.UUID, str]:
    ...
```

### Docstrings

Every public class and every public function with non-obvious behavior must have a docstring:

```python
class RFQService:
    """
    Orchestrates all RFQ business operations.
    Receives repositories via injection; no SQLAlchemy sessions directly.
    No FastAPI imports.
    """

    async def submit_rfq(self, rfq_id: uuid.UUID, user: CurrentUser) -> RFQ:
        """
        Transition an RFQ from draft to submitted.
        Raises BusinessRuleError if the current status does not allow submission.
        Dispatches email notification task after successful save.
        """
```

**Private methods** do not require docstrings unless the logic is non-obvious.

### Error Handling

Use domain exceptions from `app/core/errors.py`. Never raise generic `Exception` or `ValueError` in service code:

```python
# ✅ Correct
if not rfq:
    raise NotFoundError(f"RFQ {rfq_id} not found")

if rfq.organization_id != user.organization_id:
    raise TenantIsolationError()

if not RFQStatus(rfq.status).can_transition_to(RFQStatus.SUBMITTED):
    raise BusinessRuleError("RFQ cannot be submitted from its current state")

# ❌ Wrong
if not rfq:
    raise ValueError("Not found")

if rfq.organization_id != user.organization_id:
    raise Exception("Wrong org")
```

### Async

All database operations and I/O must use `async/await`. Synchronous database calls are prohibited in request handlers:

```python
# ✅ Correct
rfq = await self.rfq_repo.get_by_id(rfq_id)

# ❌ Wrong
rfq = self.rfq_repo.get_by_id(rfq_id)  # blocks event loop
```

### Sensitive Data Rules

1. Never log: `password`, `hashed_password`, `token`, `refresh_token`, `jwt`, `mfa_secret`, `cost_price`, `margin`, `supplier_price`, `api_key`
2. Never return in any response schema: `hashed_password`, `mfa_secret`, `refresh_token_hash`, `cost_price`, `gross_margin`, `unit_cost`, `line_margin` (customer schemas)
3. The `_drop_sensitive_fields` structlog processor enforces rule 1 automatically
4. Customer schemas must be verified via integration tests (rule 2)

---

## 7. TypeScript Standards

### TypeScript Configuration

`tsconfig.json` enforces:
- `"strict": true` — all strict checks enabled
- `"noUncheckedIndexedAccess": true` — array access returns `T | undefined`
- `"allowJs": false` — no plain JavaScript files
- `@/*` path alias maps to `./src/*`

### Component Patterns

**All React components use function declarations, not arrow functions:**

```typescript
// ✅ Correct
export function RFQList({ organizationId }: RFQListProps) {
  ...
}

// ❌ Wrong
const RFQList = ({ organizationId }: RFQListProps) => {
  ...
}
```

**Props interfaces are defined above the component, not inline:**

```typescript
// ✅ Correct
interface RFQDetailProps {
  rfqId: string;
  onClose?: () => void;
}

export function RFQDetail({ rfqId, onClose }: RFQDetailProps) { ... }

// ❌ Wrong
export function RFQDetail({ rfqId, onClose }: { rfqId: string; onClose?: () => void }) { ... }
```

**Server Components vs Client Components:**

```typescript
// Server Component (default — no "use client")
// ✅ Can use async/await, access server-side session
export default async function RFQDetailPage({ params }: { params: { id: string } }) {
  ...
}

// Client Component — only when needed (event handlers, hooks, browser APIs)
"use client";
export function RFQForm() { ... }
```

### API Calls Pattern

API functions live in `lib/api/endpoints/{module}.ts` and are called from feature hooks:

```typescript
// lib/api/endpoints/rfqs.ts
import { apiGet, apiPost, apiPatch } from "@/lib/api/client";
import type { components } from "@/types/api";

type RFQResponse = components["schemas"]["RFQResponse"];
type RFQListResponse = components["schemas"]["PaginatedRFQResponse"];
type CreateRFQRequest = components["schemas"]["CreateRFQRequest"];

export const rfqEndpoints = {
  list: (params: Record<string, string>) =>
    apiGet<RFQListResponse>("/rfqs", { params }),
  get: (id: string) =>
    apiGet<RFQResponse>(`/rfqs/${id}`),
  create: (data: CreateRFQRequest) =>
    apiPost<RFQResponse>("/rfqs", data),
  submit: (id: string) =>
    apiPost<RFQResponse>(`/rfqs/${id}/submit`),
};

// features/rfq/useRFQs.ts
export function useRFQs(params: RFQListParams) {
  return useQuery({
    queryKey: [...QUERY_KEYS.rfqs, params],
    queryFn: () => rfqEndpoints.list(params),
  });
}
```

### Zod Validation

Form schemas live in `lib/validation/` (shared) or `features/{module}/` (module-specific):

```typescript
// lib/validation/rfq.ts
import { z } from "zod";

export const rfqLineItemSchema = z.object({
  productDescription: z.string().min(3, "Description requise").max(1000),
  quantity: z.number().positive("La quantité doit être positive"),
  unitOfMeasure: z.string().default("pcs"),
  catalogueProductId: z.string().uuid().optional(),
  targetPrice: z.number().positive().optional(),
});

export const createRFQSchema = z.object({
  subject: z.string().min(3).max(500),
  items: z.array(rfqLineItemSchema).min(1, "Au moins un article requis"),
  requiredDeliveryDate: z.string().datetime().optional(),
  deliveryAddress: z.string().max(1000).optional(),
  specialRequirements: z.string().max(2000).optional(),
});

export type CreateRFQInput = z.infer<typeof createRFQSchema>;
```

### State Management Rules

| State type | Solution | Never use |
|---|---|---|
| Server data (API responses) | TanStack Query | Zustand, useState |
| Form state | React Hook Form | TanStack Query, useState for complex forms |
| Derived UI state | `useMemo`, computed | Separate state that duplicates server data |
| Simple UI toggles | `useState` | Zustand for single-component state |
| Cross-component UI | Zustand (sparingly) | React context for frequently-updating state |
| Auth / current user | AuthContext + TanStack Query `/me` | Local storage, cookies manually |

**Prohibited patterns:**
```typescript
// ❌ Never store API data in Zustand
const store = create(() => ({ rfqs: [] })); // Wrong

// ❌ Never manually manage auth tokens
localStorage.setItem("token", token); // Wrong — use httpOnly cookies via API

// ❌ Never duplicate server state in useState
const [rfq, setRFQ] = useState(null); // Wrong if this comes from an API call
```

---

## 8. API Standards

### URL Structure

All API endpoints follow:
```
/api/v1/{module}/{id?}/{action?}
```

| Pattern | Example | Use |
|---|---|---|
| Collection | `GET /api/v1/rfqs` | List with filtering + pagination |
| Single resource | `GET /api/v1/rfqs/{id}` | Detail |
| Create | `POST /api/v1/rfqs` | Create new resource |
| Update | `PATCH /api/v1/rfqs/{id}` | Partial update of non-status fields |
| Status transition | `POST /api/v1/rfqs/{id}/submit` | Lifecycle state change |
| Sub-resource | `GET /api/v1/rfqs/{id}/items` | Nested resource list |
| File upload | `POST /api/v1/rfqs/{id}/documents` | Attach file to resource |
| File download | `GET /api/v1/compliance/{id}/download` | Get presigned URL |

**Status transitions must use sub-resource endpoints** — never `PATCH { status: "submitted" }`.

### Request / Response Schema Naming

Backend schemas in `interfaces/schemas/{module}.py`:

```python
# For resources with customer/internal split:
class RFQPublicSchema(BaseModel):        # Customer-visible fields only
class RFQInternalSchema(RFQPublicSchema): # Adds internal_notes, assignee details

class QuoteCustomerSchema(BaseModel):    # No cost/margin
class QuoteInternalSchema(QuoteCustomerSchema): # Adds cost/margin

# Request schemas:
class CreateRFQRequest(BaseModel):       # POST body
class UpdateRFQRequest(BaseModel):       # PATCH body (all optional)
class SubmitRFQRequest(BaseModel):       # POST body for action (may be empty)
```

### Response Envelope — Error Format

```json
{
  "error": {
    "code": "BUSINESS_RULE_VIOLATION",
    "message": "Ce devis ne peut pas être soumis dans son état actuel.",
    "details": { "current_status": "accepted", "attempted_transition": "submit" },
    "request_id": "550e8400-e29b-41d4-a716-446655440000"
  }
}
```

- `code` — `UPPER_SNAKE_CASE` constant matching the domain exception class
- `message` — French (primary language), human-readable
- `details` — structured context for debugging; never contains sensitive data
- `request_id` — from `X-Request-ID` header

### Pagination Response Format

```json
{
  "items": [],
  "page": 1,
  "page_size": 25,
  "total": 142
}
```

- Default page size: 25
- Maximum page size: 200
- All list endpoints must be paginated — no endpoint returns unbounded lists
- Filter parameters as query strings: `?status=submitted&page=2&page_size=25`

### Idempotency

Endpoints that create quotes or orders accept `Idempotency-Key` header. If the same key is reused within 24 hours, the original response is returned without side effects. This prevents duplicate submissions on network retry.

---

## 9. Database Standards

### Schema Conventions (enforced — no exceptions)

| Convention | Rule |
|---|---|
| Primary keys | UUID, `DEFAULT gen_random_uuid()` |
| Table names | `snake_case`, plural (`rfqs`, `quote_items`, `organizations`) |
| Column names | `snake_case` |
| Timestamps | `timestamptz` (never `timestamp` without timezone) |
| `created_at` / `updated_at` | On every core table; `server_default=func.now()` |
| Money | `NUMERIC(18,4)` — **never FLOAT or REAL** |
| Percentages | `NUMERIC(5,4)` — e.g., `0.1900` = 19% TVA |
| Booleans | `Boolean`, never `SMALLINT` or `INTEGER` |
| Enums | `VARCHAR` storing the string value of the Python `StrEnum` — not PostgreSQL native `ENUM` type |
| JSONB | Only for genuinely variable schema: product attributes, AI metadata, audit log state snapshots |
| Foreign keys | Always explicit with `ON DELETE` behaviour stated |
| Indexes | Every FK column gets an index; composite indexes for common filters |
| Soft delete | `status` field for business records; `is_active` for reference data; hard delete only for non-business records |

### Index Naming Convention

```sql
ix_{table}_{columns}

Examples:
ix_rfqs_organization_id
ix_rfqs_org_status          -- composite: (organization_id, status)
ix_compliance_expiry        -- composite: (expiry_date, status)
ix_audit_entity             -- composite: (entity_type, entity_id)
```

### Migration Rules

1. **Each schema change = one migration file.** Do not batch unrelated changes.
2. **Never edit an applied migration** — create a new one.
3. **Naming:** `{seq:04}_{short_description}.py` — e.g., `0003_add_crm_activity_outcome.py`
4. **Both `upgrade()` and `downgrade()` must be implemented** for every migration.
5. **Backward compatibility:** A migration applied to production must not break the previous app version (no destructive column renames/drops in a single step — use 3-step: add → migrate → drop).
6. **CI validation:** Every migration is run against a clean PostgreSQL container in CI before merge.

### Tenant Isolation Rule

**Every query that touches customer data must filter by `organization_id`.**

Repository method naming convention for clarity:

```python
# ✅ Scoped — for customer-facing APIs
async def get_by_id_for_org(self, id: UUID, org_id: UUID) -> RFQ
async def list_for_org(self, org_id: UUID, ...) -> tuple[list[RFQ], int]

# ✅ Unscoped — for IDS internal APIs only
async def get_by_id(self, id: UUID) -> RFQ
async def list_all(self, ...) -> tuple[list[RFQ], int]
```

The service layer chooses the correct method based on `user.is_ids_internal`.

---

## 10. Testing Standards

### Test Organisation

```
unit/domain/      → Status transitions, business rules, permission checks, security utils
unit/application/ → Service logic with mocked repositories (pytest-mock)
unit/core/        → Config validation, pagination utilities, error formatting
integration/      → Real PostgreSQL + real FastAPI test client (httpx AsyncClient)
```

### Test Naming

Every test name must describe exactly what it verifies:

```python
# ✅ Correct — specific and readable
def test_rfq_cannot_transition_from_converted_to_submitted():
def test_customer_buyer_cannot_read_internal_quote_fields():
def test_submitted_rfq_cannot_be_edited_by_customer():
def test_quote_acceptance_creates_order_automatically():

# ❌ Wrong — vague
def test_rfq_status():
def test_quote():
def test_permissions():
```

### Required Test Categories

These tests are **mandatory** and must exist before any feature is merged:

| Category | What to test | Where |
|---|---|---|
| Status transitions | Every `can_transition_to()` path (valid and invalid) | `unit/domain/` |
| Permission checks | Every role's permission set; especially cost/margin protection | `unit/domain/` |
| Tenant isolation | Cross-org access returns 403 or empty result | `integration/` |
| Internal field exclusion | `CUSTOMER_*` API call never returns `cost_price`, `gross_margin`, `unit_cost`, `line_margin`, `internal_notes` | `integration/` |
| Auth flows | Login success, login failure, token refresh, logout | `integration/` |
| RFQ lifecycle | Draft → submit → in_review → quoted → converted | `integration/` |
| Quote lifecycle | Draft → approval → sent → accepted → order created | `integration/` |
| Service logic | Business rule validation in service layer | `unit/application/` |

### Test Markers

```python
@pytest.mark.unit       # No external dependencies
@pytest.mark.integration # Requires PostgreSQL + Redis
@pytest.mark.slow        # Long-running tests (>5s)
```

Run in CI in this order:
1. `pytest -m unit` (fast, no infrastructure)
2. `pytest -m integration` (requires DB container)

### Fixtures

All shared fixtures live in `tests/conftest.py` or `tests/fixtures/`. Use `factory_boy` for model factories:

```python
# tests/fixtures/organizations.py
import factory
from factory.alchemy import SQLAlchemyModelFactory
from app.infrastructure.database.models.organization import Organization

class OrganizationFactory(SQLAlchemyModelFactory):
    class Meta:
        model = Organization
        sqlalchemy_session_persistence = "commit"

    name = factory.Faker("company", locale="fr_FR")
    slug = factory.LazyAttribute(lambda o: slugify(o.name))
    country = "TN"
    is_active = True
```

### Coverage Targets

| Layer | Target |
|---|---|
| `domain/` | 100% — pure functions, no excuses |
| `application/services/` | ≥ 90% |
| `interfaces/routers/` | ≥ 80% (integration tests cover the rest) |
| `infrastructure/repositories/` | ≥ 70% (integration tests cover DB paths) |
| Overall | ≥ 80% |

---

## 11. Documentation Standards

### When to Update Documentation

| Event | Documents to update |
|---|---|
| New API endpoint added | `docs/API.md` |
| Schema changed | `docs/DATABASE.md` |
| Security model changed | `docs/SECURITY.md` |
| UI/UX flow added | `docs/UI_UX.md` |
| New architecture decision | `docs/ADR/ADR-{NNN}-{slug}.md` + `docs/ARCHITECTURE.md` |
| Any meaningful change | `docs/PROJECT_MEMORY.md` + `docs/CHANGELOG_AI.md` |

### Code Comments Policy

**Comment why, not what:**

```python
# ✅ Correct — explains non-obvious reason
# SHA-256 hash stored instead of raw token to prevent timing attacks
# and avoid token exposure if the DB is compromised
refresh_token_hash = hashlib.sha256(token.encode()).hexdigest()

# ❌ Wrong — states the obvious
# Hash the token
refresh_token_hash = hashlib.sha256(token.encode()).hexdigest()
```

**Use `# TODO: {description}` comments** for known gaps — they appear in grep searches:
```python
# TODO: Add rate limiting per user after Redis integration (Milestone 5)
```

**Use `# SECURITY:` for security-critical comments:**
```python
# SECURITY: This field must never be returned in customer-facing responses.
# See docs/SECURITY.md § Sensitive Field Registry.
cost_price: Decimal | None
```

### Module Docstrings

Every Python file must have a module docstring:

```python
"""
RFQ service — orchestrates all RFQ business operations.
No FastAPI imports. Receives repositories via constructor injection.
Business rules: draft → submitted → in_review → quoted → converted | cancelled.
"""
```

Every TypeScript feature module must have a JSDoc comment:

```typescript
/**
 * RFQ submission and management feature.
 * Customer-facing: list, detail, create, cancel.
 * IDS-internal: review, assign, add internal notes, create quote from RFQ.
 */
```

---

## 12. Environment Variable Standards

### Naming Convention

All environment variables are `UPPER_SNAKE_CASE`. Grouped by prefix:

| Prefix | Group |
|---|---|
| `APP_` | Application-level (env, debug, secret key) |
| `POSTGRES_` / `DATABASE_` | Database connection |
| `REDIS_` / `CELERY_` | Redis and task queue |
| `JWT_` | Authentication tokens |
| `COOKIE_` | Cookie security settings |
| `STORAGE_` | Object storage (MinIO / S3) |
| `SMTP_` / `EMAIL_` | Email configuration |
| `AI_` / `OPENAI_` | AI provider settings |
| `RATE_LIMIT_` | Rate limiting thresholds |
| `LOG_` | Logging configuration |
| `SENTRY_` | Error monitoring |
| `FEATURE_` | Feature flags |

### Feature Flags Convention

Feature flags use the `FEATURE_` prefix and are boolean:

```bash
FEATURE_AI_ENABLED=true          # V2 AI features
FEATURE_MANAGED_INVENTORY=false  # V2 inventory
FEATURE_SUPPLIER_PORTAL=false    # V2 supplier portal
FEATURE_MARKETPLACE=false        # V3 marketplace
```

Feature flags are read from `Settings` and never hardcoded in business logic:

```python
if not settings.feature_ai_enabled:
    return None  # Graceful degradation
```

### `.env.example` Policy

- `.env.example` must contain **every** environment variable the application reads
- `.env.example` must have a comment for each variable explaining its purpose
- `.env.example` must use safe placeholder values (`CHANGE_ME_...`, `false`, `0`)
- `.env` is gitignored and **never committed**
- Secrets are only in `.env` locally and in a secrets manager in production

---

## 13. Git Branch & Commit Conventions

### Branch Naming

```
{type}/{scope}-{short-description}

Types:
  feat/        — New feature or module
  fix/         — Bug fix
  refactor/    — Code refactoring without behavior change
  test/        — Adding or improving tests
  docs/        — Documentation only
  chore/       — Build, CI, dependencies
  security/    — Security fix (may be expedited)

Examples:
  feat/rfq-submission-api
  feat/quote-approval-workflow
  fix/tenant-isolation-compliance-query
  test/integration-quote-internal-fields
  docs/architecture-ai-section
  chore/update-sqlalchemy-2-0-31
```

### Commit Message Format

Follow Conventional Commits:

```
{type}({scope}): {short description}

{optional body — what and why}

{optional footer — breaking changes, closes issues}
```

```
feat(rfq): add RFQ submission API endpoint and lifecycle transition

Implements POST /api/v1/rfqs/{id}/submit with permission check (rfq:create).
Status transition validated against RFQStatus.can_transition_to().
Audit log entry created on submission.
Email notification dispatched via Celery task.

Closes #42
```

```
fix(quotes): exclude internal cost fields from customer schema

QuoteCustomerSchema was inadvertently including unit_cost and line_margin
when a QuoteItem had those fields set. Added explicit exclude list to
model_config and added integration test to prevent regression.

SECURITY: This was a data exposure bug — cost data could reach customer APIs.
```

### Branch Protection Rules

- `main` branch requires:
  - CI passing (lint + type check + unit tests + integration tests)
  - At least 1 review approval (for multi-person teams)
  - No direct push (all changes via PR)
- Migrations must be validated in CI before merge
- PRs with `SECURITY:` in the title or body are expedited review

---

## 14. AI Session Protocol

Every AI coding session operating on this repository **must follow this protocol**. This prevents context drift, duplicate code, and architecture violations across sessions.

### Before Writing Any Code

An AI session must:

1. **Read `docs/PROJECT_MEMORY.md`** — understand current milestone, completed modules, known limitations, next recommended steps.
2. **Read `docs/REPO_STANDARDS.md`** (this document) — understand all naming, structure, and coding rules.
3. **Read `docs/ARCHITECTURE.md`** — understand layer responsibilities and dependency rules.
4. **Inspect the relevant existing files** — never duplicate a utility, component, or schema that already exists.
5. **Check `apps/api/app/interfaces/schemas/`** before creating any new Pydantic schema.
6. **Check `apps/web/src/components/shared/`** before creating any new shared UI component.
7. **Check `apps/web/src/lib/api/endpoints/`** before creating any new API call function.

### During Implementation

- **Do not create a new `BaseRepository` subclass** unless the model is not yet covered by an existing one.
- **Do not create a new utility function** that duplicates `app/core/` functionality.
- **Do not add a new `QUERY_KEY`** unless it is in `apps/web/src/lib/constants.ts`.
- **Do not create a duplicate schema** — check `interfaces/schemas/` first.
- **Do not hardcode strings** that belong in `constants.ts` or `app/core/config.py`.
- **Do not add a `print()` statement** — use `log = structlog.get_logger(__name__)`.
- **Do not add inline business logic in a router** — it belongs in the service layer.

### After Completing a Milestone

An AI session **must** update these documents before reporting completion:

#### `docs/PROJECT_MEMORY.md`

Update the following sections:

```markdown
## Current Milestone
{New milestone name and status}

## Completed Modules
{Add new checklist items under the correct milestone heading}

## Known Limitations
{Add any new limitations discovered}

## Next Recommended Steps
{Update based on what was just completed}
```

#### `docs/CHANGELOG_AI.md`

Append a new entry at the top using this template:

```markdown
## {YYYY-MM-DD} — {Milestone Name}: {Short Description}

### Summary
{2–3 sentences describing what was built and why.}

### Files Created
- `path/to/file.py` — purpose
- `path/to/component.tsx` — purpose

### Files Modified
- `path/to/existing.py` — what changed and why

### Key Decisions Made
1. {Decision} — {rationale}
2. {Decision} — {rationale}

### Tests Added
- `test_xyz.py` — what is tested

### Architecture Violations: {None | describe any deviation and why}
### Security Regressions: {None | describe any concern}
### Known Limitations: {None | describe gaps}
```

#### Other docs (update only if relevant)

| Changed | Update |
|---|---|
| New API endpoint | `docs/API.md` |
| Schema change | `docs/DATABASE.md` |
| Security change | `docs/SECURITY.md` |
| UI flow change | `docs/UI_UX.md` |
| New arch decision | `docs/ADR/ADR-{NNN}.md` + `docs/ARCHITECTURE.md` |

### Reporting Completion

At the end of every AI session, report:

```
## Session Complete — {Milestone}

### Files created: {N}
{list}

### Files modified: {N}
{list}

### Tests added: {N} ({pass/fail status}

### Commands to run:
{alembic upgrade head, pytest, pnpm install, etc.}

### Known limitations:
{anything incomplete or deferred}

### Next recommended step:
{specific next task}
```

### Prohibited Actions

An AI session must **never**:

- Create a file in a directory not listed in Section 1 without updating this document
- Duplicate a utility, schema, or component that already exists
- Bypass the Clean Architecture layers (e.g., router calling repository directly)
- Add a new database column without a corresponding Alembic migration
- Use `float` for any monetary or percentage value
- Store secrets in code, config files, or environment defaults other than `.env.example`
- Write `# type: ignore` without a comment explaining exactly why it is necessary
- Emit a log entry containing password, token, cost, margin, or supplier data
- Create a Pydantic schema that returns `cost_price`, `gross_margin`, `unit_cost`, `line_margin`, or `internal_notes` to a customer role
- Mark a task as complete without updating `docs/PROJECT_MEMORY.md`
