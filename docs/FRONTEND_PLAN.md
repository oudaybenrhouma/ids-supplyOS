# IDS SupplyOS — Frontend Plan

> **Version:** 1.0
> **Status:** Authoritative — all frontend implementation must reference this document
> **Created:** 2026-07-28
> **Last Updated:** 2026-07-28
> **Stack:** Next.js 14 App Router · TypeScript · Tailwind CSS · shadcn/ui · TanStack Query · React Hook Form · Zod

---

## Table of Contents

1. [Route Architecture](#1-route-architecture)
2. [Complete Route Map](#2-complete-route-map)
   - [Unauthenticated Routes](#21-unauthenticated-routes)
   - [Customer Portal Routes](#22-customer-portal-routes)
   - [IDS Internal Portal Routes](#23-ids-internal-portal-routes)
3. [User Flows](#3-user-flows)
4. [Component Inventory](#4-component-inventory)
5. [Page Data Requirements](#5-page-data-requirements)
6. [Role & Permission Visibility Rules](#6-role--permission-visibility-rules)
7. [Shared Hooks Reference](#7-shared-hooks-reference)
8. [Implementation Order](#8-implementation-order)

---

## 1. Route Architecture

### 1.1 Next.js App Router File Structure

```
apps/web/src/app/
│
├── layout.tsx                      Root layout — fonts, metadata, Providers
├── page.tsx                        Redirect: / → /dashboard
│
├── (auth)/                         ← Unauthenticated route group
│   ├── layout.tsx                  Auth shell: logo, no sidebar/topbar
│   ├── login/
│   │   └── page.tsx
│   ├── forgot-password/
│   │   └── page.tsx
│   └── reset-password/
│       └── page.tsx
│
├── (portal)/                       ← Authenticated route group
│   ├── layout.tsx                  Auth guard + portal shell (role-aware)
│   │
│   ├── dashboard/
│   │   └── page.tsx                Role-aware dashboard
│   │
│   ├── catalogue/
│   │   ├── page.tsx                Product list/search
│   │   └── [productId]/
│   │       └── page.tsx            Product detail
│   │
│   ├── rfqs/
│   │   ├── page.tsx                RFQ list (customer: own; IDS: all)
│   │   ├── new/
│   │   │   └── page.tsx            Create RFQ (customer only)
│   │   └── [id]/
│   │       ├── page.tsx            RFQ detail
│   │       └── edit/
│   │           └── page.tsx        Edit draft RFQ (customer only)
│   │
│   ├── quotes/
│   │   ├── page.tsx                Quote list
│   │   ├── new/
│   │   │   └── page.tsx            Create quote — IDS internal only
│   │   └── [id]/
│   │       ├── page.tsx            Quote detail
│   │       └── approve/
│   │           └── page.tsx        Approval page — IDS_MANAGER only
│   │
│   ├── orders/
│   │   ├── page.tsx                Order list
│   │   └── [id]/
│   │       └── page.tsx            Order detail + timeline
│   │
│   ├── compliance/
│   │   ├── page.tsx                Compliance library
│   │   ├── new/
│   │   │   └── page.tsx            Upload document — IDS internal only
│   │   └── [id]/
│   │       └── page.tsx            Document detail
│   │
│   ├── managed-inventory/
│   │   ├── page.tsx                Managed inventory contracts list (V2)
│   │   └── [id]/
│   │       └── page.tsx            Contract detail + stock reporting
│   │
│   ├── crm/                        ← IDS internal only (403 for customers)
│   │   └── page.tsx                CRM activities + overdue follow-ups
│   │
│   ├── profile/
│   │   └── page.tsx                My profile + change password
│   │
│   └── admin/                      ← IDS internal only (403 for customers)
│       ├── page.tsx                Redirect → /admin/accounts
│       │
│       ├── accounts/               (= Organizations)
│       │   ├── page.tsx            Organization list
│       │   ├── new/
│       │   │   └── page.tsx        Create organization
│       │   └── [id]/
│       │       ├── page.tsx        Organization detail + sites + contacts
│       │       └── sites/
│       │           └── new/
│       │               └── page.tsx Add site
│       │
│       ├── products/               IDS catalogue management
│       │   ├── page.tsx            Product list (all visibility states)
│       │   ├── new/
│       │   │   └── page.tsx        Create product
│       │   ├── import/
│       │   │   └── page.tsx        CSV import
│       │   └── [id]/
│       │       └── page.tsx        Product edit + documents management
│       │
│       ├── users/
│       │   ├── page.tsx            User list (IDS_ADMIN only)
│       │   ├── new/
│       │   │   └── page.tsx        Create user
│       │   └── [id]/
│       │       └── page.tsx        User detail + deactivate
│       │
│       └── settings/
│           └── page.tsx            Platform settings (IDS_ADMIN)
│
└── not-found.tsx                   Global 404 page
```

### 1.2 Portal Layout Strategy

The `(portal)/layout.tsx` is the **single auth guard and layout controller** for all authenticated routes. It:

1. Reads the session server-side (cookie)
2. Redirects unauthenticated users to `/login`
3. Inspects the user's role from the JWT
4. Renders **IDS internal layout** (sidebar) for `IDS_*` roles
5. Renders **Customer portal layout** (top nav) for `CUSTOMER_*` roles
6. Wraps content in `<AppShell>` with the appropriate nav variant

```
(portal)/layout.tsx
  → reads role from session
  → renders AppShell variant:
       IDS_*      → AppShell variant="sidebar"
       CUSTOMER_* → AppShell variant="topnav"
```

Customer-specific routes under `/admin/*` and `/crm/*` return a `<PermissionGate>` 403 page — not a redirect — so the URL remains visible and the user understands the boundary.

### 1.3 Route Group Conventions

| Route Group | Auth Required | Layout | Primary Users |
|---|---|---|---|
| `(auth)` | No | Auth shell (logo only) | All unauthenticated users |
| `(portal)` | Yes | AppShell (sidebar or topnav) | All authenticated users |
| `(portal)/admin/*` | Yes + IDS role | AppShell sidebar | IDS_ADMIN, IDS_MANAGER |
| `(portal)/crm/*` | Yes + crm:read | AppShell sidebar | IDS_SALES, IDS_MANAGER |

---

## 2. Complete Route Map

### 2.1 Unauthenticated Routes

---

#### `/login`

| Attribute | Value |
|---|---|
| **Path** | `/login` (maps to `(auth)/login/page.tsx`) |
| **Purpose** | Authenticate with email + password |
| **User Stories** | US-AUTH-01 |
| **Roles** | All (unauthenticated) |
| **API Calls** | `POST /api/v1/auth/login` |
| **Core Components** | `LoginForm`, `Button`, `Input`, `NotificationToast` |
| **Data** | None on load; login response sets cookies |
| **On Success** | Redirect → `/dashboard` |
| **Mobile** | Full-width form, large touch targets |

**Page anatomy:**
```
[IDS Logo]
[Connexion à IDS SupplyOS]
[Email input]
[Password input + show/hide toggle]
[Se connecter button — full width, primary]
[Mot de passe oublié? link]
```

---

#### `/forgot-password`

| Attribute | Value |
|---|---|
| **Path** | `/forgot-password` |
| **Purpose** | Request a password reset link by email |
| **User Stories** | Supports US-AUTH-03 (V1 — full email flow) |
| **Roles** | All (unauthenticated) |
| **API Calls** | `POST /api/v1/auth/forgot-password` (V1 — not yet in API spec) |
| **Core Components** | `Input`, `Button`, `NotificationToast` |
| **MVP Note** | In MVP, admins set passwords directly. This page is a placeholder that shows "Contactez votre administrateur IDS" until V1 email invite flow is implemented |

---

#### `/reset-password`

| Attribute | Value |
|---|---|
| **Path** | `/reset-password?token={token}` |
| **Purpose** | Set a new password from a reset link |
| **User Stories** | Supports US-AUTH-03 (V1) |
| **Roles** | All (unauthenticated, token required) |
| **API Calls** | `POST /api/v1/auth/reset-password` (V1) |
| **Core Components** | `Input`, `Button` |
| **MVP Note** | Placeholder page in MVP |

---

### 2.2 Customer Portal Routes

All customer portal routes are inside `(portal)/`. The `(portal)/layout.tsx` renders the `AppShell` in `topnav` variant for `CUSTOMER_*` roles.

---

#### `/dashboard`

| Attribute | Value |
|---|---|
| **Path** | `/dashboard` |
| **Purpose** | Role-aware landing page with priority widgets |
| **User Stories** | US-DASH-03, US-DASH-04 |
| **Roles** | All customer roles |
| **Permission** | `dashboard:read` |
| **API Calls** | `GET /api/v1/dashboard`, `GET /api/v1/notifications/unread-count` |
| **Core Components** | `KPICard`, `QuickActionCard`, `RFQWidget`, `QuoteWidget`, `OrderWidget`, `ComplianceExpiryWidget`, `EmptyState` |
| **Data** | Dashboard aggregate (role-specific shape from API) |
| **Variants** | Buyer/Admin variant · HSE variant · Approver variant |
| **Mobile** | Single-column cards, "Nouvelle demande" sticky CTA at bottom |

**Buyer/Admin variant widgets (priority order):**
1. Quick actions row (Nouvelle demande · Voir mes devis · Voir commandes)
2. Mes demandes en cours (last 5 non-terminal RFQs)
3. Devis en attente d'acceptation (urgent — `accent-500` border)
4. Mes commandes récentes (last 3)
5. Documents de conformité expirant bientôt

**HSE variant widgets:**
1. Compliance health summary (total active · expiring · expired counts)
2. Documents expirant bientôt (sorted ascending by expiry)
3. Téléchargements récents

**Approver variant widgets:**
1. Devis en attente d'acceptation (hero — full width, prominent)
2. Commandes récentes
3. Mes demandes en cours

---

#### `/catalogue`

| Attribute | Value |
|---|---|
| **Path** | `/catalogue` |
| **Purpose** | Browse and search IDS product catalogue |
| **User Stories** | US-CAT-01, US-DOC-03 |
| **Roles** | All authenticated (customer + IDS) |
| **Permission** | `catalogue:read` |
| **API Calls** | `GET /api/v1/products`, `GET /api/v1/products/categories`, `GET /api/v1/products/brands` |
| **Query Params** | `q`, `category_id`, `brand_id`, `page`, `page_size` |
| **Core Components** | `FilterBar`, `ProductCard`, `ProductGrid`, `Pagination`, `CategoryTree`, `EmptyState`, `LoadingState` |
| **Mobile** | 1-column card grid; category filter in bottom sheet drawer |

**Page layout:**
```
[Search input — full width]
[Category sidebar (desktop) / Category filter (mobile)]
[Brand filter chips]
[Product grid — 3 col desktop / 2 col tablet / 1 col mobile]
[Pagination]
```

**Customer filter rules:**
- `visibility = internal_only`, `inactive`, `discontinued` products automatically excluded (API enforces)
- IDS internal users see all visibility states + status filter

---

#### `/catalogue/[productId]`

| Attribute | Value |
|---|---|
| **Path** | `/catalogue/[productId]` |
| **Purpose** | Product detail with specs, documents, and add-to-RFQ action |
| **User Stories** | US-CAT-01, US-DOC-01, US-DOC-03 |
| **Roles** | All authenticated |
| **Permission** | `catalogue:read` |
| **API Calls** | `GET /api/v1/products/{id}`, `GET /api/v1/products/{id}/documents` |
| **Core Components** | `ProductCard`, `ProductSpec`, `DocumentList`, `FileDownloadButton`, `Button`, `Tabs` |
| **Mobile** | Single column, tabs for specs/docs |

**Page layout (desktop — split):**
```
LEFT (60%):
  Product image
  Name + SKU (mono) + Brand
  Short description
  Full description
  
  Tabs: [Spécifications] [Documents] [Articles liés (V2)]
  → Spécifications: key-value spec table
  → Documents: list with download buttons

RIGHT (40%):
  List price (or "Sur devis")
  Unit of measure
  [Ajouter à une demande de devis →]
  [Télécharger la fiche technique →]
  Contact IDS block
```

**IDS internal — additional right panel:**
- Cost price (🔴)
- Supplier + supplier SKU (🔴)
- Status and visibility controls
- [Modifier le produit] button

---

#### `/rfqs`

| Attribute | Value |
|---|---|
| **Path** | `/rfqs` |
| **Purpose** | List customer's own RFQs with status + search |
| **User Stories** | US-RFQ-03 |
| **Roles** | All customer roles (scoped to org), IDS roles see `/admin/rfqs` variant |
| **Permission** | `rfq:read:own` (customer) |
| **API Calls** | `GET /api/v1/rfqs` (org-scoped automatically), `GET /api/v1/notifications/unread-count` |
| **Query Params** | `status`, `q`, `page`, `page_size` |
| **Core Components** | `DataTable`, `FilterBar`, `StatusBadge`, `Pagination`, `EmptyState`, `LoadingState` |
| **Mobile** | Card list instead of table |

**Table columns:**
- Référence (mono, link)
- Statut (StatusBadge)
- Sujet
- Nb. articles
- Date soumission
- Actions menu (Voir · Annuler)

**Empty state CTA:** [Nouvelle demande de devis]

---

#### `/rfqs/new`

| Attribute | Value |
|---|---|
| **Path** | `/rfqs/new` |
| **Purpose** | Create and submit a new RFQ |
| **User Stories** | US-RFQ-01, US-RFQ-02 |
| **Roles** | `CUSTOMER_BUYER`, `CUSTOMER_ADMIN`, `CUSTOMER_MAINTENANCE` |
| **Permission** | `rfq:create` |
| **API Calls** | `POST /api/v1/rfqs` (save draft), `POST /api/v1/rfqs/{id}/submit`, `GET /api/v1/organizations/{id}/sites`, `POST /api/v1/files/upload`, `POST /api/v1/rfqs/{id}/documents`, `GET /api/v1/products` (catalogue search) |
| **Core Components** | `RFQLineEditor`, `ProductSearch`, `FileUpload`, `Button`, `Input`, `Select`, `DatePicker`, `ConfirmDialog` |
| **Mobile** | Full-width single column; camera upload for photos |
| **Form State** | React Hook Form + Zod; auto-save draft every 60s |

**Form sections (single long page, not wizard):**
1. Informations générales (subject, site, date, reference, requirements)
2. Articles (RFQLineEditor — add/remove/reorder lines)
3. Pièces jointes (FileUpload)
4. Récapitulatif + actions (Enregistrer brouillon / Soumettre)

---

#### `/rfqs/[id]`

| Attribute | Value |
|---|---|
| **Path** | `/rfqs/[id]` |
| **Purpose** | View RFQ detail, status history, items, attachments |
| **User Stories** | US-RFQ-03, US-RFQ-04 |
| **Roles** | Customer (own RFQ) |
| **Permission** | `rfq:read:own` |
| **API Calls** | `GET /api/v1/rfqs/{id}`, `POST /api/v1/rfqs/{id}/cancel`, `POST /api/v1/rfqs/{id}/submit` (if draft), `GET /api/v1/rfqs/{id}/documents/{doc_id}/download` |
| **Core Components** | `PageHeader`, `StatusBadge`, `Breadcrumbs`, `RFQLineTable`, `DocumentList`, `StatusTimeline`, `ConfirmDialog`, `Button` |
| **Mobile** | Stacked single column; actions sticky at bottom |

**Page layout (split on desktop):**
```
LEFT (60%):
  Header: RFQ-2026-001847 · [StatusBadge]
  Articles table (read-only for submitted)
  Pièces jointes
  
RIGHT (40%):
  Statut actuel
  [Annuler] button (if draft/submitted)
  [Soumettre] button (if draft)
  [Créer une nouvelle demande similaire] (V1 — reorder)
  Historique des statuts (timeline)
  Informations (date, site, ref client)
```

**Customer never sees:** `internal_notes`, `assigned_to` details

---

#### `/rfqs/[id]/edit`

| Attribute | Value |
|---|---|
| **Path** | `/rfqs/[id]/edit` |
| **Purpose** | Edit a draft RFQ before submission |
| **User Stories** | US-RFQ-01 (draft editing) |
| **Roles** | `CUSTOMER_BUYER`, `CUSTOMER_ADMIN`, `CUSTOMER_MAINTENANCE` |
| **Permission** | `rfq:create` |
| **Business Rule** | Only `draft` status RFQs are editable; redirect to detail if submitted |
| **API Calls** | `GET /api/v1/rfqs/{id}`, `PATCH /api/v1/rfqs/{id}`, `POST /api/v1/rfqs/{id}/submit` |
| **Core Components** | Same as `/rfqs/new` — pre-filled |

---

#### `/quotes`

| Attribute | Value |
|---|---|
| **Path** | `/quotes` |
| **Purpose** | List received quotes with status |
| **User Stories** | US-QUOT-04, US-QUOT-05 |
| **Roles** | `CUSTOMER_ADMIN`, `CUSTOMER_BUYER`, `CUSTOMER_APPROVER` |
| **Permission** | `quote:read:own` |
| **API Calls** | `GET /api/v1/quotes` (org-scoped) |
| **Query Params** | `status`, `q`, `page`, `page_size` |
| **Core Components** | `DataTable`, `FilterBar`, `StatusBadge`, `Pagination`, `EmptyState` |
| **Mobile** | Card list with prominent "À accepter" highlight |

**Table columns:**
- Référence (mono, link)
- Statut (StatusBadge)
- Demande liée (RFQ reference)
- Total (right-aligned, mono)
- Expire le
- Actions (Voir · Accepter)

**`CUSTOMER_HSE` and `CUSTOMER_MAINTENANCE`:** Redirect to `/rfqs` (no `quote:read:own` for HSE; maintenance has it but quotes rarely apply).

---

#### `/quotes/[id]`

| Attribute | Value |
|---|---|
| **Path** | `/quotes/[id]` |
| **Purpose** | Review quote details and accept/reject |
| **User Stories** | US-QUOT-04, US-QUOT-05 |
| **Roles** | `CUSTOMER_ADMIN`, `CUSTOMER_BUYER` (read), `CUSTOMER_APPROVER` (read + accept/reject) |
| **Permission** | `quote:read:own`; accept/reject requires `quote:accept` |
| **API Calls** | `GET /api/v1/quotes/{id}`, `POST /api/v1/quotes/{id}/accept`, `POST /api/v1/quotes/{id}/reject`, `GET /api/v1/quotes/{id}/documents`, `GET /api/v1/files/{id}/download` |
| **Core Components** | `PageHeader`, `StatusBadge`, `QuoteLineTable`, `DocumentList`, `ConfirmDialog`, `Button`, `StatusTimeline` |
| **Mobile** | Stacked; Accept/Reject buttons sticky at bottom (56px height each) |
| **Security** | `total_cost`, `gross_margin`, `unit_cost`, `line_margin`, `internal_notes` — **never rendered** |

**Page layout (split on desktop):**
```
LEFT (60%):
  [AI Draft Banner if ai_draft=true]
  Quote reference + date + status
  Line items table:
    Description | Quantité | Prix unit. | Total ligne
  Sous-total · TVA (19%) · TOTAL
  Notes du devis (notes_to_customer)

RIGHT (40%):
  Expiration: "Expire le XX/XX — N jours restants"
  Conditions: paiement, livraison, délai
  
  [PermissionGate: quote:accept]
    [Accepter ce devis] — full width, primary
    [Refuser ce devis] — full width, secondary-destructive
  
  Historique (timeline)
  Demande d'origine (RFQ link)
```

---

#### `/orders`

| Attribute | Value |
|---|---|
| **Path** | `/orders` |
| **Purpose** | List all customer orders with status |
| **User Stories** | US-ORD-01 |
| **Roles** | `CUSTOMER_ADMIN`, `CUSTOMER_BUYER`, `CUSTOMER_APPROVER`, `CUSTOMER_MAINTENANCE` |
| **Permission** | `order:read:own` |
| **API Calls** | `GET /api/v1/orders` (org-scoped) |
| **Query Params** | `status`, `q`, `from_date`, `to_date`, `page`, `page_size` |
| **Core Components** | `DataTable`, `FilterBar`, `StatusBadge`, `Pagination`, `EmptyState` |
| **Mobile** | Card list with delivery status prominent |

**Table columns:**
- Référence (mono)
- Réf. commande client (PO number)
- Statut (StatusBadge)
- Total (mono, right)
- Livraison prévue
- Actions (Voir · Commander à nouveau)

---

#### `/orders/[id]`

| Attribute | Value |
|---|---|
| **Path** | `/orders/[id]` |
| **Purpose** | Order detail with line items, tracking, and event timeline |
| **User Stories** | US-ORD-01, US-ORD-02 |
| **Roles** | Customer roles (own orders only) |
| **Permission** | `order:read:own` |
| **API Calls** | `GET /api/v1/orders/{id}`, `POST /api/v1/quotes/{id}/reorder` (reorder action) |
| **Core Components** | `PageHeader`, `StatusBadge`, `OrderLineTable`, `OrderEventTimeline`, `Button`, `Breadcrumbs` |
| **Mobile** | Stacked; timeline as vertical list |
| **Security** | `internal_notes` never rendered |

**Right panel content:**
- Statut + tracking number (if available)
- Dates: commande · confirmation · livraison prévue · livraison effective
- Adresse de livraison
- [Commander à nouveau →] (reorder button)

**Timeline:**
```
✓ Livrée — 08/08/2026, 10h30
✓ Expédiée — DHL-1234567890 — 05/08/2026
✓ En préparation — 01/08/2026
✓ Confirmée — 30/07/2026
● Créée — 29/07/2026
```

---

#### `/compliance`

| Attribute | Value |
|---|---|
| **Path** | `/compliance` |
| **Purpose** | Compliance document library — browse, filter, download |
| **User Stories** | US-COMP-01, US-COMP-02, US-COMP-03 |
| **Roles** | `CUSTOMER_HSE`, `CUSTOMER_ADMIN` |
| **Permission** | `compliance:read` |
| **API Calls** | `GET /api/v1/compliance`, `GET /api/v1/compliance/expiring?within_days=30` |
| **Query Params** | `document_type`, `status`, `site_id`, `q`, `expiring_within_days`, `page`, `page_size` |
| **Core Components** | `DataTable`, `FilterBar`, `StatusBadge`, `ComplianceExpiryBadge`, `FileDownloadButton`, `EmptyState` |
| **Mobile** | Card list; filter in bottom sheet |

**Expiry alert banner** (if documents expiring in ≤30 days):
```
⚠ 4 documents expirent dans les 30 prochains jours.
[Voir les documents concernés →]
```

**Table columns:**
- Titre (link to detail)
- Type
- Statut (StatusBadge)
- Date d'expiration (with urgency colour)
- Jours restants
- [↓ Télécharger]

---

#### `/compliance/[id]`

| Attribute | Value |
|---|---|
| **Path** | `/compliance/[id]` |
| **Purpose** | Compliance document detail with download and event history |
| **User Stories** | US-COMP-02 |
| **Roles** | `CUSTOMER_HSE`, `CUSTOMER_ADMIN` |
| **Permission** | `compliance:read` |
| **API Calls** | `GET /api/v1/compliance/{id}`, `GET /api/v1/compliance/{id}/download`, `GET /api/v1/compliance/{id}/events` |
| **Core Components** | `PageHeader`, `StatusBadge`, `ComplianceExpiryBadge`, `FileDownloadButton`, `ComplianceEventTimeline`, `DocumentMetadata` |

---

#### `/managed-inventory`

| Attribute | Value |
|---|---|
| **Path** | `/managed-inventory` |
| **Purpose** | View managed inventory contracts and report stock levels |
| **User Stories** | US-INV-02, US-INV-03 |
| **Roles** | `CUSTOMER_ADMIN`, `CUSTOMER_BUYER`, `CUSTOMER_MAINTENANCE` |
| **Permission** | `inventory:read` |
| **API Calls** | `GET /api/v1/inventory/contracts` (org-scoped) |
| **Phase** | **V2** — page renders "Fonctionnalité bientôt disponible" for MVP |
| **Core Components** | `EmptyState` (MVP), `InventoryContractCard`, `StockReportForm` (V2) |

---

#### `/profile`

| Attribute | Value |
|---|---|
| **Path** | `/profile` |
| **Purpose** | View and edit own profile; change password |
| **User Stories** | US-AUTH-03, US-AUTH-04 |
| **Roles** | All authenticated |
| **API Calls** | `GET /api/v1/auth/me`, `PATCH /api/v1/auth/me`, `POST /api/v1/auth/change-password` |
| **Core Components** | `ProfileForm`, `ChangePasswordForm`, `Button`, `Input`, `NotificationToast` |

---

#### `/settings/team`

| Attribute | Value |
|---|---|
| **Path** | `/settings/team` |
| **Purpose** | CUSTOMER_ADMIN manages their organization's users |
| **User Stories** | US-AUTH-07 |
| **Roles** | `CUSTOMER_ADMIN` only |
| **Permission** | `user:manage` |
| **API Calls** | `GET /api/v1/users?organization_id={own}`, `POST /api/v1/users`, `POST /api/v1/users/{id}/deactivate` |
| **Core Components** | `DataTable`, `UserForm`, `ConfirmDialog`, `Button` |
| **Note** | Route is `/settings/team` for customer portal, distinct from `/admin/users` for IDS |

---

### 2.3 IDS Internal Portal Routes

All IDS routes share the same `(portal)` group but the `(portal)/layout.tsx` renders the sidebar AppShell variant for `IDS_*` roles.

---

#### `/dashboard` — IDS Variant

| Attribute | Value |
|---|---|
| **Path** | `/dashboard` (same path, different component by role) |
| **Purpose** | IDS sales/manager/warehouse operational overview |
| **User Stories** | US-DASH-01, US-DASH-02, US-DASH-05 |
| **Roles** | All IDS roles |
| **Permission** | `dashboard:read`; pipeline metrics require `dashboard:internal` |
| **API Calls** | `GET /api/v1/dashboard`, `GET /api/v1/crm/follow-ups/overdue`, `GET /api/v1/notifications/unread-count` |
| **Core Components** | `KPICard`, `RFQQueueWidget`, `QuoteAgingWidget`, `OrderTransitWidget`, `OverdueFollowUpWidget`, `ComplianceAlertWidget`, `PipelineMetricsWidget` (manager only) |

**Variant routing (same `/dashboard` path):**
```typescript
// In page.tsx
const user = await getUser()
if (isIDSManager(user)) return <ManagerDashboard />
if (isIDSSales(user)) return <SalesDashboard />
if (isIDSWarehouse(user)) return <WarehouseDashboard />
return <DefaultDashboard />
```

---

#### `/admin/accounts`

| Attribute | Value |
|---|---|
| **Path** | `/admin/accounts` |
| **Purpose** | Customer organization list with CRM activity indicators |
| **User Stories** | US-ORG-01, US-CRM-04 |
| **Roles** | `IDS_ADMIN`, `IDS_MANAGER`, `IDS_SALES`, `IDS_ENGINEER`, `IDS_SUPPORT` |
| **Permission** | `org:read` |
| **API Calls** | `GET /api/v1/organizations`, `GET /api/v1/dashboard/inactive-customers` |
| **Query Params** | `q`, `is_active`, `industry`, `page`, `page_size` |
| **Core Components** | `DataTable`, `FilterBar`, `ActivityIndicator`, `Button`, `EmptyState` |

**Table columns:**
- Nom (link)
- Secteur
- Commercial assigné
- Dernière activité
- Nb. commandes
- Statut (actif/inactif)
- Actions (Voir · Ajouter activité)

---

#### `/admin/accounts/[id]`

| Attribute | Value |
|---|---|
| **Path** | `/admin/accounts/[id]` |
| **Purpose** | Full customer account detail — sites, contacts, history, CRM |
| **User Stories** | US-ORG-02, US-ORG-04, US-CRM-01, US-CRM-02 |
| **Roles** | `org:read` |
| **API Calls** | `GET /api/v1/organizations/{id}`, `GET /api/v1/organizations/{id}/sites`, `GET /api/v1/rfqs?organization_id={id}`, `GET /api/v1/quotes?organization_id={id}`, `GET /api/v1/orders?organization_id={id}`, `GET /api/v1/crm/activities?organization_id={id}`, `PATCH /api/v1/organizations/{id}` |
| **Core Components** | `Tabs`, `DataTable`, `CRMActivityFeed`, `SiteList`, `ActivityForm`, `Button` |

**Tabs:**
- Vue d'ensemble (summary + key contacts + assigned rep)
- Sites (site list)
- Demandes (RFQ list filtered)
- Devis (quote list filtered)
- Commandes (order list filtered)
- Conformité (compliance docs filtered)
- CRM (activity feed)

---

#### `/admin/accounts/new`

| Attribute | Value |
|---|---|
| **Path** | `/admin/accounts/new` |
| **Purpose** | Create a new customer organization |
| **User Stories** | US-ORG-01 |
| **Roles** | `IDS_ADMIN`, `IDS_MANAGER` |
| **Permission** | `org:manage` |
| **API Calls** | `POST /api/v1/organizations` |
| **Core Components** | `OrganizationForm`, `Button`, `Input`, `Select`, `NotificationToast` |

---

#### `/rfqs` — IDS Variant

| Attribute | Value |
|---|---|
| **Path** | `/rfqs` |
| **Purpose** | All RFQs across all organizations — IDS work queue |
| **User Stories** | US-RFQ-05, US-RFQ-06, US-RFQ-07 |
| **Roles** | `IDS_SALES`, `IDS_ENGINEER`, `IDS_MANAGER`, `IDS_ADMIN`, `IDS_SUPPORT` |
| **Permission** | `rfq:read:all` |
| **API Calls** | `GET /api/v1/rfqs` (all orgs), with filters |
| **Query Params** | `status`, `assigned_to`, `organization_id`, `q`, `from_date`, `to_date`, `page` |
| **Core Components** | `DataTable`, `FilterBar`, `StatusBadge`, `UserAssignSelect`, `Pagination` |

**Additional columns vs customer view:**
- Organisation (link to `/admin/accounts/[id]`)
- Assigné à (with "Non assigné" highlight)

**Unassigned RFQs** are pinned to the top with `accent-500` left border in the table.

---

#### `/rfqs/[id]` — IDS Variant

| Attribute | Value |
|---|---|
| **Path** | `/rfqs/[id]` |
| **Purpose** | Review RFQ, assign, add internal notes, create quote |
| **User Stories** | US-RFQ-05, US-RFQ-06, US-RFQ-07 |
| **Roles** | IDS roles with `rfq:review` or `rfq:read:all` |
| **API Calls** | `GET /api/v1/rfqs/{id}`, `POST /api/v1/rfqs/{id}/assign`, `PATCH /api/v1/rfqs/{id}` (internal notes), `POST /api/v1/rfqs/{id}/cancel` |
| **Core Components** | `RFQLineTable`, `InternalNotesEditor`, `AssigneeSelect`, `StatusTimeline`, `Button`, `PermissionGate`, `ConfirmDialog` |

**IDS-only right panel additions:**
- Assign to user (dropdown of IDS users)
- Internal notes editor (🔴 red "Interne" label)
- [Prendre en charge] button
- [Créer un devis →] button (navigates to `/quotes/new?rfq={id}`)
- [Annuler la demande] (requires reason)

---

#### `/quotes/new`

| Attribute | Value |
|---|---|
| **Path** | `/quotes/new?rfq={id}` |
| **Purpose** | Create a quote (IDS internal only), optionally from an RFQ |
| **User Stories** | US-QUOT-01 |
| **Roles** | `IDS_SALES`, `IDS_ENGINEER`, `IDS_MANAGER`, `IDS_ADMIN` |
| **Permission** | `quote:create` |
| **API Calls** | `GET /api/v1/rfqs/{id}` (pre-fill), `POST /api/v1/quotes` (Idempotency-Key required), `GET /api/v1/products` (search), `GET /api/v1/organizations/{id}/customer-prices` (V2) |
| **Core Components** | `QuoteLineEditor`, `ProductSearch`, `QuoteSummaryPanel`, `InternalCostPanel`, `Button`, `Select` |
| **Security** | Internal cost panel (🔴) only shown to IDS users |

**Split layout:**
```
LEFT (60%): QuoteLineEditor — line items with price + unit cost
RIGHT (40%): QuoteSummaryPanel — totals, conditions, notes + InternalCostPanel
```

---

#### `/quotes` — IDS Variant

| Attribute | Value |
|---|---|
| **Path** | `/quotes` |
| **Purpose** | All quotes — including approval queue |
| **User Stories** | US-QUOT-02, US-QUOT-03 |
| **Roles** | IDS roles with `quote:read:all` |
| **Permission** | `quote:read:all` |
| **API Calls** | `GET /api/v1/quotes`, with `pending_approval`, `expiring_soon` filters |
| **Core Components** | `DataTable`, `FilterBar`, `StatusBadge`, `Pagination` |

**Additional columns vs customer view:**
- Organisation
- Commercial (created_by)
- Marge brute (🔴 — `quote:read:internal` only)

---

#### `/quotes/[id]` — IDS Variant

| Attribute | Value |
|---|---|
| **Path** | `/quotes/[id]` |
| **Purpose** | Full quote detail with internal cost fields |
| **User Stories** | US-QUOT-02, US-QUOT-03 |
| **Roles** | IDS roles with `quote:read:all` |
| **Permission** | `quote:read:all`; `quote:read:internal` for cost/margin |
| **API Calls** | `GET /api/v1/quotes/{id}`, `POST /api/v1/quotes/{id}/submit-for-approval`, `POST /api/v1/quotes/{id}/send`, `POST /api/v1/quotes/{id}/cancel` |
| **Core Components** | `QuoteLineTable`, `InternalCostPanel`, `StatusTimeline`, `Button`, `PermissionGate` |

**IDS-only actions (by permission):**
- [Soumettre pour approbation] — `quote:create`
- [Envoyer au client] — `quote:send` (only if approved)
- [Annuler] — `quote:create`
- Link to `/quotes/{id}/approve` — `quote:approve`

---

#### `/quotes/[id]/approve`

| Attribute | Value |
|---|---|
| **Path** | `/quotes/[id]/approve` |
| **Purpose** | Manager reviews and approves or returns a quote |
| **User Stories** | US-QUOT-02 |
| **Roles** | `IDS_MANAGER`, `IDS_ADMIN` |
| **Permission** | `quote:approve` |
| **API Calls** | `GET /api/v1/quotes/{id}`, `POST /api/v1/quotes/{id}/approve`, `POST /api/v1/quotes/{id}/return-to-draft` |
| **Core Components** | `QuoteLineTable`, `InternalCostPanel`, `ConfirmDialog`, `Textarea`, `Button` |
| **Mobile** | Critical for Leila (manager approval on mobile) — large touch targets |

---

#### `/orders` — IDS Variant

| Attribute | Value |
|---|---|
| **Path** | `/orders` |
| **Purpose** | All orders — warehouse queue management |
| **User Stories** | US-ORD-03, US-ORD-04 |
| **Roles** | All IDS roles (warehouse primary) |
| **Permission** | `order:read:all` |
| **API Calls** | `GET /api/v1/orders`, with status filter (default: pending/confirmed/processing) |
| **Core Components** | `DataTable`, `FilterBar`, `StatusBadge`, `Pagination` |

**Additional columns vs customer view:**
- Organisation
- Géré par (managed_by)

---

#### `/orders/[id]` — IDS Variant

| Attribute | Value |
|---|---|
| **Path** | `/orders/[id]` |
| **Purpose** | Order management — update status, add tracking, log events |
| **User Stories** | US-ORD-03, US-ORD-04 |
| **Roles** | IDS roles with `order:manage` |
| **API Calls** | `GET /api/v1/orders/{id}`, `POST /api/v1/orders/{id}/confirm`, `POST /api/v1/orders/{id}/process`, `POST /api/v1/orders/{id}/ship`, `POST /api/v1/orders/{id}/mark-partial`, `POST /api/v1/orders/{id}/deliver`, `POST /api/v1/orders/{id}/cancel`, `POST /api/v1/orders/{id}/events` |
| **Core Components** | `OrderLineTable`, `OrderStatusActions`, `TrackingForm`, `OrderEventTimeline`, `InternalNotesEditor`, `PermissionGate` |

**IDS-only right panel:**
- Status action buttons (valid transitions only shown)
- Tracking number + carrier input
- [Ajouter un événement] (custom event)
- Internal notes (🔴)

---

#### `/compliance` — IDS Variant

| Attribute | Value |
|---|---|
| **Path** | `/compliance` |
| **Purpose** | Manage compliance documents across all customers |
| **User Stories** | US-COMP-05, US-COMP-06 |
| **Roles** | IDS roles with `compliance:read` |
| **Permission** | `compliance:read` |
| **API Calls** | `GET /api/v1/compliance`, `GET /api/v1/compliance/expiring?within_days=90` |
| **Core Components** | `DataTable`, `FilterBar`, `StatusBadge`, `Button`, `EmptyState` |

**Additional filters vs customer view:**
- Organization filter (all orgs)
- "À revoir" filter (pending_review status)

---

#### `/compliance/new`

| Attribute | Value |
|---|---|
| **Path** | `/compliance/new` |
| **Purpose** | Upload a compliance document for a customer |
| **User Stories** | US-COMP-05 |
| **Roles** | `IDS_ENGINEER`, `IDS_ADMIN` |
| **Permission** | `compliance:write` |
| **API Calls** | `POST /api/v1/files/upload`, `POST /api/v1/compliance`, `GET /api/v1/organizations` (dropdown), `GET /api/v1/organizations/{id}/sites` |
| **Core Components** | `ComplianceUploadForm`, `FileUpload`, `OrganizationSelect`, `SiteSelect`, `DatePicker`, `Button` |

---

#### `/compliance/[id]` — IDS Variant

| Attribute | Value |
|---|---|
| **Path** | `/compliance/[id]` |
| **Purpose** | Document detail + review action + archive |
| **User Stories** | US-COMP-06 |
| **Roles** | IDS roles with `compliance:read` |
| **API Calls** | `GET /api/v1/compliance/{id}`, `POST /api/v1/compliance/{id}/review`, `POST /api/v1/compliance/{id}/archive`, `GET /api/v1/compliance/{id}/events` |
| **Core Components** | `DocumentMetadata`, `ComplianceEventTimeline`, `Button`, `PermissionGate`, `ConfirmDialog` |

---

#### `/crm`

| Attribute | Value |
|---|---|
| **Path** | `/crm` |
| **Purpose** | CRM activity log + overdue follow-ups |
| **User Stories** | US-CRM-01, US-CRM-02, US-CRM-03 |
| **Roles** | `IDS_SALES`, `IDS_MANAGER`, `IDS_ADMIN` |
| **Permission** | `crm:read` |
| **API Calls** | `GET /api/v1/crm/activities`, `GET /api/v1/crm/follow-ups/overdue` |
| **Core Components** | `DataTable`, `FilterBar`, `CRMActivityForm`, `OverdueFollowUpWidget`, `Button` |
| **403 for customers** | Redirect to `/dashboard` with no UI for this route |

---

#### `/admin/products`

| Attribute | Value |
|---|---|
| **Path** | `/admin/products` |
| **Purpose** | Product catalogue management (all visibility states) |
| **User Stories** | US-CAT-02, US-CAT-03, US-CAT-04 |
| **Roles** | `IDS_ENGINEER`, `IDS_MANAGER`, `IDS_ADMIN`, `IDS_SALES` |
| **Permission** | `catalogue:write` |
| **API Calls** | `GET /api/v1/products` (all visibility), `GET /api/v1/products/categories`, `GET /api/v1/products/brands` |
| **Core Components** | `DataTable`, `FilterBar`, `StatusBadge`, `VisibilityBadge`, `Button` |

**Additional columns vs customer catalogue:**
- SKU (mono)
- Visibilité (internal/customer_visible/public)
- Coût (🔴)
- Statut (draft/active/archived)
- Actions (Modifier · Archiver · Dupliquer)

---

#### `/admin/products/[id]`

| Attribute | Value |
|---|---|
| **Path** | `/admin/products/[id]` |
| **Purpose** | Edit product + manage attached documents |
| **User Stories** | US-CAT-02, US-CAT-03, US-CAT-05 |
| **Roles** | `IDS_ENGINEER`, `IDS_ADMIN` |
| **Permission** | `catalogue:write` |
| **API Calls** | `GET /api/v1/products/{id}`, `PATCH /api/v1/products/{id}`, `GET /api/v1/products/{id}/documents`, `POST /api/v1/products/{id}/documents`, `DELETE /api/v1/products/{id}/documents/{doc_id}`, `POST /api/v1/files/upload` |
| **Core Components** | `ProductForm`, `ProductSpecEditor`, `FileUpload`, `DocumentList`, `Tabs`, `Button` |

**Tabs:** Général · Spécifications · Documents · Fournisseurs (🔴) · Historique

---

#### `/admin/products/import`

| Attribute | Value |
|---|---|
| **Path** | `/admin/products/import` |
| **Purpose** | Bulk product import from CSV |
| **User Stories** | US-CAT-04 |
| **Roles** | `IDS_ENGINEER`, `IDS_ADMIN` |
| **Permission** | `catalogue:manage` |
| **API Calls** | `POST /api/v1/products/import`, `GET /api/v1/products/import/{job_id}` (polling) |
| **Core Components** | `FileUpload`, `ImportProgressCard`, `Button`, `ErrorTable` |

---

#### `/admin/users`

| Attribute | Value |
|---|---|
| **Path** | `/admin/users` |
| **Purpose** | Platform user management (IDS_ADMIN only) |
| **User Stories** | US-AUTH-05, US-AUTH-06 |
| **Roles** | `IDS_ADMIN` |
| **Permission** | `user:manage` |
| **API Calls** | `GET /api/v1/users`, `POST /api/v1/users/{id}/deactivate`, `POST /api/v1/users/{id}/reactivate` |
| **Core Components** | `DataTable`, `FilterBar`, `UserForm`, `ConfirmDialog`, `Button` |

---

#### `/admin/settings`

| Attribute | Value |
|---|---|
| **Path** | `/admin/settings` |
| **Purpose** | Platform configuration (quote approval threshold, notification settings) |
| **Roles** | `IDS_ADMIN` |
| **Permission** | `org:manage` |
| **API Calls** | TBD in V2 (settings API not yet specified) |
| **Core Components** | `SettingsForm`, `Button` |
| **MVP Note** | Placeholder page — settings managed via env vars in MVP |

---

## 3. User Flows

### 3.1 Login Flow

```
User visits any authenticated route
  → (portal)/layout.tsx auth guard detects no session
  → Redirect to /login

/login page:
  User types email + password
  → POST /api/v1/auth/login
  → Success: cookies set, redirect to /dashboard
  → Failure: "Identifiants incorrects" toast (no field hint — security)
  → Rate limit: "Trop de tentatives. Réessayez dans quelques secondes."
  → Deactivated: "Votre compte a été désactivé."

/dashboard:
  AuthProvider fetches GET /api/v1/auth/me
  Role detected → appropriate dashboard variant rendered
```

**Decision points:**
- First login (forced password change in V1 — currently skipped in MVP)
- Deactivated account → error message, no redirect to dashboard
- Session expired during active use → 401 intercepted by axios → silent refresh → retry → on refresh failure: redirect to /login

---

### 3.2 Submit RFQ Flow

```
Customer clicks [Nouvelle demande] from dashboard or /rfqs

/rfqs/new:
  1. Fill Informations générales (subject, site, date, ref client, requirements)
  2. Add articles via RFQLineEditor:
       a. Click [+ Ajouter un article]
       b. Type product description
       c. Optional: [Rechercher dans catalogue] → ProductSearch popover
            → Search products → Select → auto-fills description + MPN + UOM
       d. Set quantity + UOM
       e. Optional: target price
       f. Repeat for more articles
  3. Attach files via FileUpload (optional)
  4. Review at bottom of page
  5. Click [Enregistrer brouillon] → POST /api/v1/rfqs (draft)
     OR
  6. Click [Soumettre la demande] →
       a. If no draft: POST /api/v1/rfqs → then POST /api/v1/rfqs/{id}/submit
       b. If draft exists: POST /api/v1/rfqs/{id}/submit
       c. Confirmation modal: "Confirmer la soumission de RFQ-XXX ?"
       d. Success: toast "Demande soumise. Mohamed Ayari sera notifié."
       e. Redirect to /rfqs/{id}
```

**Auto-save behaviour:**
- Draft auto-saves every 60 seconds (PATCH /api/v1/rfqs/{id})
- "Brouillon enregistré il y a 30s" indicator in page header

---

### 3.3 Build Quote Flow (IDS Internal)

```
IDS_SALES receives notification: new RFQ

/rfqs/{id} (IDS view):
  1. Click [Prendre en charge] → POST /rfqs/{id}/assign (to self)
     OR IDS_MANAGER assigns via [Assigner à] dropdown
  2. Review RFQ items + attachments
  3. Add internal notes (🔴)
  4. Click [Créer un devis →] → navigate to /quotes/new?rfq={id}

/quotes/new:
  1. Line items pre-filled from RFQ items (editable)
  2. For each line:
       a. Select product from catalogue (ProductSearch)
       b. Set unit price (customer-visible)
       c. Set unit cost (🔴 IDS internal)
       d. Review auto-calculated margin (🔴)
  3. Set commercial conditions (payment terms, delivery, validity)
  4. Add notes to customer (customer-visible)
  5. Add internal notes (🔴)
  6. Totals auto-calculate in right panel
  7. Click [Enregistrer brouillon] → POST /api/v1/quotes (Idempotency-Key generated)

  8. Click [Soumettre pour approbation] →
       → POST /api/v1/quotes/{id}/submit-for-approval
       → Toast: "Devis soumis. L'équipe de management a été notifiée."
       → Redirect to /quotes/{id}

IDS_MANAGER receives notification:
/quotes/{id}/approve:
  1. Review all line items + cost + margin
  2. [Approuver] → POST /api/v1/quotes/{id}/approve → status: approved
     OR [Retourner en brouillon] → POST /api/v1/quotes/{id}/return-to-draft + reason

/quotes/{id} (after approval):
  IDS_SALES sees [Envoyer au client] button (active now that status=approved)
  Click [Envoyer au client] → POST /api/v1/quotes/{id}/send
  → Toast: "Devis envoyé à Sfax Petrochemical."
```

---

### 3.4 Accept Quote Flow

```
Customer receives email notification:
  "Votre devis QT-2026-004231 est disponible"
  → Link to /quotes/{id}

/quotes/{id} (customer view):
  Page loads with:
    - Line items (no cost/margin)
    - Total TND
    - Expiry countdown
    - [Accepter ce devis] — full width primary (CUSTOMER_APPROVER)
    - [Refuser ce devis] — full width secondary

  Click [Accepter ce devis]:
    1. Confirmation modal appears:
       "En acceptant ce devis, vous confirmez la commande pour 12,450 TND
        selon les conditions indiquées. Cette action est irréversible."
    2. [Confirmer l'acceptation] → POST /api/v1/quotes/{id}/accept
    3. Success: toast "Devis accepté. Une commande a été créée."
    4. Redirect to /orders/{new_order_id}

  Click [Refuser ce devis]:
    1. Modal with required reason textarea (min 10 chars)
    2. [Confirmer le refus] → POST /api/v1/quotes/{id}/reject
    3. Success: toast "Devis refusé."
    4. Stay on /quotes/{id} (now shows rejected badge)

  Quote expired case:
    - Accept/Reject buttons absent
    - Banner: "Ce devis a expiré le 28/07/2026.
              Contactez IDS pour une nouvelle offre."
```

---

### 3.5 Reorder Previous Items Flow

```
Customer on /orders/{id} (delivered order):
  Clicks [Commander à nouveau →]
  → POST /api/v1/quotes/{quote_id}/reorder
  → Returns new draft RFQ ID

Redirect to /rfqs/{new_id}/edit:
  RFQ pre-filled with:
    - Same items (description, qty, UOM)
    - Same delivery address
    - Note: "Réapprovisionnement — basé sur ORD-2026-007341"
  
  Customer reviews + adjusts quantities if needed
  → Submits normally
```

---

### 3.6 Download Certificate Flow

```
CUSTOMER_HSE on /compliance:
  1. Views list of documents with expiry dates
  2. Finds desired certificate
  3. Clicks [↓ Télécharger] or navigates to /compliance/{id}

/compliance/{id}:
  Clicks [Télécharger →]
  → GET /api/v1/compliance/{id}/download
  → Returns { url, expires_at, filename }
  → Browser opens presigned URL in new tab
  → File downloads from MinIO/S3 directly
  → Audit log: compliance_doc_downloaded

  If document is expired:
    Banner: "⚠ Ce document a expiré le 15/09/2026. Un renouvellement est nécessaire."
    Download button still functional (historical records must remain accessible)
```

---

### 3.7 Track Compliance Expiry Flow

```
Automated (background):
  Daily Celery job at 07:00 checks expiry
  → Sends email to CUSTOMER_HSE + IDS_SALES

CUSTOMER_HSE visits /compliance:
  Banner at top (if docs expiring in ≤30 days):
    "⚠ 4 documents expirent dans les 30 prochains jours."
    [Voir les documents concernés →]

  Filter: "Expirant bientôt" tab shows:
    - Documents where expiry_date ≤ today + 30 days AND status = active
    - Sorted ascending by expiry_date
    - Color coding: 0-7 days = error, 8-30 days = warning

Customer dashboard widget:
  "📋 Documents expirant bientôt (4)"
  [Voir bibliothèque →]

CUSTOMER_HSE requests renewal:
  - Opens document detail
  - Contacts IDS via assigned sales rep email link
  (Automated renewal request: V2 feature)
```

---

### 3.8 Configure Managed Inventory Flow (V2)

```
IDS_SALES on /admin/accounts/{id}:
  1. Reviews order history for customer (frequent reorders of same products)
  2. Clicks [Proposer un inventaire géré] (V2 feature flag)
  3. Navigate to /admin/inventory/new?org={id}

/admin/inventory/new:
  1. Select products to include
  2. Set minimum thresholds + target levels per product
  3. Choose pricing model + review frequency
  4. Click [Envoyer la proposition] → POST /api/v1/inventory/contracts

Customer receives notification:
  "IDS vous propose un contrat d'inventaire géré"

Customer on /managed-inventory:
  1. Reviews proposed contract
  2. Clicks [Approuver le contrat] → POST /api/v1/inventory/contracts/{id}/approve
  3. Contract becomes active

When stock falls below threshold:
  System creates draft RFQ automatically
  Customer notified: "Réapprovisionnement suggéré pour Gants nitrile T-L"
  Customer reviews draft RFQ → submits → normal flow continues
```

---

### 3.9 Internal Admin Product Management Flow

```
IDS_ENGINEER visits /admin/products:
  Sees all products (draft, active, internal_only, etc.)
  Filter by status/visibility

Create product:
  Clicks [Nouveau produit] → /admin/products/new
  1. Fill: SKU, name, description, category, brand, UOM
  2. Set pricing: list_price (optional), cost_price (🔴), supplier (🔴)
  3. Set status: draft (default), visibility: internal_only (default)
  4. POST /api/v1/products
  5. Redirect to /admin/products/{id}

Edit product:
  /admin/products/{id}:
  - Tabs: Général · Spécifications · Documents
  - Edit fields → PATCH /api/v1/products/{id}

Publish product:
  Change visibility from internal_only → customer_visible
  Change status from draft → active
  → Product now visible to customers in /catalogue

Attach documents:
  Tab: Documents → [Téléverser un document]
  POST /api/v1/files/upload → POST /api/v1/products/{id}/documents
  
Bulk import:
  /admin/products/import → upload CSV
  → POST /api/v1/products/import (async job)
  → Poll GET /api/v1/products/import/{job_id}
  → Show progress + error report
```

---

## 4. Component Inventory

All components live in `apps/web/src/components/`. Domain-specific feature components live in `apps/web/src/features/`. This inventory prevents duplication before implementation begins.

### 4.1 Layout Components (`components/layout/`)

---

#### `AppShell`

**File:** `components/layout/AppShell.tsx`

**Purpose:** Root authenticated layout container. Renders the correct nav variant based on user role and screen size.

**Props:**
```typescript
interface AppShellProps {
  variant: "sidebar" | "topnav";
  children: React.ReactNode;
}
```

**Renders:**
- `variant="sidebar"` → `<Sidebar>` + main content area (IDS internal)
- `variant="topnav"` → `<TopNav>` + main content area (customer)
- Both: `<TopBar>` for mobile hamburger + notifications
- Handles sidebar collapse state (persisted in `localStorage`)

**Used by:** `(portal)/layout.tsx`

---

#### `Sidebar`

**File:** `components/layout/Sidebar.tsx`

**Purpose:** IDS internal left-side navigation with role-based item filtering, collapse support, and pending-count badges.

**Props:**
```typescript
interface SidebarProps {
  collapsed?: boolean;
  onCollapse?: () => void;
}
```

**Features:**
- Reads `useCurrentUser()` to filter nav items by role
- Reads `usePermission()` for granular item visibility
- Renders count badges via `GET /api/v1/notifications/unread-count` and `GET /api/v1/dashboard` pending counts
- Collapses to 64px icon-only mode on user toggle
- On mobile (< lg): hidden, replaced by `BottomTabBar`

**Never duplicated:** `TopNav` and `Sidebar` are exclusive — one or the other, never both.

---

#### `TopNav`

**File:** `components/layout/TopNav.tsx`

**Purpose:** Customer portal horizontal top navigation bar.

**Props:**
```typescript
interface TopNavProps {
  unreadCount: number;
}
```

**Features:**
- Logo (left)
- Nav links filtered by customer role
- Notification bell with unread badge
- User avatar + dropdown (profile / logout)
- On mobile (< md): collapses to hamburger → drawer

---

#### `TopBar`

**File:** `components/layout/TopBar.tsx`

**Purpose:** Utility bar shown on all authenticated pages: breadcrumbs (desktop), page actions slot, notification bell, user menu.

**Props:**
```typescript
interface TopBarProps {
  showBreadcrumbs?: boolean;
}
```

**Note:** Distinct from `TopNav`. `TopBar` sits above the content area in the IDS sidebar layout. `TopNav` is the full top navigation for customers.

---

#### `BottomTabBar`

**File:** `components/layout/BottomTabBar.tsx`

**Purpose:** Mobile-only tab bar for IDS internal portal (< lg breakpoint). Renders 4 role-appropriate tabs.

**Used on:** Mobile IDS internal only. Hidden on desktop.

---

#### `Breadcrumbs`

**File:** `components/layout/Breadcrumbs.tsx`

**Purpose:** Navigation trail from current page to root.

**Props:**
```typescript
interface BreadcrumbsProps {
  items: Array<{ label: string; href?: string }>;
}
```

**Rules:** Last item has no `href` (current page). Truncates on mobile to `… / parent / current`.

---

#### `PageHeader`

**File:** `components/layout/PageHeader.tsx`

**Purpose:** Standardised top section of every page: title, optional subtitle, optional actions.

**Props:**
```typescript
interface PageHeaderProps {
  title: string;
  subtitle?: string;
  actions?: React.ReactNode;
  backHref?: string;
  badge?: React.ReactNode;
}
```

---

### 4.2 Data Display Components (`components/shared/`)

---

#### `DataTable`

**File:** `components/shared/DataTable.tsx`

**Purpose:** The single reusable table component used across all list pages. Never re-implement a table inline.

**Props:**
```typescript
interface DataTableProps<T> {
  columns: ColumnDef<T>[];
  data: T[];
  isLoading?: boolean;
  emptyState?: React.ReactNode;
  onRowClick?: (row: T) => void;
  selectable?: boolean;
  bulkActions?: BulkAction[];
}
```

**Features:**
- Sortable columns (click header)
- Row hover highlight
- Checkbox selection + bulk action bar
- Loading skeleton (matches column count)
- Empty state slot
- Sticky header
- Horizontal scroll on mobile

---

#### `FilterBar`

**File:** `components/shared/FilterBar.tsx`

**Purpose:** Consistent search + filter row above every data table. Renders search input + filter dropdowns + active filter chips.

**Props:**
```typescript
interface FilterBarProps {
  searchPlaceholder?: string;
  filters: FilterConfig[];
  onFilterChange: (filters: Record<string, string>) => void;
  onClear: () => void;
}

type FilterConfig = {
  key: string;
  label: string;
  options: Array<{ value: string; label: string }>;
};
```

**Features:**
- Debounced search (300ms)
- Active filter chips below the bar
- [Effacer les filtres] button (only when filters are active)

---

#### `StatusBadge`

**File:** `components/shared/StatusBadge.tsx`

**Purpose:** Single source of truth for all status badge rendering. Maps status string to colour + label.

**Props:**
```typescript
interface StatusBadgeProps {
  status: string;
  domain: "rfq" | "quote" | "order" | "compliance" | "product" | "inventory";
  size?: "sm" | "md";
}
```

**Features:**
- Reads from status label maps in `lib/constants.ts`
- Applies correct colour pair (background + text) from the status badge system (§16 UI_UX.md)
- Renders dot + text (never colour alone)
- `size="sm"` for table badges; `size="md"` for detail page badges

---

#### `KPICard`

**File:** `components/shared/KPICard.tsx`

**Purpose:** Dashboard KPI widget with large number, label, and optional trend.

**Props:**
```typescript
interface KPICardProps {
  title: string;
  value: number | string;
  unit?: string;
  href?: string;
  urgency?: "default" | "warning" | "error" | "success";
  icon?: React.ReactNode;
}
```

**Variants via `urgency`:**
- `default` → no coloured border
- `warning` → `border-l-4 border-warning`
- `error` → `border-l-4 border-error` (for expired/overdue counts)
- `success` → `border-l-4 border-success`

---

#### `EmptyState`

**File:** `components/shared/EmptyState.tsx`

**Purpose:** Standardised empty list/page state with contextual icon, title, description, and optional CTA.

**Props:**
```typescript
interface EmptyStateProps {
  icon?: React.ReactNode;
  title: string;
  description?: string;
  action?: {
    label: string;
    href?: string;
    onClick?: () => void;
  };
}
```

**Never:** Render a raw "Aucun résultat" string without using this component.

---

#### `LoadingState`

**File:** `components/shared/LoadingState.tsx`

**Purpose:** Skeleton loader that matches the expected content structure.

**Props:**
```typescript
interface LoadingStateProps {
  variant: "table" | "cards" | "detail" | "full-page";
  rows?: number;
}
```

---

#### `ErrorState`

**File:** `components/shared/ErrorState.tsx`

**Purpose:** Error display for failed API calls at the page or section level.

**Props:**
```typescript
interface ErrorStateProps {
  title?: string;
  description?: string;
  requestId?: string;
  onRetry?: () => void;
}
```

---

#### `PermissionGate`

**File:** `components/shared/PermissionGate.tsx`

**Purpose:** Conditionally render children based on user permission. Renders `null` (not disabled) if permission is absent.

**Props:**
```typescript
interface PermissionGateProps {
  permission: Permission;
  children: React.ReactNode;
  fallback?: React.ReactNode;
}
```

**Security note:** UI only. API-level RBAC is the true enforcement boundary.

---

#### `ConfirmDialog`

**File:** `components/shared/ConfirmDialog.tsx`

**Purpose:** Reusable confirmation modal for destructive or irreversible actions.

**Props:**
```typescript
interface ConfirmDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  title: string;
  description: string;
  confirmLabel?: string;
  cancelLabel?: string;
  variant?: "default" | "destructive";
  onConfirm: () => void | Promise<void>;
  requireTyping?: string; // If set, user must type this string to confirm
}
```

---

#### `NotificationToast`

**File:** `components/shared/NotificationToast.tsx`

**Purpose:** Application-wide toast notification system. Wraps Radix UI Toast.

**Usage:** Via `useToast()` hook — imperative, not declarative.

```typescript
// In any component:
const { toast } = useToast();
toast({ type: "success", title: "Devis accepté", description: "Commande ORD-XXX créée." });
```

**Variants:** `success` · `error` · `warning` · `info`

---

### 4.3 Domain Feature Components (`features/`)

---

#### `ProductCard`

**File:** `features/catalogue/ProductCard.tsx`

**Purpose:** Card rendering of a single product in the grid view.

**Shows:** Image · Name · Brand · Category · UOM · Price (or "Sur devis") · [Ajouter à une demande →]

**Never shows (customer):** Cost price, supplier info

---

#### `ProductSearch`

**File:** `features/catalogue/ProductSearch.tsx`

**Purpose:** Searchable combobox popover that calls `GET /api/v1/products?q=...`. Used inside `RFQLineEditor` to find and auto-fill a catalogue product for a line item.

**Props:**
```typescript
interface ProductSearchProps {
  onSelect: (product: ProductSummary) => void;
  placeholder?: string;
}
```

---

#### `RFQLineEditor`

**File:** `features/rfq/RFQLineEditor.tsx`

**Purpose:** Dynamic list of RFQ line items with add/remove/reorder support. Integrates `ProductSearch` for catalogue matching.

**Props:**
```typescript
interface RFQLineEditorProps {
  lines: RFQLineInput[];
  onChange: (lines: RFQLineInput[]) => void;
  readOnly?: boolean;
}
```

**Features:**
- Drag-to-reorder (using `@dnd-kit/sortable`)
- Each line: description · MPN · quantity · UOM · target price · notes
- [Rechercher dans catalogue] per line
- [+ Ajouter un article] at bottom
- Validation: quantity > 0, description required

---

#### `QuoteLineEditor`

**File:** `features/quotes/QuoteLineEditor.tsx`

**Purpose:** IDS-internal quote line editor. Extends `RFQLineEditor` with price + cost columns.

**Props:**
```typescript
interface QuoteLineEditorProps {
  lines: QuoteLineInput[];
  onChange: (lines: QuoteLineInput[]) => void;
  showCostColumns: boolean; // true for IDS internal
}
```

**Internal cost columns (only when `showCostColumns=true`):**
- Unit cost (🔴)
- Line margin auto-calculated (🔴)

---

#### `QuoteLineTable`

**File:** `features/quotes/QuoteLineTable.tsx`

**Purpose:** Read-only table of quote line items. Used in both customer and IDS detail views.

**Props:**
```typescript
interface QuoteLineTableProps {
  lines: QuoteLineItem[];
  showInternalFields: boolean; // false for customer view
  currency: string;
}
```

**Security:** `showInternalFields=false` in all customer-facing contexts — `unit_cost` and `line_margin` never rendered.

---

#### `FileUpload`

**File:** `features/files/FileUpload.tsx`

**Purpose:** Drag-and-drop file upload component. Handles upload to `POST /api/v1/files/upload` and returns `file_object_id`.

**Props:**
```typescript
interface FileUploadProps {
  purpose: "rfq_attachment" | "compliance" | "quote_document" | "avatar";
  maxFiles?: number;
  onUpload: (fileObjectIds: string[]) => void;
  existingFiles?: UploadedFile[];
}
```

**Features:**
- Drag-and-drop zone
- Camera/gallery access on mobile (via `accept="image/*;capture=environment"`)
- Per-file progress bars
- MIME type + size validation before upload
- Error display per file

---

#### `DocumentViewer`

**File:** `features/files/DocumentViewer.tsx`

**Purpose:** Preview and download document. Shows metadata + calls download endpoint for presigned URL.

**Props:**
```typescript
interface DocumentViewerProps {
  documentId: string;
  downloadEndpoint: string; // e.g. "/api/v1/compliance/{id}/download"
  metadata: DocumentMetadata;
}
```

**Features:**
- PDF preview in `<iframe>` (desktop) — or download link on mobile
- File size, type, language, version display
- [Télécharger] button → opens presigned URL in new tab

---

#### `StatusTimeline`

**File:** `features/shared/StatusTimeline.tsx`

**Purpose:** Vertical timeline of status changes for RFQ, Quote, Order, or Compliance documents.

**Props:**
```typescript
interface StatusTimelineProps {
  events: Array<{
    status: string;
    label: string;
    at: string; // ISO timestamp
    actor?: string;
    isCustomerVisible?: boolean;
  }>;
  domain: "rfq" | "quote" | "order" | "compliance";
  showInternalEvents?: boolean; // false for customer view
}
```

---

#### `CRMActivityFeed`

**File:** `features/crm/CRMActivityFeed.tsx`

**Purpose:** Chronological list of CRM activities for a customer organization. IDS internal only.

**Props:**
```typescript
interface CRMActivityFeedProps {
  organizationId: string;
  showOverdueOnly?: boolean;
}
```

---

### 4.4 Component Reuse Matrix

This matrix ensures components are not reimplemented per feature:

| Component | Used in Pages |
|---|---|
| `DataTable` | `/rfqs`, `/quotes`, `/orders`, `/compliance`, `/admin/accounts`, `/admin/products`, `/admin/users`, `/crm`, all admin list pages |
| `FilterBar` | Same as `DataTable` — always paired |
| `StatusBadge` | Every list page + every detail page |
| `EmptyState` | Every list page, every widget with 0 items |
| `LoadingState` | Every data-fetching page section |
| `ErrorState` | Every data-fetching page section |
| `PermissionGate` | Every conditional action button |
| `ConfirmDialog` | Submit RFQ · Cancel RFQ · Accept/Reject Quote · Cancel Order · Deactivate user · Archive product |
| `PageHeader` | Every authenticated page |
| `Breadcrumbs` | Every page ≥ 2 levels deep |
| `FileUpload` | `/rfqs/new`, `/compliance/new`, `/admin/products/[id]`, `/quotes/[id]` documents |
| `DocumentViewer` | `/compliance/[id]`, `/catalogue/[productId]` (document tab), `/quotes/[id]` (documents tab) |
| `ProductSearch` | `/rfqs/new`, `/rfqs/[id]/edit`, `/quotes/new` |
| `StatusTimeline` | `/rfqs/[id]`, `/quotes/[id]`, `/orders/[id]`, `/compliance/[id]` |
| `KPICard` | `/dashboard` (all variants) |
| `NotificationToast` | App-wide (via hook) |

---

## 5. Page Data Requirements

### 5.1 Data Loading Strategy

**Server-side (React Server Components):**
- Page metadata (title, description)
- Initial auth check (redirect if unauthenticated)
- Static page structure

**Client-side (TanStack Query):**
- All business data (RFQs, quotes, orders, products, etc.)
- Dashboard widgets
- Filter-dependent lists
- Notification counts

**Stale time defaults:**
- Notification unread count: `staleTime: 30_000` (30s) — needs to be fresh
- Dashboard data: `staleTime: 60_000` (1min)
- List data: `staleTime: 60_000` (1min)
- Detail page data: `staleTime: 30_000` (30s)
- Static data (categories, brands): `staleTime: 300_000` (5min)

### 5.2 Query Keys (from `lib/constants.ts`)

Extend `QUERY_KEYS` in `constants.ts` with all missing keys:

```typescript
export const QUERY_KEYS = {
  me: ["auth", "me"],
  notifications: ["notifications"],
  notificationsUnread: ["notifications", "unread-count"],
  dashboard: ["dashboard"],
  dashboardPipeline: ["dashboard", "pipeline"],
  dashboardInactive: ["dashboard", "inactive-customers"],

  organizations: ["organizations"],
  organization: (id: string) => ["organizations", id],
  organizationSites: (id: string) => ["organizations", id, "sites"],

  users: ["users"],
  user: (id: string) => ["users", id],

  products: ["products"],
  product: (id: string) => ["products", id],
  productDocuments: (id: string) => ["products", id, "documents"],
  categories: ["product-categories"],
  brands: ["brands"],

  rfqs: ["rfqs"],
  rfq: (id: string) => ["rfqs", id],
  rfqDocuments: (id: string) => ["rfqs", id, "documents"],

  quotes: ["quotes"],
  quote: (id: string) => ["quotes", id],
  quoteDocuments: (id: string) => ["quotes", id, "documents"],

  orders: ["orders"],
  order: (id: string) => ["orders", id],

  compliance: ["compliance"],
  complianceDoc: (id: string) => ["compliance", id],
  complianceEvents: (id: string) => ["compliance", id, "events"],
  complianceExpiring: ["compliance", "expiring"],
  complianceAssets: ["compliance", "assets"],

  crmActivities: ["crm-activities"],
  crmOverdueFollowups: ["crm-activities", "overdue"],

  inventoryContracts: ["inventory-contracts"],
  inventoryContract: (id: string) => ["inventory-contracts", id],

  auditLogs: ["audit-logs"],
  aiRecommendations: ["ai", "recommendations"],
} as const;
```

### 5.3 Critical Prefetch Targets

These queries should be prefetched in the `(portal)/layout.tsx` to avoid waterfall loading:

```typescript
// Prefetch on portal load:
await queryClient.prefetchQuery({ queryKey: QUERY_KEYS.me })
await queryClient.prefetchQuery({ queryKey: QUERY_KEYS.notificationsUnread })
await queryClient.prefetchQuery({ queryKey: QUERY_KEYS.dashboard })
```

---

## 6. Role & Permission Visibility Rules

### 6.1 Route-Level Access

| Route Pattern | Allowed Roles | Redirect if Denied |
|---|---|---|
| `/(auth)/*` | Unauthenticated only | `/dashboard` if logged in |
| `/(portal)/*` | All authenticated | `/login` if not |
| `/(portal)/rfqs/new` | CUSTOMER_BUYER, CUSTOMER_ADMIN, CUSTOMER_MAINTENANCE | `/rfqs` with 403 toast |
| `/(portal)/quotes/[id]` (accept button) | CUSTOMER_APPROVER, CUSTOMER_ADMIN | Button hidden (PermissionGate) |
| `/(portal)/crm/*` | IDS_SALES, IDS_MANAGER, IDS_ADMIN | 403 page (not redirect) |
| `/(portal)/admin/*` | IDS_ADMIN, IDS_MANAGER, IDS_SALES, IDS_ENGINEER | 403 page |
| `/(portal)/admin/users` | IDS_ADMIN only | 403 page |
| `/(portal)/admin/settings` | IDS_ADMIN only | 403 page |
| `/(portal)/compliance/new` | IDS_ENGINEER, IDS_ADMIN | 403 page |
| `/(portal)/quotes/new` | IDS internal (quote:create) | 403 page |
| `/(portal)/quotes/[id]/approve` | IDS_MANAGER, IDS_ADMIN | 403 page |

### 6.2 UI Element Visibility by Role

| UI Element | Condition |
|---|---|
| Cost/margin columns in QuoteLineTable | `showInternalFields = user.can("quote:read:internal")` |
| Internal notes panel | `user.is_ids_internal` |
| [Créer un devis] on RFQ detail | `user.can("quote:create")` |
| [Approuver] on quote detail | `user.can("quote:approve")` |
| [Envoyer au client] on quote detail | `user.can("quote:send")` |
| [Accepter] / [Refuser] on quote | `user.can("quote:accept")` |
| [Nouvelle demande] (RFQ creation) | `user.can("rfq:create")` |
| [Annuler] on RFQ (customer) | Status in `[draft, submitted]` AND customer owns it |
| [Annuler] on RFQ (IDS) | Status not terminal AND `user.can("rfq:manage")` |
| Expiry column in compliance | All users with `compliance:read` |
| Marge brute in quote list | `user.can("quote:read:internal")` |
| Pipeline metrics on dashboard | `user.can("dashboard:internal")` |
| CRM activities tab | `user.can("crm:read")` |
| 🔴 Internal labels on cost fields | Always shown in IDS internal context |

### 6.3 Navigation Visibility

Handled by `Sidebar` and `TopNav` using `usePermission()`:

```typescript
// In Sidebar.tsx
const navItems = NAV_ITEMS.filter(item =>
  !item.requiredPermission || user.can(item.requiredPermission)
);
```

`NAV_ITEMS` is a static config array defined in `lib/constants.ts` (not `QUERY_KEYS`):

```typescript
export const SIDEBAR_NAV_ITEMS = [
  { label: "Tableau de bord", href: "/dashboard", icon: LayoutDashboard, requiredPermission: "dashboard:read" },
  { label: "Clients", href: "/admin/accounts", icon: Building2, requiredPermission: "org:read" },
  { label: "Demandes", href: "/rfqs", icon: FileText, requiredPermission: "rfq:read:all", badgeKey: "rfq_pending" },
  { label: "Devis", href: "/quotes", icon: Quote, requiredPermission: "quote:read:all", badgeKey: "quote_pending_approval" },
  { label: "Commandes", href: "/orders", icon: Package, requiredPermission: "order:read:all" },
  { label: "Catalogue", href: "/catalogue", icon: Archive, requiredPermission: "catalogue:read" },
  { label: "Conformité", href: "/compliance", icon: Shield, requiredPermission: "compliance:read" },
  { label: "CRM", href: "/crm", icon: Users, requiredPermission: "crm:read" },
  { label: "Utilisateurs", href: "/admin/users", icon: UserCog, requiredPermission: "user:manage", idsOnly: true },
] as const;
```

---

## 7. Shared Hooks Reference

All hooks live in `apps/web/src/hooks/`. They must not be duplicated in feature directories.

| Hook | File | Purpose |
|---|---|---|
| `useCurrentUser` | `hooks/useCurrentUser.ts` | Returns `User | null` from `AuthContext` |
| `usePermission(p)` | `hooks/usePermission.ts` | `boolean` — does current user have permission `p`? |
| `usePagination` | `hooks/usePagination.ts` | Manages `page`/`page_size` from URL search params |
| `useToast` | `hooks/useToast.ts` | Imperative toast dispatch |
| `useFileUpload` | `hooks/useFileUpload.ts` | File drag-drop, progress, MIME validation, upload to API |
| `useDebounce` | `hooks/useDebounce.ts` | Debounce value for search inputs (300ms) |
| `useConfirm` | `hooks/useConfirm.ts` | Imperative confirmation dialog (returns a Promise) |
| `useDownload` | `hooks/useDownload.ts` | Fetches presigned URL and opens in new tab |

**Feature-specific query hooks** live in feature directories (e.g., `features/rfq/useRFQs.ts`) and wrap TanStack Query calls to API endpoints in `lib/api/endpoints/`.

---

## 8. Implementation Order

Milestones for incremental frontend implementation (maps to backend milestone plan):

### Milestone 2 — Auth + Layout + Catalogue

**Priority: Unblock all other work**

1. `(auth)/login/page.tsx` + `LoginForm` feature
2. `(portal)/layout.tsx` — auth guard + AppShell routing
3. `AppShell`, `Sidebar`, `TopNav`, `TopBar`, `BottomTabBar`, `Breadcrumbs`, `PageHeader`
4. `/dashboard` — placeholder with loading state (real data in milestone 5)
5. `/catalogue` + `/catalogue/[productId]` — product browse + detail
6. `DataTable`, `FilterBar`, `EmptyState`, `LoadingState`, `ErrorState`
7. `StatusBadge`, `KPICard`, `PermissionGate`, `ConfirmDialog`, `NotificationToast`

### Milestone 3 — RFQ + Quote Customer Flows

1. `/rfqs` list + `/rfqs/new` + `/rfqs/[id]`
2. `RFQLineEditor`, `ProductSearch`, `FileUpload`
3. `/quotes` list + `/quotes/[id]` (accept/reject)
4. `QuoteLineTable`, `StatusTimeline`
5. IDS: `/rfqs/[id]` (assign + internal notes) + `/quotes/new` + `/quotes/[id]/approve`
6. `QuoteLineEditor`, `InternalCostPanel`

### Milestone 4 — Orders + Compliance + CRM

1. `/orders` list + `/orders/[id]`
2. `OrderEventTimeline`, `TrackingForm`
3. `/compliance` list + `/compliance/[id]` + `/compliance/new` (IDS)
4. `DocumentViewer`, `ComplianceExpiryBadge`
5. `/crm` + `CRMActivityFeed`
6. `/admin/accounts` + `/admin/accounts/[id]` (IDS)

### Milestone 5 — Dashboards + Notifications + Polish

1. Full customer dashboard variants (buyer, HSE, approver)
2. Full IDS dashboard variants (sales, manager, warehouse)
3. Notification inbox popover + `/notifications` page
4. `/profile` + `ChangePasswordForm`
5. `/settings/team` (CUSTOMER_ADMIN user management)
6. `/admin/users` + `/admin/products/*` (IDS)
7. Mobile testing + responsive polish
8. `BottomTabBar` implementation for IDS mobile

### Milestone 6+ — AI + Managed Inventory (V2)

1. AI extraction UI in `/rfqs/new`
2. AI quote copilot UI in `/quotes/new`
3. `/managed-inventory` pages
4. AI compliance assistant in `/compliance`
5. Reorder recommendations widget on dashboard
