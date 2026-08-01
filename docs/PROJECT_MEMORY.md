# IDS SupplyOS — Project Memory

> Living document. Updated after every meaningful milestone.
> Last updated: 2026-08-01

---

## Current Milestone

**Milestone 23 — IDS Internal Admin Dashboard — complete**

Status: ✅ COMPLETE

Previous milestones:
- **Milestone 22 — Managed Inventory Frontend** ✅ COMPLETE — 2026-08-01
- **Milestone 21 — Compliance & Document Frontend** ✅ COMPLETE — 2026-07-29
- **Milestone 20 — Quote & Order Frontend** ✅ COMPLETE — 2026-07-31

---

## Milestone 23 — IDS Internal Admin Dashboard Key Decisions

| Decision | Rationale |
|---|---|
| Server-side SQL aggregations in `/dashboard/internal` | Never fetch unbounded lists client-side; all counts are `func.count()` SQL queries |
| `DASHBOARD_INTERNAL` permission for revenue fields | `accepted_quote_value` and `quote_conversion_rate` only for IDS_ADMIN + IDS_MANAGER |
| `PermissionGate(dashboard:internal)` in KPI cards | Revenue cards show "—" fallback to IDS_SALES who lack this permission |
| CSS bar charts (no third-party library) | No bundle weight; accessible with ARIA progressbar role |
| `IDSDashboard` replaces placeholder in `/dashboard` | `DashboardPageClient` now uses real IDSDashboard via IDSGate |
| `/admin/dashboard` as dedicated admin route | IDS staff can bookmark it directly; also accessible from `/dashboard` |
| Date range presets (7d / 30d / 90d / YTD) | Most common operational windows; window filter sent to backend |
| `Organization` model import from `organization.py` (not `organizations.py`) | Matches actual file structure |

---

## Milestone 22 — Managed Inventory Frontend Key Decisions

| Decision | Rationale |
|---|---|
| `getStockUrgency()` as pure function in `types/inventory.ts` | Reused across `StockLevelBar`, `StockStatusBadge`, `InventoryItemCard`, tests — single urgency source |
| `getStockFillPercent()` pure helper | Visual progress bar percentage, capped at 100 |
| `StockLevelBar` with ARIA `progressbar` role | Accessible stock level visualization for min/current/max |
| Mobile-friendly `StockCountDialog` with large numeric input | Field technicians use tablets for physical counting |
| `ReplenishmentPanel` — DRAFT only, no auto-submit | Human-in-the-loop: IDS sales rep reviews and converts manually (AI/IoT constraint) |
| Admin `/admin/inventory` requires org UUID input | IDS staff browse any org — backend RBAC enforces; frontend requires explicit selection |
| `organization_id` from JWT, never URL on customer pages | Tenant isolation — customers cannot manipulate org_id |
| `DialogRoot` for composed dialogs (RecordConsumption, StockCount) | `Dialog` wrapper requires `title` prop; `DialogRoot` is for manual composition |
| `InventoryItem` type in `src/types/inventory.ts` | Clean separation from API endpoint file; `LowStockAlerts.tsx` updated to import from types |

### ✅ Milestone 22 — Files Added

**Types:**
- [x] `src/types/inventory.ts` — Full inventory type system + `getStockUrgency()` + `getStockFillPercent()` + all labels

**API:**
- [x] `src/lib/api/endpoints/inventory.ts` — Full CRUD: locations, items, events, low-stock, replenishment

**Constants:**
- [x] `src/lib/constants.ts` — Added `inventoryLocations`, `inventoryLocation`, `inventoryItems`, `inventoryItem`, `inventoryEvents`, `replenishmentOrders`, `replenishmentOrder` query keys

**Hooks:**
- [x] `src/features/inventory/hooks/useInventoryData.ts` — 12 query hooks + 8 mutation hooks

**Components:**
- [x] `src/features/inventory/components/StockLevelBar.tsx` — Accessible min/current/max progress bar
- [x] `src/features/inventory/components/StockStatusBadge.tsx` — Urgency badge (En stock / Stock faible / Épuisé)
- [x] `src/features/inventory/components/InventoryItemCard.tsx` — Compact item card with stock bar
- [x] `src/features/inventory/components/RecordConsumptionDialog.tsx` — Consumption/return/adjustment dialog
- [x] `src/features/inventory/components/StockCountDialog.tsx` — Physical count dialog (mobile-friendly)
- [x] `src/features/inventory/components/ReplenishmentPanel.tsx` — Low-stock list + generate draft replenishment
- [x] `src/features/inventory/components/LocationForm.tsx` — Create/edit location form
- [x] `src/features/inventory/components/AddItemForm.tsx` — Add product to location form
- [x] `src/features/inventory/index.ts` — Barrel exports

**Pages:**
- [x] `src/app/(portal)/managed-inventory/page.tsx` — Customer inventory list (SSR wrapper)
- [x] `src/app/(portal)/managed-inventory/ManagedInventoryClient.tsx` — Tabs: Locations | Stock faible | Réapprovisionnement
- [x] `src/app/(portal)/managed-inventory/[id]/page.tsx` — Location detail (SSR wrapper)
- [x] `src/app/(portal)/managed-inventory/[id]/LocationDetailClient.tsx` — Items + History + Replenishment tabs
- [x] `src/app/(portal)/admin/inventory/page.tsx` — Admin inventory view (SSR wrapper)
- [x] `src/app/(portal)/admin/inventory/AdminInventoryClient.tsx` — IDS cross-org inventory admin

**Tests:**
- [x] `src/features/inventory/__tests__/inventory.test.tsx` — 50 tests (pure functions, components, forms, dialogs)

**Modified:**
- [x] `src/components/layout/Sidebar.tsx` — Added `/admin/inventory` to ADMIN_NAV
- [x] `src/features/dashboard/components/LowStockAlerts.tsx` — Updated import to `@/types/inventory`

### Frontend Test Counts

| Milestone | Tests |
|---|---|
| M21 Compliance | 261 |
| **M22 Inventory** | **311** |

---

## Milestone 21 — Compliance Frontend Key Decisions

| Decision | Rationale |
|---|---|
| `getExpiryUrgency()` as pure function in `types/compliance.ts` | Reused in `ExpiryBadge`, `ComplianceItemCard`, `ExpiryDashboard` — single source of truth for urgency buckets |
| `ExpiryBadge` returns `null` for `no-expiry` | Keeps undefined expiry items clean in lists — no confusing "—" badge |
| `ComplianceStatusBadge` + icon per status | WCAG: colour + icon + text, never colour alone |
| Tabs: Dashboard (HSE default) | `defaultValue="dashboard"` for HSE, `"items"` for others — context-aware |
| Audit pack as separate tab (not page) | Avoids navigation friction for HSE users who need quick compliance overview |
| `organization_id` from JWT, not URL | Tenant isolation — customers cannot manipulate org_id query param |
| Admin compliance: org filter via URL | IDS users can browse any org by adding `?org=` — backend enforces auth |
| `document_file_key` not in types | Backend schema correctly omits it; `has_document + document_file_name` is the safe interface |

### ✅ Milestone 21 — Files Added

**Types:**
- [x] `src/types/compliance.ts` — Full compliance type system + `getExpiryUrgency()` + labels

**API:**
- [x] `src/lib/api/endpoints/compliance.ts` — Extended: full CRUD (assets, items, events, link-doc, audit-pack)

**Hooks:**
- [x] `src/features/compliance/hooks/useComplianceData.ts` — Complete TanStack Query hooks

**Components:**
- [x] `src/features/compliance/components/ComplianceStatusBadge.tsx` — `ComplianceStatusBadge` + `ExpiryBadge`
- [x] `src/features/compliance/components/ComplianceItemCard.tsx` — Urgency card with left-border encoding
- [x] `src/features/compliance/components/ExpiryDashboard.tsx` — KPI cards + urgency buckets
- [x] `src/features/compliance/components/ComplianceItemForm.tsx` — Zod-validated create/edit form
- [x] `src/features/compliance/index.ts` — Barrel export

**Pages:**
- [x] `/compliance` — Tabs: Dashboard | Tous les éléments | Pack d'audit
- [x] `/compliance/new` — Create compliance item
- [x] `/compliance/[id]` — Detail + edit + events + document
- [x] `/admin/compliance` — IDS admin list with org filter

**Tests:**
- [x] `src/features/compliance/__tests__/compliance.test.tsx` — 38 tests

### Build: ✅ Clean | Tests: **261 / 261 passing** (+38 compliance tests)

---

## Milestone 20 — Quote & Order Frontend — complete

Status: ✅ COMPLETE

Previous milestones:
- **Milestone 19 — RFQ Frontend Workflow** ✅ COMPLETE — 2026-07-31
- **Milestone 18 — Product Catalogue Frontend** ✅ COMPLETE — 2026-07-31

---

## Milestone 20 — Quote & Order Frontend Key Decisions

| Decision | Rationale |
|---|---|
| `QuotePublic` vs `QuoteInternal` TypeScript types in `src/types/quote.ts` | Parallel to backend schema split; compiler enforces no cost/margin leakage |
| `QuoteItemsTable` with `showInternal` prop | Single table component, flag controls 🔴 cost column; admin passes `true`, customer never does |
| `OrderStatusTimeline` with `customerOnly` prop | Single timeline component; `false` shows IDS internal events with "Interne IDS" badge |
| `QuoteTotalsCard` never renders `gross_margin` | No prop for it — field simply doesn't exist in `QuotePublic` at TypeScript level |
| Accept flow: `router.push('/orders/{id}')` on success | User is taken to the new order immediately after accepting |
| Reject dialog with reason textarea | Reason is optional (backend accepts `null`); dialog avoids accidental rejection |
| Admin `QuoteLineEditor` with `unit_cost` field | IDS internal visible — margin computed from `(price - cost) / price` in `computeMargin()` |
| Dashboard `RecentQuotes.tsx` updated to `QuotePublic` | `quotesApi.list()` now returns `QuotePublic[]` not old `Quote[]` |

### ✅ Milestone 20 — Files Added

**Types:**
- [x] `src/types/quote.ts` — `QuotePublic`, `QuoteInternal`, `QuoteItemPublic`, `QuoteItemInternal`, `QuoteDocument`, create/update payloads

**API:**
- [x] `src/lib/api/endpoints/quotes.ts` — Extended: `create()`, `update()`, `setLines()`, `submitApproval()`, `approve()`, `send()`, `expire()`, `cancel()`
- [x] `src/lib/api/endpoints/orders.ts` — Extended: `createFromQuote()`, `updateStatus()`, `OrderDetail`

**Hooks:**
- [x] `src/features/quotes/hooks/useQuoteData.ts` — Full TanStack Query hooks for quotes + orders

**Components:**
- [x] `src/features/quotes/components/QuoteTotalsCard.tsx` — Customer-safe totals (no internal fields)
- [x] `src/features/quotes/components/QuoteItemsTable.tsx` — Customer/IDS table with `showInternal` flag
- [x] `src/features/quotes/components/QuoteLineEditor.tsx` — IDS line editor with 🔴 cost fields
- [x] `src/features/quotes/components/OrderStatusTimeline.tsx` — Timeline with `customerOnly` filter

**Pages:**
- [x] `/quotes` + `QuoteListClient.tsx` — Customer list with status filter
- [x] `/quotes/[id]` + `QuoteDetailClient.tsx` — Accept/reject, PDF download, expiry warning
- [x] `/orders` + `OrderListClient.tsx` — Customer order list
- [x] `/orders/[id]` + `OrderDetailClient.tsx` — Items, timeline, documents
- [x] `/admin/quotes` + `AdminQuotesClient.tsx` — IDS list with all statuses
- [x] `/admin/quotes/[id]` + `AdminQuoteDetailClient.tsx` — Quote builder + approval workflow
- [x] `/admin/orders` + `AdminOrdersClient.tsx` — IDS order management list
- [x] `src/features/dashboard/components/RecentQuotes.tsx` — Updated to `QuotePublic`

**Tests:**
- [x] `src/features/quotes/__tests__/quotes.test.tsx` — 25 tests (totals, items table, line editor, timeline, security)

### Build: ✅ Clean | Tests: **223 / 223 passing** (+25 quote/order tests)

---

## Milestone 19 — RFQ Frontend Workflow — complete

Status: ✅ COMPLETE

Previous milestones:
- **Milestone 18 — Product Catalogue Frontend** ✅ COMPLETE — 2026-07-31
- **Milestone 17 — Customer Dashboard** ✅ COMPLETE — 2026-07-31

---

## Milestone 19 — RFQ Frontend Key Decisions

| Decision | Rationale |
|---|---|
| Single-page RFQ form (not wizard) | Per docs/UI_UX.md §10.3 — users need to review all items together before submitting |
| `RFQLineEditor` as separate reusable component | Will be reused in RFQ edit page; product search is encapsulated |
| Create DRAFT → upload files → submit in sequence | Backend requires RFQ id before attaching documents |
| File uploads are best-effort (non-fatal) | RFQ still submits even if attachment upload fails |
| Product search in `ProductSearch` popover | Isolated query for catalogue search with free-text fallback |
| `makeEmptyLine()` generates unique `_key` | React key stability without IDs (client-side only) |
| `RFQDocument` added to `types/index.ts` | Backend always returns `documents: []` on RFQ detail |
| `beforeAll(async () => import(...))` for test imports | Next.js parenthetical route paths `(portal)` confuse Jest static imports |

### ✅ Milestone 19 — Files Added

