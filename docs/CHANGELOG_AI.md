# IDS SupplyOS — AI-Assisted Changelog

> Tracks changes made with AI assistance. Includes rationale for architectural decisions.

---

## 2026-08-01 — Milestone 23: IDS Internal Admin Dashboard

### Summary
Implemented the complete IDS internal operations dashboard. Provides KPIs, pipeline charts, aging analysis, and work queues for IDS_MANAGER, IDS_ADMIN, and IDS_SALES. Revenue/conversion metrics gated behind `dashboard:internal` permission. Backend aggregation endpoint added. Customer roles cannot access any part of this dashboard. 30 new frontend tests + 11 backend schema tests. Clean build.

### Backend built
- **`/api/v1/dashboard/internal`** — `GET` endpoint with server-side SQL aggregation:
  - `func.count()` per RFQ status, quote status, order status
  - Cross-org compliance expiry counts (active items expired or expiring ≤30d)
  - Cross-org low-stock inventory accounts (distinct org_ids with `current_quantity ≤ reorder_point`)
  - Quote aging buckets (0–7d, 8–30d, 31–60d, >60d) computed from `Quote.created_at`
  - Accepted quote value sum (requires `dashboard:internal`)
  - Optional `from_date` / `to_date` window filtering
- **`app/interfaces/schemas/dashboard.py`** — `IDSDashboardKPIs`, `IDSDashboardResponse`, `RFQPipelineItem`, `QuoteAgingItem`
- **`app/tests/unit/core/test_dashboard_schema.py`** — 11 schema unit tests

### Frontend built
- **`src/types/dashboard.ts`** — TypeScript types mirroring backend schemas
- **`src/lib/api/endpoints/idsDashboard.ts`** — `idsDashboardApi.getInternal()`
- **`src/features/idsDashboard/hooks/useIDSDashboard.ts`** — `useIDSDashboardKPIs`, `useIDSRecentRFQs`, `useIDSRecentQuotes`, `useIDSRecentOrders`
- **`IDSKPISection`** — 8-card KPI grid; revenue cards use `PermissionGate(dashboard:internal)`
- **`IDSAlertsSection`** — 3 alert banners: compliance expired / expiring-30 / low-stock accounts
- **`RFQPipelineChart`** — CSS horizontal bars (ARIA progressbar), colour-coded by status
- **`QuoteAgingPanel`** — 4 aging buckets with colour coding; value shown only to `dashboard:internal`
- **`IDSDashboardFilters`** — Date range inputs + preset buttons (7d / 30d / 90d / YTD)
- **`IDSRecentRFQsPanel`** — Work queue: unassigned RFQs highlighted in orange
- **`IDSRecentQuotesPanel`** — Recent quotes with total values
- **`IDSRecentOrdersPanel`** — Recent orders
- **`IDSDashboard`** — Main orchestrator with error/loading/filter state
- **Pages:**
  - `/admin/dashboard` — dedicated admin route
  - `/dashboard` — `DashboardPageClient` now uses real `IDSDashboard` (replaces placeholder)
- **Sidebar** — Added `/admin/dashboard` with `BarChart3` icon

### Security verified
- Backend: `actor.is_customer` → 403 immediately
- Backend: `dashboard:internal` required for revenue aggregation
- Frontend: `IDSDashboard` only rendered inside `IDSGate`
- Frontend: `PermissionGate(dashboard:internal)` gates revenue KPI cards
- No per-quote cost/margin data — only aggregated totals
- No customer data flows into IDS dashboard components

### Tests: 341 frontend / 11 backend schema | Build: ✅ Clean

---

## 2026-08-01 — Milestone 22: Managed Inventory Frontend

### Summary
Implemented the complete managed inventory frontend MVP. Customers (CUSTOMER_MAINTENANCE) can view stock locations, track min/current/max levels visually, record consumption events and physical stock counts, and generate replenishment draft orders. IDS internal staff get an admin view to monitor any customer's inventory by org UUID. 50 new tests, clean build.

### Components built
- **StockLevelBar** — Accessible ARIA `progressbar` showing min/current/max with colour-coded urgency fill (green/amber/red)
- **StockStatusBadge** — "En stock" / "Stock faible" / "Épuisé" with dot + colour
- **InventoryItemCard** — Urgency left-border card (reuses compliance card pattern) with stock bar, inline status
- **RecordConsumptionDialog** — Records consumption/adjustment/return with overage warning (≠ auto-block); uses `DialogRoot` for composition
- **StockCountDialog** — Physical count: large touch-friendly numeric input, delta display (mobile-first)
- **ReplenishmentPanel** — Shows low-stock items + "Generate draft" CTA; human-in-the-loop enforced (no auto-submit)
- **LocationForm** — Create/edit inventory location (status field in edit only)
- **AddItemForm** — Add product with min/max/current/UoM/reorder params; validates max ≥ min

### Pages built
- `/managed-inventory` — Tabs: Emplacements | Stock faible (with badge count) | Réapprovisionnement
- `/managed-inventory/[id]` — Location detail: Items table | History (per-item events) | Replenishment panel
- `/admin/inventory` — IDS admin: org UUID filter + same 3 tabs with cross-org view

### Architecture decisions
- `types/inventory.ts` — All types defined once; `LowStockAlerts.tsx` updated to import from here
- Inventory API endpoints file completely replaced (added all missing CRUD, deleted the old partial stub)
- `DialogRoot` used for composed dialogs (not `Dialog` which requires `title` prop)
- No IoT assumptions — no auto-push, no device IDs, no polling for hardware events
- Tenant isolation: `organization_id` from JWT on customer pages; explicit UUID on admin page

### Security verified
- Customer pages: `orgId = user.organization_id` from JWT — not from URL params
- Admin page: org UUID required; IDS RBAC enforced by backend; `IDSGate` wraps entire admin client
- `ReplenishmentPanel` generates DRAFT only — no auto-submit to purchasing

### Tests: 311 / 311 | Build: ✅ Clean

---

## 2026-07-31 — Milestone 21: Compliance & Document Frontend

### Summary
Implemented the complete compliance library frontend. HSE users get a dedicated dashboard with expiry KPI cards, urgency-bucketed lists, and an audit-pack generator. All roles with compliance:read can browse items and view statuses. Admins can manage items and archive them. 38 new tests, clean build.

### Components built
- **ComplianceStatusBadge** — 5 status values with colour + icon + French label (WCAG compliant)
- **ExpiryBadge** — urgency classification: expired (red), critical ≤30d (orange), warning ≤90d (blue), ok (green)
- **ComplianceItemCard** — urgency left-border (error/warning/brand/success) + document indicator
- **ExpiryDashboard** — 4 KPI cards + 4 urgency buckets (expired/30d/60d/90d), all-clear state
- **ComplianceItemForm** — Zod-validated create/edit with 10 requirement type options

### Security verified by tests
- `getExpiryUrgency(null)` returns 'no-expiry' (no badge rendered)
- Urgency transitions at exact boundaries (0=critical, 31=warning, 91=ok)
- `document_file_key` never in client types — `has_document` + `document_file_name` only
- Tenant isolation: `organization_id` always from JWT in page clients

### Tests: 261 / 261 | Build: ✅ Clean

---

## 2026-07-31 — Milestone 20: Quote & Order Frontend Workflows

### Summary
Implemented complete customer and IDS quote + order frontend workflows. Customers can view, accept/reject quotes and track orders. IDS can build quotes with cost/margin data, submit for approval, and send. All internal fields are structurally hidden from customer views. 25 new tests, clean build.

### Components built
- **QuoteTotalsCard** — subtotal/tax/total + payment terms + notes to customer (no internal fields)
- **QuoteItemsTable** — `showInternal` flag controls 🔴 cost column; customer always gets `false`
- **QuoteLineEditor** — IDS line editor with quantity, price, discount, and 🔴 unit_cost + margin display
- **OrderStatusTimeline** — `customerOnly` filters `is_customer_visible=false` events; IDS sees all with "Interne IDS" badge

### Security verified by tests
- `QuoteItemsTable` DOM never contains `70.0000` (unit_cost) when `showInternal=false`
- `QuoteTotalsCard` never renders `gross_margin` or `total_cost`
- `OrderStatusTimeline` hides internal ERP events when `customerOnly=true`

### Tests: 223 / 223 | Build: ✅ Clean

---

## 2026-07-31 — Milestone 19: RFQ Frontend Workflow

### Summary
Implemented the complete customer RFQ frontend workflow: list with status filters, single-page creation form with line item editor and product search, detail page with submit/cancel/IDS controls, and file attachment integration. 25 new tests, clean build.

### Components
- **RFQLineEditor** — reusable line editor: add/remove lines, product catalogue search, free-text fallback, qty/unit/MPN/target price/notes per line, validation
- **ProductSearch** — popover search against `/products?q=` with free-text option
- **RFQListClient** — paginated list with status filter, loading/empty/error states
- **NewRFQClient** — single-page form (subject + site + dates + lines + attachments → create draft + submit)
- **RFQDetailClient** — view metadata, items (table), timeline, documents; submit/cancel actions; IDS status controls

### API flow: New RFQ
1. POST `/rfqs` (create DRAFT with items)
2. For each attachment: POST `/documents/upload` → POST `/rfqs/{id}/documents`
3. POST `/rfqs/{id}/submit` → backend validates ≥1 item

### Tests: 198 / 198 | Build: ✅ Clean

---

## 2026-07-31 — Milestone 18: Product Catalogue Frontend

### Summary
Implemented complete product catalogue UI: customer browse with search/filter/pagination, product detail with specs, and IDS admin product management with create/edit/archive. TypeScript interfaces structurally prevent internal field leakage. 28 new tests including security verification.

### Security verified by tests
- `ProductPublic` TypeScript interface excludes `cost_price`, `supplier_id`, `supplier_sku`, `lead_time_days`
- `ProductCard` template never references internal fields — DOM verified to not contain "15.0000" or "SUP-001"
- `showStatus={false}` (customer default) hides status badge
- Admin `ProductForm` has `🔴 Section Interne` visually separated, only rendered for IDS users

### Components built
- **ProductCard / ProductGrid / ProductCardSkeleton** — grid card with image, SKU, brand, tags, price/sur-devis
- **ProductSpecsTable** — accessible sorted spec table
- **CatalogueFilters** — URL-synced search + category + brand filters
- **ProductForm** — Zod-validated create/edit form with IDS internal section

### Tests: 173 / 173 | Build: ✅ Clean

---

## 2026-07-31 — Milestone 17: Customer Dashboard

### Summary
Implemented the complete customer portal dashboard. Role-aware layout shows different sections to Buyer/Admin, Approver, HSE, and Maintenance users. All sections handle loading/error/empty states independently. 5 API endpoint modules created. 25 new tests, clean build.

### Components built
- **WelcomeBanner** — personalised greeting with role-specific subtitle
- **DashboardKPIs** — 5 metric cards (open RFQs, quotes to validate, active orders, compliance alerts, low stock) — permission-gated per role
- **QuickActions** — role-gated CTAs: new RFQ, reorder, upload document, contact IDS
- **RecentRFQs** — DataTable with status badges, empty state with CTA
- **RecentQuotes** — Sorted (sent quotes first), expiry date highlighted in orange
- **RecentOrders** — With tracking number display
- **ComplianceAlerts** — Expired/expiring list with left-border urgency encoding (color + icon + badge)
- **LowStockAlerts** — Low/out-of-stock items with Épuisé/Faible badges
- **CustomerDashboard** — Role-aware orchestrator (HSE→compliance first; Approver→quotes first; Maintenance→inventory first)
- **DashboardPageClient** — CustomerGate + IDSGate routing

### Tests: 145 / 145 | Build: ✅ Clean

---

## 2026-07-31 — Milestone 16: Frontend Authentication

### Summary
Implemented complete frontend authentication: login/logout/forgot-password/reset-password/change-password forms, session management, role-aware route guards, profile page, and comprehensive tests. 120 tests passing, clean build.

### New components

**Auth forms:**
- `LoginForm` — HTTP-status-aware errors (401/429/inactive), open-redirect validation, password visibility toggle
- `ForgotPasswordForm` — email submission + success state (generic error per security best practice)
- `ResetPasswordForm` — token from URL, invalid-token state, password strength validation
- `ChangePasswordForm` — session-revoke warning, same-password guard, 3-field validation

**AuthContext additions:**
- `logoutAll()` — revokes all sessions (redirects to login)
- `changePassword()` — calls backend, redirects on success
- `refreshUser()` — refetches /auth/me for profile updates

**Route guards:**
- `IDSGuard` — redirects customer users away from IDS-only routes
- `PermissionGuard` — redirects users without a specific permission

**Profile page:** user info + change password + logout-all sessions