**API:**
- [x] `src/lib/api/endpoints/rfq.ts` — Extended: `update()`, `setItems()`, `assign()`, `updateStatus()`, `attachDocument()`
- [x] `src/lib/api/endpoints/sites.ts` — `sitesApi.list()` for org sites

**Hooks:**
- [x] `src/features/rfq/hooks/useRFQData.ts` — Full TanStack Query hooks for all RFQ operations

**Components:**
- [x] `src/features/rfq/components/RFQLineEditor.tsx` — Line item editor with product search, free-text, qty, unit, MPN, notes

**Pages:**
- [x] `src/app/(portal)/rfqs/page.tsx` — Customer RFQ list with status filter + pagination
- [x] `src/app/(portal)/rfqs/RFQListClient.tsx`
- [x] `src/app/(portal)/rfqs/new/page.tsx` — New RFQ single-page form
- [x] `src/app/(portal)/rfqs/new/NewRFQClient.tsx`
- [x] `src/app/(portal)/rfqs/[id]/page.tsx` — RFQ detail + submit/cancel/IDS controls
- [x] `src/app/(portal)/rfqs/[id]/RFQDetailClient.tsx`

**Types:**
- [x] `src/types/index.ts` — Added `RFQDocument`, updated `RFQ.documents`
- [x] `src/features/rfq/index.ts` — Barrel export

**Tests:**
- [x] `src/features/rfq/__tests__/rfq.test.tsx` — 25 tests (RFQLineEditor, makeEmptyLine, RFQListClient)

### Build: ✅ Clean | Tests: **198 / 198 passing** (+25 RFQ tests)

---

## Milestone 18 — Product Catalogue Frontend — complete

Status: ✅ COMPLETE

Previous milestones:
- **Milestone 17 — Customer Dashboard** ✅ COMPLETE — 2026-07-31
- **Milestone 16 — Frontend Authentication** ✅ COMPLETE — 2026-07-31

---

## Milestone 18 — Product Catalogue Frontend Key Decisions

| Decision | Rationale |
|---|---|
| `ProductPublic` vs `ProductInternal` TypeScript interfaces | Mirrors backend schema split; compiler enforces no leakage of cost/supplier fields |
| `showStatus` prop on `ProductCard` | IDS internal sees status badge; customers don't — single component, role-aware |
| `ResizeObserver` polyfill in individual test file | `next/jest` doesn't run `jest.setup.ts` via `setupFilesAfterFramework`; inline polyfill is reliable |
| `getByPlaceholderText` for FormField inputs | `FormField` uses `useId()` so `htmlFor` doesn't match hardcoded ids in tests |
| Catalogue filters sync to URL (bookmarkable) | Back button returns to correct filter state; shareable search URLs |
| `ProductGrid` with `href` prop | Admin and customer use same grid, different href patterns |
| `prefer-const` for test mock variables | ESLint enforces const for never-reassigned variables |
| Admin archive via `ConfirmDialog` inline in table | Consistent with `ConfirmDialog` pattern from shared components |

### ✅ Milestone 18 — Files Added

**Types:**
- [x] `src/types/catalogue.ts` — `ProductPublic`, `ProductInternal`, `Category`, `Brand`, `ProductSpec`, enums + labels

**API:**
- [x] `src/lib/api/endpoints/catalogue.ts` — `catalogueApi` (products, specs, categories, brands)

**Hooks:**
- [x] `src/features/catalogue/hooks/useCatalogueData.ts` — `useProducts`, `useProduct`, `useProductSpecs`, `useCategories`, `useBrands`, mutations

**Components:**
- [x] `src/features/catalogue/components/ProductCard.tsx` — `ProductCard`, `ProductGrid`, `ProductCardSkeleton`
- [x] `src/features/catalogue/components/ProductSpecsTable.tsx` — sorted specs table, accessible
- [x] `src/features/catalogue/components/CatalogueFilters.tsx` — URL-synced search/category/brand filters
- [x] `src/features/catalogue/components/ProductForm.tsx` — create/edit form (Zod validation), IDS internal section

**Pages:**
- [x] `src/app/(portal)/catalogue/page.tsx` — Customer catalogue with search/filter/pagination
- [x] `src/app/(portal)/catalogue/CataloguePageClient.tsx`
- [x] `src/app/(portal)/catalogue/[productId]/page.tsx` — Product detail
- [x] `src/app/(portal)/catalogue/[productId]/ProductDetailClient.tsx`
- [x] `src/app/(portal)/admin/products/page.tsx` — Admin product table
- [x] `src/app/(portal)/admin/products/AdminProductsClient.tsx`
- [x] `src/app/(portal)/admin/products/new/page.tsx` — Create product
- [x] `src/app/(portal)/admin/products/new/AdminProductNewClient.tsx`
- [x] `src/app/(portal)/admin/products/[id]/page.tsx` — Edit product
- [x] `src/app/(portal)/admin/products/[id]/AdminProductDetailClient.tsx`
- [x] `src/features/catalogue/index.ts` — Updated barrel

**Tests:**
- [x] `src/features/catalogue/__tests__/catalogue.test.tsx` — 28 tests (ProductCard, ProductGrid, ProductSpecsTable, ProductForm, security)

### Build: ✅ Clean | Tests: **173 / 173 passing** (+28 catalogue tests)

---

## Milestone 17 — Customer Dashboard — complete

Status: ✅ COMPLETE

Previous milestones:
- **Milestone 16 — Frontend Authentication** ✅ COMPLETE — 2026-07-31
- **Milestone 15 — Shared UI Component Library** ✅ COMPLETE — 2026-07-31

---

## Milestone 17 — Customer Dashboard Key Decisions

| Decision | Rationale |
|---|---|
| No dedicated `/dashboard/summary` backend endpoint | Data assembled client-side from 5 separate paginated list queries — more maintainable, each section fails independently |
| `useDashboardData()` single hook for all 5 queries | Centralises cache keys; avoids duplicate fetches if two components use same data |
| `useQuery` per section (not `useQueries`) | Each section handles its own loading/error independently — one failure doesn't block others |
| Role-based layout switching in `CustomerDashboard` | HSE → compliance first; Approver → quotes first; Maintenance → inventory first — matches mental model |
| `setupQueryMocks` in tests by call order | useQuery is called 5 times in order (rfqs, quotes, orders, compliance, inventory) — mock by index |
| `getAllByText(/nouvelle demande/i)` instead of `getByText` | Text appears in both QuickActions CTA and empty-state button |
| `IDSDashboardPlaceholder` not `null` | IDS users see a useful placeholder with navigation, not a blank page |
| Compliance alerts use `border-l-4` visual encoding | Color alone insufficient (WCAG) — left border + icon + text badge per role |

### ✅ Milestone 17 — Files Added

**API endpoints:**
- [x] `src/lib/api/endpoints/rfq.ts` — `rfqApi.list()`, `create()`, `submit()`, `cancel()`
- [x] `src/lib/api/endpoints/quotes.ts` — `quotesApi.list()`, `get()`, `accept()`, `reject()`
- [x] `src/lib/api/endpoints/orders.ts` — `ordersApi.list()`, `get()`
- [x] `src/lib/api/endpoints/compliance.ts` — `complianceApi.listItems()`, `expirySummary()`, `expiring()`
- [x] `src/lib/api/endpoints/inventory.ts` — `inventoryApi.lowStock()`, `listItems()`, `consume()`

**Dashboard feature:**
- [x] `src/features/dashboard/hooks/useDashboardData.ts` — TanStack Query hooks + KPI derivation
- [x] `src/features/dashboard/components/WelcomeBanner.tsx` — Role-aware greeting
- [x] `src/features/dashboard/components/DashboardKPIs.tsx` — 5 KPI cards (permission-gated)
- [x] `src/features/dashboard/components/QuickActions.tsx` — New RFQ, reorder, upload, contact
- [x] `src/features/dashboard/components/RecentRFQs.tsx` — DataTable with status badges
- [x] `src/features/dashboard/components/RecentQuotes.tsx` — Sorted: sent quotes first
- [x] `src/features/dashboard/components/RecentOrders.tsx` — With tracking number display
- [x] `src/features/dashboard/components/ComplianceAlerts.tsx` — Expired/expiring list with urgency colours
- [x] `src/features/dashboard/components/LowStockAlerts.tsx` — Low/out-of-stock with visual severity
- [x] `src/features/dashboard/CustomerDashboard.tsx` — Role-aware layout orchestrator
- [x] `src/features/dashboard/index.ts` — Barrel export

**Pages:**
- [x] `src/app/(portal)/dashboard/page.tsx` — Updated to use DashboardPageClient
- [x] `src/app/(portal)/dashboard/DashboardPageClient.tsx` — Customer/IDS gate + loading
- [x] `src/lib/constants.ts` — Added `complianceExpiry`, `inventoryLowStock`, `dashboardKPIs` query keys

**Tests:**
- [x] `src/features/dashboard/__tests__/dashboard.test.tsx` — 25 dashboard tests

### Build: ✅ Clean | Tests: **145 / 145 passing** (+25 dashboard tests)

### API Gap Documentation
No `/dashboard/summary` endpoint on the backend. Data is assembled from:
- `GET /rfqs` → open RFQ count
- `GET /quotes` → actionable quote count (status=sent)
- `GET /orders` → active order count
- `GET /compliance/expiry?organization_id=` → compliance alert summary
- `GET /inventory/low-stock?organization_id=` → low-stock item list

---

## Milestone 16 — Frontend Authentication — complete

Status: ✅ COMPLETE

Previous milestones:
- **Milestone 15 — Shared UI Component Library** ✅ COMPLETE — 2026-07-31
- **Milestone 14 — Frontend Foundation (Next.js)** ✅ COMPLETE — 2026-07-31

---

## Milestone 16 — Frontend Authentication Key Decisions

| Decision | Rationale |
|---|---|
| Single `jest.mock("@/lib/auth/auth-context")` at top level | Second `jest.mock` overrides first in Jest — keep one mock per module per file |
| `resolveLoginError()` in LoginForm | HTTP status code → French user message (401 = "Email ou mot de passe incorrect", 429 = rate limit) |
| Validated `?next=` redirect (startsWith "/", not "//") | Open-redirect prevention — only relative same-origin paths allowed |
| `changePassword()` in AuthContext does hard redirect | Backend revokes all sessions on password change — redirect flushes the React state |
| `logoutAll()` separate from `logout()` | Power users can terminate all devices; normal logout only terminates current session |
| Double `jest.mock` at top solves mock-override problem | Single mock object shared across all test cases in file |
| `IDSGuard` layout for `/admin/*` and `/crm/*` | Redirect customers to /dashboard without 403 flashing |
| `ForgotPasswordForm` shows generic error (not "email not found") | Security best practice — don't reveal email existence |

### ✅ Milestone 16 — Files Added/Modified

- [x] `src/lib/auth/auth-context.tsx` — Added `logoutAll()`, `changePassword()`, `refreshUser()`; improved error handling
- [x] `src/lib/auth/types.ts` — Added `ChangePasswordRequest`, `RegisterRequest`, role sets (`QUOTE_APPROVER_ROLES`, `QUOTE_ACCEPTOR_ROLES`)
- [x] `src/lib/api/client.ts` — Robust 401 refresh queue, open-redirect validation, `getAPIErrorCode()`, `getHTTPStatus()`
- [x] `src/components/layout/AuthGuard.tsx` — Added `IDSGuard`, `PermissionGuard` variants
- [x] `src/components/layout/Sidebar.tsx` — Full user menu (avatar, name, role, profile link, logout confirm)
- [x] `src/features/auth/LoginForm.tsx` — HTTP-status-aware error messages, open-redirect protection
- [x] `src/features/auth/LoginSuccessMessage.tsx` — NEW: contextual messages after password change/reset/session expiry
- [x] `src/features/auth/ForgotPasswordForm.tsx` — NEW: complete email submission + success state
- [x] `src/features/auth/ResetPasswordForm.tsx` — NEW: token-based password reset with validation
- [x] `src/features/auth/ChangePasswordForm.tsx` — NEW: authenticated change-password with session-revoke warning
- [x] `src/features/auth/index.ts` — Updated barrel exports
- [x] `src/app/(auth)/auth/login/page.tsx` — Added `LoginSuccessMessage` component
- [x] `src/app/(auth)/auth/forgot-password/page.tsx` — Real form (was placeholder)
- [x] `src/app/(auth)/auth/reset-password/page.tsx` — Real form (was placeholder)
- [x] `src/app/(portal)/profile/page.tsx` — Real profile page
- [x] `src/app/(portal)/profile/ProfilePageClient.tsx` — NEW: user info + change password + logout-all
- [x] `src/app/(portal)/admin/layout.tsx` — NEW: `IDSGuard` wraps all `/admin/*` routes
- [x] `src/app/(portal)/crm/layout.tsx` — NEW: `IDSGuard` wraps `/crm`
- [x] `src/hooks/useCurrentUser.ts` — Added `useIsIDSInternal()`, `useIsCustomer()` convenience hooks
- [x] `src/lib/auth/__tests__/auth.test.ts` — NEW: 25 role classification tests
- [x] `src/features/auth/__tests__/auth-forms.test.tsx` — NEW: 22 form tests

### Build: ✅ Clean (0 errors, 0 warnings)
### Tests: **120 / 120 passing**

---

## Milestone 15 — Shared UI Component Library — complete

Status: ✅ COMPLETE

Previous milestones:
- **Milestone 14 — Frontend Foundation (Next.js)** ✅ COMPLETE — 2026-07-31
- **Milestone 13 — Notification & Email Infrastructure** ✅ COMPLETE — 2026-07-30

---

## Milestone 15 — UI Component Library Key Decisions

| Decision | Rationale |
|---|---|
| Barrel export `src/components/ui/index.ts` | Feature pages import from `@/components/ui` — one import path, easy to rename/refactor |
| `DataTable<T extends Record<string, unknown>>` | Generic constraint allows typed rows while satisfying TS index signature |
| `FormField` injects `aria-describedby` automatically | Error ID + hint ID chained without manual wiring in every form |
| `PermissionGate` reads from AuthContext | No prop drilling — same API surface as backend permissions |
| `FileUpload` delegates upload to caller | Component handles validation/UX; caller owns the API call (no business logic in UI) |
| `ConfirmDialog` auto-closes after onConfirm | Prevents double-confirm pattern; idempotent from UX perspective |
| `StatusBadge` has dot + text | Per UI_UX.md §18: never colour alone — always colour + text/icon |
| `KPICard` renders `<Link>` when href provided | Avoids wrapping a div in a link (invalid HTML) |
| `MobileNav` hidden above sm: breakpoint | Tailwind `sm:hidden` — no JS breakpoint detection needed |
| `AppShell` uses `useEffect([pathname])` to close drawer | Closes mobile nav on route change without prop drilling |

### ✅ Milestone 15 — Files Added

**UI components (`src/components/ui/`):**
- [x] `Button.tsx` — (existing, kept)
- [x] `Input.tsx` — (existing, kept)
- [x] `Badge.tsx` + `StatusBadge` — (existing, kept + status badge)
- [x] `Spinner.tsx` — (existing, kept)
- [x] `Alert.tsx` — (existing, kept)
- [x] `EmptyState.tsx` — (existing, kept)
- [x] `ErrorBoundary.tsx` — (existing, kept)
- [x] `Toaster.tsx` — (existing, kept)
- [x] `Dialog.tsx` — NEW: `Dialog`, `ConfirmDialog`, layout slots
- [x] `Select.tsx` — NEW: Radix-based accessible select
- [x] `FormField.tsx` — NEW: `FormField`, `Textarea`, `Checkbox`, `Switch`
- [x] `DataTable.tsx` — NEW: typed, sortable, accessible, loading skeletons
- [x] `Pagination.tsx` — NEW: prev/next + page numbers + page size
- [x] `FilterBar.tsx` — NEW: search + filter selects + CTA slot
- [x] `PageHeader.tsx` — NEW: `PageHeader`, `Divider`, `SectionTitle`
- [x] `KPICard.tsx` — NEW: `KPICard`, `KPIGrid`
- [x] `FileUpload.tsx` — NEW: drag-and-drop, MIME/size validation, preview
- [x] `DocumentViewer.tsx` — NEW: `DocumentCard`, `DocumentList`
- [x] `PermissionGate.tsx` — NEW: `PermissionGate`, `RoleGate`, `IDSGate`, `CustomerGate`
- [x] `Tooltip.tsx` — NEW: Radix tooltip
- [x] `Tabs.tsx` — NEW: line + pills styles
- [x] `Avatar.tsx` — NEW: Radix avatar + fallback initials
- [x] `StateViews.tsx` — NEW: `LoadingState`, `ErrorState`, `EmptyListState`, `NotFoundState`
- [x] `index.ts` — NEW: barrel export of all UI components

**Layout components (`src/components/layout/`):**
- [x] `AppShell.tsx` — NEW: full portal shell (Sidebar + Topbar + responsive drawer)
- [x] `MobileNav.tsx` — NEW: bottom mobile navigation bar
- [x] `index.ts` — NEW: barrel export

**App routes:**
- [x] `src/app/(portal)/components/page.tsx` — NEW: visual demo page at `/components`
- [x] `src/app/(portal)/components/ComponentsDemo.tsx` — NEW: interactive kitchen-sink
- [x] `src/app/(portal)/layout.tsx` — UPDATED: uses `AppShell` + `MobileNav`

**Tests:**
- [x] `src/components/ui/__tests__/components.test.tsx` — NEW: 47 component tests

### Build: ✅ Clean (0 errors, 0 warnings)
### Tests: **72 / 72 passing** (25 utility + 47 component)

---

## Milestone 14 — Frontend Foundation (Next.js) — complete

Status: ✅ COMPLETE

Previous milestones:
- **Milestone 13 — Notification & Email Infrastructure** ✅ COMPLETE — 2026-07-30
- **Milestone 12 — Managed Inventory** ✅ COMPLETE — 2026-07-30

---

## Milestone 14 — Frontend Foundation Key Decisions

| Decision | Rationale |
|---|---|
| `next.config.ts` → `next.config.mjs` | Next.js 14.2 only supports .mjs or .js for config (not .ts directly via Jest pipeline) |
| `Suspense` wrapper on `useSearchParams()` | Next.js 14 requires Suspense boundary for any component using useSearchParams during static generation |
| ESLint: removed `next/typescript` extend | Package not available in this Next 14.2 installation; `next/core-web-vitals` provides type checking |
| `useMemo` for `permissions` in AuthContext | Prevents `useCallback(can)` from re-creating on every render (react-hooks/exhaustive-deps) |
| `ErrorBoundary` as class component | React's error boundary API requires class components for `getDerivedStateFromError` |
| `useToast` with reducer (no Zustand) | Avoids an extra state management library for a simple notification queue |
| Template literals for cn() base styles | More readable than long className strings; Tailwind IntelliSense still works |
| Role-aware Sidebar | IDS internal users see IDS nav; customers see customer nav — from same component, same layout |

### ✅ Milestone 14 — Files Added/Modified (Frontend)

**Core configuration:**
- [x] `apps/web/next.config.mjs` — Converted from .ts; rewrites, security headers
- [x] `apps/web/.eslintrc.json` — Cleaned up ESLint config
- [x] `apps/web/jest.config.js` — Working Jest setup with next/jest
- [x] `apps/web/jest.setup.ts` — `@testing-library/jest-dom` setup
- [x] `apps/web/.env.local.example` — Environment variables template
- [x] `apps/web/src/styles/globals.css` — Complete design system: CSS vars, base styles, component utilities

**UI Components:**
- [x] `src/components/ui/Button.tsx` — 6 variants, loading state, accessible
- [x] `src/components/ui/Input.tsx` — prefix/suffix icons, error state, accessible
- [x] `src/components/ui/Badge.tsx` — Generic Badge + StatusBadge for all workflow statuses
- [x] `src/components/ui/Spinner.tsx` — Spinner, PageLoader, InlineLoader
- [x] `src/components/ui/Alert.tsx` — 4 variants (info/success/warning/error) with icons
- [x] `src/components/ui/EmptyState.tsx` — Generic + contextual empty states
- [x] `src/components/ui/ErrorBoundary.tsx` — Class ErrorBoundary + RouteError component
- [x] `src/components/ui/Toaster.tsx` — Radix UI toast provider + variants

**Layout Components:**
- [x] `src/components/layout/Providers.tsx` — QueryClient + ThemeProvider + AuthProvider + ErrorBoundary
- [x] `src/components/layout/AuthGuard.tsx` — Client-side auth check + redirect
- [x] `src/components/layout/Sidebar.tsx` — Role-aware nav (IDS vs customer)
- [x] `src/components/layout/Topbar.tsx` — Breadcrumb + notification bell + avatar

**App Routes:**
- [x] `src/app/layout.tsx` — Root layout with Inter font + Providers
- [x] `src/app/page.tsx` — Root redirect → /dashboard
- [x] `src/app/error.tsx` — Global error boundary
- [x] `src/app/not-found.tsx` — 404 page
- [x] `src/app/(auth)/layout.tsx` — Auth shell (centered card)
- [x] `src/app/(auth)/auth/login/page.tsx` — Login page with Suspense + LoginForm
- [x] `src/app/(portal)/layout.tsx` — Portal shell (AuthGuard + Sidebar + Topbar)
- [x] `src/app/(portal)/dashboard/page.tsx` — Dashboard placeholder
- [x] `src/app/(portal)/rfqs/page.tsx` — RFQ list placeholder

**Hooks:**
- [x] `src/hooks/useCurrentUser.ts` — Returns authenticated user with `isIDSInternal`, `isCustomer`, `can()`
- [x] `src/hooks/usePermission.ts` — Re-export wrapper
- [x] `src/hooks/usePagination.ts` — URL-synced pagination params
- [x] `src/hooks/useDebounce.ts` — Debounced value (350ms default)
- [x] `src/hooks/useConfirm.ts` — Confirmation before destructive actions
- [x] `src/hooks/useDownload.ts` — Fetch + download file from presigned URL
- [x] `src/hooks/useFileUpload.ts` — Validate + multipart upload to /documents/upload
- [x] `src/hooks/useToast.ts` — Toast queue with success/error/warning/info helpers

**Lib:**
- [x] `src/lib/utils.ts` — cn(), formatCurrency, formatDate, getInitials, truncate, buildUrl, etc.
- [x] `src/lib/api/endpoints/auth.ts` — Typed auth API calls
- [x] `src/lib/api/endpoints/notifications.ts` — Typed notification API calls

**Features:**
- [x] `src/features/auth/LoginForm.tsx` — Full login form (RHF + Zod + AuthContext)
- [x] `src/features/auth/index.ts` — Feature exports

**Types:**
- [x] `src/types/index.ts` — All domain type interfaces (Organization, Product, RFQ, Quote, Order, etc.)

**Tests:**
- [x] `src/lib/__tests__/utils.test.ts` — 25 unit tests for all utility functions

### Build results: ✅ Clean build (0 errors, 0 warnings)
### Test results: 25 / 25 passing (utility tests)

---

## Milestone 13 — Notification & Email Infrastructure — complete

Status: ✅ COMPLETE

Previous milestones:
- **Milestone 12 — Managed Inventory** ✅ COMPLETE — 2026-07-30
- **Milestone 11 — Compliance Module** ✅ COMPLETE — 2026-07-30

---

## Milestone 13 — Notification Infrastructure Key Decisions

| Decision | Rationale |
|---|---|
| `NotificationService` creates DB record sync, enqueues email async | In-app notification always persists even if Celery is down; email is best-effort |
| `_enqueue_email()` wraps Celery call in try/except | Unit tests don't have Celery — failure is logged but never raises |
| `MemoryEmailAdapter` for tests | No I/O; captures all sent messages; find_by_subject, count_to, last helpers |
| Template functions: (payload: dict) → (html, text) | Pure functions; no I/O; easy to swap for Jinja2 later |
| HTML escaping via `html.escape()` on all payload values | XSS prevention — verified by test |
| `notify_ids_internal()` queries DB for IDS role users | Avoids hardcoded IDS user IDs; works with any IDS team size |
| `notify_org_role()` filters by role from user list | Simple and correct; adequate for MVP org sizes |
| `NOTIFICATION_TITLES` dict | Single source of truth for human-readable type names |
| Celery Beat daily tasks for compliance expiry + low-stock | Replaces the TODO stub in `compliance.py` tasks |
| `tenant isolation`: `list_for_user(user_id)` always uses JWT user_id | Cannot access another user's notifications by design |

### ✅ Milestone 13 — Files Added/Modified

- [x] `app/domain/enums/notification.py` — `NotificationType` enum + `NOTIFICATION_TITLES`
- [x] `app/domain/enums/__init__.py` — Added `NotificationType`, `NOTIFICATION_TITLES` exports
- [x] `app/infrastructure/email/templates.py` — 10 template functions + `render_email()` registry
- [x] `app/infrastructure/email/smtp.py` — Full `SMTPEmailAdapter` (aiosmtplib) + `MemoryEmailAdapter` for tests
- [x] `app/infrastructure/database/repositories/notification_repository.py` — `NotificationRepository` with list/mark-read/count
- [x] `app/application/services/notification_service.py` — `NotificationService` with all typed factory methods
- [x] `app/infrastructure/celery/tasks/email.py` — `send_notification_email` + `send_raw_email` Celery tasks
- [x] `app/infrastructure/celery/tasks/notifications.py` — `check_compliance_expiry` + `check_low_stock_alerts` scheduled tasks
- [x] `app/infrastructure/celery/celery_app.py` — Added `check-low-stock-daily` Beat schedule
- [x] `app/interfaces/schemas/notification.py` — `NotificationSchema`, `UnreadCountSchema`, response schemas
- [x] `app/interfaces/routers/notifications.py` — 4 endpoints under `/api/v1/notifications`
- [x] `app/main.py` — Registered `notifications_router`
- [x] `app/tests/unit/application/test_notification_service.py` — 35 service + template tests
- [x] `app/tests/unit/core/test_notification_endpoints.py` — 14 endpoint HTTP tests

### Test results: **810 / 811 passing** (1 pre-existing known failure)
### New tests added: **49**

---

## Milestone 12 — Managed Inventory — complete

Status: ✅ COMPLETE

Previous milestones:
- **Milestone 11 — Compliance Module** ✅ COMPLETE — 2026-07-30
- **Milestone 10 — Order Tracking** ✅ COMPLETE — 2026-07-29

---

## Milestone 12 — Managed Inventory Key Decisions