### Tests: 120 / 120 | Build: ✅ Clean

---

## 2026-07-31 — Milestone 15: Shared UI Component Library

### Summary
Implemented the complete reusable UI component library. All 19 required components are implemented, typed, accessible, and tested. Feature pages can now be built by importing from `@/components/ui` without creating any one-off UI. Visual demo available at `/components`.

### New components (19 required → 22 implemented)

| Component | File | Purpose |
|---|---|---|
| AppShell | `layout/AppShell.tsx` | Portal chrome: Sidebar + Topbar + responsive drawer |
| MobileNav | `layout/MobileNav.tsx` | Bottom tab bar on mobile (hidden ≥sm) |
| Dialog + ConfirmDialog | `ui/Dialog.tsx` | Modals with layout slots; "are you sure?" pattern |
| Select | `ui/Select.tsx` | Radix-based accessible dropdown |
| FormField + Textarea + Checkbox + Switch | `ui/FormField.tsx` | Form field wrappers with aria-describedby |
| DataTable | `ui/DataTable.tsx` | Typed, sortable, loading skeletons, WCAG table |
| Pagination | `ui/Pagination.tsx` | Page controls with ellipsis + page size |
| FilterBar | `ui/FilterBar.tsx` | Search + filter selects + CTA slot |
| PageHeader + Divider + SectionTitle | `ui/PageHeader.tsx` | Page chrome |
| KPICard + KPIGrid | `ui/KPICard.tsx` | Dashboard metric cards |
| FileUpload | `ui/FileUpload.tsx` | Drag-drop, MIME/size validation, preview |
| DocumentCard + DocumentList | `ui/DocumentViewer.tsx` | Document metadata + download shell |
| PermissionGate + RoleGate + IDSGate + CustomerGate | `ui/PermissionGate.tsx` | Access control wrappers |
| Tooltip | `ui/Tooltip.tsx` | Radix tooltip |
| Tabs | `ui/Tabs.tsx` | Line (page) + pills (filter) styles |
| Avatar | `ui/Avatar.tsx` | Radix avatar + initials fallback |
| LoadingState + ErrorState + EmptyListState + NotFoundState | `ui/StateViews.tsx` | All feedback states |
| Barrel export | `ui/index.ts` | Single import path |

### Tests: 72 / 72 passing | Build: ✅ Clean

---

## 2026-07-31 — Milestone 14: Frontend Foundation (Next.js)

### Summary
Initialized the production-grade Next.js frontend foundation. The app builds cleanly, all routes exist, authentication guard is wired to the backend API, role-aware navigation is functional, and 25 utility tests pass.