| Decision | Rationale |
|---|---|
| `InventoryLocation` + `InventoryItem` + `ConsumptionEvent` + `ReplenishmentOrder` | Clean layer separation: location = where, item = what/how much, event = audit trail, order = recommendation |
| `is_low_stock` and `quantity_to_reorder` as computed Python properties | Not stored in DB — computed from `current_quantity`/`reorder_point`/`max_quantity` on every access; testable without SQL |
| Unique constraint `(location_id, product_id)` | One product tracked once per location — prevents duplicate items |
| `ConsumptionEvent` is append-only | Never update/delete — full audit trail of all stock movements |
| `ReplenishmentOrder` is a recommendation, not an RFQ | IDS reviews it and creates an RFQ manually; avoids coupling inventory to the RFQ workflow |
| Low-stock query in Python | `list_low_stock_for_org` loads all active items then filters by `is_low_stock` property — avoids complex COALESCE SQL; adequate for MVP |
| `CUSTOMER_MAINTENANCE` gets `INVENTORY_MANAGE` | On-site technicians need to record consumption and count stock without calling IDS |
| `CUSTOMER_BUYER` has no `INVENTORY_READ/MANAGE` | Buyers don't manage physical stock — that's maintenance/HSE territory |
| Return event type adds back to stock | `quantity` is always positive; `event_type=return` means "add back" |
| `record_stock_count` cannot be negative | Enforced in service before DB write — `BusinessRuleError` |

### ✅ Milestone 12 — Files Added/Modified

- [x] `alembic/versions/0007_add_managed_inventory.py` — 4 new tables with all indexes and unique constraints
- [x] `app/infrastructure/database/models/inventory.py` — `InventoryLocation`, `InventoryItem` (with `is_low_stock`/`quantity_to_reorder` properties), `ConsumptionEvent`, `ReplenishmentOrder`
- [x] `app/infrastructure/database/models/__init__.py` — Added inventory model exports
- [x] `app/infrastructure/database/repositories/inventory_repository.py` — 4 repositories
- [x] `app/application/services/inventory_service.py` — `InventoryService` with full workflow
- [x] `app/interfaces/schemas/inventory.py` — All inventory schemas
- [x] `app/interfaces/routers/inventory.py` — 16 endpoints under `/api/v1/inventory`
- [x] `app/core/permissions.py` — Added `INVENTORY_MANAGE` to `CUSTOMER_MAINTENANCE`
- [x] `app/main.py` — Registered `inventory_router`
- [x] `app/tests/unit/application/test_inventory_service.py` — 37 service unit tests
- [x] `app/tests/unit/core/test_inventory_endpoints.py` — 21 endpoint HTTP tests

### Test results: **761 / 762 passing** (1 pre-existing known failure)
### New tests added: **58**

---

## Milestone 11 — Compliance Module — complete

Status: ✅ COMPLETE

Previous milestones:
- **Milestone 10 — Order Tracking** ✅ COMPLETE — 2026-07-29
- **Milestone 9 — Quote Workflow** ✅ COMPLETE — 2026-07-29

---

## Milestone 11 — Compliance Module Key Decisions

| Decision | Rationale |
|---|---|
| `CustomerAsset` + `ComplianceItem` + `ComplianceEvent` as three new models | Clean separation: asset = physical equipment, item = one compliance requirement, event = immutable activity log |
| `ComplianceDocument` (migration 0001) preserved | Legacy file-centric model kept for backward compatibility. New code uses `ComplianceItem.document_file_key` |
| `CUSTOMER_HSE` gets `COMPLIANCE_WRITE` | HSE managers must create/update their own compliance records without calling IDS every time |
| `IDS_ENGINEER` gets `COMPLIANCE_MANAGE` | Engineers regularly archive superseded certificates and need full manage access |
| Expiry windows computed in Python not SQL | Database-agnostic, testable with mock repositories; windows are exclusive (30 ⊂ 60 ⊂ 90 partitioned) |
| `generate_audit_pack()` sorts expired-first | Auditors care most about expired or near-expired items — sort order matches HSE workflow |
| `document_file_key` on `ComplianceItem` (not FK) | Decoupled from `DocumentRecord` to keep compliance module lightweight; `link_document()` sets the key |
| `AuditPackEntry` is a dataclass not ORM model | Computed, sorted, filtered view — never persisted |
| Archived items excluded from audit-pack | Decommissioned items should not appear in active audit dossiers |

### ✅ Milestone 11 — Files Added/Modified

- [x] `alembic/versions/0006_add_compliance_module.py` — `customer_assets`, `compliance_items`, `compliance_events` tables
- [x] `app/infrastructure/database/models/compliance.py` — Added `CustomerAsset`, `ComplianceItem`, `ComplianceEvent`; preserved `ComplianceDocument`
- [x] `app/infrastructure/database/models/__init__.py` — Added new compliance model exports
- [x] `app/infrastructure/database/repositories/compliance_repository.py` — `CustomerAssetRepository`, `ComplianceItemRepository`, `ComplianceEventRepository`
- [x] `app/application/services/compliance_service.py` — Full `ComplianceService` with expiry, audit-pack, events
- [x] `app/interfaces/schemas/compliance.py` — All compliance schemas
- [x] `app/interfaces/routers/compliance.py` — 16 endpoints under `/api/v1/compliance`
- [x] `app/main.py` — Registered `compliance_router`
- [x] `app/core/permissions.py` — Added `COMPLIANCE_WRITE` to `CUSTOMER_HSE`; added `COMPLIANCE_MANAGE` to `IDS_ENGINEER`
- [x] `app/tests/unit/application/test_compliance_service.py` — 31 service unit tests
- [x] `app/tests/unit/core/test_compliance_endpoints.py` — 20 endpoint HTTP tests

### Test results: **703 / 704 passing** (1 pre-existing known failure)
### New tests added: **51**

---

## Milestone 10 — Order Tracking — complete

Status: ✅ COMPLETE

Previous milestones:
- **Milestone 9 — Quote Workflow** ✅ COMPLETE — 2026-07-29
- **Milestone 8 — RFQ Workflow** ✅ COMPLETE — 2026-07-29
- **Milestone 7 — Secure File Upload & Document Management** ✅ COMPLETE — 2026-07-29

---

## Milestone 10 — Order Tracking Key Decisions

| Decision | Rationale |
|---|---|
| Migration 0005 for ERP fields | Additive: `erp_order_id`, `erp_synced_at`, `erp_sync_status` + `order_documents` table. Nullable fields — MVP doesn't require ERP. |
| `OrderDocument` as separate model | Same pattern as `RFQDocument`/`QuoteDocument` — decoupled from the new `DocumentRecord` to keep order attachment lightweight |
| `OrderEvent` as immutable timeline | Append-only; `is_customer_visible` flag controls what customers see. IDS internal events (ERP sync, supplier notes) are never visible to customers |
| `is_customer_visible` filtering in router | Both `OrderEvent` and `OrderDocument` lists are pre-filtered in `_build_order_schema()` for customers — structural, not optional |
| `internal_notes` / ERP fields in `OrderInternalSchema` only | Same structural split as Quote; `OrderPublicSchema` doesn't declare these fields at all |
| Idempotency check before order creation | `get_by_quote()` called first; `AlreadyExistsError` (409) returned if order exists |
| QuoteItems copied to OrderItems | Full denormalization at creation — order is independent of quote after creation |
| `_build_order_schema()` constructs schemas manually | Avoids Pydantic `model_validate` on MagicMock objects in tests; also allows precise relation filtering |
| `generate_order_reference` in order_service | Matches quote_service pattern; both use `ORD-{YYYYMM}-{SEQ5}` |

### ✅ Milestone 10 — Files Added/Modified

- [x] `alembic/versions/0005_add_order_erp_fields.py` — Adds `erp_order_id`, `erp_synced_at`, `erp_sync_status` to orders; creates `order_documents` table
- [x] `app/infrastructure/database/models/order.py` — Added ERP fields, `OrderDocument` model, updated relationships
- [x] `app/infrastructure/database/models/__init__.py` — Added `OrderDocument` export
- [x] `app/infrastructure/database/repositories/order_repository.py` — `OrderRepository`, `OrderItemRepository`, `OrderEventRepository`, `OrderDocumentRepository`
- [x] `app/application/services/order_service.py` — `OrderService` (create/status/erp/docs/get/list), `OrderEventType`, `generate_order_reference()`
- [x] `app/interfaces/schemas/order.py` — `OrderPublicSchema`, `OrderInternalSchema`, `OrderListItemSchema`, `OrderItemSchema`, `OrderEventSchema`, `OrderDocumentSchema`, all request schemas
- [x] `app/interfaces/routers/order.py` — 6 endpoints under `/api/v1/orders`
- [x] `app/main.py` — Registered `order_router` under `/api/v1`
- [x] `app/tests/unit/application/test_order_service.py` — 46 service unit tests
- [x] `app/tests/unit/core/test_order_endpoints.py` — 27 endpoint HTTP tests

### Test results: **652 / 653 passing** (1 pre-existing known failure)
### New tests added: **73**

---

## Milestone 9 — Quote Workflow — complete

Status: ✅ COMPLETE

Previous milestones:
- **Milestone 8 — RFQ Workflow** ✅ COMPLETE — 2026-07-29
- **Milestone 7 — Secure File Upload & Document Management** ✅ COMPLETE — 2026-07-29
- **Milestone 6 — Product Catalogue API** ✅ COMPLETE — 2026-07-28

---

## Milestone 9 — Quote Workflow Key Decisions

| Decision | Rationale |
|---|---|
| `QuotePublicSchema` / `QuoteInternalSchema` structural split | `total_cost`, `gross_margin`, `unit_cost`, `line_margin`, `internal_notes` are absent from `QuotePublicSchema` at the Pydantic model level — cannot be accidentally included |
| `response_model=None` on mixed-schema endpoints | Allows same endpoint to return `QuoteInternalSchema` (IDS) or `QuotePublicSchema` (customer) without FastAPI stripping IDS fields |
| `calculate_totals(lines, Decimal("0"))` start value | `sum()` with no start returns `int(0)` not `Decimal("0")` on empty iterable — explicit start prevents AttributeError |
| Human-in-the-loop accept | `accept()` raises `PermissionDeniedError` if caller is not a customer — IDS cannot accept on behalf |
| Customer QUOTE_ACCEPT = accept + reject | Same permission covers both customer actions; CUSTOMER_BUYER lacks QUOTE_ACCEPT so they view only |
| PDF generation best-effort | `send_to_customer()` wraps PDF gen/storage in try/except — PDF failure doesn't block quote sending |
| `quote_pdf.py` module pattern | ReportLab if available, structured UTF-8 text fallback — same bytes interface |
| Order created inside `accept()` atomically | `_create_order_from_quote()` is called in the same DB transaction as the quote status change |
| `QuoteItemInternalSchema` in `QuoteInternalSchema.items` | Overrides the base class `items` list type so IDS sees `unit_cost` + `line_margin` on items too |

### ✅ Milestone 9 — Files Added

- [x] `app/infrastructure/database/repositories/quote_repository.py` — `QuoteRepository`, `QuoteItemRepository`, `QuoteDocumentRepository`, `OrderRepository`
- [x] `app/application/services/quote_pdf.py` — `generate_quote_pdf()` (ReportLab + text fallback), `quote_pdf_mime_type()`, `quote_pdf_extension()`
- [x] `app/application/services/quote_service.py` — `QuoteService` (create/lines/update/submit/approve/send/accept/reject/expire/cancel/get/list), `generate_quote_reference()`, `generate_order_reference()`, `calculate_totals()`, `calculate_line_total()`
- [x] `app/interfaces/schemas/quote.py` — `QuotePublicSchema`, `QuoteInternalSchema`, `QuoteItemPublicSchema`, `QuoteItemInternalSchema`, `OrderCreatedSchema`, `AcceptQuoteResponse`, all request schemas
- [x] `app/interfaces/routers/quote.py` — 13 endpoints under `/api/v1/quotes`
- [x] `app/main.py` — Registered `quote_router` under `/api/v1`
- [x] `app/tests/unit/application/test_quote_service.py` — 72 service unit tests
- [x] `app/tests/unit/core/test_quote_endpoints.py` — 25 endpoint HTTP tests

### Test results: **579 / 580 passing** (1 pre-existing known failure)
### New tests added: **97**

---

## Milestone 8 — RFQ Workflow — complete

Status: ✅ COMPLETE

Previous milestones:
- **Milestone 7 — Secure File Upload & Document Management** ✅ COMPLETE — 2026-07-29
- **Milestone 6 — Product Catalogue API** ✅ COMPLETE — 2026-07-28
- **Milestone 5 — Account Management APIs** ✅ COMPLETE — 2026-07-29

---

## Milestone 8 — RFQ Workflow Key Decisions

| Decision | Rationale |
|---|---|
| `RFQRepository` / `RFQItemRepository` / `RFQDocumentRepository` split | Clean responsibility separation; item and document operations are distinct access patterns |
| `generate_rfq_reference(org_slug, seq)` → `RFQ-{SLUG6}-{YYYYMM}-{SEQ4}` | Human-readable, org-scoped, sortable by month |
| Full-replace semantics on `set_items()` | Consistent with existing `set_product_specs()` precedent; avoids partial-update edge cases |
| Customer cancel limited to DRAFT only | Submitted RFQs may already be in IDS processing; IDS must cancel those with `RFQ_MANAGE` |
| `internal_notes` and `ai_extraction_data` excluded from `RFQPublicSchema` | Security contract — these fields are set by IDS never visible to customers |
| `response_model=None` on mixed-schema endpoints | Allows returning `RFQInternalSchema` for IDS (with `internal_notes`) vs `RFQPublicSchema` for customers from the same endpoint |
| `attach_document()` writes `RFQDocument` metadata only | Actual file bytes are managed by DocumentService/StorageAdapter; this keeps the RFQ workflow decoupled |
| `RFQ_CREATE` added to `IDS_SALES` | IDS sales reps need to create RFQs on behalf of customer orgs in phone/email workflows |
| Notification event is a structured log entry | Celery task integration deferred to V2; the `notification_event` key in the log is the hook |
| `selectinload` on items + documents | Avoids N+1 on RFQ detail fetch; list endpoints use compact `RFQListItemSchema` without items |

### ✅ Milestone 8 — Files Added

- [x] `app/infrastructure/database/repositories/rfq_repository.py` — `RFQRepository`, `RFQItemRepository`, `RFQDocumentRepository`
- [x] `app/application/services/rfq_service.py` — `RFQService` (create/update/submit/cancel/assign/status/list/get/attach), `generate_rfq_reference()`, `_validate_items()`
- [x] `app/interfaces/schemas/rfq.py` — `RFQPublicSchema`, `RFQInternalSchema`, `RFQListItemSchema`, `RFQItemSchema`, `RFQDocumentSchema`, all request schemas
- [x] `app/interfaces/routers/rfq.py` — 10 endpoints under `/api/v1/rfqs`
- [x] `app/main.py` — Registered `rfq_router` under `/api/v1`
- [x] `app/core/permissions.py` — Added `RFQ_CREATE` to `IDS_SALES` role map
- [x] `app/tests/unit/application/test_rfq_service.py` — 68 service unit tests
- [x] `app/tests/unit/core/test_rfq_endpoints.py` — 24 endpoint HTTP tests

### Test results: **482 / 483 passing** (1 pre-existing known failure)
### New tests added: **92**

---

---

## Milestone 7 — File/Document Management Key Decisions

| Decision | Rationale |
|---|---|
| `FileObject` + `DocumentRecord` as two separate tables | FileObject = storage registry (where bytes live); DocumentRecord = domain metadata (what the file means). Separation allows one file to link to multiple doc records in future. |
| `MemoryStorageAdapter` for unit tests | Allows full service-layer testing without MinIO. S3StorageAdapter uses aioboto3 in production. |
| Pre-signed URLs only — never raw bucket URLs | All downloads go through `/api/v1/documents/{id}/download-url`. Raw `bucket` + `storage_key` never appear in any API response. |
| DB write before storage upload | FileObject row is the source of truth. If storage upload fails, row is marked + Celery retries. No orphan risk. |
| `is_internal` flag on DocumentRecord | Allows product datasheets to be public-facing while cost/engineering specs (internal SOPs) remain IDS-only. Customers who call an internal doc get 403. |
| Storage key sanitization | `build_storage_key()` sanitizes entity_type + entity_id to prevent path traversal (`.` and `/` stripped). |
| Soft-delete on FileObject, hard-delete via Celery | Audit trail preserved in DB; async storage deletion prevents blocking the API response. |
| `organization_id=NULL` = IDS-global file | Product datasheets and SDS sheets are shared across all customers; compliance certificates are org-scoped. |
| Three new permissions: DOCUMENTS_READ/WRITE/MANAGE | READ = view metadata + download; WRITE = upload; MANAGE = archive + purge. Fine-grained control for warehouse, support, engineers. |
| `from_record_and_file()` classmethod duck-typed | No `isinstance()` check so it works with both ORM models and MagicMock in tests without coupling schema to model import. |

### ✅ Milestone 7 — Files Added

- [x] `app/infrastructure/storage/protocols.py` — Updated `StorageAdapter` protocol with `get_object_size()`
- [x] `app/infrastructure/storage/s3.py` — Full `S3StorageAdapter` implementation (aioboto3) + `MemoryStorageAdapter` for tests
- [x] `app/infrastructure/database/models/file_object.py` — `FileObject` + `DocumentRecord` ORM models
- [x] `app/infrastructure/database/models/__init__.py` — Added `FileObject`, `DocumentRecord` exports
- [x] `alembic/versions/0004_add_file_objects.py` — Creates `file_objects` + `document_records` tables with all indexes
- [x] `app/application/services/file_validation.py` — MIME allowlists, size validation, filename sanitization, `build_storage_key()`
- [x] `app/infrastructure/database/repositories/document_repository.py` — `FileObjectRepository` + `DocumentRecordRepository`
- [x] `app/application/services/document_service.py` — `DocumentService` with upload/download/list/archive/purge + full audit logging
- [x] `app/core/permissions.py` — Added `DOCUMENTS_READ`, `DOCUMENTS_WRITE`, `DOCUMENTS_MANAGE` to `Permission` enum + all role maps
- [x] `app/interfaces/schemas/documents.py` — `DocumentRecordSchema`, `FileObjectSchema`, `UploadDocumentRequest`, `DownloadURLResponse`, `ArchiveDocumentResponse`, `UploadDocumentResponse`
- [x] `app/interfaces/routers/documents.py` — 8 endpoints under `/api/v1/documents`
- [x] `app/main.py` — Registered `documents_router` under `/api/v1`
- [x] `app/tests/unit/application/test_document_service.py` — 49 service + validation unit tests
- [x] `app/tests/unit/core/test_document_endpoints.py` — 22 HTTP authorization + response shape tests

### Test results: **390 / 391 passing** (1 pre-existing known failure in test_database_session.py)
### New tests added: **71**

---

## Implemented API Endpoints — after M7

### Documents `/api/v1/documents`
- `POST /documents/upload` — multipart upload (DOCUMENTS_WRITE)
- `GET /documents/product/{product_id}` — list product docs (DOCUMENTS_READ)
- `GET /documents/org/{org_id}` — list org/compliance docs (DOCUMENTS_READ + tenant check)
- `GET /documents/` — IDS internal list all (DOCUMENTS_MANAGE)
- `GET /documents/{document_id}` — get doc metadata (DOCUMENTS_READ + visibility check)
- `GET /documents/{document_id}/download-url` — pre-signed URL 15 min TTL (DOCUMENTS_READ)
- `POST /documents/{document_id}/archive` — archive (DOCUMENTS_MANAGE)
- `DELETE /documents/files/{file_object_id}` — purge from storage (DOCUMENTS_MANAGE)

---

---

## Milestone 6 — Product Catalogue Key Decisions

| Decision | Rationale |
|---|---|
| `ProductSpec` as normalised key-value rows (not JSONB) | Enables faceted search indexing; spec_name + spec_value are indexed separately |
| `brand_id` FK added in migration 0003 (legacy `brand` VARCHAR kept) | Backward-compatible 3-step migration; existing data stays valid while new code uses brand_id |
| `set_product_specs` uses full-replace semantics | Simplest consistent contract; avoids partial-update edge cases for structured specs |
| Customer list uses `list_customer()`, IDS uses `list_internal()` | Repository-level enforcement means visibility filter cannot be bypassed by accident |
| `_product_schema()` helper selects Public vs Internal at router level | Single helper prevents schema selection from being scattered across endpoints |
| `supplier_products` and `price_lists` deferred | DATABASE.md migration plan puts them in 0004; they require IDS operational data not yet available |
| Cost fields stripped from audit log `after_state` | Audit logs are queryable by IDS_MANAGER — they must never expose margin data |
| Static ordering `/categories` and `/brands` before `/{product_id}` | Prevents FastAPI routing "categories" as a UUID-typed path parameter |

### ✅ Milestone 6 — Files Added

- [x] `app/infrastructure/database/models/product.py` — Added `ProductSpec` model, `brand_id` FK, `is_ai_indexable`, `min_order_quantity`, `lead_time_days`, `brand_rel` relationship
- [x] `app/infrastructure/database/models/__init__.py` — Added `ProductSpec` export
- [x] `alembic/versions/0003_add_product_specs_brand_fk.py` — Adds `product_specs` table, `brand_id` FK, new product columns
- [x] `app/infrastructure/database/repositories/catalogue_repository.py` — `ProductRepository` (customer/internal variants), `CategoryRepository`, `BrandRepository`, `ProductSpecRepository`
- [x] `app/application/services/catalogue_service.py` — Full product/category/brand/spec CRUD with audit logs
- [x] `app/interfaces/schemas/catalogue.py` — `ProductPublicSchema`, `ProductInternalSchema`, `CategorySchema`, `BrandSchema`, `ProductSpecSchema`, request schemas
- [x] `app/interfaces/routers/catalogue.py` — 17 endpoints under `/api/v1/products`
- [x] `app/tests/unit/application/test_catalogue_service.py` — 14 service unit tests
- [x] `app/tests/unit/core/test_catalogue_endpoints.py` — 18 endpoint authorization/visibility tests

### Test results: **320 / 320 passing, 0 warnings**

---

### ✅ Milestone 5 — Organizations, Sites, Users & CRM APIs

Status: ✅ COMPLETE

Previous milestones:
- **Milestone 4 — Auth & RBAC** ✅ COMPLETE — 2026-07-29
- **Milestone 3 — Database Model Foundation** ✅ COMPLETE — 2026-07-28

---

## Milestone 5 — Account Management Key Decisions

| Decision | Rationale |
|---|---|
| `notes` excluded from `OrganizationPublicSchema` | IDS internal commentary must never reach customer users; separate schemas enforce this structurally |
| `UserInternalSchema` extends `UserPublicSchema` | DRY — internal view adds `notes` to the public base; avoids duplicating all user fields |
| `_get_org_service` dependency factory in routers | Services receive DB session per-request via FastAPI dependency injection; repositories are created fresh per call |
| `verify_org_access` called per endpoint, not as a Depends | Tenant check runs after the resource is fetched; resource's `org_id` must be known first |
| `CUSTOMER_ADMIN` can only assign `CUSTOMER_*` roles | Enforced in `UserManagementService._check_role_assignment_permission()`; tested at service and HTTP level |
| `deactivate_user` also revokes all sessions | Security event; prevents deactivated users from remaining logged in |
| `deactivate_user` cannot target self | Prevents accidental self-lockout by admins |
| CRM activities require `crm:read/write` permissions | Customer roles never have these → 403 before any data is fetched |
| `auto_slug` from name in `CreateOrganizationRequest` | Callers don't provide slugs — slugs are always derived from names (consistent, no user error) |
| `follow_up_date = None` to mark follow-up done | Clean field semantics — cleared = complete; no extra boolean column needed |

### ✅ Milestone 5 — Files Added

**Repositories:**
- [x] `app/infrastructure/database/repositories/crm_repository.py` — `CRMRepository` with `list_for_org()` (all filters) and `get_by_id_for_org()`

**Services:**
- [x] `app/application/services/organization_service.py` — org + site CRUD with audit logs
- [x] `app/application/services/user_management_service.py` — create/update/deactivate/reactivate with role-assignment permission check
- [x] `app/application/services/crm_service.py` — CRM activity CRUD with `mark_follow_up_complete`

**Schemas:**
- [x] `app/interfaces/schemas/organizations.py` — `OrganizationPublicSchema` (no notes), `OrganizationInternalSchema` (with notes), `SiteSchema`, request schemas
- [x] `app/interfaces/schemas/users_mgmt.py` — `CreateUserRequest`, `UpdateUserRequest`, `UserInternalSchema`, `UserListSchema`
- [x] `app/interfaces/schemas/crm.py` — `CreateCRMActivityRequest`, `CRMActivitySchema`, etc.

**Routers (wired into main.py):**
- [x] `app/interfaces/routers/organizations.py` — 11 endpoints for org + site management
- [x] `app/interfaces/routers/users.py` — 6 user management endpoints
- [x] `app/interfaces/routers/crm.py` — 6 CRM activity endpoints

**Tests:**
- [x] `app/tests/unit/application/test_organization_service.py` — 8 tests
- [x] `app/tests/unit/application/test_user_management_service.py` — 10 tests
- [x] `app/tests/unit/application/test_crm_service.py` — 7 tests
- [x] `app/tests/unit/core/test_account_mgmt_endpoints.py` — 14 authorization boundary tests

### Test results: **288 / 288 passing, 0 warnings**

---

### ✅ Milestone 4 — Authentication, RBAC & Permission Enforcement

Status: ✅ COMPLETE

Previous milestones:
- **Milestone 3 — Database Model Foundation** ✅ COMPLETE — 2026-07-28

---

## Milestone 4 — Auth & RBAC Key Decisions

| Decision | Rationale |
|---|---|
| `CurrentUser.user_id` is `str`, not `uuid.UUID` | JWT claims are strings; conversion to UUID only where DB requires it via `.user_uuid` property |
| `CurrentUser.user_uuid` + `organization_uuid` properties | Convenience for service/repository calls without re-parsing strings everywhere |
| `verify_org_access()` is a plain function, not a FastAPI dependency | Tenant isolation is enforced at the service layer; it's called inside service methods after fetching the resource, not in the router |
| `require_authenticated_user` as explicit alias for `get_current_user` | Signals intent: "this endpoint requires auth" vs "this endpoint resolves the user as a side effect" |
| `change_password` revokes all sessions (not just current) | Password change is a security event — all devices must re-authenticate |
| `UserPublicSchema.full_name` via `model_validator`, not `@property` | Pydantic v2 does not call `@property` on model instances during serialisation; `model_validator(mode='after')` is the correct pattern |
| `_set_auth_cookies` and `_clear_auth_cookies` are router-level helpers | Cookie management belongs in the HTTP layer; the service returns plain token strings |
| Rate limiting documented as Nginx-enforced (V2: in-process via slowapi) | Nginx handles production rate limits; app-level rate limiting reserved for V2 without architecture change |

### ✅ Milestone 4 — Files Added/Modified