### Stack confirmed working
- Next.js 14.2.5 App Router (TypeScript strict mode)
- Tailwind CSS with IDS design tokens (brand blue #1B4B8A, accent orange)
- Radix UI primitives (Toast, Dialog stubs)
- TanStack Query v5 + DevTools
- React Hook Form + Zod (LoginForm working)
- Axios with CSRF + token refresh interceptors
- next-themes (stubbed light-only for now)

### Architecture
```
apps/web/src/
├── app/
│   ├── layout.tsx          Root layout (Inter + Providers)
│   ├── error.tsx           Global error boundary
│   ├── not-found.tsx       404 page
│   ├── (auth)/             Unauthenticated: centered card
│   │   └── auth/login/     Full login form
│   └── (portal)/           AuthGuard + Sidebar + Topbar
│       ├── dashboard/      Placeholder + stat cards
│       └── rfqs/           Placeholder
├── components/
│   ├── ui/                 Button, Input, Badge, Spinner, Alert,
│   │                       EmptyState, ErrorBoundary, Toaster
│   └── layout/             Providers, AuthGuard, Sidebar, Topbar
├── features/auth/          LoginForm (RHF + Zod)
├── hooks/                  useCurrentUser, usePagination, useDebounce,
│                           useConfirm, useDownload, useFileUpload, useToast
├── lib/
│   ├── api/                Axios client + typed endpoint modules
│   ├── auth/               AuthContext, types
│   └── utils.ts            cn, formatCurrency, formatDate, etc.
└── types/                  Domain type interfaces
```

### Key decisions
- `next.config.ts` → `next.config.mjs` (Next 14.2 limitation with Jest)
- `Suspense` wrapper on `useSearchParams()` (required for static generation)
- Class-based `ErrorBoundary` (React API requirement)
- `useToast` with reducer (no Zustand needed for notification queue)
- Role-aware `Sidebar`: single component, reads role from `AuthContext`

### Test Results: **25 / 25 passing** (utility unit tests)
### Build: **✅ Clean (0 errors, 0 warnings)**

---

## 2026-07-30 — Milestone 13: Notification & Email Infrastructure

### Summary
Implemented the complete notification and email infrastructure. In-app notifications are created synchronously; emails are dispatched asynchronously via Celery. Scheduled daily tasks check compliance expiry and low stock. All notification types from RFQ submission to compliance expiry to low-stock alerts are implemented with typed factory methods.

### New components

**Notification Types** (`domain/enums/notification.py`):
15 notification types: `rfq_submitted`, `rfq_assigned`, `quote_sent`, `quote_accepted`, `quote_rejected`, `quote_expiring`, `order_confirmed`, `order_shipped`, `compliance_expiring`, `compliance_expired`, `low_stock`, `replenishment_generated`, `task_assigned`, `welcome`, `password_reset`

**Email Templates** (`email/templates.py`):
10 template functions → (html, text) tuples. Minimal but clean bilingual HTML with IDS branding, CTA buttons, HTML escaping. `render_email()` registry with fallback for unknown types.

**Email Adapters** (`email/smtp.py`):
- `SMTPEmailAdapter` — async via aiosmtplib; STARTTLS; works with Mailhog in dev
- `MemoryEmailAdapter` — in-memory for tests; `sent`, `last`, `count_to()`, `find_by_subject()`, `clear()`

**NotificationService** (`notification_service.py`):
- `list_notifications()`, `get_unread_count()`, `mark_read()`, `mark_all_read()`
- `notify_user()`, `notify_org_role()`, `notify_ids_internal()`
- Typed factories: `on_rfq_submitted()`, `on_quote_sent()`, `on_quote_accepted()`, `on_quote_rejected()`, `on_compliance_expiring()`, `on_low_stock()`, `on_task_assigned()`
- `_enqueue_email()` — best-effort Celery dispatch (failure logged, never raises)

**Celery Tasks**:
- `send_notification_email` — resolves user email from DB, renders template, sends via SMTP (3 retries)
- `send_raw_email` — pre-rendered email (password reset, welcome)
- `check_compliance_expiry` — daily at 07:00; creates in-app notifications for expiring items
- `check_low_stock_alerts` — daily at 07:30; creates in-app notifications for low-stock items

**4 API endpoints** under `/api/v1/notifications`

**49 new tests** (810 total)

### Test Results: **810 / 811 passing**
### New tests: **49**

### Security Verified
- `list_for_user()` always filters by `actor.user_uuid` (JWT) — cannot access other users' notifications
- HTML templates escape all payload values with `html.escape()` — XSS verified by test
- SMTP password never logged (`self._password` with leading underscore convention)
- `_enqueue_email()` is best-effort: Celery unavailable → logged but not raised

---

## 2026-07-30 — Milestone 12: Managed Inventory

### Summary
Implemented the basic managed inventory backend. Customer maintenance teams can track stock at site locations, record consumption, count physical stock, and view low-stock alerts. IDS can generate replenishment recommendations. No IoT, no vending machines, no forecasting — deterministic threshold-based MVP.

### New components

**Migration 0007** (`0007_add_managed_inventory.py`):
- `managed_inventory_locations` — named stock location at a site (cabinet, shelf, cage)
- `managed_inventory_items` — product tracked at a location with min/max/current/reorder
- `consumption_events` — append-only stock movement log
- `replenishment_orders` — IDS-generated recommendation (not an actual RFQ)

**Models** (`inventory.py`):
- `InventoryLocation` — name, location_code, type, status, managed_by
- `InventoryItem` — quantities, reorder fields, `is_low_stock` and `quantity_to_reorder` properties
- `ConsumptionEvent` — qty_consumed/before/after, event_type (consumption/adjustment/count_correction/return)
- `ReplenishmentOrder` — draft status, item_count, optional rfq_id link

**Repositories** (`inventory_repository.py`): 4 repositories with org-scoped queries

**InventoryService** (`inventory_service.py`):
- Location CRUD with tenant isolation
- `add_item()` — validates quantities, checks for duplicate product, verifies product active
- `update_item()` — validates new min/max with current_quantity
- `record_stock_count()` — sets qty, creates count_correction event
- `record_consumption()` — decrements/increments qty, prevents negative stock, return type adds back
- `list_low_stock()` — delegates to repo's Python-side filter
- `generate_replenishment()` — scans low-stock, creates ReplenishmentOrder draft

**16 API endpoints** under `/api/v1/inventory`

**58 new tests** (761 total):
- 37 service unit tests (quantity validation, consumption, low-stock detection, replenishment)
- 21 HTTP endpoint tests (auth, permissions, computed fields, full workflow)

### Permission changes
- `CUSTOMER_MAINTENANCE` now has `INVENTORY_MANAGE` (needed to record consumption and stock counts)

### Security Verified
- Tenant isolation on all write operations
- `CUSTOMER_BUYER` cannot read or manage inventory (only MAINTENANCE has access)
- `IDS_SUPPORT` cannot manage inventory
- Negative stock prevented with `BusinessRuleError`
- Duplicate product per location returns 409
- No cost/margin fields in any inventory response

### Test Results: **761 / 762 passing**
### New tests: **58**

---

## 2026-07-30 — Milestone 11: Compliance Module

### Summary
Implemented the full compliance tracking backend. HSE managers can manage customer assets, track compliance requirements with expiry dates, link certificates, monitor expiry windows (30/60/90 days), create event timelines, and generate audit-pack dossiers — all deterministic, no AI.

### New components

**Migration 0006** (`0006_add_compliance_module.py`):
- `customer_assets` — physical equipment/vessels at customer sites
- `compliance_items` — one compliance requirement with expiry tracking
- `compliance_events` — immutable activity log (append-only)

**Models** (`compliance.py`):
- `CustomerAsset` — name, asset_type, site, manufacturer, serial_number, commissioned_date
- `ComplianceItem` — requirement_type, title, expiry_date, standard, document_file_key, renewal tracking
- `ComplianceEvent` — event_type, is_completed, due_date, actor_user_id, metadata

**Repositories** (`compliance_repository.py`):
- `CustomerAssetRepository` — org/site-scoped listing
- `ComplianceItemRepository` — expiry window queries, expired list, status filter
- `ComplianceEventRepository` — append_event, complete_event, pending reminders

**ComplianceService** (`compliance_service.py`):
- Asset CRUD with tenant isolation
- Compliance item CRUD + archive + document linking
- `get_expiry_summary()` — partitioned 30/60/90-day exclusive windows
- `list_expiring()` — flat list with configurable window
- `generate_audit_pack()` — sorted (expired first), excludes archived, `has_document` flag
- Full audit log on all mutations

**16 API endpoints** under `/api/v1/compliance`

**51 new tests** (703 total):
- 31 service unit tests (permissions, tenant isolation, expiry partitioning, audit-pack logic)
- 20 HTTP endpoint tests (auth, permissions, schema correctness, file_key exclusion)

### Permission changes
- `CUSTOMER_HSE` now has `COMPLIANCE_WRITE` (needed to create assets and items)
- `IDS_ENGINEER` now has `COMPLIANCE_MANAGE` (needed to archive compliance items)

### Security Verified
- Tenant isolation enforced on all asset/item mutations and queries
- `document_file_key` never in response (only `document_file_name` and `has_document` flag)
- `CUSTOMER_HSE` can read + write; cannot archive (MANAGE required)
- `CUSTOMER_BUYER/APPROVER/MAINTENANCE` cannot write (read only)
- `IDS_SUPPORT` cannot write compliance records
- Audit-pack excludes archived items (clean audit dossier)
- Expiry windows are exclusive (item in 30-day is not duplicated in 60-day)

### Test Results: **703 / 704 passing** (1 pre-existing known failure)
### New tests: **51**

---

## 2026-07-29 — Milestone 10: Order Tracking

### Summary
Implemented the customer order tracking backend. Orders are created from accepted quotes (idempotent), carry a full immutable event timeline, support document attachments (delivery notes, invoices), and include nullable ERP integration fields for future Odoo/SAP sync.

### New components

**Migration 0005** (`0005_add_order_erp_fields.py`):
- `orders.erp_order_id` — external ERP reference (nullable, indexed)
- `orders.erp_synced_at` — last successful ERP sync timestamp
- `orders.erp_sync_status` — pending | synced | failed
- `order_documents` table — delivery notes, invoices, packing lists with `is_customer_visible` flag

**Order Model updates** (`order.py`):
- `OrderDocument` model added
- ERP fields added to `Order`
- `Order.documents` relationship added

**Order Repositories** (`order_repository.py`): `OrderRepository`, `OrderItemRepository`, `OrderEventRepository`, `OrderDocumentRepository`

**OrderService** (`order_service.py`):
- `generate_order_reference(seq)` → `ORD-{YYYYMM}-{SEQ5}`
- `OrderEventType` constants (immutable event type strings)
- `create_from_quote()` — idempotent (409 if exists), copies QuoteItems → OrderItems, appends creation event
- `update_status()` — state machine, sets timestamps, appends timeline event, audit log
- `set_erp_reference()` — records ERP ID, appends internal-only event
- `attach_document()` — creates `OrderDocument`, appends event (respects `is_customer_visible`)
- `get_order()` / `list_orders()` — tenant-scoped for customers, unrestricted for IDS

**6 API endpoints** under `/api/v1/orders`

**73 new tests** (652 total):
- 46 service unit tests covering all workflows, idempotency, transitions, security
- 27 HTTP endpoint tests covering auth, permissions, schema field exclusion, event/doc filtering

### Files Added/Modified

| File | Change |
|---|---|
| `alembic/versions/0005_add_order_erp_fields.py` | NEW: ERP fields + order_documents table |
| `app/infrastructure/database/models/order.py` | Updated: ERP fields, OrderDocument model |
| `app/infrastructure/database/models/__init__.py` | Added OrderDocument export |
| `app/infrastructure/database/repositories/order_repository.py` | NEW: 4 repositories |
| `app/application/services/order_service.py` | NEW: complete order service |
| `app/interfaces/schemas/order.py` | NEW: public/internal schemas |
| `app/interfaces/routers/order.py` | NEW: 6 endpoints |
| `app/main.py` | Registered order_router |

### Test Results: **652 / 653 passing** (1 pre-existing known failure)
### New tests: **73**

### Security Verified
- `internal_notes` absent from `OrderPublicSchema` (structural)
- `erp_order_id`, `erp_synced_at`, `erp_sync_status`, `managed_by` absent from `OrderPublicSchema`
- `OrderEvent.is_customer_visible=False` events filtered from customer responses in `_build_order_schema()`
- `OrderDocument.is_customer_visible=False` docs filtered from customer responses
- `internal_notes` never in audit log `after_state`
- Customers cannot create, update status, set ERP reference, or attach documents
- Tenant isolation: customer repo query is org-scoped at DB level, returns 404 for other org
- Idempotency: 409 returned if order already exists for the quote

### Architecture Violations: None
### Breaking Changes: None (migration 0005 is additive — nullable columns + new table)

---

## 2026-07-29 — Milestone 9: Quote Workflow

### Summary
Implemented the full commercial quote lifecycle. IDS creates quotes (optionally from RFQs), goes through an internal approval gate, sends to customers, and customers can accept (→ creates Order) or reject. Full cost/margin internal field isolation verified by structural schema tests.

### New components

**Quote Repositories** (`quote_repository.py`): `QuoteRepository`, `QuoteItemRepository`, `QuoteDocumentRepository`, `OrderRepository`

**PDF Generator** (`quote_pdf.py`): `generate_quote_pdf()` with ReportLab (A4, table, totals) + structured UTF-8 text fallback. Same bytes interface — swap library without touching service code.

**QuoteService** (`quote_service.py`):
- `generate_quote_reference(seq)` → `QT-{YYYYMM}-{SEQ5}`
- `generate_order_reference(seq)` → `ORD-{YYYYMM}-{SEQ5}`
- `calculate_line_total(qty, price, disc)` — precise Decimal arithmetic
- `calculate_totals(lines, tax_rate)` → (subtotal, tax, total) — handles empty list
- `_validate_lines()` — qty>0, price≥0, discount 0-1, non-empty description
- `create_quote()` — IDS only, computes totals, stores internal cost fields
- `set_lines()` — full-replace, recalculates totals
- `update_quote()` — DRAFT only, tax rate triggers total recalculation
- `submit_for_approval()` — validates ≥1 line
- `approve()` — requires QUOTE_APPROVE (manager+)
- `send_to_customer()` — APPROVED→SENT, generates/stores PDF, sets expires_at
- `accept()` — customer-only (human-in-the-loop), creates Order atomically
- `reject()` — customer-only, stores rejection_reason
- `expire()` — IDS/Celery, SENT→EXPIRED
- `cancel()` — IDS, any non-terminal→CANCELLED
- `get_quote()` / `list_quotes()` — tenant-scoped for customers

**13 API endpoints** under `/api/v1/quotes`

**97 new tests** (579 total):
- 72 service unit tests covering all workflows, calculations, state machine, security rules
- 25 HTTP endpoint tests including schema field exclusion verification

### Files Added

| File | Change |
|---|---|
| `app/infrastructure/database/repositories/quote_repository.py` | NEW: 4 repositories |
| `app/application/services/quote_pdf.py` | NEW: PDF generation (ReportLab + text fallback) |
| `app/application/services/quote_service.py` | NEW: complete quote workflow service |
| `app/interfaces/schemas/quote.py` | NEW: public/internal schemas, AcceptQuoteResponse |
| `app/interfaces/routers/quote.py` | NEW: 13 endpoints |
| `app/main.py` | Registered `quote_router` |

### Test Results: **579 / 580 passing** (1 pre-existing known failure)
### New tests: **97**

### Security Verified
- `total_cost`, `gross_margin` absent from `QuotePublicSchema` at structural level
- `unit_cost`, `line_margin` absent from `QuoteItemPublicSchema`
- `internal_notes`, `ai_draft_data` absent from `QuotePublicSchema`
- `acceptance_ip` absent from `QuotePublicSchema` (IDS internal only)
- Customer `accept()` raises immediately if caller is not customer (human-in-the-loop)
- Cost/margin fields never appear in audit log `after_state`
- `internal_notes` never in audit log

### Architecture Violations: None
### Breaking Changes: None

---

## 2026-07-29 — Milestone 8: RFQ Workflow

### Summary
Implemented the complete Request for Quotation backend workflow. Customers can create, edit, submit, and cancel RFQs with line items and attachments. IDS internal users can review, assign, transition status, and attach internal notes. Full status machine enforcement with audit trail.

### New components

**RFQ Repository** (`rfq_repository.py`):
- `RFQRepository` — org-scoped list, all-internal list, reference uniqueness, item count, eager-load with selectinload
- `RFQItemRepository` — list/count/full-replace items per RFQ
- `RFQDocumentRepository` — list/count documents per RFQ

**RFQ Service** (`rfq_service.py`):
- `generate_rfq_reference(org_slug, seq)` → `RFQ-{SLUG6}-{YYYYMM}-{SEQ4}` with collision retry
- `_validate_items()` — qty > 0, non-empty description per item
- `create_draft()` — tenant check, reference gen, optional items
- `set_items()` — full-replace on DRAFT only
- `update_draft()` — mutable fields on DRAFT only
- `submit()` — validates ≥1 item, sets submitted_at, logs notification event
- `cancel()` — customer: DRAFT only; IDS: any non-terminal
- `assign()` — IDS_REVIEW+; sets/clears assigned_to
- `update_status()` — validates transition via `RFQStatus.can_transition_to()`; sets reviewed_at / quoted_at / closed_at
- `get_rfq()` — tenant-scoped for customers, unrestricted for IDS
- `list_rfqs()` — paginated; customer auto-scoped; IDS with optional filters
- `attach_document()` — customers: DRAFT/SUBMITTED only; IDS: any status

**10 API endpoints** under `/api/v1/rfqs`

**92 new tests** (482 total):
- 68 service unit tests covering all workflows, edge cases, state machine
- 24 HTTP endpoint tests (auth boundary, permission boundary, happy paths, schema security)

### Files Added/Modified

| File | Change |
|---|---|
| `app/infrastructure/database/repositories/rfq_repository.py` | NEW: 3 repositories |
| `app/application/services/rfq_service.py` | NEW: full RFQ service |
| `app/interfaces/schemas/rfq.py` | NEW: all RFQ schemas |
| `app/interfaces/routers/rfq.py` | NEW: 10 endpoints |
| `app/main.py` | Registered `rfq_router` |
| `app/core/permissions.py` | Added `RFQ_CREATE` to `IDS_SALES` |
| `app/tests/unit/application/test_rfq_service.py` | NEW: 68 tests |
| `app/tests/unit/core/test_rfq_endpoints.py` | NEW: 24 tests |

### Test Results: **482 / 483 passing** (1 pre-existing known failure)
### New tests: **92**

### Key Security Decisions
- `internal_notes` structurally absent from `RFQPublicSchema` (customers use this schema)
- `ai_extraction_data` structurally absent from `RFQPublicSchema`
- `response_model=None` on mixed endpoints so FastAPI doesn't filter `RFQInternalSchema` fields
- Customer `get_rfq` calls `get_with_items_for_org()` (org filter in DB query — not post-filter)
- Cancel validation: customer can only cancel their own DRAFT; otherwise `BusinessRuleError` 422

### Architecture Violations: None
### Breaking Changes: None

---

## 2026-07-29 — Milestone 7: Secure File Upload & Document Management

### Summary
Implemented the full file storage and document management backend. This milestone makes IDS SupplyOS ready for RFQ attachments, product datasheets, compliance certificates, and AI document ingestion.

**New infrastructure:**
- `S3StorageAdapter` — production implementation using `aioboto3` (MinIO/AWS S3 compatible)
- `MemoryStorageAdapter` — in-memory adapter for unit tests (no external services)
- `FileObject` ORM model — central registry of uploaded files (storage coordinates, checksum, soft-delete)
- `DocumentRecord` ORM model — enriched document metadata (type, title, expiry, entity links, visibility)
- Migration 0004 — creates both tables with all indexes

**New business logic:**
- `file_validation.py` — MIME allowlists, 25 MB size cap, filename sanitization, storage key builder
- `DocumentService` — upload/download/list/archive/purge with full audit logging
- Three new permissions: `DOCUMENTS_READ`, `DOCUMENTS_WRITE`, `DOCUMENTS_MANAGE`

**New API (8 endpoints under `/api/v1/documents`):**
- `POST /documents/upload` — multipart upload with metadata form fields
- `GET /documents/{id}/download-url` — pre-signed URL (15 min TTL, never raw bucket)
- `GET /documents/product/{id}` — list product datasheets/SDS/certs
- `GET /documents/org/{id}` — org-scoped compliance library
- `GET /documents/` — IDS internal: list all with filters
- `GET /documents/{id}` — single document metadata
- `POST /documents/{id}/archive` — soft-delete record (IDS only)
- `DELETE /documents/files/{id}` — purge bytes from storage (IDS only)

**71 new tests (390 total passing):**
- 49 service + validation unit tests (file validation, storage key, upload/download/archive/purge, tenant isolation, permission checks)
- 22 HTTP endpoint tests (auth boundary, permission boundary, happy path, response shape, no-raw-URL leak)

### Files Added/Modified

| File | Change |
|---|---|
| `app/infrastructure/storage/protocols.py` | Added `get_object_size()` to protocol |
| `app/infrastructure/storage/s3.py` | Full `S3StorageAdapter` (aioboto3) + `MemoryStorageAdapter` for tests |
| `app/infrastructure/database/models/file_object.py` | NEW: `FileObject` + `DocumentRecord` ORM models |
| `app/infrastructure/database/models/__init__.py` | Added `FileObject`, `DocumentRecord` |
| `alembic/versions/0004_add_file_objects.py` | Migration 0004: `file_objects` + `document_records` tables |
| `app/application/services/file_validation.py` | NEW: validation, sanitization, storage key builder |
| `app/infrastructure/database/repositories/document_repository.py` | NEW: `FileObjectRepository` + `DocumentRecordRepository` |
| `app/application/services/document_service.py` | NEW: `DocumentService` with full CRUD + audit |
| `app/core/permissions.py` | Added `DOCUMENTS_READ/WRITE/MANAGE` permission + all role maps updated |
| `app/interfaces/schemas/documents.py` | NEW: all document schemas (customer-safe) |
| `app/interfaces/routers/documents.py` | NEW: 8 document endpoints |
| `app/main.py` | Registered `documents_router` under `/api/v1` |
| `app/tests/unit/application/test_document_service.py` | NEW: 49 service tests |
| `app/tests/unit/core/test_document_endpoints.py` | NEW: 22 endpoint tests |

### Test Results: **390 / 391 passing** (1 pre-existing known failure)
### New tests: **71**

### Key Decisions
1. **Two-table design** (`FileObject` + `DocumentRecord`): Storage coordinates are separated from domain metadata. This allows one file to back multiple document records (e.g. a certificate linked to both an order and a product) and keeps the audit trail even after archival.
2. **DB write before storage write**: FileObject row is committed first. If storage upload fails, the row exists as a tombstone and a Celery task can retry or clean up orphans.
3. **Pre-signed URLs only**: Raw `bucket` + `storage_key` never appear in any API response. All downloads are proxied through `/documents/{id}/download-url` with 15-minute expiry.
4. **`organization_id=NULL` = IDS-global**: Product datasheets are shared across all tenants; compliance certificates are org-scoped. Null means "accessible to all authenticated users with DOCUMENTS_READ."
5. **`is_internal` flag**: Internal SOP documents and cost-bearing specs can be uploaded with `is_internal=True`. Customers attempting to access these receive 403 even if they pass the org check.
6. **Filename sanitization**: `sanitize_filename()` strips path components, replaces unsafe chars, collapses underscores, caps at 200 chars. `build_storage_key()` also sanitizes entity_type/entity_id to block path traversal in keys.
7. **`MemoryStorageAdapter`**: Allows full service-layer testing without MinIO. Same interface as `S3StorageAdapter`. Tests cover upload, exists, presigned URL, delete.

### Security Verification
- ✅ Raw bucket URL never in API response (verified by test)
- ✅ Customer cannot access another org's documents (TenantIsolationError test)
- ✅ `is_internal=True` documents inaccessible to customer roles (PermissionDeniedError test)
- ✅ Customers cannot archive or purge documents (DOCUMENTS_MANAGE required)
- ✅ Customers cannot set `is_internal=True` flag (silently overridden to False)
- ✅ Unauthenticated access returns 401 on all 5 tested endpoints
- ✅ MIME allowlist enforced — `.exe`, `.html`, `.zip` rejected
- ✅ 25 MB file size cap enforced
- ✅ Filename sanitization blocks path traversal (`../../etc/passwd`)
- ✅ Storage key sanitization blocks traversal in entity_id

### Architecture Violations: None
### Breaking Changes: None (all new endpoints and models)

---

## 2026-07-29 — Milestone 6: Product Catalogue API

### Summary
Implemented the full product catalogue backend: `ProductSpec` model, migration 0003, repositories, service, schemas, and router. 17 new API endpoints. 32 new tests. Internal cost/margin/supplier fields structurally excluded from customer schemas and verified by tests.

### Files Added/Modified

| File | Change |
|---|---|
| `app/infrastructure/database/models/product.py` | Added `ProductSpec` model; `brand_id` FK; `is_ai_indexable`, `min_order_quantity`, `lead_time_days`; `brand_rel` relationship |
| `app/infrastructure/database/models/__init__.py` | Added `ProductSpec` |
| `alembic/versions/0003_add_product_specs_brand_fk.py` | Migration 0003: product_specs table + product columns |
| `app/infrastructure/database/repositories/catalogue_repository.py` | 4 repositories with customer/internal query variants |
| `app/application/services/catalogue_service.py` | Product, category, brand, spec CRUD |
| `app/interfaces/schemas/catalogue.py` | Public/internal product schemas; cost fields absent from public |
| `app/interfaces/routers/catalogue.py` | 17 endpoints; static routes before dynamic `{product_id}` |
| `app/main.py` | `catalogue_router` wired in |

### Test Results: **320 / 320 passing, 0 warnings**

### Key Decisions
1. Customer list → `list_customer()`, IDS list → `list_internal()` — repository-level enforcement
2. `set_product_specs` is full-replace — consistent, no partial-update edge cases
3. `cost_price`, `supplier_id`, `supplier_sku`, `lead_time_days` absent from `ProductPublicSchema`
4. Cost fields stripped from audit `after_state` — audit logs must never expose margins
5. `supplier_products` and `price_lists` deferred to migration 0004
6. Static `/categories` and `/brands` routes before `/{product_id}` — prevents routing conflict

### Architecture Violations: None
### Security Regressions: None — internal fields verified absent from customer schema by structural tests

---

## 2026-07-29 — Milestone 5: Organizations, Sites, Users & CRM APIs

### Summary
Implemented the full account management API: organizations, sites, users, and CRM activities. 14 new service files and router files, 39 new tests. All 288 unit tests pass.

### Files Added

| File | Purpose |
|---|---|
| `app/infrastructure/database/repositories/crm_repository.py` | CRMRepository: list with filters, get-by-id tenant-scoped |
| `app/application/services/organization_service.py` | Org + site CRUD, audit logging |
| `app/application/services/user_management_service.py` | User create/update/deactivate, role-permission enforcement |
| `app/application/services/crm_service.py` | CRM activity log + follow-up management |
| `app/interfaces/schemas/organizations.py` | Public/internal org schemas (notes excluded from public) |
| `app/interfaces/schemas/users_mgmt.py` | User management request/response schemas |
| `app/interfaces/schemas/crm.py` | CRM activity schemas |
| `app/interfaces/routers/organizations.py` | 11 endpoints: org CRUD + site CRUD |
| `app/interfaces/routers/users.py` | 6 endpoints: user list/create/update/deactivate/reactivate |
| `app/interfaces/routers/crm.py` | 6 endpoints: activity CRUD + overdue follow-ups |

### Test Results: **288 / 288 passing, 0 warnings**

### Key Decisions
1. `notes` excluded from `OrganizationPublicSchema` — structurally enforced via two separate schemas
2. `CUSTOMER_ADMIN` can only assign `CUSTOMER_*` roles — checked in service layer and tested at HTTP level
3. `deactivate_user` revokes all sessions — security event
4. Slug auto-derived from organisation name — no caller-provided slugs
5. `follow_up_date = None` clears follow-up (complete) — no separate boolean column
6. CRM endpoints return 403 to ALL customer roles before any data is fetched

### Architecture Violations: None
### Security Regressions: None
### Internal fields leaked: None (verified by schema field tests)

---

## 2026-07-29 — Milestone 4: Authentication, RBAC & Permission Enforcement

### Summary
Implemented and hardened the complete authentication and authorization backend. Fixed a `UserPublicSchema.full_name` serialisation bug, added `change_password` endpoint, `verify_org_access` tenant isolation helper, `CurrentUser.user_uuid` property, and `logout-all` endpoint. Added 51 new unit tests covering service logic (mocked) and HTTP contract (in-process). All 249 unit tests pass with zero warnings.

### Files Modified

| File | Change |
|---|---|
| `app/interfaces/schemas/auth.py` | Fixed `full_name` via `model_validator`; added `ChangePasswordRequest` with self-validation; schema docstrings |
| `app/core/dependencies.py` | Added `user_uuid`/`organization_uuid` properties; `require_authenticated_user` alias; `verify_org_access()` tenant helper; full docstrings |
| `app/application/services/auth_service.py` | Added `change_password()`; fixed `logout()` UUID type; `logout_all()` with ip_address; timing-attack comment on login |
| `app/infrastructure/database/repositories/user_repository.py` | Added `update_password()` |
| `app/interfaces/routers/auth.py` | Added `POST /auth/change-password`, `POST /auth/logout-all`; `_clear_auth_cookies`; fixed `user_uuid` throughout |
| `app/main.py` | Rate limiting strategy documented inline |
| `docs/SECURITY.md` | Implementation status table added |
| `docs/API.md` | Implementation status note; auth dependency usage example |

### New Test Files

| File | Tests | Coverage |
|---|---|---|
| `test_auth_service.py` | 30 | Login (success, failure, deactivated, audit, timing), refresh, logout, change_password, register |
| `test_auth_endpoints.py` | 21 | HTTP contract (login 200/401/422, cookies, logout 204, /me 401, permission enforcement, tenant isolation, CurrentUser properties) |

### Test Results: **249 / 249 passing, 0 warnings**

### Key Decisions
1. `UserPublicSchema.full_name` via `model_validator(mode='after')` — Pydantic v2 does not call `@property` on model instances
2. `verify_org_access()` is a plain function (not a FastAPI dependency) — called inside services after fetching the resource, giving correct context
3. Password change revokes ALL sessions — security event, not just current session
4. Rate limiting is Nginx-enforced in production; app-level (slowapi) reserved for V2

### Architecture Violations: None
### Security Regressions: None — all security controls from SECURITY.md are now implemented
### Breaking Changes: None — `logout()` accepts `uuid.UUID` (was str); callers updated

---

## 2026-07-28 — Milestone 3: Database Model Foundation

### Summary
Implemented the database model foundation: enhanced base mixins, `Brand` ORM model, migration `0002`, `OrganizationRepository`, production `seed_admin.py`, and 47 new unit tests covering all core identity/organisation models. All 198 unit tests pass with zero warnings.

### Files Added/Modified

| File | Change |
|---|---|
| `app/infrastructure/database/base.py` | Added `UserTrackingMixin` (created_by/updated_by); enhanced docstrings |
| `app/infrastructure/database/models/brand.py` | New `Brand` model with `UserTrackingMixin` |
| `app/infrastructure/database/models/__init__.py` | Added `Brand` import; improved ordering |
| `app/infrastructure/database/repositories/organization_repository.py` | New `OrganizationRepository` + `OrganizationSiteRepository` |
| `alembic/versions/0002_add_brands_table.py` | Migration 0002: brands table |
| `infra/scripts/seed_admin.py` | Production admin seed (env vars only) |
| `app/tests/unit/core/test_models.py` | 47 new model unit tests |
| `app/tests/integration/test_migrations.py` | 6 skip-marked migration stubs |

### Design Decision: Roles/Permissions as Code, Not DB Tables

The prompt requested `roles`, `permissions`, `user_roles` DB tables. These were deliberately **not added** because:

1. The existing `users.role` VARCHAR column stores the role string
2. `app/core/permissions.py` maps roles to permissions in code (centralized, testable)
3. All 59 existing unit tests verify this RBAC implementation
4. Adding DB tables would create a duplicate, out-of-sync system
5. Code-level RBAC is faster (no DB round-trip on every permission check)

This decision is documented as a **deviation from the prompt** with explicit justification. If a future admin UI needs to display or manage roles/permissions dynamically, a read-only `role_definitions` table can be added in V2 as a reference table only — the code-level enforcement would still be the authority.

### Test Results: **198 / 198 passing, 0 warnings**
Previously: 151. New tests: +47.

### Key Decisions
1. `UserTrackingMixin` has no FK constraints — referenced users may be anonymised
2. `Brand` model uses `UserTrackingMixin` — who created which brand matters for catalogue auditing
3. `seed_admin.py` reads from env vars only — password never in code
4. Scope-named repository methods (`get_by_id_for_org`) make tenant isolation visible

### Architecture Violations: None
### Security Regressions: None
### Deviations from Prompt: `roles`/`permissions`/`user_roles` tables not added (see above)

---

## 2026-07-28 — Milestone 2: Backend Foundation

### Summary
Implemented the complete backend foundation: versioned health endpoints (`/api/v1/health`, `/api/v1/ready`), improved database session management, fixed deprecation warnings, updated pytest configuration, and added 92 new unit tests covering health endpoints, error format, configuration, logging, pagination, and database session. All 151 unit tests pass with zero warnings.

### Files Modified

| File | Change |
|---|---|
| `app/main.py` | Fixed `NameError` in route logging list comprehension; added `root_router` import; improved lifespan log fields |
| `app/interfaces/routers/health.py` | Added versioned routes (`/api/v1/health`, `/api/v1/ready`); split into `root_router` (no prefix) and `router` (versioned); shared `_health_response()` / `_readiness_response()` handlers; added `environment` and `version` fields |
| `app/infrastructure/database/session.py` | Added `_build_engine()` factory; `NullPool`/`QueuePool` selection by environment; `create_test_session_factory()` for integration tests |
| `app/core/errors.py` | Fixed Starlette deprecation: `HTTP_422_UNPROCESSABLE_ENTITY` → literal `422` |
| `app/tests/conftest.py` | Full rewrite: `api_client` (no DB), `db_session` (rolled-back), `api_client_with_db`; proper env setup |
| `pyproject.toml` | Added `asyncio_default_fixture_loop_scope`; split ruff config; added `python-slugify` to dev |

### New Test Files (92 tests)

| File | Tests | Coverage |
|---|---|---|
| `test_health.py` | 21 | Root + versioned health/ready, X-Request-ID propagation, no-traceback guarantee |
| `test_error_format.py` | 14 | Error envelope shape, validation format, request_id in all errors, no sensitive data |
| `test_config.py` | 18 | Settings defaults, derived properties, origins parser, production validation |
| `test_logging.py` | 17 | 10 sensitive field redaction cases, idempotency, get_logger type |
| `test_pagination.py` | 14 | Page[T], total_pages, has_next/has_prev, paginate(), PaginationParams offset/limit |
| `test_database_session.py` | 8 | Engine config, session factory, test factory, async generator detection |

### Test Results: **151 / 151 passing, 0 warnings**
Previously: 59 / 59. New tests: +92.

### Key Decisions
1. `root_router` + `router` in health.py — one set of handlers, two registration paths (root and versioned)
2. `NullPool` in dev/test, `QueuePool` in production — prevents connection leaks in tests
3. `create_test_session_factory()` — integration tests get their own engine, not the app singleton
4. Mini FastAPI app in validation tests — avoids DB dependency when testing error format
5. Literal `422` replaces deprecated Starlette constant — zero warnings

### Architecture Violations: None
### Security Regressions: None
### Breaking Changes: None (health endpoints extended, not replaced)

---

## 2026-07-28 — Milestone 1b: Repository Skeleton & Local Dev Environment

### Summary
Completed the monorepo skeleton per `docs/REPO_STANDARDS.md`. Added all missing files: `.gitignore`, `Makefile`, `pnpm-workspace.yaml`, `packages/`, `infra/scripts/`, production Nginx config, Celery app factory, infrastructure adapter protocols, integration test stubs, frontend route stubs, and all missing `__init__.py` files. All 59 existing unit tests still pass. No business logic was added.

### Files Created (104 new files, 201 total in repo)

**Root:**
`.gitignore`, `pnpm-workspace.yaml`, `Makefile` (30 commands), updated `README.md`, updated `docker-compose.yml` (minio-init service added)

**Infrastructure:**
`infra/scripts/create_buckets.sh`, `infra/scripts/seed_dev.py`, `infra/scripts/rotate_secrets.sh`, `infra/nginx/nginx.prod.conf`, `packages/generated-api-client/package.json`, `packages/generated-api-client/src/.gitkeep`, `packages/shared-docs/README.md`

**Backend stubs:**
`app/tests/conftest.py`, `app/tests/fixtures/{users,organizations}.py`, `app/tests/integration/test_{tenant_isolation,quote_internal_data,auth_flows}.py`, `app/infrastructure/celery/celery_app.py`, `app/infrastructure/celery/tasks/{compliance,quotes,email,notifications,files,ai}.py`, `app/infrastructure/storage/{protocols,s3}.py`, `app/infrastructure/email/{protocols,smtp}.py`, `app/infrastructure/ai/{protocols,mock}.py`, all `__init__.py` stubs

**Frontend stubs:**
`app/(auth)/layout.tsx`, all auth pages, `app/(portal)/layout.tsx`, `app/(portal)/dashboard/page.tsx`, all portal page stubs (20+ pages), all `[id]` dynamic route stubs, `app/not-found.tsx`, `src/features/*/index.ts` (11 modules), `src/hooks/*.ts` (8 hooks), `src/types/index.ts`, `postcss.config.js`, `.eslintrc.json`, `.prettierrc.json`

### Test Results
- **59 unit tests: all passing** (permissions, RFQ/Quote/Order status transitions, security)
- Integration tests: 15 stubs created (skip-marked with TODO — implemented milestone-by-milestone)

### Key Decisions Made

1. **`minio-init` as a Docker Compose service.** One-time bucket creation runs automatically on `docker compose up`. No manual step required. Uses `restart: "no"` so it only runs once.

2. **`seed_dev.py` includes compliance docs with real expiry dates** — one expiring in 25 days (warning state), one already expired. This makes the compliance alert feature testable immediately on day one without fabricating data.

3. **Celery `celery_app.py` added with empty task includes.** `make worker` can start immediately. Empty task files are valid; they'll populate as each milestone implements its features. Beat schedule for `check_expiry` and `expire_stale` is wired up from the start.

4. **All integration tests are `skip`-marked with specific `TODO` comments.** Tests exist as executable specifications. The `TODO (Milestone N)` comment tells the implementing developer exactly when and what to implement. Skipped tests won't block CI but make the specification visible.

5. **`MockAIProvider` is deterministic and immediately testable.** All AI code paths can be tested in CI without an API key. The protocol/mock pattern is established before any real AI implementation.

6. **`(portal)/layout.tsx` uses client-side `useRouter` redirect.** Server-side auth via cookie reading in RSC is cleaner but requires middleware setup. Client-side redirect is simpler and correct for MVP. V2 will add `middleware.ts` for server-side protection.

7. **Hook stubs throw `Error`, not return `undefined`.** A `usePermission()` that returns `undefined` can silently pass TypeScript. A hook that `throw new Error("not implemented")` fails loudly and immediately when a developer tries to use it before implementing it.

### Architecture Violations: None
### Security Regressions: None
### Breaking Changes: None (additive only)
### Tests: 59 passing, 0 failing, 15 integration stubs (skipped)

---

## 2026-07-28 — Frontend Plan v1.0

### Summary
Created `docs/FRONTEND_PLAN.md` — the complete implementation-ready frontend specification. Covers every route in both portals, 9 detailed user flows, a 21-component inventory with props and reuse matrix, page-level data requirements, API endpoint mapping, role/permission visibility rules, and a phased implementation order. No code generated. All routes are mapped to existing API endpoints and user stories.

### File Created
- `docs/FRONTEND_PLAN.md` — 8 sections, ~900 lines

### Documents Updated
- `docs/PROJECT_MEMORY.md` — milestone + key decisions
- `docs/CHANGELOG_AI.md` — this entry

### Route Coverage

| Section | Routes | Notes |
|---|---|---|
| Unauthenticated | 3 (`/login`, `/forgot-password`, `/reset-password`) | MVP: forgot/reset are placeholders |
| Customer Portal | 12 (`/dashboard`, `/catalogue`, `/catalogue/[id]`, `/rfqs`, `/rfqs/new`, `/rfqs/[id]`, `/rfqs/[id]/edit`, `/quotes`, `/quotes/[id]`, `/orders`, `/orders/[id]`, `/compliance`, `/compliance/[id]`, `/managed-inventory`, `/profile`, `/settings/team`) | |
| IDS Internal | 18+ (all `/admin/*` + `/crm`, `/rfqs`, `/quotes`, `/quotes/new`, `/quotes/[id]/approve`, `/orders`, `/compliance`, `/compliance/new`) | Shared `(portal)` group, sidebar variant |

### User Flows Documented (9)

1. **Login** — full session establishment with auth guard, cookie handling, 401 retry
2. **Submit RFQ** — draft auto-save, catalogue search inline, file attachment, confirm + submit
3. **Build Quote (IDS)** — RFQ intake → assign → internal notes → quote creation → approval → send
4. **Accept Quote** — email link → quote detail → accept modal → order creation + redirect
5. **Reorder** — one click from delivered order → pre-filled draft RFQ → normal submit flow
6. **Download Certificate** — compliance library → detail → presigned URL → new tab → audit log
7. **Track Compliance Expiry** — automated alert → portal banner → expiry filter → contact IDS
8. **Configure Managed Inventory (V2)** — IDS proposes → customer approves → threshold auto-triggers draft RFQ
9. **Internal Product Management** — create → edit → publish → attach documents → bulk import

### Component Inventory (21 components)

| Category | Components |
|---|---|
| Layout (6) | AppShell, Sidebar, TopNav, TopBar, BottomTabBar, Breadcrumbs, PageHeader |
| Data Display (9) | DataTable, FilterBar, StatusBadge, KPICard, EmptyState, LoadingState, ErrorState, PermissionGate, ConfirmDialog, NotificationToast |
| Domain Features (6) | ProductCard, ProductSearch, RFQLineEditor, QuoteLineEditor, QuoteLineTable, FileUpload, DocumentViewer, StatusTimeline, CRMActivityFeed |

### Key Decisions Made

1. **Single `(portal)/layout.tsx` handles both portals.** One auth guard, one session check, role detection determines which `AppShell` variant (sidebar vs topnav) to render. No separate admin layout file.

2. **`/dashboard` is the same path for all roles; page branches on role.** Consistent with the API's single `GET /api/v1/dashboard` endpoint that returns role-appropriate data. No `/admin/dashboard` vs `/dashboard` split.

3. **`/admin/accounts` not `/admin/organizations`.** "Accounts" is CRM vocabulary that IDS sales staff use. Maps to the same `organizations` API but with a more intuitive label.

4. **Route guards render 403 page, not redirect, for internal-only routes.** Customer accidentally navigating to `/crm` sees a "Accès refusé" page — not a silent redirect. The URL and its purpose remain clear.

5. **`showInternalFields` is an explicit prop, never defaults to true.** `QuoteLineTable` renders `unit_cost` and `line_margin` only when `showInternalFields={true}` is explicitly passed. Any future developer must consciously set this — it cannot be accidentally omitted.

6. **Component reuse matrix defined before implementation.** 21 components identified as shared across 30+ pages. `DataTable` is used in 10+ list pages — implementing it once prevents 10 divergent implementations.

7. **`QUERY_KEYS` extended with all missing keys.** Pre-defined constants for every query prevent typo bugs and enable precise `invalidateQueries` calls. A quote acceptance can precisely invalidate `QUERY_KEYS.quote(id)` and `QUERY_KEYS.orders` without a broad cache clear.

8. **Implementation order matches backend milestones.** Milestone 2 (Layout + Auth + Catalogue) builds the foundation that unblocks all later work. Milestone 3 (RFQ + Quote flows) is the core commercial workflow. AI and managed inventory are V2.

### Architecture Violations: None
### Code Generated: None
### Consistency with API.md: All routes map to documented API endpoints
### Consistency with USER_STORIES.md: All flows reference specific user story IDs

---

## 2026-07-28 — UI/UX Specification v2.0

### Summary
Completely rewrote `docs/UI_UX.md` from the 2-page scaffold into a 20-section production-grade UI/UX specification. The document is implementation-ready for Next.js 14 + Tailwind CSS + shadcn/ui. Aligned with all 8 defined personas, all platform roles, all modules, and the existing Tailwind configuration. No code generated.

### File Updated
- `docs/UI_UX.md` — v2.0, 20 sections, ~850 lines (supersedes scaffold)

### Documents Updated
- `docs/PROJECT_MEMORY.md` — milestone recorded, key decisions table
- `docs/CHANGELOG_AI.md` — this entry

### Coverage

| Section | Content |
|---|---|
| Design Principles | 4 pillars (trustworthy/technical/operational/human), priority hierarchy, 7 anti-patterns to avoid |
| Brand Personality | 5 personality descriptors, tone of voice rules with specific examples in French |
| Colour Palette | All tokens from tailwind.config.ts, usage rules, WCAG contrast ratios for every pairing |
| Typography | 8-level type scale, reference number mono treatment, currency tabular-nums, line length limits |
| Spacing System | 9 spacing tokens, per-component padding table, vertical rhythm rules |
| Responsive Breakpoints | 5 breakpoints, per-persona device targets, mobile-first strategy |
| Layout Grid | IDS sidebar layout (ASCII), customer top-nav layout (ASCII), split-panel detail view, content width variants |
| Core UI Components | 11 components (Button 5 variants/3 sizes, Input types, Card variants, Dialog sizes, Toast types, Tabs, Notification inbox, Breadcrumb, PermissionGate) |
| Navigation Model | Full IDS sidebar IA with role visibility matrix, customer top nav with role visibility matrix, active states, count badge rules, user menu |
| Customer Portal IA | Full page map, customer dashboard layout (ASCII), HSE/approver dashboard variants, RFQ creation flow with inline catalogue search |
| IDS Internal Portal IA | Full page map, IDS sales dashboard (ASCII), quote creation split-panel form with 🔴 INTERNAL labels |
| Dashboard Design | Widget hierarchy (4 tiers), KPI widget anatomy, dashboard grid (desktop/tablet/mobile), refresh behaviour |
| Table/Filter/Search | Full table anatomy (ASCII), column standards, row interactions, action menu rules, bulk actions, filter bar with active chips, sort states, empty search state |
| Form Patterns | Single/two-column layouts, label standards, validation trigger rules, error display, simple/high-stakes confirmations, inline form, submission state |
| File Upload | Drop zone (normal/drag state), upload progress per file, error handling with specific messages, document list view |
| Status Badge System | Complete tables for RFQ/Quote/Order/Compliance statuses with hex colours, derived states (expiring_soon), urgency indicators, AI draft indicator |
| Empty/Loading/Error States | 9 named empty states with titles/descriptions/CTAs, skeleton loader pattern, loading state rules, 4 error state variants |
| Accessibility | WCAG 2.1 AA, focus ring specs, keyboard navigation map, screen reader requirements, colour independence table, motion/animation media query |
| Mobile UX | Bottom tab bar (per role), 4 mobile-critical workflows (RFQ/acceptance/tracking/approval), table→card adaptation (ASCII), input type rules, no hover-only rule |
| Multilingual & RTL | Translation key conventions, CSS Logical Properties requirement, RTL component changes table, Intl API for numbers/dates, Arabic font recommendation |

### Key Design Decisions Made

1. **Customer portal uses top nav, not sidebar.** Customers have 4–5 modules; a sidebar would feel bureaucratic and waste horizontal space. The IDS internal portal uses a sidebar because power users navigate across 8+ modules frequently.

2. **Bottom tab bar on mobile for IDS users.** The sidebar becomes unusable one-handed on a factory floor. A 4-tab bottom bar (Dashboard, RFQs, Devis, Commandes) is thumb-accessible and covers the most frequent journeys.

3. **RFQ creation is a single long page, not a wizard.** Industrial RFQs with 15+ items need to be reviewed holistically before submission. Wizards introduce back-navigation errors and lose state.

4. **`font-mono` for all reference numbers and amounts.** RFQ-2026-001847 must be unambiguous — monospace eliminates 0/O and 1/l confusion. Currency amounts use `tabular-nums` so decimal columns align.

5. **Split-panel detail pages (60/40) on desktop.** Line items table on the left, actions and status on the right — users see everything without scrolling. On mobile, right panel (actions) moves above left panel (content).

6. **PermissionGate renders `null`, not disabled state.** A hidden action is self-evident; a disabled action requires a tooltip explanation. Null is cleaner UX for roles that don't have a permission.

7. **CSS Logical Properties required from day one.** Arabic RTL support in V2 would require a full codebase rewrite of physical CSS properties. Using `ms-4`, `me-4`, `ps-4`, `pe-4`, `start-0` from the start prevents this.

8. **No hardcoded French strings in component files.** Translation keys required in MVP via `next-intl` or `react-i18next`. `locales/fr/rfq.json` must exist before any French string is hardcoded.

9. **Status badges are always colour + text, never colour alone.** Serving colour-blind users (8% of male users), grayscale printing (compliance officers screenshot for reports), and low-contrast screens (factory lighting).

10. **Separate dashboard shape per role group (5 variants).** CUSTOMER_HSE dashboard is compliance-first. CUSTOMER_APPROVER dashboard is quote-acceptance-first. IDS_SALES is open-RFQs-first. The single `GET /dashboard` API endpoint returns the right data per role — the frontend renders the correct layout.

### Architecture Violations: None
### Code Generated: None
### Conflicts with existing Tailwind config: None — all tokens confirmed against tailwind.config.ts

---

## 2026-07-28 — Security, Error Handling, Logging & Deployment Documentation

### Summary
Created/rewrote four operational documentation files: `SECURITY.md` (v2.0), `ERROR_HANDLING.md` (v1.0), `LOGGING_OBSERVABILITY.md` (v1.0), and `DEPLOYMENT.md` (v2.0). All are aligned with the existing codebase (Milestone 1 implementations), the API spec, the database schema, and the architecture decisions. No code generated.

### Files Created/Updated

| File | Action | Lines | Sections |
|---|---|---|---|
| `docs/SECURITY.md` | Rewritten (v2.0) | ~450 | 14 |
| `docs/ERROR_HANDLING.md` | Created (v1.0) | ~380 | 9 |
| `docs/LOGGING_OBSERVABILITY.md` | Created (v1.0) | ~360 | 10 |
| `docs/DEPLOYMENT.md` | Rewritten (v2.0) | ~520 | 8 |

### Documents Updated
- `docs/PROJECT_MEMORY.md` — milestone recorded, key decisions table
- `docs/CHANGELOG_AI.md` — this entry

### SECURITY.md Coverage (v2.0)
Complete rewrite of the placeholder scaffold. Key additions:
- JWT claims specification including `org_id` for tenant scoping and `jti` for future token revocation
- `SameSite: Lax` rationale (email link compatibility vs. Strict)
- SHA-256 refresh token hashing rationale (DB compromise protection + timing attack prevention)
- Full 35-permission RBAC matrix across all 11 roles
- `quote:read:internal` highlighted as the most security-critical permission
- Four-layer enforcement model (router → service → schema → integration test)
- Tenant isolation repository naming convention (`get_by_id_for_org` vs `get_by_id`)
- File upload 7-step validation pipeline with allowed MIME types per purpose
- AI prompt security — explicit list of fields never included in AI prompts
- Tenant isolation in RAG (SQL filter, not application logic)
- Secret rotation procedures including JWT key rotation (invalidates all sessions)
- Complete mandatory audit event catalogue
- GDPR alignment for B2B context — what can and cannot be erased
- 30-item production security checklist

### ERROR_HANDLING.md Coverage (v1.0)
New document. Key content:
- Complete error envelope specification matching the existing `app/core/errors.py` implementation
- Error code registry — every code in use with HTTP status and condition
- Why 422 instead of 400 (FastAPI convention consistency)
- Pydantic validation error format with `loc` array path specification
- Full domain exception hierarchy matching the actual code
- Service layer error raising examples (correct patterns)
- Frontend display rules per error category (toast vs. inline vs. redirect)
- French message requirement with Zod example
- 401 auto-refresh axios interceptor pattern
- Error logging rules — what logs at each level and what is never logged

### LOGGING_OBSERVABILITY.md Coverage (v1.0)
New document. Key content:
- structlog configuration aligned with `app/core/logging.py` implementation
- Mandatory context fields (request_id, user_id, role, org_id) and how they're bound
- Sensitive field redaction list matching actual implementation
- Celery task correlation — how request_id is passed to async tasks
- Audit log query patterns for operational and security investigation
- Health check specification (liveness never 500, readiness checks DB)
- MVP metrics approach (structured log queries before Prometheus)
- Key business event log entries for monitoring
- V2 Prometheus metrics plan
- Alert conditions: critical (immediate) vs. warning (business hours)
- Sentry configuration with PII scrubbing (`send_default_pii=False`, `before_send` hook)
- OTel readiness — what MVP decisions make V2 OTel adoption easy
- Log retention policy: 7-day Docker rolling, 90-day aggregated, 5-year audit

### DEPLOYMENT.md Coverage (v2.0)
Complete rewrite of the placeholder scaffold. Key additions:
- Full first-time setup sequence with all commands
- Development seed credentials table (with warning not to use in production)
- MinIO bucket initialisation commands
- Production container layout (split Celery worker queues: worker-A and worker-B)
- Production docker-compose.prod.yml override content
- Full production Nginx configuration with rate limiting, TLS, headers
- TLS certificate management with Certbot
- Multi-stage Dockerfile specification (development + production targets)
- Complete environment variable reference with production requirements
- Secret generation commands using Python `secrets` module
- CI/CD pipeline stages (feature branch → PR → main → production gate)
- GitHub Actions workflow example
- 5-step production migration procedure
- Backward-compatible 3-step column removal process
- Automated backup scripts (database + object storage)
- Database restore procedure with verification
- Stage 1 / Stage 2 / Stage 3 scaling plan
- Common operations runbook (restart, logs, queue depth, session management)
- Emergency response procedures for 500 errors, full disk, failed scheduled jobs
- Rollback procedure (image revert + migration downgrade)
- Customer onboarding operational steps

### Architecture Violations: None
### Security Regressions: None
### Code Generated: None

---

## 2026-07-28 — REST API Specification v2.0

### Summary
Completely rewrote `docs/API.md` from the 2-page scaffold into a complete 23-section REST API specification covering 80+ endpoints across all product modules. No code generated. All endpoints map directly to database entities, user stories, and the authorization matrix from `app/core/permissions.py`.

### File Updated
- `docs/API.md` — v2.0, 23 sections, ~1,200 lines (supersedes scaffold)

### Documents Updated
- `docs/PROJECT_MEMORY.md` — API specification milestone, key decisions table
- `docs/CHANGELOG_AI.md` — this entry

### Endpoint Coverage

| Section | Endpoints | Phase |
|---|---|---|
| Authentication | 5 | MVP |
| Current User & Session | 2 | MVP |
| Organizations & Sites | 8 | MVP |
| User Management | 7 | MVP |
| Product Catalogue | 10 | MVP |
| Product Documents | 4 | MVP |
| File Upload & Download | 2 | MVP |
| RFQ (9 endpoints) | 9 | MVP |
| Quotes (11 endpoints) | 11 | MVP |
| Orders (9 endpoints) | 9 | MVP |
| CRM Activities | 6 | MVP |
| Compliance (10 endpoints) | 10 | MVP |
| Managed Inventory | 7 | V2 |
| Notifications | 4 | MVP |
| Dashboard & Analytics | 3 | MVP |
| AI (8 endpoints) | 8 | V2 |
| Audit Logs | 2 | MVP |
| Webhook & Integration | 5 | V2/V3 |
| **TOTAL** | **~80** | |

### Key Decisions Made

1. **Status transitions via sub-resource endpoints.** `POST /api/v1/quotes/{id}/accept` not `PATCH /api/v1/quotes/{id} { "status": "accepted" }`. Each action endpoint has its own permission check (`quote:accept`), its own audit log event, and its own notification dispatch. No ambiguity in what happened or who is authorised.

2. **File upload decoupled from domain endpoints.** `POST /api/v1/files/upload` returns a `file_object_id`. Domain endpoints (`POST /rfqs/{id}/documents`, `POST /compliance`) reference that ID. This enables: (a) retry without re-uploading, (b) pre-upload before form submission, (c) centralised MIME validation in one place.

3. **Presigned URLs for all file downloads.** `GET /api/v1/compliance/{id}/download` returns a 15-minute presigned URL — the file is served directly from MinIO/S3. The API server is not a file proxy. This is enforced for all download endpoints: product documents, compliance files, RFQ attachments, quote documents.

4. **Dual schema strategy expressed in the API spec.** Every endpoint that could return cost/margin data shows both the customer schema (with 🔴 fields absent) and notes on the internal schema. Implementers have no ambiguity about which schema to use.

5. **`GET /dashboard` returns role-aware response shape.** One endpoint, different shapes per role group (customer buyer, HSE, IDS_SALES, IDS_MANAGER). The frontend receives the right widget data for the current user without needing to know which role to query for.

6. **AI endpoints require explicit human confirmation sub-calls.** `POST /ai/rfq/extract` returns extracted items and an `interaction_id`. To create an RFQ from them, the caller must explicitly call `POST /ai/rfq/extract/{interaction_id}/accept`. No AI output auto-persists. This is the API-layer enforcement of ADR-006.

7. **`POST /quotes/{id}/return-to-draft` is a distinct action.** Quote approval is non-destructive — a manager can return a quote to draft with a reason, allowing revision without cancelling the quote. This maps to US-QUOT-02 acceptance criteria and prevents managers from having to cancel-and-recreate quotes that need minor changes.

8. **`POST /orders/{id}/mark-partial` with per-line quantity.** Partial shipments update `quantity_shipped` on individual `order_lines` records. This enables accurate partial delivery tracking and the `partially_shipped` order status to reflect reality.

9. **`GET /api/v1/notifications/unread-count` as a lightweight endpoint.** The navigation badge only needs a count. Fetching the full notification list on every page load wastes bandwidth and database queries. This endpoint returns `{ "unread_count": 5 }` in one fast indexed query.

10. **Authorization matrix covers all 11 roles × 40 endpoint groups.** Every row shows ✅/❌/⚠️ (scoped)/🔴 (no internal fields). This makes the role expectations explicit for implementers and reviewers — no guessing.

11. **`IDEMPOTENCY_KEY_CONFLICT` as a distinct error code.** Reusing an idempotency key with a different request body is a caller programming error — different from `ALREADY_EXISTS` (which is a business conflict). Separate code makes debugging clear.

12. **CRM endpoints return 403 to customer roles at route layer.** No content negotiation, no field filtering — customer roles simply cannot reach CRM data. The 403 is returned by the `require_permission(Permission.CRM_READ)` dependency before any database query runs.

### Architecture Violations: None
### Security Regressions: None — all 🔴 fields consistently excluded from customer schemas
### Conflicts with DATABASE.md: None — all endpoints map to documented tables
### Conflicts with USER_STORIES.md: None — all 60 stories have at least one corresponding endpoint
### Code Generated: None

---

## 2026-07-28 — Database Schema v2.0

### Summary
Completely rewrote `docs/DATABASE.md` from the 1-page scaffold into a comprehensive 40-table production database schema reference. The schema covers all MVP modules plus V2 (AI, managed inventory, suppliers, ERP integration) and V3 preparation (pgvector RAG). No code or migrations generated — design document only. All tables are detailed enough to directly generate SQLAlchemy models and Alembic migrations.

### File Updated
- `docs/DATABASE.md` — v2.0, 20 sections, ~1,000 lines (supersedes scaffold)

### Documents Updated
- `docs/PROJECT_MEMORY.md` — Database schema milestone, key decisions table
- `docs/CHANGELOG_AI.md` — this entry

### Schema Coverage

**40 tables defined across 12 functional groups:**

| Group | Tables | Scope |
|---|---|---|
| Tenant & Identity | organizations, organization_sites, users, user_sessions | MVP |
| Product Catalogue | brands, product_categories, products, product_specs, product_documents, suppliers, supplier_products, price_lists, customer_prices | MVP core + V2 pricing |
| RFQ | rfqs, rfq_lines, rfq_documents | MVP |
| Quote | quotes, quote_lines, quote_documents | MVP |
| Order | orders, order_lines, order_events | MVP |
| Inventory | stock_locations, stock_items, stock_movements | V2 |
| Managed Inventory | managed_inventory_contracts, managed_inventory_lines, consumption_events, replenishment_orders | V2 |
| Compliance | compliance_documents, compliance_events, customer_assets | MVP + V2 |
| CRM | crm_activities | MVP |
| Notifications & Files | notifications, file_objects | MVP |
| AI & Knowledge | knowledge_documents, document_chunks, ai_interactions, ai_recommendations | V2 |
| Audit & Integration | audit_logs, integration_events | MVP + V2 |

### Key Design Decisions Made

1. **`file_objects` as a centralised file metadata table.** All document tables (`product_documents`, `rfq_documents`, `quote_documents`, `compliance_documents`, `knowledge_documents`) reference `file_objects` via FK instead of storing `file_key`, `file_name`, `mime_type`, `file_size_bytes` redundantly on each table. Single source of truth for storage metadata, checksum, and soft-delete.

2. **`brands` normalised.** The existing `products.brand VARCHAR(200)` in Milestone 1 ORM models is replaced by `products.brand_id → brands`. This enables brand-level filtering, brand display pages, and future brand agreements — without string duplication. Migration 0002 handles this transition.

3. **`product_specs` as key-value rows.** Structured technical specifications (IP class, size, temperature range) stored as indexed `(product_id, spec_name, spec_value)` rows instead of only in JSONB `attributes`. Enables faceted catalogue search by specification.

4. **`suppliers` + `supplier_products` + `price_lists` + `customer_prices` added.** The PRD requires IDS to pre-populate quotes from historical customer pricing. These tables support that workflow without exposing IDS's cost or supplier identity to customers. All classified as 🔴 INTERNAL ONLY.

5. **`document_chunks` with `organization_id` for RAG tenant isolation.** Vector similarity queries use `WHERE organization_id = :org_id OR organization_id IS NULL` (global IDS documents). The `organization_id` column is indexed separately from the vector index. This enforces tenant isolation at the data layer, not just the application layer.

6. **`vector(1536)` column with `ivfflat` index.** OpenAI `text-embedding-3-small` produces 1536-dimensional embeddings. The `ivfflat` index with `lists = 100` provides approximate nearest neighbour search. Migration 0010 adds `CREATE EXTENSION vector` and this index after embeddings are populated.

7. **`compliance_events` as a separate immutable log.** Compliance document lifecycle events (upload, download, alert sent, expired, renewed) are stored in their own append-only table, not just in `audit_logs`. This enables compliance-specific reporting (e.g. "how many expiry alerts were sent for org X?") without scanning the system-wide audit log.

8. **`customer_assets` table.** Enables compliance documents to be linked to physical equipment (lifting gear, pressure vessels, PPE sets). Supports future inspection scheduling and HSE asset registers. Addresses user story US-COMP-01 (Sana, HSE officer).

9. **`replenishment_orders` table links managed inventory to RFQ workflow.** When a threshold breach is detected, the system creates a `replenishment_orders` record pointing to a draft RFQ. Customer reviews and submits the draft — the system never auto-submits. Enforces human-in-the-loop at the data model level.

10. **`integration_events` with retry state.** Outbound events to ERP, WhatsApp, and carriers need retry logic. This table tracks attempt count, last attempted timestamp, next retry, and idempotency key — replacing an in-memory Celery-only approach that doesn't survive worker restart.

11. **Audit log has no FK constraints.** `audit_logs.actor_user_id` and `audit_logs.organization_id` have no foreign key constraints. This ensures audit records persist even if the referenced user or organization is deleted. Audit integrity is maintained; entity integrity is not needed.

12. **Migration sequence 0001–0010 pre-planned.** Future AI sessions can implement migrations in order without conflicts. Each migration is scoped to one feature area. Backward-compatibility constraint (nullable-first approach for column removals) is documented.

### Architecture Violations: None
### Security Regressions: None — 🔴 INTERNAL ONLY classifications maintained for all 8 protected field groups
### Conflicts with PRD: None
### Conflicts with User Stories: None
### Code Generated: None

---

## 2026-07-28 — Repository & Coding Standards v1.0

### Summary
Created `docs/REPO_STANDARDS.md` — the authoritative coding standards and repository structure reference for all future AI sessions and engineers. The document was written by inspecting the actual codebase (Milestone 1) and reconciling it with the architecture documents. No code generated.

### File Created
- `docs/REPO_STANDARDS.md` — 14 sections, ~600 lines

### Documents Updated
- `docs/PROJECT_MEMORY.md` — Standards milestone recorded, key rules table, updated next steps
- `docs/CHANGELOG_AI.md` — this entry

### REPO_STANDARDS.md Coverage

| Section | Content |
|---|---|
| §1 Monorepo Structure | Complete annotated directory tree — every path has a defined purpose. 80+ entries. Matches actual Milestone 1 codebase exactly. Future paths pre-defined (repositories, routers, feature modules, task files). |
| §2 Backend Folder Responsibilities | Per-layer rules: what belongs, what is forbidden, correct code patterns for service, router, and repository layers. |
| §3 Frontend Folder Responsibilities | Per-directory rules: `app/`, `components/ui/`, `components/shared/`, `features/`, `hooks/`, `lib/`, `types/`. |
| §4 Naming Conventions | Python vs TypeScript naming tables covering: files, classes, functions, constants, enums, test names. |
| §5 File Naming Conventions | Consistent file naming for backend (service, repo, router, schema, model, task, migration) and frontend (component, hook, endpoint, page, layout). |
| §6 Python Standards | Language version, import order, type annotation rules, docstring policy, error handling (domain exceptions only), async requirements, sensitive data rules. |
| §7 TypeScript Standards | tsconfig rules, component declaration style, props interfaces, Server vs Client component guidance, API call pattern, Zod schema pattern, state management rules with explicit prohibitions. |
| §8 API Standards | URL patterns, sub-resource status transitions (not PATCH), schema naming (PublicSchema/InternalSchema/CustomerSchema), error envelope, pagination format, idempotency. |
| §9 Database Standards | Schema conventions table, index naming, migration rules (7 rules), tenant isolation repository naming convention (`get_by_id_for_org` vs `get_by_id`). |
| §10 Testing Standards | Test organisation, test naming rules, 8 mandatory test categories (incl. tenant isolation + internal field exclusion), test markers, fixtures with factory_boy, coverage targets. |
| §11 Documentation Standards | When to update which doc, comment policy (why not what), SECURITY: and TODO: conventions, module docstring rules. |
| §12 Environment Variable Standards | Prefix conventions, feature flag naming, `.env.example` policy. |
| §13 Git Branch & Commit Conventions | Branch naming `{type}/{scope}-{desc}`, Conventional Commits format with real examples, branch protection rules. |
| §14 AI Session Protocol | Pre-coding checklist (5 steps), during-implementation prohibitions (12 rules), post-milestone update requirements, session completion report template, prohibited actions list (14 items). |

### Key Decisions Made

1. **AI Session Protocol is a first-class standard.** Section 14 defines exactly what an AI session must read before starting, what it must not do during implementation, and what it must update after completing work. This prevents context drift across sessions — the root cause of most AI-assisted project failures.

2. **Repository method naming encodes security intent.** `get_by_id_for_org()` (scoped) vs `get_by_id()` (unscoped) makes tenant isolation visible at the method name level. A service calling `get_by_id()` for a customer request is immediately recognisable as a potential bug.

3. **`src/types/api.d.ts` is declared auto-generated and never-manually-edited.** This prevents the most common source of type drift between backend and frontend — manually maintained TypeScript types that diverge from Pydantic schemas.

4. **Sub-resource status transition endpoints are a hard standard.** `POST /api/v1/quotes/{id}/accept` not `PATCH /api/v1/quotes/{id} { status: "accepted" }`. This makes permission checks, audit logging, and event dispatch unambiguous.

5. **Test categories are mandatory, not aspirational.** The 8 required test categories (especially tenant isolation and internal field exclusion) are specified as must-exist before a feature is merged — not nice-to-have coverage.

6. **The complete future directory structure is pre-defined.** Rather than inventing paths ad hoc, all future service files, repository files, router files, feature directories, and task files are named in §1. Future AI sessions cannot place files in wrong locations.

### Architecture Violations: None
### Security Regressions: None
### Code Generated: None

---

## 2026-07-28 — Architecture v2.0 + ADR Suite

### Summary
Rewrote `docs/ARCHITECTURE.md` from the initial scaffold into a complete 16-section technical architecture document. Created 6 Architecture Decision Records. No code generated. All decisions aligned with PRD v1.0, User Stories v1.0, and the Master Context Prompt. Existing Milestone 1 code was inspected to ensure architecture describes the actual codebase.

### Files Created
- `docs/ARCHITECTURE.md` — v2.0, 16 sections, ~700 lines (supersedes v1.0 scaffold)
- `docs/ADR/ADR-001-monorepo.md`
- `docs/ADR/ADR-002-fastapi-nextjs-stack.md`
- `docs/ADR/ADR-003-modular-monolith.md`
- `docs/ADR/ADR-004-postgresql-primary-database.md`
- `docs/ADR/ADR-005-rest-api.md`
- `docs/ADR/ADR-006-ai-human-in-the-loop.md`

### Documents Updated
- `docs/PROJECT_MEMORY.md` — Architecture milestone, key decisions table
- `docs/CHANGELOG_AI.md` — this entry

### Architecture Document Coverage

| Section | Content |
|---|---|
| 1. Overview | System classification, guiding principles, high-level ASCII diagram |
| 2. Context Diagram | External actors, system boundary, trust boundaries, integration landscape |
| 3. Containers | 8 runtime containers, port map, Celery queue architecture (4 queues, 3 worker groups) |
| 4. Backend Layers | Clean Architecture map, dependency rule with violations listed, module-to-service mapping, request lifecycle, API conventions |
| 5. Frontend | Directory structure, portal routing, auth guard pattern, state management rules, dual-portal strategy |
| 6. Data | Schema conventions, tenant isolation pattern, ER overview, sensitive field registry, migration strategy |
| 7. Integrations | Email adapter pattern, object storage adapter, future ERP/Odoo, WhatsApp (V2/V3), carrier APIs (V3) |
| 8. AI | AI service abstraction, RAG pipeline, AI interaction audit log, tenant isolation in embeddings |
| 9. Background Jobs | Celery config, task catalogue (12 tasks), Celery Beat schedule, failure handling |
| 10. File Storage | Upload flow, download flow (presigned URL), key conventions, file validation |
| 11. Security | Full auth flow, CSRF, RBAC chain, rate limits, audit trail schema, secrets management |
| 12. Observability | Structured log format, health endpoints, Sentry, request tracing, business metrics |
| 13. Deployment | Environment strategy, MVP single-server vs V2 Swarm/K8s, CI/CD pipeline, DB migration procedure, Nginx config |
| 14. Scaling | MVP baseline targets, 3-stage scaling playbook, statelessness guarantees |
| 15. Key Decisions | Cross-reference to ADRs + internal decisions |
| 16. Risks | 12 risks with severity, probability, and mitigation |

### ADR Decisions Made

**ADR-001 Monorepo:** Accepted. Atomic commits across API+frontend, OpenAPI client generation, single CI pipeline, shared docker-compose. Rejected separate repos due to version matrix cost and team size.

**ADR-002 FastAPI + Next.js:** Accepted. FastAPI beats DRF (async, OpenAPI-native, Clean Architecture fit). Next.js App Router beats SPA (server-side auth guard, automatic code splitting). Rejected Django, GraphQL, gRPC, Vue.

**ADR-003 Modular Monolith:** Accepted. Microservices would consume 40–60% of MVP engineering on infrastructure not product. At 500 concurrent users the monolith has no bottleneck. Bounded module directories + Clean Architecture boundaries enable future service extraction along module lines if needed.

**ADR-004 PostgreSQL:** Accepted. JSONB, pgvector (V2), pg_trgm, ACID transactions, Alembic compatibility, asyncpg. Rejected MySQL (no pgvector, weaker JSONB), MongoDB (no ACID for financial records), distributed SQL (cost/complexity not justified at MVP scale).

**ADR-005 REST API:** Accepted. REST over GraphQL — simpler security model (no field-level query permissions), OpenAPI auto-generation, HTTP caching, no field-leak risk from cost columns. Status transitions via sub-resource endpoints (`POST /quotes/{id}/accept`) not PATCH — explicit permissions and audit.

**ADR-006 AI Human-in-the-Loop:** Accepted as permanent product value. AI drafts enter at `draft` status and must pass through the same approval workflow as manual quotes. No AI feature auto-submits RFQs or finalises quotes. Tenant isolation enforced at vector retrieval layer. Internal cost data stripped before any customer-facing AI prompt. Graceful degradation to non-AI workflow when AI service is unavailable.

### Architecture Violations: None
### Conflicts with PRD: None
### Conflicts with User Stories: None
### Code Generated: None

---

## 2026-07-28 — User Stories v1.0: Personas, Stories & Acceptance Criteria

### Summary
Created `docs/USER_STORIES.md` from scratch — 60 complete user stories across 12 modules, with 8 full persona profiles and testable acceptance criteria for every story. No code generated. All decisions aligned with PRD v1.0 and the Master Context Prompt.

### File Created
- `docs/USER_STORIES.md` — 8 personas, 60 stories, 12 modules, priority-labelled

### Documents Updated
- `docs/PROJECT_MEMORY.md` — User Stories milestone recorded, key decisions table added
- `docs/CHANGELOG_AI.md` — this entry

### Story Coverage

| Module | Stories | MVP |
|---|---|---|
| Authentication & Account Access | 7 | 6 |
| Customer Account & Site Management | 4 | 4 |
| Product Catalogue | 5 | 4 |
| RFQ Submission | 7 | 7 |
| Quote Review & Acceptance | 7 | 6 |
| Order Tracking | 4 | 4 |
| Product Documents & Certificates | 3 | 3 |
| Compliance Tracking | 6 | 5 |
| Managed Inventory | 3 | 0 (V2/Future) |
| Internal CRM | 4 | 3 |
| Admin Dashboards | 5 | 4 |
| AI-Assisted Workflows | 5 | 0 (V2) |
| **TOTAL** | **60** | **40** |

### Persona Additions vs. PRD

The PRD defined 5 personas. This document expands to 8 to give every major user group a named voice:

| Persona | Role | Added |
|---|---|---|
| Karim — Procurement Manager | `CUSTOMER_BUYER` / `CUSTOMER_ADMIN` | PRD |
| Riadh — Maintenance Engineer | `CUSTOMER_MAINTENANCE` | PRD |
| Sana — HSE Officer | `CUSTOMER_HSE` | PRD |
| Mehdi — Factory General Manager | `CUSTOMER_APPROVER` | New (maps "General Manager" to correct role) |
| Mohamed — IDS Sales Rep | `IDS_SALES` | PRD |
| Yasmine — IDS Technical Engineer | `IDS_ENGINEER` | New (catalogue, docs, compliance) |
| Amine — IDS Warehouse Operator | `IDS_WAREHOUSE` | New (order status, logistics) |
| Leila — IDS Operations Manager | `IDS_MANAGER` / `IDS_ADMIN` | PRD |

### Key Decisions Made

1. **Internal notes AC explicitly tests API layer**: US-RFQ-06 states internal notes are "tested at the API level" — this carries the security requirement from the PRD into a concrete, verifiable acceptance criterion that an implementation team can write a test for.

2. **RFQ cancellation rules differ by status**: US-RFQ-04 correctly models that customers can cancel `draft` or `submitted` RFQs but NOT `in_review` ones — because IDS is already working on it. This is a business rule not stated explicitly in the PRD but required for correct workflow.

3. **Customer APPROVER role correctly mapped**: The PRD persona "Factory General Manager" was mapped to `CUSTOMER_APPROVER` role — the platform role that has `quote:accept` permission. GMs don't submit RFQs; they approve commercial commitments. US-QUOT-04 and US-QUOT-05 are written from Mehdi's perspective.

4. **AI stories all include graceful degradation ACs**: Every AI story includes an acceptance criterion for what happens when the AI service is unavailable — matching the architecture's "AI is an enhancement, not a dependency" principle.

5. **Managed inventory human-in-the-loop enforced at story level**: US-INV-02 explicitly states "System never auto-submits an RFQ without customer action" as an AC — this embeds the PRD's AI/automation principle into a concrete requirement.

6. **Quote expiry is a System actor story**: US-QUOT-06 is deliberately written with "System" as the actor and a background job as the mechanism — this prevents future confusion about whether expiry is a user action or automated, and drives the Celery job requirement.

7. **Cost/margin exclusion tested per-story**: US-QUOT-03 (send quote), US-ORD-01 (view order), and US-AI-02 (AI draft quote) each contain explicit ACs stating internal cost/margin fields are never shown to customers — tripling the enforcement signal.

### Architecture Violations: None
### Security Regressions: None
### Conflicts with Master Context: None
### Conflicts with PRD v1.0: None
### Code Generated: None

---

## 2026-07-28 — PRD v1.0: Product Requirements Document

### Summary
Created the complete Product Requirements Document (`docs/PRD.md`) for IDS SupplyOS from scratch. No code generated. All decisions aligned with the Master Context Prompt and Milestone 1 architectural choices.

### File Created
- `docs/PRD.md` — 15 sections, ~750 lines, production-grade PRD

### Documents Updated
- `docs/PROJECT_MEMORY.md` — PRD milestone recorded, key product decisions documented
- `docs/CHANGELOG_AI.md` — this entry

### PRD Structure
1. Product Overview — platform purpose, B2B-not-e-commerce positioning, problem-solution mapping
2. Business Context — IDS's market, why digital procurement matters in Tunisia, strategic rationale
3. Target Users — all 13 defined roles across IDS internal and customer groups
4. User Personas — 5 detailed personas (Karim/buyer, Sana/HSE, Mohamed/sales, Riadh/maintenance, Leila/manager)
5. Business Goals — 10 measurable goals with platform mechanisms
6. MVP Scope — 11 modules with full functional descriptions and lifecycle rules
7. Out of Scope for MVP — 20 explicitly excluded features with justifications and target phases
8. Functional Requirements — 70+ specific requirements across all MVP modules (AUTH, ORG, CAT, RFQ, QUOT, ORD, CRM, COMP, NOTIF, DASH)
9. Non-Functional Requirements — performance, scalability, reliability, usability, maintainability
10. Data Requirements — entity ownership, sensitive field catalogue, retention policies, portability
11. AI Requirements — human-in-the-loop principles, 6 V2 AI features, RAG knowledge base constraints
12. Compliance & Security — auth, RBAC, data protection, audit, Tunisian regulatory context
13. Success Metrics — adoption, quote turnaround, commercial performance, compliance, operational efficiency
14. Risks & Assumptions — 8 risks with mitigations, 8 assumptions with consequences
15. Release Phases — 4 phases: Foundation (done), MVP Core (M2–M4), Launch (M5), V2 AI (M6–M8), V3 Scale

### Key Product Decisions Made

1. **Public e-commerce is explicitly NOT the MVP**: IDS's commercial model is quote-based, relationship-driven, and compliance-sensitive. A public checkout flow misrepresents the business and delivers no differentiation. Documented with explicit rationale to prevent scope creep.

2. **Compliance module is MVP, not V2**: Compliance document management is the highest-value retention mechanism and future subscription revenue driver. HSE officers have an acute unmet need. Treating it as V2 would delay IDS's primary differentiation.

3. **AI is human-in-the-loop at all commercial and safety decision points**: Six specific AI features defined for V2, each with explicit human review requirements. No AI feature can finalize a quote, approve terms, or make a safety decision autonomously. Cross-tenant data isolation enforced in AI context.

4. **Managed inventory is V2**: Requires operational data (inventory counts), contractual framework (consignment or consignment-like), and customer trust that can only be established after MVP adoption.

5. **4-phase release plan**: Foundation (complete) → MVP Core (8–10 weeks, RFQ/Quote/Order + Compliance + CRM) → Internal Launch (3–4 weeks, email/dashboards/first customers) → V2 AI (12–16 weeks).

6. **Success metrics are quantitative and operational**: Quote turnaround time (48h → 24h → 8h), quote conversion rate (target 45%), repeat order rate (target 60%), compliance subscriptions (10 in 12 months), portal adoption (80% of active customers in 6 months). Not vanity metrics.

7. **All roles from Master Context are represented in functional requirements**: Every permission boundary (cost data, internal notes, approval gates, tenant isolation) is expressed as a specific functional requirement with Must Have priority.

### Architecture Violations: None
### Security Regressions: None
### Conflicts with Master Context: None
### Code Generated: None

---

## 2026-07-28 — Milestone 1: Foundation

### Summary
Complete project initialization from empty repository. Established the full monorepo architecture, database schema, auth system, RBAC, and frontend foundation.

### Files Created (77 files)

**Infrastructure**
- `docker-compose.yml` — full dev stack (postgres, redis, minio, mailhog, api, worker, web, nginx)
- `.env.example` — all environment variables documented
- `infra/docker/postgres/init.sql`
- `infra/nginx/nginx.dev.conf`

**Backend Core**
- `apps/api/pyproject.toml` — Python 3.12, FastAPI, SQLAlchemy 2.0, full dep tree
- `apps/api/app/core/config.py` — Pydantic Settings v2 with production validation
- `apps/api/app/core/logging.py` — structlog with sensitive field redaction
- `apps/api/app/core/errors.py` — typed domain exceptions + FastAPI handlers
- `apps/api/app/core/security.py` — bcrypt, JWT, CSRF, cookies
- `apps/api/app/core/permissions.py` — RBAC: 13 roles, 35 permissions, full mapping
- `apps/api/app/core/pagination.py` — generic Page[T], PaginationParams
- `apps/api/app/core/dependencies.py` — FastAPI deps: auth, CSRF, permissions

**Backend Domain**
- 7 enum files covering all business lifecycles with transition rules

**Backend Infrastructure (Database)**
- 11 ORM model files (organizations, users, audit, products, rfq, quotes, orders, compliance, crm, notifications)
- 3 repository files (base, user, audit)
- Alembic env.py + full initial migration (0001)

**Backend Application**
- `auth_service.py` — complete auth workflow (login, refresh, logout, register)

**Backend Interfaces**
- Auth router (login, refresh, logout, /me, register)
- Health router (/health, /ready)
- Auth schemas

**Backend Entry Point**
- `app/main.py` — FastAPI app with middleware stack

**Tests (Unit)**
- RFQ/Quote/Order lifecycle transitions (17 tests)
- RBAC permissions (20 tests, including cost data protection)
- Security utilities — passwords, JWT, CSRF (12 tests)

**Frontend**
- Next.js 14 + TypeScript + Tailwind configuration
- IDS design system tokens (brand blue, industrial orange, status colors)
- Global CSS with utility classes
- axios API client with CSRF + request ID + 401 refresh
- Auth context, TanStack Query integration
- Root providers, layout

**Documentation**
- README, .env.example, ARCHITECTURE, DATABASE, SECURITY, API, UI_UX, DEPLOYMENT, PROJECT_MEMORY, CHANGELOG_AI

### Key Decisions Made

1. **Customer cost data protection**: Dual defense — separate DB columns (`cost_price`, `gross_margin`, `unit_cost`, `line_margin`) + separate permission (`quote:read:internal`). Customer roles never granted this permission. Tested explicitly.

2. **Quote approval gate**: Quotes cannot bypass `pending_internal_approval → approved → sent` lifecycle. This is encoded in the state machine and tested. AI cannot finalize quotes.

3. **Refresh token hashing**: SHA-256 hash stored in DB. Token comparison uses constant-time `compare_digest`. Rotation on every refresh. Server-side revocation.

4. **Tenant scoping via JWT claim**: `organization_id` embedded in access token, never trusted from request body for scoping purposes.

5. **Structlog sensitive field redaction**: `_drop_sensitive_fields` processor removes password, token, cost, margin, supplier_price from all log output before emission.

### Tests Status
- **Unit tests**: 49 tests defined — expected to pass without external dependencies
- **Integration tests**: Not yet written — require running PostgreSQL
- **E2E tests**: Deferred to future milestone

### Architecture Violations: None
### Security Regressions: None
### Breaking Changes: N/A (initial version)