- [x] `app/interfaces/schemas/auth.py` — Fixed `UserPublicSchema.full_name` (model_validator, not @property); added `ChangePasswordRequest` with different-password validation; field docstrings
- [x] `app/core/dependencies.py` — Added `CurrentUser.user_uuid` + `organization_uuid`; `require_authenticated_user` alias; `verify_org_access()` tenant isolation helper; full docstrings
- [x] `app/application/services/auth_service.py` — Added `change_password()`; fixed `logout()` to accept `uuid.UUID` (was str); `logout_all()` with ip_address; full docstrings; timing-attack note
- [x] `app/infrastructure/database/repositories/user_repository.py` — Added `update_password()` method
- [x] `app/interfaces/routers/auth.py` — Added `POST /auth/change-password`; added `POST /auth/logout-all`; `_set_auth_cookies` / `_clear_auth_cookies` helpers; fixed `user_uuid` usage throughout
- [x] `app/main.py` — Rate limiting strategy documented inline
- [x] `app/tests/unit/application/test_auth_service.py` — 30 new tests covering login, refresh, logout, change_password, register (all with mocked repos)
- [x] `app/tests/unit/core/test_auth_endpoints.py` — 24 new tests covering HTTP contract, cookie behavior, error format, tenant isolation, CurrentUser properties

### Test results: **249 / 249 passing, 0 warnings**
Previously: 198. New tests: +51.

---

### ✅ Milestone 3 — Database Model Foundation

Status: ✅ COMPLETE

Previous milestones:
- **Milestone 2 — Backend Foundation** ✅ COMPLETE — 2026-07-28
- **Milestone 1b — Repository Skeleton** ✅ COMPLETE — 2026-07-28
- **REST API Specification v2.0** ✅ COMPLETE — 2026-07-28
- **Database Schema v2.0** ✅ COMPLETE — 2026-07-28
- **Repository & Coding Standards v1.0** ✅ COMPLETE — 2026-07-28
- **Technical Architecture v2.0 + ADRs** ✅ COMPLETE — 2026-07-28
- **User Stories v1.0** ✅ COMPLETE — 2026-07-28
- **PRD v1.0** ✅ COMPLETE — 2026-07-28
- **Milestone 1 — Foundation** ✅ COMPLETE — 2026-07-28

---

## Completed Modules

### ✅ Milestone 1 — Foundation

#### Repository & Infrastructure
- [x] Full monorepo directory structure initialized
- [x] `docker-compose.yml` — postgres, redis, minio, mailhog, api, worker, web, nginx
- [x] `.env.example` — all environment variables documented
- [x] `infra/docker/postgres/init.sql` — UUID, trigram extensions
- [x] `infra/nginx/nginx.dev.conf` — development reverse proxy

#### Backend — Core (`app/core/`)
- [x] `config.py` — Pydantic Settings v2, all env vars, production validation
- [x] `logging.py` — structlog structured logging, sensitive field redaction
- [x] `errors.py` — typed domain exceptions + FastAPI exception handlers
- [x] `security.py` — bcrypt passwords, JWT access/refresh, CSRF tokens, cookie helpers
- [x] `permissions.py` — UserRole enum, Permission enum, ROLE_PERMISSIONS map, helper functions
- [x] `pagination.py` — PaginationParams, Page[T] generic model
- [x] `dependencies.py` — FastAPI deps: DB session, current user, CSRF, permission factories

#### Backend — Domain (`app/domain/`)
- [x] `enums/rfq.py` — RFQStatus with lifecycle transition rules
- [x] `enums/quote.py` — QuoteStatus with lifecycle transition rules
- [x] `enums/order.py` — OrderStatus with lifecycle transition rules
- [x] `enums/product.py` — ProductVisibility, ProductStatus
- [x] `enums/inventory.py` — ManagedInventoryStatus
- [x] `enums/document.py` — DocumentType, DocumentStatus
- [x] `enums/common.py` — Currency, Language, NotificationChannel

#### Backend — Infrastructure (`app/infrastructure/`)
- [x] `database/session.py` — async SQLAlchemy engine + session factory + FastAPI dep
- [x] `database/base.py` — DeclarativeBase, TimestampMixin, UUIDPrimaryKeyMixin, SoftDeleteMixin
- [x] `database/models/organization.py` — Organization, OrganizationSite
- [x] `database/models/user.py` — User, UserSession
- [x] `database/models/audit.py` — AuditLog (immutable)
- [x] `database/models/product.py` — ProductCategory, Product, ProductDocument
- [x] `database/models/rfq.py` — RFQ, RFQItem, RFQDocument
- [x] `database/models/quote.py` — Quote, QuoteItem, QuoteDocument
- [x] `database/models/order.py` — Order, OrderItem, OrderEvent
- [x] `database/models/compliance.py` — ComplianceDocument
- [x] `database/models/crm.py` — CRMActivity
- [x] `database/models/notification.py` — Notification
- [x] `database/repositories/base.py` — Generic BaseRepository[T]
- [x] `database/repositories/user_repository.py` — UserRepository, UserSessionRepository
- [x] `database/repositories/audit_repository.py` — AuditRepository

#### Backend — Application (`app/application/`)
- [x] `services/auth_service.py` — login, refresh, logout, logout_all, register_user

#### Backend — Interfaces (`app/interfaces/`)
- [x] `schemas/auth.py` — LoginRequest, TokenResponse, UserPublicSchema, MeResponse, RegisterRequest
- [x] `routers/auth.py` — login, refresh, logout, /me, register endpoints
- [x] `routers/health.py` — /health, /ready endpoints

#### Backend — Entry Point
- [x] `app/main.py` — FastAPI app with middleware, CORS, error handlers, routers

#### Alembic
- [x] `alembic/env.py` — async-compatible migration environment
- [x] `alembic/versions/0001_initial_schema.py` — complete initial schema migration

#### Tests
- [x] `tests/unit/domain/test_rfq_status.py` — RFQ/Quote/Order lifecycle transitions
- [x] `tests/unit/domain/test_permissions.py` — RBAC permission coverage incl. cost data protection
- [x] `tests/unit/domain/test_security.py` — Password hashing, JWT tokens, CSRF

#### Frontend — Foundation
- [x] `package.json` — all dependencies defined
- [x] `tsconfig.json` — strict TypeScript config
- [x] `next.config.ts` — security headers, image domains, API proxy rewrite
- [x] `tailwind.config.ts` — IDS SupplyOS design tokens
- [x] `src/styles/globals.css` — base styles, design system utilities
- [x] `src/app/layout.tsx` — root layout with providers
- [x] `src/components/layout/Providers.tsx` — QueryClient, ThemeProvider, AuthProvider
- [x] `src/lib/constants.ts` — all constants, query keys, labels
- [x] `src/lib/api/client.ts` — axios client with CSRF, request ID, 401 refresh
- [x] `src/lib/auth/types.ts` — TypeScript auth types
- [x] `src/lib/auth/auth-context.tsx` — AuthProvider, useAuth hook, usePermission hook

#### Documentation
- [x] `README.md`
- [x] `.env.example`
- [x] `docs/PRD.md` — Full Product Requirements Document (v1.0)
- [x] `docs/USER_STORIES.md` — 60 user stories across 12 modules with acceptance criteria (v1.0)
- [x] `docs/ARCHITECTURE.md` — Full technical architecture v2.0 (16 sections)
- [x] `docs/ADR/ADR-001-monorepo.md`
- [x] `docs/ADR/ADR-002-fastapi-nextjs-stack.md`
- [x] `docs/ADR/ADR-003-modular-monolith.md`
- [x] `docs/ADR/ADR-004-postgresql-primary-database.md`
- [x] `docs/ADR/ADR-005-rest-api.md`
- [x] `docs/ADR/ADR-006-ai-human-in-the-loop.md`
- [x] `docs/REPO_STANDARDS.md` — Repository structure, coding standards, AI session protocol (v1.0)
- [x] `docs/DATABASE.md` — Production database schema v2.0 — 40+ tables, full column specs, indexes, tenant isolation, audit, migrations, seed data, retention (v2.0)
- [x] `docs/API.md` — REST API specification v2.0 — 23 sections, 80+ endpoints, full request/response schemas, authorization matrix, idempotency rules (v2.0)
- [x] `docs/SECURITY.md` — Security model v2.0 — 14 sections, RBAC matrix, tenant isolation, file security, AI security, secrets, audit, privacy, checklists
- [x] `docs/ERROR_HANDLING.md` — Error handling standards v1.0 — 9 sections, complete error code registry, validation format, frontend display rules
- [x] `docs/LOGGING_OBSERVABILITY.md` — Logging & observability v1.0 — 10 sections, structured logging, correlation IDs, health checks, metrics, alerting, Sentry/OTel
- [x] `docs/DEPLOYMENT.md` — Deployment guide v2.0 — 8 sections, local Docker Compose, production strategy, CI/CD, migrations, backup/restore, scaling, runbook
- [x] `docs/UI_UX.md` — UI/UX specification v2.0 — 20 sections, design system, component library, navigation IA, dashboard patterns, status badges, accessibility, mobile UX, RTL plan
- [x] `docs/FRONTEND_PLAN.md` — Frontend plan v1.0 — 8 sections, 30+ routes, 9 user flows, 21-component inventory, data requirements, permission rules, implementation order

### ✅ Milestone 3 — Database Model Foundation

#### Files added/modified

**Models & infrastructure:**
- [x] `apps/api/app/infrastructure/database/base.py` — Enhanced with `UserTrackingMixin` (created_by/updated_by UUID columns), improved docstrings for all mixins; no breaking changes to existing mixins
- [x] `apps/api/app/infrastructure/database/models/brand.py` — New `Brand` ORM model (from DATABASE.md migration plan 0002); uses `UUIDPrimaryKeyMixin`, `TimestampMixin`, `UserTrackingMixin`
- [x] `apps/api/app/infrastructure/database/models/__init__.py` — Added `Brand` import (Alembic discovery); improved import ordering with comments
- [x] `apps/api/app/infrastructure/database/repositories/organization_repository.py` — New `OrganizationRepository` + `OrganizationSiteRepository`; both implement `get_by_id_for_org` (tenant-scoped) + unscoped variants; unique slug/tax_id existence checks

**Migrations:**
- [x] `apps/api/alembic/versions/0002_add_brands_table.py` — Adds `brands` table with all columns, constraints, indexes; down_revision=0001; complete `downgrade()` implemented

**Seed scripts:**
- [x] `infra/scripts/seed_admin.py` — Production-safe admin seed; reads ALL credentials from environment variables; idempotent (skips if IDS tenant exists); validates password policy before hashing; creates audit_log entry on creation

**Tests:**
- [x] `apps/api/app/tests/unit/core/test_models.py` — 47 new unit tests covering: all 4 mixins (UUIDPrimaryKey, Timestamp, UserTracking, SoftDelete), all 6 core models (Organization, OrganizationSite, User, UserSession, AuditLog, Brand), Base.metadata table/column validation

**Integration test stubs:**
- [x] `apps/api/app/tests/integration/test_migrations.py` — 6 skip-marked migration validation tests with precise TODO comments

#### Test results: **198 / 198 passing, 0 warnings**

### ✅ Milestone 2 — Backend Foundation

#### Files updated
- [x] `apps/api/app/main.py` — Fixed `NameError` in route logging; added `root_router` import; improved lifespan logging
- [x] `apps/api/app/interfaces/routers/health.py` — Added `/api/v1/health` + `/api/v1/ready` versioned endpoints; shared `_health_response()` and `_readiness_response()` handler functions; added `root_router` (no prefix) + `router` (versioned); added `environment` and `version` fields
- [x] `apps/api/app/infrastructure/database/session.py` — Added `_build_engine()` factory; `NullPool` for dev/test; `QueuePool` for production; added `create_test_session_factory()` helper for integration tests
- [x] `apps/api/app/core/errors.py` — Fixed Starlette deprecation: `HTTP_422_UNPROCESSABLE_ENTITY` → `422` literal
- [x] `apps/api/pyproject.toml` — Added `asyncio_default_fixture_loop_scope = "function"`; split `[tool.ruff]` into `[tool.ruff]` + `[tool.ruff.lint]`; added `python-slugify` to dev extras
- [x] `apps/api/app/tests/conftest.py` — Full rewrite: `api_client` (no DB), `db_session` (rolled-back), `api_client_with_db` fixtures; proper env var setup at top

#### New test files (92 new tests)
- [x] `apps/api/app/tests/unit/core/test_health.py` — 21 tests: root + versioned health/ready endpoints, X-Request-ID propagation
- [x] `apps/api/app/tests/unit/core/test_error_format.py` — 14 tests: error envelope shape, validation error format, request_id propagation, sensitive data exclusion
- [x] `apps/api/app/tests/unit/core/test_config.py` — 18 tests: defaults, derived properties, allowed_origins parser, production validation, singleton
- [x] `apps/api/app/tests/unit/core/test_logging.py` — 17 tests: sensitive field redaction (10 fields), configure_logging idempotency, get_logger
- [x] `apps/api/app/tests/unit/core/test_pagination.py` — 14 tests: Page[T] model, total_pages, has_next/has_prev, paginate(), PaginationParams
- [x] `apps/api/app/tests/unit/core/test_database_session.py` — 8 tests: engine config, session factory, test session factory, async generator check

#### Test results: **151 / 151 passing, 0 warnings**

### ✅ Milestone 1b — Repository Skeleton

#### Root-level files added/updated
- [x] `.gitignore` — Python, Node, IDE, secrets, Docker, log files
- [x] `README.md` — Updated with full quick-start, service URLs, seed accounts, Makefile reference
- [x] `Makefile` — 30+ dev commands: `make infra`, `make api`, `make migrate`, `make test-unit`, `make lint`, `make seed`, `make generate-client`, etc.
- [x] `pnpm-workspace.yaml` — Monorepo workspace config linking `apps/web` + `packages/*`
- [x] `docker-compose.yml` — Updated: added `minio-init` service for bucket auto-creation; fixed nginx `profiles`

#### Infrastructure (`infra/`)
- [x] `infra/scripts/create_buckets.sh` — MinIO bucket initialisation (ids-documents, ids-products, ids-exports)
- [x] `infra/scripts/seed_dev.py` — Full dev seed: IDS org, 6 IDS users, demo org, 5 customer users, 5 categories, 10 products, 4 compliance docs
- [x] `infra/scripts/rotate_secrets.sh` — Secret rotation helper (generates `APP_SECRET_KEY`, `JWT_SECRET_KEY`, DB password)
- [x] `infra/nginx/nginx.prod.conf` — Full production Nginx config (TLS, rate limiting, security headers)

#### Packages (`packages/`)
- [x] `packages/generated-api-client/package.json` — OpenAPI TS client package stub
- [x] `packages/generated-api-client/src/.gitkeep` — Directory placeholder with instructions
- [x] `packages/shared-docs/README.md` — Shared docs assets directory

#### Backend stubs (`apps/api/app/`)
- [x] `app/tests/conftest.py` — Shared fixtures: settings override, unit test data, db_session, api_client
- [x] `app/tests/fixtures/users.py` — Factory Boy UserFactory
- [x] `app/tests/fixtures/organizations.py` — Factory Boy OrganizationFactory
- [x] `app/tests/integration/test_tenant_isolation.py` — 6 integration test stubs (skip-marked, TODO comments)
- [x] `app/tests/integration/test_quote_internal_data.py` — 3 integration test stubs for cost field protection
- [x] `app/tests/integration/test_auth_flows.py` — 6 auth integration test stubs
- [x] `app/infrastructure/celery/celery_app.py` — Celery app factory: queues, routes, Beat schedule
- [x] `app/infrastructure/celery/tasks/compliance.py` — `check_expiry` task stub
- [x] `app/infrastructure/celery/tasks/quotes.py` — `expire_stale` task stub
- [x] `app/infrastructure/celery/tasks/{email,notifications,files,ai}.py` — Task stubs
- [x] `app/infrastructure/storage/protocols.py` — `StorageAdapter` Protocol
- [x] `app/infrastructure/storage/s3.py` — `S3StorageAdapter` stub
- [x] `app/infrastructure/email/protocols.py` — `EmailAdapter` Protocol
- [x] `app/infrastructure/email/smtp.py` — `SMTPEmailAdapter` stub
- [x] `app/infrastructure/ai/protocols.py` — `AIProvider` Protocol + result dataclasses
- [x] `app/infrastructure/ai/mock.py` — `MockAIProvider` (deterministic, for tests)
- [x] All missing `__init__.py` stubs for new directories

#### Frontend stubs (`apps/web/src/`)
- [x] `app/(auth)/layout.tsx` — Auth shell layout (centered, logo, no sidebar)
- [x] `app/(auth)/auth/login/page.tsx` — Login page placeholder
- [x] `app/(auth)/auth/forgot-password/page.tsx` — Placeholder
- [x] `app/(auth)/auth/reset-password/page.tsx` — Placeholder
- [x] `app/(portal)/layout.tsx` — Auth guard + role-aware AppShell selector
- [x] `app/(portal)/dashboard/page.tsx` — Dashboard placeholder (role-aware shell)
- [x] All portal pages stubs: catalogue, rfqs, quotes, orders, compliance, crm, profile, managed-inventory, all admin pages
- [x] All `[id]` dynamic route stubs
- [x] `app/not-found.tsx` — Global 404 page
- [x] `src/features/{auth,catalogue,rfq,quotes,orders,compliance,crm,dashboard,admin,notifications,files}/index.ts` — Feature module stubs
- [x] `src/hooks/{useCurrentUser,usePermission,usePagination,useToast,useFileUpload,useDebounce,useConfirm,useDownload}.ts` — Hook stubs
- [x] `src/types/index.ts` — Type re-exports stub
- [x] `postcss.config.js` — PostCSS config for Tailwind
- [x] `.eslintrc.json` — ESLint config (next/core-web-vitals + typescript)
- [x] `.prettierrc.json` — Prettier config with tailwind plugin
- [x] `docs/ARCHITECTURE.md`
- [x] `docs/DATABASE.md`
- [x] `docs/SECURITY.md`
- [x] `docs/API.md`
- [x] `docs/UI_UX.md`
- [x] `docs/DEPLOYMENT.md`
- [x] `docs/PROJECT_MEMORY.md`
- [x] `docs/CHANGELOG_AI.md`

---

## Milestone 1b — Repository Skeleton Key Decisions

| Decision | Rationale |
|---|---|
| `minio-init` as a separate Docker Compose service | One-time bucket creation on first `docker compose up` — no manual `make buckets` needed in full Docker mode |
| `seed_dev.py` creates compliance docs with real expiry dates | "Expiring in 25 days" and "already expired" documents verify the compliance alert logic visually without waiting |
| Celery `celery_app.py` as the task registry even before tasks are implemented | `make worker` can start immediately; `celery_app.py` with empty tasks lists is valid and testable |
| `(portal)/layout.tsx` is `"use client"` with `useRouter` redirect | Server-side auth check via cookies is preferred in V2; client-side redirect is sufficient for MVP |
| All integration tests are `skip`-marked with `TODO` comments | Tests exist as specification from day one; they will un-skip as each milestone implements the feature |
| `MockAIProvider` as deterministic fake | Enables AI-path code to be tested in CI without an API key or external service |
| `useHook()` stubs throw `Error` not return `undefined` | Forces developers to implement the hook before using it; `undefined` returns can silently pass type checks |
| `not-found.tsx` as a global 404 | Next.js App Router uses this file for all unmatched routes; brand-consistent error page from day one |

## Frontend Plan — Key Decisions (v1.0)

| Decision | Rationale |
|---|---|
| Single `(portal)/layout.tsx` routes both IDS and customer | One auth guard, one session check, role determines which `AppShell` variant to render |
| Dashboard uses same `/dashboard` path with server-side variant selection | No separate `/admin/dashboard` vs `/dashboard` — the page.tsx branches on role, consistent with API's single dashboard endpoint |
| `/admin/accounts` (not `/admin/organizations`) | "Accounts" is more intuitive to IDS sales staff than "Organizations"; maps to the same API endpoint |
| Route guards render 403 page (not redirect) for internal-only routes | Customer can see the URL exists but cannot access it — cleaner UX than silent redirect |
| `ProductSearch` as standalone component used in both RFQ and Quote forms | Prevents duplicating catalogue search logic in two features |
| `QuoteLineTable` (read-only) separate from `QuoteLineEditor` (write) | Read view (customer quote detail, IDS detail) uses the table; write view (IDS quote creation) uses the editor |
| `showInternalFields` prop controls cost/margin visibility in `QuoteLineTable` | Structural prop prevents any risk of accidental rendering — must be explicitly set to `true`, never defaults |
| `StatusTimeline` supports all 4 domains with `showInternalEvents` prop | One component for RFQ, Quote, Order, Compliance timelines — `showInternalEvents=false` for customer |
| `useConfirm` as an imperative hook | Avoids threading `open` state through parent components for every confirmation — returns a Promise |
| Query key constants extended in `QUERY_KEYS` | Pre-defined keys prevent typos and enable precise cache invalidation without searching for string matches |
| Implementation order matches backend milestones | Frontend and backend are developed in sync — no frontend page blocked waiting for API that doesn't exist yet |

---

## UI/UX — Key Decisions (v2.0)

| Decision | Rationale |
|---|---|
| Customer portal uses top nav (not sidebar) | Customers have 4–5 modules; sidebar would waste space and feel bureaucratic. Top nav is simpler and gives more horizontal width. |
| IDS internal portal uses sidebar with icon-only collapse | IDS power users navigate frequently across 8+ modules; sidebar is faster than top nav for this. Icon collapse saves space without hiding navigation. |
| Bottom tab bar on mobile for IDS internal (4 tabs max) | Thumb-accessible navigation on small screens; sidebar drawer is harder to use one-handed on a factory floor. |
| Separate dashboard variants per role group | CUSTOMER_HSE sees compliance first; CUSTOMER_APPROVER sees quotes first; IDS_SALES sees open RFQs first. One GET /dashboard returns the right data per role. |
| `font-mono` for reference numbers | RFQ-2026-001847 must be unambiguous — monospace prevents 0/O and 1/l confusion. Also applies to currency amounts with `tabular-nums`. |
| Split-panel detail pages (60/40) | Desktop users need to see line items AND actions simultaneously. On mobile, right panel stacks above (actions first). |
| RFQ form is a single long page (not wizard) | Industrial procurement requires reviewing all items together. Wizards lose state and increase accidental back-navigation errors. |
| `SameSite: Lax` only — all animations respect `prefers-reduced-motion` | Factory users work in varied lighting and may have vestibular conditions. Opt-out via media query is mandatory. |
| CSS Logical Properties from day one | RTL Arabic support in V2 requires logical properties. Physical properties (`margin-left`) would need a full codebase rewrite. |
| No hardcoded French strings anywhere | Translation keys required even in MVP. This prevents a painful refactor when Arabic or English support is added. |
| Status badges always include text, never colour alone | Colour-blind accessibility + users who print in greyscale + compliance officers who screenshot for reports. |
| PermissionGate renders null, not disabled | A hidden action doesn't prompt curiosity or confusion. Disabled actions require explanation; null is self-evident for the user's role. |

---

## Security, Ops & Deployment — Key Decisions

| Decision | Rationale |
|---|---|
| `SameSite: Lax` over `Strict` | Allows quote acceptance links in email notifications to work — Strict blocks cross-site navigations |
| SHA-256 hash for refresh token storage | DB compromise does not expose usable tokens; constant-time comparison prevents timing attacks |
| CSRF only for cookie-auth writes, not Bearer | API clients use Bearer and manage their own CSRF; double-enforcement would block legitimate API use |
| `_drop_sensitive_fields` as a structlog processor | Automatic, cannot be forgotten; runs before every log entry regardless of developer care |
| No raw stack traces in production error responses | Prevents information leakage; Sentry captures full traces separately with PII scrubbing |
| `request_id` passed to Celery tasks | Enables correlation of async task logs back to the originating HTTP request |
| Health check never returns 500 | Liveness 500 causes container restarts; transient DB hiccup should not cause restart loop |
| Audit log has no FK constraints | Log must survive deletion of referenced users and orgs — regulatory requirement |
| 3-step backward-compatible migration for column removal | Prevents zero-downtime deployment failures when old app reads removed column |
| Pre-migration backup mandatory | Explicit runbook step — cannot be skipped; backup exists before any destructive schema change |
| bcrypt cost 12 | ~300ms on modern hardware — balanced between user experience and brute-force resistance |
| Sentry `send_default_pii=False` | Prevents email addresses and IP addresses from being auto-captured in Sentry traces |
| Stage 1 / Stage 2 / Stage 3 scaling plan | Avoids premature optimization — MVP runs on a single server; architecture allows horizontal scale when needed |

---

## API Specification — Key Decisions (v2.0)

| Decision | Rationale |
|---|---|
| Status transitions via dedicated sub-resource endpoints | `POST /quotes/{id}/accept` not `PATCH` — unambiguous permissions, audit, and notifications per action |
| `POST /api/v1/files/upload` decoupled from domain endpoints | Upload returns `file_object_id`; domain endpoints reference it — enables retry without re-uploading |
| Presigned URLs for downloads (never stream through API) | MinIO/S3 serves file directly — reduces API server load; 15-min expiry enforced |
| Dual schema strategy at serialisation layer | `QuoteCustomerSchema` vs `QuoteInternalSchema` — cost/margin exclusion structural, not conditional |
| `GET /dashboard` returns role-aware shape | One endpoint, server selects view by role — avoids frontend needing multiple dashboard endpoints |
| `GET /api/v1/notifications/unread-count` separate endpoint | Lightweight polling for nav badge — avoids fetching full notification list on every page load |
| AI endpoints require human confirmation sub-calls | `POST /ai/rfq/extract/{id}/accept` — AI output never auto-persists; human action always required |
| Quote `reorder` creates a draft RFQ, not a new quote | Preserves the standard RFQ → quote → order workflow; customer must submit the draft |
| `POST /quotes/{id}/return-to-draft` | Approval workflow is non-destructive — manager can send quote back for revision without cancelling it |
| CRM endpoints return 403 to all customer roles | No content negotiation — customer roles simply cannot reach CRM data at the route layer |
| `IDEMPOTENCY_KEY_CONFLICT` as a distinct error code | Different body + same key is a caller bug — distinct from `ALREADY_EXISTS` |

---

## Database Schema — Key Decisions (v2.0)

| Decision | Rationale |
|---|---|
| `brands` normalised as a separate table | Avoids string duplication; enables brand-level filtering and display; future brand portal |
| `file_objects` as a central file metadata table | Single source of truth for all uploaded files; all document tables FK to `file_objects` instead of storing raw paths |
| `product_specs` as normalised key-value rows | Enables faceted search indexing; supplements `products.attributes` JSONB for indexable dimensions |
| `suppliers` + `supplier_products` added | IDS supply chain management; enables cost-based pricing in quotes; all INTERNAL ONLY |
| `price_lists` + `customer_prices` added | Supports differentiated customer pricing for quote pre-population; INTERNAL ONLY |
| `document_chunks` with `organization_id` | Tenant isolation in vector similarity queries is enforced at the column level, not application logic |
| `document_chunks.embedding` as `vector(1536)` | OpenAI `text-embedding-3-small` dimensionality; pgvector ivfflat index for ANN search |
| `compliance_events` as separate immutable log | Separates compliance lifecycle events from document metadata; enables 7-year event trail |
| `customer_assets` table | Enables asset-linked compliance documents; supports future IoT and inspection scheduling |
| `managed_inventory_contracts` separate from sites | A contract may span multiple sites or be at org level; loose coupling avoids rigidity |
| `replenishment_orders` links managed inventory to RFQs | Preserves the human-in-the-loop: system creates draft RFQ, customer submits it |
| `integration_events` with idempotency key | Prevents duplicate ERP/WhatsApp sends on Celery retry; self-contained retry state |
| `ai_interactions.input_hash` not raw input | Privacy and cost: SHA-256 hash enables deduplication without storing potentially sensitive prompts |
| `order_events` has no `updated_at` | Immutable — rows are never modified after creation |
| `audit_logs` has no FK constraints | Log must survive deletion of the entities it references |
| Migration sequence pre-planned (0001–0010) | Prevents unplanned schema conflicts as V2 features are added |
| Nightly purge jobs defined | `user_sessions`, `notifications`, expired quotes, expired compliance docs — daily at 02:00 |

---

## Repository Standards — Key Rules (v1.0)

| Rule | Enforcement |
|---|---|
| Every folder has a single documented responsibility | `REPO_STANDARDS.md` §2–3 |
| Routers never contain business logic | Code review + architecture test (future) |
| Services never import FastAPI | mypy strict + manual review |
| Repositories are the only DB access layer | Code review |
| Customer schemas exclude 8 sensitive fields | Integration test `test_quote_internal_data.py` |
| `src/types/api.d.ts` is auto-generated, never manually edited | CI: regenerate and diff |
| All QUERY_KEYS in `constants.ts` only | ESLint custom rule (future) |
| No duplicate utilities across layers | Pre-implementation inspection protocol |
| AI sessions update PROJECT_MEMORY.md before reporting done | AI Session Protocol §14 |
| Status transitions only via sub-resource endpoints | API Standards §8 |
| Sensitive fields never logged | structlog `_drop_sensitive_fields` processor |
| `NUMERIC(18,4)` for all monetary values | Database Standards §9 |
| Each migration = one schema change + both upgrade/downgrade | Database Standards §9 |

---

## Architecture — Key Decisions (v2.0)

| Decision | Rationale |
|---|---|
| Modular monolith (not microservices) | 2–5 person team; MVP scale; Clean Architecture boundaries allow future extraction |
| Status transitions via sub-resource endpoints | `POST /quotes/{id}/accept` — explicit permission, explicit audit, no PATCH status ambiguity |
| Celery queues separated by type | ai/email/files/scheduled queues — isolated scaling, isolated failure, isolated time limits |
| AI drafts enter at `draft` status, never `pending_approval` | Human must still proceed through approval workflow even for AI-generated quotes |
| Pre-signed URLs for file downloads | MinIO/S3 serves files directly — reduces API load, time-limited access (15 min) |
| Storage key includes `organization_id` | Physical isolation of tenant files in object storage — not only logical |
| Backward-compatible migrations only | New column → migrate data → drop old (3 steps) — enables zero-downtime deploy |
| Status transitions tested as domain unit tests | `RFQStatus.can_transition_to()` tested without DB — fast, isolated |
| Audit log is append-only, never deleted | Commercial and regulatory requirement; 5-year minimum retention |
| pgvector (V2) on existing PostgreSQL | No new vector DB service for initial AI; migrate to Weaviate only if scale demands |
| `FEATURE_AI_ENABLED` flag | AI is opt-in; platform operates without AI; testing does not require AI provider |

---

## User Stories — Key Decisions (v1.0)

| Decision | Rationale |
|---|---|
| 8 persona profiles instead of PRD's 5 | Added IDS Warehouse (Amine) and IDS Engineer (Yasmine) as distinct personas — they have different workflows and were underspecified |
| Factory General Manager → `CUSTOMER_APPROVER` | Mapped correctly: GMDs and finance directors approve quotes, they don't submit RFQs. Role is `CUSTOMER_APPROVER` in the system |
| 60 stories, 40 MVP | Exceeds 40-story minimum; all MVP stories are implementation-ready with specific, testable acceptance criteria |
| Internal notes explicitly tested at API level | US-RFQ-06 and US-QUOT-01 both specify that internal notes are "never returned in customer-facing API responses — tested at the API level" — carries the security requirement into story-level ACs |
| RFQ cancellation: different rules by status | US-RFQ-04 correctly restricts customer cancellation in `in_review` — they cannot cancel once IDS is working on it |
| Quote expiry is system-automated | US-QUOT-06 is written from System actor perspective with a background job — aligns with Celery architecture |
| Reorder never auto-submits | US-INV-02 and US-AI-04 both explicitly state the system creates a draft RFQ only; customer must review and submit — human-in-the-loop principle |
| AI stories all V2 with mandatory human review ACs | Every AI story includes an AC that prevents the AI from finalizing, auto-submitting, or bypassing the existing workflow |

---

## PRD — Key Decisions (v1.0)

| Decision | Rationale |
|---|---|
| MVP is NOT public e-commerce | Most products are quote-based; B2B relationship model is the IDS differentiator |
| Compliance module is in MVP scope | Primary retention driver and future recurring revenue; high customer pain point |
| CRM activity is in MVP scope | Sales visibility is critical from day one; data quality degrades if added later |
| AI is human-in-the-loop only | No AI finalizes quotes, approves terms, or makes safety decisions autonomously |
| Managed inventory is V2 | Requires inventory data and contract structure not available at MVP |
| Public catalogue is V2 | Customer-authenticated access is the correct model; public pages follow after validation |
| French-first, i18n-ready | All customer users are French-speaking; Arabic support in architecture from day one |
| Approval threshold for quotes | Configurable — ensures IDS_MANAGER reviews high-value deals before they reach customers |
| Quote acceptance is auditable | Timestamped, IP-logged acceptance creates legal binding record |
| 4-phase release plan | Foundation → MVP Core → Internal Launch → V2 AI → V3 Scale |

---

## Key Architectural Decisions

| Decision | Rationale |
|---|---|
| UUID PKs everywhere | No enumerable IDs, distributed-safe |
| NUMERIC for money | Float arithmetic unsuitable for financial data |
| Status state machines in domain | Centralized, testable transition rules |
| `quote:read:internal` permission | Hard guard against cost/margin leaking to customers |
| httpOnly cookie + CSRF | Prevents XSS token theft in browsers |
| Refresh token hashed in DB | Rotation + revocation without exposing tokens |
| Provider-agnostic AI abstraction | No vendor lock-in, human-review required for commercial/safety outputs |
| Clean Architecture layers | Testable services, swappable infrastructure |
| Celery + Redis background jobs | Non-blocking AI, email, file processing |

---

## Existing Commands

```bash
# Start infrastructure
docker compose up -d postgres redis minio mailhog

# Backend dev server
cd apps/api && uvicorn app.main:app --reload --port 8000

# Run migrations
cd apps/api && alembic upgrade head

# Run unit tests (no DB required)
cd apps/api && pytest app/tests/unit -m unit -v

# Frontend dev
cd apps/web && pnpm dev
```

---

## Known Limitations (Milestone 1)

1. **No Celery app file yet** — `app/infrastructure/celery/` directory not created; worker container will fail until Milestone 5 (background jobs)
2. **Frontend Toaster** is a stub — full shadcn/ui component integration in UI milestone
3. **Tailwind `tailwindcss-animate` plugin** referenced in config — add to package.json when running `pnpm install`
4. **OpenAPI TS client not generated yet** — `packages/generated-api-client/` is empty; run `pnpm generate:api` after API is running
5. **No integration tests** — unit tests pass without DB; integration tests require running containers
6. **AI service abstraction** — interface defined but implementation deferred to AI milestone
7. **Organization router, product router, RFQ/quote/order routers** — planned for next milestones
8. **i18n** — constants defined in French but no i18n library integrated yet (next.js i18n or react-i18next)

---

## Database Foundation — Key Decisions (Milestone 3)

| Decision | Rationale |
|---|---|
| Roles/permissions NOT added as DB tables | The existing `users.role` VARCHAR column + `app/core/permissions.py` code-level RBAC is the enforcement mechanism. Adding a separate `roles`/`permissions`/`user_roles` DB table would duplicate this and require keeping two systems in sync. If a future admin UI needs to display roles, it reads from the `UserRole` enum. If per-user custom permissions are needed in V3, a `user_permission_overrides` table can be added then. |
| `UserTrackingMixin` has no FK constraint on created_by/updated_by | The referenced user may be anonymised or deleted while the business record must be retained. FK would block deletion or cascade nullify the audit trail. |
| `Brand` model added in migration 0002 | DATABASE.md specified `brands` as the first migration extension (migration 0002: add brands table). It normalises the `products.brand` VARCHAR column that will be wired as `brand_id` FK in migration 0003. |
| `seed_admin.py` separate from `seed_dev.py` | `seed_dev.py` is development-only with hardcoded dev password. `seed_admin.py` is production-safe: reads secrets from env, validates password policy, idempotent, creates audit log entry. |
| `OrganizationRepository.get_by_id_for_org` naming convention | Matches REPO_STANDARDS.md §9 — the scoped method name makes tenant isolation visible at call sites. |
| 21 tables in Base.metadata (includes future models from Milestone 1) | All models from the initial schema migration (0001) are already defined as ORM models and registered in `models/__init__.py`. The `brands` table (0002) is now also included. |

## Backend Foundation — Key Decisions (Milestone 2)

| Decision | Rationale |
|---|---|
| `root_router` + `router` in health.py | `/health` must exist at root for Nginx/Docker; `/api/v1/health` needed for API clients. Shared handler functions avoid duplication. |
| `_build_engine()` factory function | Separates engine creation from module-level assignment; allows tests to call it with a test URL without affecting the module singleton |
| `NullPool` in development+test, `QueuePool` in production | NullPool prevents connection leaks between test cases; QueuePool reuses connections in production for performance |
| `create_test_session_factory()` helper | Integration tests need their own engine/factory separate from the app's singleton; prevents test-to-test interference |
| `conftest.py` `api_client` raises `NotImplementedError` on DB | Forces test authors to use `api_client_with_db` explicitly for DB-touching tests; prevents silent integration tests masquerading as unit tests |
| Mini FastAPI app in validation/error format tests | Avoids DB dependency in tests that only care about Pydantic validation error format; tests the error handler directly without auth router complexity |
| `422` literal instead of `HTTP_422_UNPROCESSABLE_ENTITY` | The Starlette constant was deprecated in favour of `HTTP_422_UNPROCESSABLE_CONTENT`; using the literal `422` avoids the deprecation warning without introducing the new constant prematurely |
| `asyncio_default_fixture_loop_scope = "function"` in pytest config | Silences `pytest-asyncio` warning about unset default; `function` scope is safest for avoiding state leakage between async tests |

## Existing Commands (Updated)

```bash
# Infrastructure
make infra              # Start postgres + redis + minio + mailhog
make infra-down         # Stop all containers
make status             # Show container status

# Backend
make api-setup          # Create .venv and install Python deps
make migrate            # Apply all Alembic migrations
make migrate-create MSG="add_field_x"  # Create new migration
make seed               # Seed dev database
make api                # Start FastAPI dev server (port 8000)
make worker             # Start Celery worker

# Frontend
make web-setup          # Install frontend deps (pnpm install)
make web                # Start Next.js dev server (port 3000)
make generate-client    # Regenerate TypeScript API client

# Tests
make test-unit          # Unit tests (no DB required) — 59 passing
make test-integration   # Integration tests (requires DB)

# Quality
make lint               # ruff + eslint
make fmt                # ruff format + prettier
make type-check         # mypy + tsc

# Full stack
make up                 # docker compose up --build
make down               # docker compose down
```

## Next Recommended Steps (Milestone 2)

> Pre-work: All sessions must read `docs/REPO_STANDARDS.md` before any implementation.

1. **Organizations & Users API** — CRUD for organizations, sites, users with tenant isolation; add `organization_repository.py`, `user_service.py`, `organizations.py` router + schema
2. **Product Catalogue API** — categories, products, product documents with visibility rules; dual schemas `ProductPublicSchema` / `ProductInternalSchema`
3. **Frontend: Auth pages** — login page (`app/(auth)/auth/login/page.tsx`), portal layout auth guard (`app/(portal)/layout.tsx`)
4. **Frontend: Layout components** — `Sidebar.tsx`, `TopNav.tsx`, `PortalShell.tsx`, role-aware navigation
5. **Frontend: Shared components** — `DataTable.tsx`, `StatusBadge.tsx`, `FilterBar.tsx`, `PermissionGate.tsx`
6. **Integration tests** — `test_tenant_isolation.py`, `test_quote_internal_data.py` (mandatory before quote feature)
7. **Celery app** — `infrastructure/celery/celery_app.py` + task skeleton files

---

## PRD Document Reference

`docs/PRD.md` — v1.0 — 2026-07-28  
15 sections covering: product overview, business context, 5 user personas, 10 business goals, MVP scope (11 modules), out-of-scope items, functional requirements (70+ FRs), NFRs, data requirements, AI requirements, compliance/security, success metrics, risks/assumptions, and 4-phase release plan.
