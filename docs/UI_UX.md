# IDS SupplyOS — UI/UX Specification & Design System

> **Version:** 2.0 (supersedes scaffold)
> **Status:** Authoritative — all frontend implementation must follow this document
> **Created:** 2026-07-28
> **Last Updated:** 2026-07-28
> **Stack:** Next.js 14 App Router · TypeScript · Tailwind CSS · shadcn/ui · Radix UI

---

## Table of Contents

1. [Design Principles](#1-design-principles)
2. [Brand Personality](#2-brand-personality)
3. [Colour Palette](#3-colour-palette)
4. [Typography](#4-typography)
5. [Spacing System](#5-spacing-system)
6. [Responsive Breakpoints](#6-responsive-breakpoints)
7. [Layout Grid](#7-layout-grid)
8. [Core UI Components](#8-core-ui-components)
9. [Navigation Model](#9-navigation-model)
10. [Customer Portal — Information Architecture](#10-customer-portal--information-architecture)
11. [IDS Internal Portal — Information Architecture](#11-ids-internal-portal--information-architecture)
12. [Dashboard Design Principles](#12-dashboard-design-principles)
13. [Table, Filter & Search Patterns](#13-table-filter--search-patterns)
14. [Form Patterns](#14-form-patterns)
15. [File Upload Patterns](#15-file-upload-patterns)
16. [Status Badge System](#16-status-badge-system)
17. [Empty, Loading & Error States](#17-empty-loading--error-states)
18. [Accessibility Requirements](#18-accessibility-requirements)
19. [Mobile UX Rules](#19-mobile-ux-rules)
20. [Multilingual & RTL Considerations](#20-multilingual--rtl-considerations)

---

## 1. Design Principles

### 1.1 The Four Pillars

**Trustworthy** — Industrial procurement involves commercial commitments, safety certifications, and financial decisions. Every pixel must communicate reliability: clean layouts, consistent patterns, unambiguous status indicators, and no decorative elements that distract from data.

**Technical** — Users are engineers, procurement officers, HSE specialists, and warehouse operators. They understand data. The UI does not need to hide complexity — it needs to organise it. Dense but readable tables beat simplified card grids for power users.

**Operational** — The platform is used during active work: submitting an urgent RFQ before a production line stops, approving a quote on a phone between factory visits, checking compliance before an audit. Every interaction must be fast, direct, and forgiving.

**Human** — Despite being industrial, IDS SupplyOS is not cold. Language is clear and friendly, confirmations are reassuring, and error messages tell users what to do next. The platform feels like a competent colleague, not a bureaucratic system.

### 1.2 Priority Hierarchy

When design decisions conflict, resolve in this order:

1. **Clarity** — Can the user immediately understand what this is and what to do?
2. **Speed** — Is the critical action reachable in ≤ 3 clicks from the dashboard?
3. **Safety** — Is it impossible to perform a destructive action accidentally?
4. **Density** — Can power users see more data without scrolling?
5. **Polish** — Does it look professional without being ornate?

### 1.3 Anti-Patterns to Avoid

| Anti-Pattern | Reason |
|---|---|
| Skeleton loaders on every tiny element | Industrial users find excessive shimmer animations distracting |
| Modals for navigation | Navigation belongs in nav; modals are for focused actions only |
| Infinite scroll on procurement lists | Users need to find RFQ #47 from last month — pagination + search is better |
| Auto-advancing forms (wizard patterns) | Industrial forms need review before submission |
| Colour as the only status indicator | Colour-blind users exist; always pair colour with text or icon |
| "Smart" empty states that auto-create | Never auto-create business records; always require explicit action |
| Hiding actions behind hover | Mobile users cannot hover |

---

## 2. Brand Personality

### 2.1 Personality Descriptors

| Attribute | Expression |
|---|---|
| **Reliable** | Consistent layouts, predictable interactions, no surprises |
| **Expert** | Technical terminology is respected, not dumbed down |
| **Efficient** | Short labels, direct actions, no marketing copy in the UI |
| **Local** | French-first, Tunisian context (TND currency, Arabic script ready) |
| **Professional** | Clean, structured, enterprise-quality — not consumer flashy |

### 2.2 Tone of Voice (UI Strings)

- **Imperative, active:** "Soumettre", not "Veuillez soumettre votre demande"
- **Specific, not vague:** "Devis expiré le 28/07/2026", not "Ce devis n'est plus valable"
- **Reassuring on success:** "Demande soumise. Mohamed Ayari sera notifié.", not just "Succès"
- **Helpful on error:** "Ajoutez au moins un article avant de soumettre.", not "Erreur de validation"
- **Respectful of urgency:** No "Did you mean to do that?" for non-destructive actions

---

## 3. Colour Palette

All colour tokens are defined in `apps/web/tailwind.config.ts`. This section is the canonical reference.

### 3.1 Brand Colours

```
brand-600: #1B4B8A  ← Primary — IDS deep blue (all primary actions, selected states, links)
brand-500: #3370BE  ← Hover on primary
brand-700: #163D72  ← Active/pressed on primary
brand-100: #DDEAF8  ← Light background — selected rows, chips, tag backgrounds
brand-50:  #EFF4FB  ← Very light — hover on subtle elements
```

**Usage rules:**
- `brand-600` is the only colour used for primary interactive elements (buttons, links, active nav)
- Never use `brand-600` text on a white background for decorative purposes — reserve it for actionable elements
- `brand-100` is the row hover/selected background in tables

### 3.2 Accent Colour

```
accent-500: #F97316  ← Industrial orange (CTAs, urgent badges, notification dots)
accent-600: #EA580C  ← Hover on accent CTAs
```

**Usage rules:**
- Use `accent-500` sparingly — only for the most important call-to-action on a page, or for urgent status indicators
- Never use orange and brand blue on the same interactive element simultaneously
- Appropriate for: "Nouvelle demande" primary CTA, compliance expiry urgency badges, unread notification count

### 3.3 Status Colours

```
success:       #16A34A  ← Text/icon on light background
success-light: #DCFCE7  ← Badge background, alert backgrounds
success-dark:  #14532D  ← Text on success-light background

warning:       #D97706  ← Text/icon
warning-light: #FEF3C7  ← Badge background
warning-dark:  #78350F  ← Text on warning-light

error:         #DC2626  ← Text/icon
error-light:   #FEE2E2  ← Badge background
error-dark:    #7F1D1D  ← Text on error-light
```

**Usage rules:**
- Status colours are always used as pairs: `error-light` background with `error-dark` text
- Never use raw `error: #DC2626` as a background colour — use `error-light`
- Success green is for terminal positive states only (delivered, accepted) — not for "in progress" states

### 3.4 Neutral Greys

```
neutral-900: #111827  ← Primary text (headings, body)
neutral-800: #1F2937  ← Secondary body text
neutral-700: #374151  ← Tertiary text
neutral-600: #4B5563  ← Placeholder text, disabled labels
neutral-500: #6B7280  ← Captions, metadata, timestamps
neutral-400: #9CA3AF  ← Disabled text
neutral-300: #D1D5DB  ← Disabled borders
neutral-200: #E5E7EB  ← Standard borders, dividers
neutral-100: #F3F4F6  ← Table row alternating (optional), sidebar background
neutral-50:  #F9FAFB  ← Page background, table header background
```

### 3.5 Semantic CSS Custom Properties

Defined in `globals.css` as CSS custom properties for shadcn/ui compatibility:

```css
--background: neutral-50    /* Page background */
--foreground: neutral-900   /* Primary text */
--card: white               /* Card surface */
--primary: brand-600        /* Primary interactive */
--primary-foreground: white
--secondary: neutral-100    /* Secondary buttons, chips */
--muted: neutral-100        /* Muted backgrounds */
--muted-foreground: neutral-500
--border: neutral-200       /* All borders */
--input: neutral-200        /* Input borders */
--ring: brand-600           /* Focus ring */
--destructive: error        /* Destructive actions */
```

### 3.6 Contrast Ratios (WCAG AA)

| Foreground | Background | Ratio | Pass AA |
|---|---|---|---|
| neutral-900 on neutral-50 | #111827 on #F9FAFB | 16.8:1 | ✅ |
| brand-600 on white | #1B4B8A on #FFFFFF | 7.4:1 | ✅ |
| error-dark on error-light | #7F1D1D on #FEE2E2 | 7.1:1 | ✅ |
| warning-dark on warning-light | #78350F on #FEF3C7 | 6.8:1 | ✅ |
| success-dark on success-light | #14532D on #DCFCE7 | 7.3:1 | ✅ |
| neutral-500 on white | #6B7280 on #FFFFFF | 4.6:1 | ✅ (just passes) |
| white on brand-600 | #FFFFFF on #1B4B8A | 7.4:1 | ✅ |

---

## 4. Typography

Font family: **Inter** (Google Fonts) — loaded via `next/font/google` for performance.
Fallback: `system-ui, -apple-system, sans-serif`
Monospace (for codes, IDs): **JetBrains Mono**

### 4.1 Type Scale

| Name | Class | Size | Line Height | Weight | Usage |
|---|---|---|---|---|---|
| Display | `text-4xl font-bold` | 36px | 40px | 700 | Page-level headings (rare) |
| Page Title | `text-3xl font-semibold` | 30px | 36px | 600 | Module landing pages |
| Section Title | `text-xl font-semibold` | 20px | 28px | 600 | Card/panel headings |
| Card Title | `text-lg font-medium` | 18px | 28px | 500 | Widget and card titles |
| Body Large | `text-base font-normal` | 16px | 24px | 400 | Default body, form labels |
| Body | `text-sm font-normal` | 14px | 20px | 400 | Table cells, descriptions |
| Caption | `text-xs font-normal` | 12px | 16px | 400 | Timestamps, metadata, helper text |
| Label | `text-xs font-medium` | 12px | 16px | 500 | Form labels, column headers |
| Mono | `font-mono text-sm` | 14px | 20px | 400 | Reference numbers (RFQ-2026-...), IDs |

### 4.2 Typography Rules

**Reference numbers** (RFQ, quote, order) use `font-mono` to visually distinguish them from natural language. This prevents misreadings of similar characters (0/O, 1/l/I).

```
RFQ-2026-001847  ← font-mono, neutral-700
QT-2026-004231   ← font-mono, neutral-700
```

**Amounts** (TND, currency) use `font-mono tabular-nums` so columns align precisely:
```
10,450.5000 TND
 1,166.2500 TND  ← columns align
```

**Status text** is always accompanied by an icon or colour — never text alone.

**Line length limit:** Body text columns max 72 characters (≈ 640px at 14px). Long descriptions in detail panels should not span the full viewport width.

---

## 5. Spacing System

Based on Tailwind's default spacing scale (1 unit = 4px). IDS SupplyOS uses a disciplined subset:

### 5.1 Spacing Tokens

| Token | px | rem | Use |
|---|---|---|---|
| `space-1` | 4px | 0.25rem | Icon gaps, tight inline spacing |
| `space-2` | 8px | 0.5rem | Small gaps within components |
| `space-3` | 12px | 0.75rem | Form field internal padding |
| `space-4` | 16px | 1rem | Standard component padding, card inner gap |
| `space-5` | 20px | 1.25rem | Table row vertical padding (generous) |
| `space-6` | 24px | 1.5rem | Section gaps, card-to-card margins |
| `space-8` | 32px | 2rem | Major section separators |
| `space-12` | 48px | 3rem | Page-level vertical rhythm |
| `space-16` | 64px | 4rem | Empty state illustration spacing |

### 5.2 Component Spacing Rules

| Component | Padding | Gap |
|---|---|---|
| Page container | `px-6 py-8` (desktop) / `px-4 py-6` (mobile) | — |
| Card | `p-6` | — |
| Compact card | `p-4` | — |
| Table cell | `px-4 py-3` | — |
| Button (default) | `px-4 py-2` | — |
| Button (large) | `px-6 py-3` | — |
| Form field | `px-3 py-2` | — |
| Badge | `px-2 py-0.5` | — |
| Page header | `mb-6` below | `gap-4` between title and actions |
| Filter bar | `gap-3` between filters | `mb-4` below |

### 5.3 Vertical Rhythm

Inside a page:
```
Page Header (title + actions)
  ↕ mb-6
Filter/Search bar
  ↕ mb-4
Data Table or Content
  ↕ mt-4
Pagination
```

---

## 6. Responsive Breakpoints

### 6.1 Breakpoints (Tailwind defaults — unchanged)

| Name | Min width | CSS | Typical device |
|---|---|---|---|
| `sm` | 640px | `@media (min-width: 640px)` | Large phone landscape, small tablet |
| `md` | 768px | `@media (min-width: 768px)` | Tablet portrait |
| `lg` | 1024px | `@media (min-width: 1024px)` | Tablet landscape, laptop |
| `xl` | 1280px | `@media (min-width: 1280px)` | Desktop standard |
| `2xl` | 1536px | `@media (min-width: 1536px)` | Large monitor |

### 6.2 Design Targets by Persona

| Persona | Primary Device | Design Priority |
|---|---|---|
| Karim (CUSTOMER_BUYER) | Desktop (90%) + mobile status checks | Full desktop experience; mobile read-only |
| Riadh (CUSTOMER_MAINTENANCE) | **Mobile-first** (factory floor) | Must work one-handed on a phone |
| Sana (CUSTOMER_HSE) | Desktop | Dense document lists; print-optimised |
| Mehdi (CUSTOMER_APPROVER) | **Mobile** (on the go) | One-tap approve/reject — critical |
| Mohamed (IDS_SALES) | Laptop (office) + mobile (visits) | Full desktop; mobile CRM logging |
| Yasmine (IDS_ENGINEER) | Desktop (large files) | File upload, catalogue management |
| Amine (IDS_WAREHOUSE) | Desktop terminal + mobile | Order queue; quick status update |
| Leila (IDS_MANAGER) | Desktop + mobile approvals | Dashboard first; mobile approval flow |

### 6.3 Responsive Strategy

**Mobile-first CSS** — write base styles for mobile, add complexity at larger breakpoints.

**No feature hiding on mobile.** Customers must be able to submit an RFQ, view a quote, and track an order on a phone. Features may be simplified on mobile but never removed.

---

## 7. Layout Grid

### 7.1 IDS Internal Portal Layout

```
┌──────────────────────────────────────────────────────────────────┐
│ SIDEBAR (240px, fixed)     │  MAIN CONTENT AREA (flex-1)         │
│                            │                                      │
│  ┌─ IDS Logo ─────────┐   │  ┌─ TOP BAR ───────────────────┐   │
│  │  IDS SupplyOS       │   │  │ Breadcrumb | Actions | Bell  │   │
│  └────────────────────┘   │  └─────────────────────────────┘   │
│                            │                                      │
│  ┌─ Nav Group ─────────┐  │  ┌─ PAGE HEADER ───────────────┐   │
│  │ 📊 Tableau de bord  │  │  │ Title                        │   │
│  └────────────────────┘   │  │ Subtitle / description       │   │
│  ┌─ Nav Group ─────────┐  │  │ Primary CTA button           │   │
│  │ 🏢 Clients          │  │  └─────────────────────────────┘   │
│  │ 📦 Catalogue        │  │                                      │
│  │ 📋 Demandes (RFQ) 3 │  │  ┌─ FILTER BAR ────────────────┐   │
│  │ 💬 Devis          1 │  │  │ Search | Status | Date | ... │   │
│  │ 📦 Commandes        │  │  └─────────────────────────────┘   │
│  │ 📄 Conformité       │  │                                      │
│  │ 💼 CRM              │  │  ┌─ DATA TABLE ────────────────┐   │
│  └────────────────────┘   │  │ ... rows ...                 │   │
│  ┌─ Nav Group ─────────┐  │  └─────────────────────────────┘   │
│  │ ⚙️ Administration   │  │                                      │
│  └────────────────────┘   │  ┌─ PAGINATION ────────────────┐   │
│                            │  │ Showing 1–25 of 83   < 1 2 >│   │
│  ┌─ User Menu ─────────┐  │  └─────────────────────────────┘   │
│  │ Mohamed Ayari ▾     │  │                                      │
│  └────────────────────┘   │                                      │
└──────────────────────────────────────────────────────────────────┘
```

**Sidebar behaviour:**
- Fixed on `lg+` — does not scroll with content
- Width: 240px collapsed to icon-only 64px (user-toggleable, state persisted in `localStorage`)
- On `md` and below: collapses to a drawer (hamburger menu in top bar)
- On `sm` and below: bottom tab bar (see §19 Mobile UX)

### 7.2 Customer Portal Layout

```
┌──────────────────────────────────────────────────────────────────┐
│  TOP NAVIGATION (64px, sticky)                                   │
│  [Logo] Mes demandes  Mes devis  Mes commandes  Conformité  [👤] │
└──────────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────────┐
│  MAIN CONTENT (max-w-7xl, mx-auto, px-6)                         │
│                                                                    │
│  ┌─ PAGE HEADER ────────────────────────────────────────────┐   │
│  │ Title                                    [Primary CTA]    │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                    │
│  ┌─ CONTENT ─────────────────────────────────────────────────┐  │
│  │ Context-dependent: Dashboard cards, table, form, detail    │  │
│  └───────────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────────────┘
```

**Customer portal rationale:** A sidebar with 6+ items would be overwhelming for a customer who only cares about their RFQs, quotes, and orders. The top navigation is simpler and more appropriate. It also gives more horizontal width for content on smaller screens.

### 7.3 Content Width

| Context | Max width | Class |
|---|---|---|
| Page content (standard) | 1280px | `max-w-7xl mx-auto` |
| Narrow forms (create/edit) | 768px | `max-w-3xl mx-auto` |
| Wide tables (full bleed) | 100% | `w-full` |
| Detail panels | 1024px | `max-w-5xl mx-auto` |
| Reading width (descriptions) | 672px | `max-w-2xl` |

### 7.4 Detail Page Layout (Split View)

For RFQ, Quote, Order detail pages on desktop (`lg+`):

```
┌─────────────────────────────────┬─────────────────────────────┐
│  LEFT PANEL (60%)               │  RIGHT PANEL (40%)           │
│  Main entity data               │  Status & Actions            │
│  Line items table               │  Status history timeline     │
│  Documents                      │  Assignee / contact          │
│                                 │  Metadata (dates, ref)       │
└─────────────────────────────────┴─────────────────────────────┘
```

On mobile: panels stack vertically (right panel moves to top — actions first).

---

## 8. Core UI Components

All components use shadcn/ui primitives (Radix UI) styled with Tailwind. Components live in `apps/web/src/components/`.

### 8.1 Button

**Variants:**

| Variant | Class | Use |
|---|---|---|
| Primary | `bg-brand-600 text-white hover:bg-brand-500` | The single most important action on the page |
| Secondary | `bg-white border border-neutral-200 text-neutral-700 hover:bg-neutral-50` | Secondary actions, filters |
| Destructive | `bg-error text-white hover:bg-red-700` | Delete, cancel, reject |
| Ghost | `text-neutral-600 hover:bg-neutral-100` | Tertiary, icon-only, table row actions |
| Link | `text-brand-600 underline-offset-4 hover:underline` | Inline text links |
| Outline Accent | `border border-accent-500 text-accent-600 hover:bg-accent-50` | Rare: urgent CTAs (compliance renewal) |

**Sizes:**

| Size | Padding | Font | Use |
|---|---|---|---|
| Large | `px-6 py-3 text-base` | 16px | Page-level primary CTA ("Nouvelle demande") |
| Default | `px-4 py-2 text-sm` | 14px | Standard actions |
| Small | `px-3 py-1.5 text-xs` | 12px | Table row actions, badges with action |
| Icon | `p-2` | — | Icon-only buttons (must have `aria-label`) |

**Rules:**
- Only one Primary button per page region
- Destructive buttons require confirmation (modal or inline alert)
- Loading state: replace button label with spinner + disabled
- Full-width on mobile forms

### 8.2 Input & Form Controls

All form controls use `border border-neutral-200 rounded bg-white` with `focus:ring-2 focus:ring-brand-600 focus:ring-offset-0 focus:border-transparent`.

| Control | Component | Notes |
|---|---|---|
| Text input | `<Input>` | Standard single-line |
| Textarea | `<Textarea>` | Auto-resize preferred for description fields |
| Select | `<Select>` (Radix) | For known option sets (status, category, role) |
| Combobox | `<Command>` (shadcn) | Searchable dropdown for organisations, products |
| Date picker | `<Calendar>` + `<Popover>` | Native input on mobile; Radix on desktop |
| Checkbox | `<Checkbox>` | Single toggle or multi-select in tables |
| Radio group | `<RadioGroup>` | Mutually exclusive options (max 4 visible) |
| Switch | `<Switch>` | Boolean toggles (is_active, visibility) |
| Number input | `<Input type="number">` | With `inputMode="decimal"` for mobile keyboards |

### 8.3 Card

```
┌─────────────────────────────────────────────────────┐
│  Card Title                          [Action button] │
├─────────────────────────────────────────────────────┤
│  Card content                                        │
│                                                      │
└─────────────────────────────────────────────────────┘
```

**Variants:**

| Variant | Style | Use |
|---|---|---|
| Default | `bg-white border border-neutral-200 rounded-lg shadow-card p-6` | Standard content card |
| Stat | `bg-white border rounded-lg p-4` + large number | Dashboard KPI widgets |
| Alert | Coloured border-left (4px solid status-colour) | Status-contextual information |
| Compact | `p-4` | Tight layouts, sidebar cards |

**Hover:** `hover:shadow-card-hover transition-shadow duration-150` only on clickable cards.

### 8.4 Badge / Status Badge

See §16 for the complete status badge system.

### 8.5 Table

See §13 for complete table, filter, and search patterns.

### 8.6 Dialog / Modal

```
┌─────────────────────────────────────────────────────┐
│  Modal Title                                    [✕]  │
├─────────────────────────────────────────────────────┤
│  Modal body content                                  │
│  (form, confirmation text, document preview)         │
│                                                      │
├─────────────────────────────────────────────────────┤
│  [Cancel]                            [Primary CTA]   │
└─────────────────────────────────────────────────────┘
```

**Size variants:**

| Size | Max Width | Use |
|---|---|---|
| Small | 400px | Simple confirmations, single-field edit |
| Default | 560px | Standard forms (create user, add site) |
| Large | 768px | Complex forms (create RFQ, create quote) |
| Full | 100% viewport | Document preview, multi-step flows (mobile) |

**Rules:**
- Clicking outside the modal dismisses it only for informational modals — not for forms with unsaved data
- `Escape` key always dismisses (with unsaved data warning if applicable)
- Focus is trapped inside the modal (Radix handles this)
- First input in a form modal receives focus on open
- Do not nest modals

### 8.7 Toast Notifications

Appear from bottom-right (desktop) or bottom-center (mobile). Maximum 3 visible simultaneously.

| Type | Colour | Duration | Icon |
|---|---|---|---|
| Success | `success` | 4 seconds | ✓ |
| Error | `error` | 6 seconds (persistent option) | ✗ |
| Warning | `warning` | 8 seconds | ⚠ |
| Info | `brand` | 5 seconds | ℹ |

**Content rules:**
- Title: ≤ 60 characters
- Description: ≤ 120 characters
- Optional action button (e.g., "Voir le devis")
- `INTERNAL_ERROR` toasts show `request_id` for support

### 8.8 Tabs

Used within detail pages to organise secondary content without navigation:

```
┌──────┬──────────┬───────────┬───────────┐
│ Info │ Articles │ Documents │ Historique│
└──────┴──────────┴───────────┴───────────┘
         ↑ active (brand-600 underline)
```

**Rules:**
- Max 5 tabs on a single panel
- Tab label: noun or noun phrase, ≤ 15 characters
- Tab content does not cause page navigation (URL hash is OK)
- Default to the most-used tab (Info / Articles)

### 8.9 Notification Inbox

Available via bell icon in the top bar. Opens as a popover (desktop) or full page (mobile).

```
┌─────────────────────────────────────────┐
│ Notifications                  [Tout lu]│
├─────────────────────────────────────────┤
│ ● Devis QT-2026-004231 disponible       │
│   Il y a 5 minutes         [Voir →]     │
├─────────────────────────────────────────┤
│   RFQ-2026-001847 en cours d'examen     │
│   Il y a 2 heures          [Voir →]     │
├─────────────────────────────────────────┤
│           Voir toutes les notifications │
└─────────────────────────────────────────┘
```

**Rules:**
- Unread count badge on bell icon: `accent-500` background, white text
- Unread items: `bg-brand-50` left border
- Each notification links directly to the relevant record
- "Tout lu" marks all notifications read via `POST /api/v1/notifications/read-all`

### 8.10 Breadcrumb

```
Tableau de bord / Demandes de devis / RFQ-2026-001847
```

- Present on all pages ≥ 2 levels deep
- Last item: not linked (current page)
- Separator: `/` in `neutral-400`
- Truncates to `… / Parent / Current` on mobile

### 8.11 PermissionGate

A wrapper component that renders its children only if the current user has the specified permission:

```tsx
<PermissionGate permission="quote:approve">
  <ApproveQuoteButton quoteId={id} />
</PermissionGate>
```

**Rules:**
- Never rely on PermissionGate alone for security — it is UX only
- API-level RBAC is always the true enforcement boundary
- Component renders `null` (not disabled state) for missing permissions — the action does not exist for that user

---

## 9. Navigation Model

### 9.1 IDS Internal Portal — Sidebar Navigation

Navigation groups and items, ordered by usage frequency:

```
IDS SupplyOS Logo
──────────────────
[Tableau de bord]           → /dashboard          (all IDS roles)

COMMERCIAL
[Clients]                   → /admin/organizations (IDS_SALES+)
[Demandes de devis]   [N]   → /rfqs               (IDS_SALES+)
[Devis]               [N]   → /quotes             (IDS_SALES+)
[Commandes]                 → /orders             (all IDS roles)

CATALOGUE
[Catalogue produits]        → /catalogue          (all IDS roles)
[Conformité]                → /compliance         (IDS_ENGINEER+)

VENTES
[CRM]                       → /crm                (IDS_SALES+)

ADMINISTRATION
[Utilisateurs]              → /admin/users        (IDS_ADMIN)
[Paramètres]                → /admin/settings     (IDS_ADMIN)
──────────────────
[Mohamed Ayari]             → /profile
[Déconnexion]
```

**[N] = unread/pending count badge**

**Visibility by role:**

| Nav Item | IDS_ADMIN | IDS_MANAGER | IDS_SALES | IDS_ENGINEER | IDS_WAREHOUSE | IDS_SUPPORT |
|---|---|---|---|---|---|---|
| Dashboard | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Clients | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ |
| Demandes (RFQ) | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ |
| Devis | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ |
| Commandes | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Catalogue | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Conformité | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ |
| CRM | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ |
| Utilisateurs | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |

### 9.2 Customer Portal — Top Navigation

```
[IDS SupplyOS Logo]  Mes demandes  Mes devis  Mes commandes  Conformité  [🔔 3] [👤]
```

**Visibility by customer role:**

| Nav Item | CUSTOMER_ADMIN | CUSTOMER_BUYER | CUSTOMER_APPROVER | CUSTOMER_HSE | CUSTOMER_MAINTENANCE |
|---|---|---|---|---|---|
| Mes demandes | ✅ | ✅ | ✅ | ✅ | ✅ |
| Mes devis | ✅ | ✅ | ✅ | ❌ | ❌ |
| Mes commandes | ✅ | ✅ | ✅ | ❌ | ✅ |
| Conformité | ✅ | ❌ | ❌ | ✅ | ❌ |
| Catalogue | ✅ | ✅ | ✅ | ✅ | ✅ |

**HSE-specific:** `CUSTOMER_HSE` sees **Conformité** as the primary nav item (not Mes demandes). Their dashboard is compliance-focused.

### 9.3 Active State

Active nav items use:
- Sidebar: `bg-brand-100 text-brand-700 font-medium` with a `3px border-l border-brand-600`
- Top nav: `border-b-2 border-brand-600 text-brand-700 font-medium`
- Never use bold alone or colour alone — always both

### 9.4 Nav Count Badges

Badge rules for pending count indicators on nav items:

| Badge | Condition | Colour |
|---|---|---|
| RFQ badge | `submitted` or `in_review` RFQs unassigned or assigned to current user | `accent-500` |
| Quote badge | Quotes `pending_internal_approval` (IDS_MANAGER only) | `accent-500` |
| Notifications (bell) | Unread notification count | `accent-500` |

Maximum badge count displayed: 99+ (show "99+" if > 99).

### 9.5 User Menu

Available by clicking the avatar/name in sidebar (IDS) or top-right (customer):

```
┌─────────────────────┐
│ 👤 Mohamed Ayari    │
│    m.ayari@ids.tn   │
│    IDS Commercial   │
├─────────────────────┤
│ Mon profil          │
│ Changer MDP         │
├─────────────────────┤
│ Déconnexion         │
└─────────────────────┘
```

---

## 10. Customer Portal — Information Architecture

### 10.1 Page Map

```
/ → /dashboard (role-aware redirect)

/auth/login
/auth/change-password

/(portal)/
  /dashboard                  Role-aware: buyer/HSE/approver variant
  /rfqs
    /rfqs/new                 Create RFQ form
    /rfqs/[id]                RFQ detail (status + items + docs + history)
  /quotes
    /quotes/[id]              Quote detail (items, total, accept/reject)
  /orders
    /orders/[id]              Order detail (items, tracking, events)
  /catalogue
    /catalogue/[id]           Product detail (specs, docs, add to RFQ)
  /compliance
    /compliance/[id]          Document detail + download
  /profile                    My profile edit
```

### 10.2 Customer Dashboard Layout

```
┌─────────────────────────────────────────────────────────────────┐
│  Bonjour, Karim   Sfax Petrochemical                            │
│  "Bienvenue sur votre portail d'approvisionnement IDS"          │
├──────────────────┬──────────────────┬──────────────────────────┤
│  QUICK ACTION    │  QUICK ACTION    │  QUICK ACTION            │
│  Nouvelle        │  Voir mes devis  │  Voir mes commandes      │
│  demande         │  (1 à accepter)  │  (2 en transit)          │
├──────────────────┴──────────────────┴──────────────────────────┤
│  MES DEMANDES EN COURS                              [Voir tout] │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │ RFQ-2026-001847  Commande EPI Q3   🔵 En cours  25/07    │  │
│  │ RFQ-2026-001823  Pièces détachées   🟡 Soumis   22/07   │  │
│  └──────────────────────────────────────────────────────────┘  │
├─────────────────────────────────────────────────────────────────┤
│  ⚡ DEVIS EN ATTENTE D'ACCEPTATION                              │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │ QT-2026-004231 — 12,450 TND — Expire le 28/08/2026      │   │
│  │ [Consulter et accepter →]                                │   │
│  └─────────────────────────────────────────────────────────┘   │
├─────────────────────────────────────────────────────────────────┤
│  MES COMMANDES RÉCENTES                             [Voir tout] │
│  ORD-2026-007341  Commande EPI  🟢 Expédiée  DHL-1234567890   │
├─────────────────────────────────────────────────────────────────┤
│  📋 DOCUMENTS EXPIRANT BIENTÔT          [Voir bibliothèque]    │
│  ⚠ Certificat étalonnage élingue — expire le 15/09/2026       │
└─────────────────────────────────────────────────────────────────┘
```

**HSE Dashboard variant** (CUSTOMER_HSE): compliance section is the primary panel, promoted to the top. RFQ/Quote sections are hidden.

**Approver Dashboard variant** (CUSTOMER_APPROVER): "Devis en attente" is the hero section — full width, prominent.

### 10.3 RFQ Creation Flow

Multi-step RFQ form is a **single long page** (not a wizard), because:
- Users need to review all items together before submitting
- Industrial RFQs benefit from seeing all context simultaneously
- Wizards lose state on accidental navigation

```
Page: /rfqs/new
─────────────────
[← Retour] Nouvelle demande de devis
─────────────────
Section 1: Informations générales
  Subject (required)
  Description (optional)
  Référence client (optional)
  Site de livraison (dropdown)
  Date de livraison souhaitée
  Exigences particulières (textarea)

Section 2: Articles demandés
  [+ Ajouter un article]
  ┌──────────────────────────────────────────────────────────┐
  │ Article 1   [Supprimer]                                  │
  │ Description produit    [Rechercher dans catalogue]       │
  │ Référence fabricant                                      │
  │ Quantité          Unité                                   │
  │ Prix cible (optionnel)                                    │
  │ Notes                                                     │
  └──────────────────────────────────────────────────────────┘

Section 3: Pièces jointes
  [Zone de dépôt — glisser-déposer vos fichiers ici]

Section 4: Récapitulatif
  [Enregistrer brouillon]  [Soumettre la demande →]
```

**Inline catalogue search:** Clicking "Rechercher dans catalogue" opens a search popover — user selects a product and it pre-fills description, MPN, and UOM.

---

## 11. IDS Internal Portal — Information Architecture

### 11.1 Page Map

```
/(portal)/ — IDS Internal
  /dashboard                       Sales/manager/warehouse variant
  /rfqs
    /rfqs/[id]                     RFQ detail + assign + internal notes + create quote
  /quotes
    /quotes/new?rfq=[id]           Create quote form (pre-filled from RFQ)
    /quotes/[id]                   Quote detail (IDS view — cost/margin visible)
    /quotes/[id]/approve           Approval form (IDS_MANAGER only)
  /orders
    /orders/[id]                   Order detail — warehouse view
    /orders/[id]/update-status     Status update form
  /catalogue
    /catalogue/new                 Create product form
    /catalogue/[id]/edit           Edit product
    /catalogue/import              CSV import page
  /compliance
    /compliance/new                Upload compliance document
    /compliance/[id]               Document detail + review
  /crm
    /crm/activities/new?org=[id]   Create activity
  /admin
    /admin/organizations
      /admin/organizations/new
      /admin/organizations/[id]
      /admin/organizations/[id]/sites/new
    /admin/users
      /admin/users/new
      /admin/users/[id]
```

### 11.2 IDS Sales Dashboard

```
┌─────────────────────────────────────────────────────────────────┐
│  Tableau de bord — Mohamed Ayari                  28 juil. 2026  │
├────────────┬────────────┬────────────┬────────────────────────-─┤
│  8 RFQ     │  3 Devis à │  5 Devis   │  2 Relances              │
│  ouverts   │  approuver │  sans répo.│  en retard               │
├─────────────────────────────────────────────────────────────────┤
│  MES DEMANDES À TRAITER                             [Voir tout] │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │ ● Non assigné     RFQ-2026-001849  Sfax Petro   Il y a 1h│  │
│  │ ● Non assigné     RFQ-2026-001848  Usine Tunis  Il y a 3h│  │
│  │   À moi           RFQ-2026-001847  Sfax Petro   Il y a 2j│  │
│  └──────────────────────────────────────────────────────────┘  │
├─────────────────────────────────────────────────────────────────┤
│  DEVIS EN ATTENTE DE RÉPONSE CLIENT (> 7 jours)   [Voir tout] │
│  QT-2026-004210  Usine Tunis   18,000 TND  Envoyé il y a 12j  │
│  QT-2026-004205  Sfax Petro     9,500 TND  Envoyé il y a 9j   │
├─────────────────────────────────────────────────────────────────┤
│  COMMANDES EN TRANSIT                              [Voir tout]  │
│  ORD-2026-007340  Usine Tunis  En traitement                   │
│  ORD-2026-007335  Sfax Petro   Expédié — DHL                   │
├─────────────────────────────────────────────────────────────────┤
│  RELANCES EN RETARD                                             │
│  ⏰ Sfax Petro — Suivi devis QT-004210    Retard de 5 jours    │
│  ⏰ Usine Tunis — Visite client T3        Retard de 2 jours    │
└─────────────────────────────────────────────────────────────────┘
```

### 11.3 Quote Creation Form (IDS)

Complex form — uses a split layout on desktop:

```
┌─────────────────────────────────────────────────────────────────┐
│ [← RFQ-2026-001847]  Nouveau devis                              │
├──────────────────────────────────┬──────────────────────────────┤
│  LEFT: Articles et prix          │  RIGHT: Conditions           │
│                                  │                              │
│  Source RFQ: RFQ-2026-001847     │  Client: Sfax Petro          │
│  ─────────────────────────────   │  Devise: TND                 │
│  Article 1                       │  Validité: 30 jours          │
│  [Casque 3M H-700  ×50  24.50]   │  Conditions paiement:        │
│  Prix client: 24.50 TND           │  [30 jours fin de mois ▾]  │
│  🔴 Coût: 16.80 TND | M: 31.4%   │  Conditions livraison:       │
│                                  │  Délai livraison: [7] jours  │
│  [+ Ajouter un article]          │                              │
│                                  │  ─────────────────────────   │
│                                  │  💬 Notes client:            │
│                                  │  [textarea]                  │
│                                  │                              │
│                                  │  🔴 Notes internes:          │
│                                  │  [textarea — jamais visible] │
│                                  │                              │
│                                  │  ─────────────────────────   │
│                                  │  Sous-total:  1,166.25 TND   │
│                                  │  TVA (19%):     221.59 TND   │
│                                  │  Total:       1,387.84 TND   │
│                                  │  🔴 Coût total:   840.00 TND │
│                                  │  🔴 Marge:         31.4%     │
│                                  │                              │
│                                  │  [Enregistrer brouillon]     │
│                                  │  [Soumettre pour approbation]│
└──────────────────────────────────┴──────────────────────────────┘
```

**🔴 = INTERNAL ONLY** — these fields are visually marked in the IDS interface with a red "interne" label to remind IDS users they are confidential.

---

## 12. Dashboard Design Principles

### 12.1 Widget Hierarchy

Every dashboard follows a strict visual hierarchy to guide attention:

```
1. ACTION REQUIRED (accent-500 border) — Devis à approuver, RFQ non traité
2. URGENT (warning border)             — Conformité expirant, devis expirant
3. ACTIVE (brand border)               — Commandes en cours, devis envoyés
4. INFORMATIONAL (neutral)             — Activité récente, métriques
```

### 12.2 Dashboard Widget Anatomy

```
┌───────────────────────────────────────────────┐
│ Widget Title                    [Link text →]  │  ← Header
├───────────────────────────────────────────────┤
│ N                                              │  ← Metric (stat widgets)
│ Unit or description                            │
├───────────────────────────────────────────────┤
│ Row 1: key info                                │  ← List (list widgets)
│ Row 2: key info                                │
│ Row 3: key info                                │
└───────────────────────────────────────────────┘
```

### 12.3 KPI Stat Widget

```
┌──────────────────────────────────┐
│ Devis en attente approbation     │
│                                  │
│        3                         │  ← Large number (text-4xl font-bold)
│        devis à approuver         │  ← Unit/description (text-sm neutral-500)
│                                  │
│ [Voir les devis →]               │
└──────────────────────────────────┘
```

Variants: neutral (informational), `border-l-4 border-accent-500` (urgent), `border-l-4 border-brand-600` (active).

### 12.4 Dashboard Grid Layout

```
Desktop (lg+): 3-column grid
  ┌──────────┬──────────┬──────────┐
  │  Stat    │  Stat    │  Stat    │
  ├──────────┴──────────┴──────────┤
  │  List widget (wide — 2 col)    │
  │                                │
  ├─────────────────┬──────────────┤
  │  List widget    │  List widget │
  └─────────────────┴──────────────┘

Tablet (md): 2-column grid, stats stack
Mobile: 1-column, priority order maintained
```

### 12.5 Refresh Behaviour

Dashboard data is fetched via TanStack Query with:
- `staleTime: 60_000` (1 minute) — no unnecessary refetches
- `refetchOnWindowFocus: true` — fresh when user returns to tab
- No manual "Refresh" button — the page self-updates

---

## 13. Table, Filter & Search Patterns

### 13.1 Standard Data Table Anatomy

```
┌─ Filter Bar ──────────────────────────────────────────────────────┐
│ [🔍 Rechercher...]  [Statut ▾]  [Date ▾]  [Client ▾]  [+ Filtres]│
└───────────────────────────────────────────────────────────────────┘

┌─ Table ───────────────────────────────────────────────────────────┐
│ ☐ │ RÉFÉRENCE      │ STATUT     │ SUJET          │ DATE    │ ⋮  │
├───┼────────────────┼────────────┼────────────────┼─────────┼────┤
│ ☐ │ RFQ-2026-001847│ 🔵 En cours│ EPI Q3 Sfax   │ 25/07   │ ⋮  │
│ ☐ │ RFQ-2026-001823│ 🟡 Soumis  │ Pièces détach.│ 22/07   │ ⋮  │
└───┴────────────────┴────────────┴────────────────┴─────────┴────┘

┌─ Pagination ─────────────────────────────────────────────────────┐
│ Affichage 1–25 sur 83     [← Précédent] 1 2 3 4 [Suivant →]     │
└──────────────────────────────────────────────────────────────────┘
```

### 13.2 Column Standards

| Column | Width | Alignment | Notes |
|---|---|---|---|
| Checkbox | 40px | Center | Bulk selection |
| Reference number | 160px | Left | `font-mono` |
| Status | 130px | Left | Badge with icon |
| Organisation name | 180px | Left | Truncate with tooltip |
| Amount/Total | 120px | Right | `font-mono tabular-nums` |
| Date | 100px | Left | Relative ("il y a 2j") + absolute on hover |
| Actions menu | 48px | Center | `⋮` icon-only button |

### 13.3 Row Interactions

- **Hover:** `bg-brand-50` (subtle brand tint)
- **Selected (checkbox):** `bg-brand-100` with brand-600 checkbox
- **Click row:** Opens detail page (not modal, unless quick-view is justified)
- **Double-click:** Not used — ambiguous on touch

### 13.4 Table Actions Menu (⋮)

Appears on hover (desktop) or always visible (mobile). Opens a dropdown:

```
┌───────────────────────┐
│ Voir le détail        │
│ Prendre en charge     │
│ Créer un devis        │
├───────────────────────┤
│ Annuler               │  ← Destructive, always last, always separated
└───────────────────────┘
```

**Rules:**
- Maximum 5 items in the action menu
- Destructive actions are always at the bottom, separated by a divider
- Show only actions the current user has permission to perform
- "Voir le détail" is always the first item

### 13.5 Bulk Actions

When rows are selected via checkboxes, a bulk action bar appears above the table:

```
┌────────────────────────────────────────────────────────────────┐
│ 3 éléments sélectionnés    [Assigner à ▾]   [Annuler]  [✕ Clear]│
└────────────────────────────────────────────────────────────────┘
```

### 13.6 Filter Bar

```
[🔍 Search input (debounced 300ms)]
[Status dropdown]
[Date range picker]
[Clear all filters] ← appears when any filter is active
```

**Debounce:** Search input waits 300ms after the last keystroke before triggering the API call. Show a loading spinner in the search input during the request.

**Active filter indicators:**
```
[Statut: Soumis, En cours ✕]  [Client: Sfax Petro ✕]
```

Active filters are shown as dismissible chips below the filter bar.

### 13.7 Sort

Columns that support sorting show:

| State | Icon |
|---|---|
| Unsorted | `↕` (neutral-300) |
| Sorted ascending | `↑` (brand-600) |
| Sorted descending | `↓` (brand-600) |

Click column header to cycle: unsorted → asc → desc → unsorted.

### 13.8 Empty Search Results

```
┌────────────────────────────────────────────────────────┐
│                                                         │
│            [Search icon — neutral-300]                  │
│                                                         │
│         Aucun résultat pour "valve 5T"                  │
│   Essayez de modifier vos filtres ou votre recherche.   │
│                                                         │
│              [Effacer les filtres]                      │
│                                                         │
└────────────────────────────────────────────────────────┘
```

---

## 14. Form Patterns

### 14.1 Form Layout

**Standard form (single column, max-w-xl):**

```
Label *
[Input field]
Helper text or error message

Label *
[Input field]

[Cancel]      [Save]
```

**Complex form (two column, max-w-3xl, desktop only):**

```
┌─────────────────────┬─────────────────────┐
│ Prénom *             │ Nom *               │
│ [input]             │ [input]              │
├─────────────────────┴─────────────────────┤
│ Email *                                    │
│ [input]                                    │
└────────────────────────────────────────────┘
```

### 14.2 Label Standards

- Labels are always **above** the input — never inside (placeholder only)
- Required fields: `Label *` with the `*` in `error: #DC2626`
- Optional fields: `Label (optionnel)` in `neutral-500`
- Readonly fields: `Label (lecture seule)` in `neutral-500`

### 14.3 Validation

**When to validate:**

| Trigger | Action |
|---|---|
| On blur (leaving field) | Validate single field |
| On submit | Validate all fields; show all errors |
| On real-time change (after first error) | Re-validate as user types |

**Error display:**
```
Label *
┌─────────────────────────────────────────┐
│  [input — red border]                   │
└─────────────────────────────────────────┘
⚠ Ce champ est obligatoire.               ← error-600, text-xs, mt-1
```

Error messages are linked via `aria-describedby` for screen readers.

**Success display:** No green success state on individual fields — success is confirmed at the form level via toast.

### 14.4 Confirmation Patterns

**Simple confirmation (modal):**
```
┌──────────────────────────────────────────┐
│ Annuler cette demande ?                   │
│                                           │
│ Cette action est irréversible. La demande │
│ RFQ-2026-001847 sera annulée.             │
│                                           │
│ [Retour]                    [Annuler →]   │
└──────────────────────────────────────────┘
```

**High-stakes confirmation (require typing):**

For actions like deactivating an account:
```
Tapez "CONFIRMER" pour continuer:
[_____________]
[Désactiver le compte]  ← disabled until user types correctly
```

### 14.5 Inline Form (Quick Edit)

For single-field edits (e.g., assigning an RFQ):
```
Assigner à: [Mohamed Ayari ▾]  [Assigner]  [Annuler]
```

Avoid full-page navigation for single-field edits.

### 14.6 Form Submission State

```
Before: [Soumettre la demande]
During: [⟳ Envoi en cours...]    ← disabled, spinner
After:  Redirect or toast
```

Never allow double-submission. The button is disabled immediately on first click.

---

## 15. File Upload Patterns

### 15.1 Drop Zone

Used in RFQ creation, compliance upload, product document upload:

```
┌──────────────────────────────────────────────────────────────┐
│                                                              │
│          📁  Glisser-déposer vos fichiers ici                │
│                                                              │
│               ou  [Sélectionner des fichiers]                │
│                                                              │
│         PDF, JPG, PNG, DOCX — max 25 MB par fichier          │
│                                                              │
└──────────────────────────────────────────────────────────────┘
```

**Active drag state:**
```
┌──────────────────────────────────────────────────────────────┐
│  [blue border, brand-50 background]                          │
│         ✓  Déposer vos fichiers                              │
└──────────────────────────────────────────────────────────────┘
```

### 15.2 Upload Progress

For each file in the queue:

```
┌────────────────────────────────────────────────────────┐
│ 📄 drawing-valve-assembly.pdf              [✕]          │
│ [████████████████░░░░] 78%   312 Ko / 512 Ko            │
└────────────────────────────────────────────────────────┘
```

After upload success:
```
┌────────────────────────────────────────────────────────┐
│ ✓ drawing-valve-assembly.pdf                [🗑 Suppr.] │
│ 512 Ko · Téléversé il y a 2 secondes                   │
└────────────────────────────────────────────────────────┘
```

### 15.3 Upload Error Handling

```
┌────────────────────────────────────────────────────────┐
│ ✗ rapport-audit.exe                        [✕]          │
│ Type de fichier non autorisé (application/x-msdownload) │
│ [Réessayer avec un autre fichier]                       │
└────────────────────────────────────────────────────────┘
```

Specific error messages for:
- `FILE_TYPE_NOT_ALLOWED` → "Ce type de fichier n'est pas accepté. Utilisez PDF, JPG, PNG ou DOCX."
- `FILE_TOO_LARGE` → "Ce fichier dépasse la limite de 25 MB."
- Network error → "Erreur de connexion. Réessayez."

### 15.4 Document List (after upload)

```
┌──────┬──────────────────────────────────┬──────────┬──────┐
│ Type │ Nom                              │ Taille   │      │
├──────┼──────────────────────────────────┼──────────┼──────┤
│ PDF  │ Fiche technique — Casque H-700   │ 245 Ko   │ [↓]  │
│ PDF  │ Certificat CE — EN 397           │ 89 Ko    │ [↓]  │
└──────┴──────────────────────────────────┴──────────┴──────┘
```

Download `[↓]` calls the presigned URL endpoint. Opens in a new tab.

---

## 16. Status Badge System

Status badges use **both colour and text** — colour alone is never sufficient.

### 16.1 Badge Anatomy

```
● Statut       ← dot (4px circle) + space + label
```

Or filled pill:
```
[Statut]       ← background-light with dark text
```

Implementation: `<StatusBadge status="submitted" />` in `components/shared/StatusBadge.tsx`

### 16.2 RFQ Statuses

| Status value | Label (FR) | Dot colour | Background | Text |
|---|---|---|---|---|
| `draft` | Brouillon | neutral-400 | neutral-100 | neutral-600 |
| `submitted` | Soumis | warning | warning-light | warning-dark |
| `in_review` | En cours d'examen | brand-500 | brand-100 | brand-700 |
| `quoted` | Devisé | brand-600 | brand-100 | brand-700 |
| `converted` | Converti | success | success-light | success-dark |
| `cancelled` | Annulé | neutral-400 | neutral-100 | neutral-600 |

### 16.3 Quote Statuses

| Status value | Label (FR) | Background | Text |
|---|---|---|---|
| `draft` | Brouillon | neutral-100 | neutral-600 |
| `pending_internal_approval` | En attente d'approbation | warning-light | warning-dark |
| `approved` | Approuvé | brand-100 | brand-700 |
| `sent` | Envoyé | brand-100 | brand-700 |
| `accepted` | Accepté | success-light | success-dark |
| `rejected` | Refusé | error-light | error-dark |
| `expired` | Expiré | neutral-100 | neutral-500 |
| `cancelled` | Annulé | neutral-100 | neutral-600 |

### 16.4 Order Statuses

| Status value | Label (FR) | Background | Text |
|---|---|---|---|
| `pending` | En attente | warning-light | warning-dark |
| `confirmed` | Confirmée | brand-100 | brand-700 |
| `processing` | En préparation | brand-100 | brand-700 |
| `partially_shipped` | Partiellement expédiée | accent-100 | accent-700 |
| `shipped` | Expédiée | success-light | success-dark |
| `delivered` | Livrée | success-light | success-dark |
| `cancelled` | Annulée | neutral-100 | neutral-600 |

### 16.5 Compliance Document Statuses

| Status value | Label (FR) | Background | Text |
|---|---|---|---|
| `active` | Actif | success-light | success-dark |
| `pending_review` | En attente de vérification | warning-light | warning-dark |
| `expiring_soon` | Expire bientôt | warning-light | warning-dark |
| `expired` | Expiré | error-light | error-dark |
| `superseded` | Remplacé | neutral-100 | neutral-500 |
| `archived` | Archivé | neutral-100 | neutral-500 |

**Note:** `expiring_soon` is a derived UI state (computed from `expiry_date` and `renewal_reminder_days`), not a stored DB status value.

### 16.6 Urgency Indicators

Beyond the badge, add urgency through:

**Days until expiry** (compliance):
- 0–7 days: `text-error font-semibold` + pulsing dot animation
- 8–30 days: `text-warning font-medium`
- 31+ days: `text-neutral-500`

**Quote aging** (IDS internal):
- Quote sent > 14 days ago with no response: yellow row highlight
- Quote sent > 21 days: orange row highlight

### 16.7 AI Draft Indicator

For AI-generated content (V2):
```
┌─────────────────────────────────────────────────────┐
│ ✨ Brouillon généré par IA — À vérifier avant envoi  │
└─────────────────────────────────────────────────────┘
```

Style: `bg-purple-50 border border-purple-200 text-purple-800` — distinct from all business status colours so it is never confused with a workflow state.

---

## 17. Empty, Loading & Error States

### 17.1 Empty States

Every list, table, or content area that can be empty must have a designed empty state.

**Generic structure:**
```
┌────────────────────────────────────────┐
│                                        │
│     [Contextual illustration]          │
│                                        │
│     Title (what is empty)              │
│     Description (what to do)           │
│                                        │
│     [Primary CTA — if applicable]      │
│                                        │
└────────────────────────────────────────┘
```

**Platform-specific empty states:**

| Context | Title | Description | CTA |
|---|---|---|---|
| RFQ list (customer, no RFQs) | Aucune demande de devis | Soumettez votre première demande pour recevoir une offre d'IDS. | [Nouvelle demande] |
| RFQ list (IDS, no unassigned) | Tout est traité ✓ | Aucune demande en attente d'assignation. | — |
| Quote list (customer, no quotes) | Aucun devis disponible | IDS vous enverra un devis après réception de votre demande. | [Voir mes demandes] |
| Compliance (empty library) | Bibliothèque vide | IDS peut gérer vos documents de conformité. | Contactez votre commercial |
| Compliance (HSE, no expiring) | Tout est à jour ✓ | Aucun document n'expire dans les 90 prochains jours. | — |
| Search results (no match) | Aucun résultat | Aucun résultat pour "[query]". Essayez de modifier vos filtres. | [Effacer filtres] |
| Notifications (none) | Aucune notification | Vous êtes à jour. | — |

### 17.2 Loading States

**Page loading (initial load):**
Full-page spinner centred on the content area. Not on the entire screen (sidebar and top nav are already rendered).

**Table loading (data fetch):**
Skeleton rows that match the table structure:
```
☐  [████████████]  [█████]  [████████████████]  [██████]
☐  [████████]      [████]   [█████████████]     [████]
☐  [██████████]    [███████] [████████████████] [████]
```
Skeleton uses `bg-neutral-200 animate-pulse rounded`.

**Button loading:**
`[⟳ Chargement...]` with spinner replacing icon, button disabled.

**Inline loading (filter/search):**
Small spinner inside the search input's right side.

**Rules:**
- Skeleton loaders only on initial page load or route transitions
- Inline spinners for actions triggered by user (button click, filter change)
- Never show skeleton + content simultaneously
- Maximum skeleton duration: if data hasn't loaded in 10 seconds, show an error state

### 17.3 Error States

**API error (page-level):**
```
┌────────────────────────────────────────┐
│                                        │
│          ⚠  Erreur de chargement       │
│                                        │
│   Impossible de charger les données.   │
│   Vérifiez votre connexion internet.   │
│                                        │
│            [Réessayer]                 │
│    [ref: 550e8400] (request_id)        │
│                                        │
└────────────────────────────────────────┘
```

**Network error (toast):**
`"Impossible de contacter le serveur. Vérifiez votre connexion internet."`

**403 Permission denied:**
```
┌────────────────────────────────────────┐
│          🔒 Accès refusé               │
│   Vous n'avez pas accès à cette page.  │
│   [Retour au tableau de bord]          │
└────────────────────────────────────────┘
```

**404 Not found:**
```
┌────────────────────────────────────────┐
│          404 — Page introuvable        │
│   Cette page n'existe pas ou a été     │
│   déplacée.                            │
│   [Retour au tableau de bord]          │
└────────────────────────────────────────┘
```

---

## 18. Accessibility Requirements

### 18.1 WCAG 2.1 AA — Mandatory

All UI must pass WCAG 2.1 Level AA. Level AAA is aspirational.

### 18.2 Focus Management

- **Visible focus ring:** `ring-2 ring-brand-600 ring-offset-2` on all interactive elements
- **Focus order:** Follows visual reading order (left to right, top to bottom)
- **Focus trap:** Active in modals and drawers — `Tab` cycles within, `Escape` closes
- **Focus restoration:** When a modal closes, focus returns to the element that opened it

### 18.3 Keyboard Navigation

| Key | Action |
|---|---|
| `Tab` / `Shift+Tab` | Move between interactive elements |
| `Enter` / `Space` | Activate button, checkbox, link |
| `Arrow keys` | Navigate within menus, radio groups, select |
| `Escape` | Close modal, popover, dropdown |
| `/` | Focus search input (if present on page) |

### 18.4 Screen Reader Requirements

- All images have descriptive `alt` text (or `alt=""` for decorative)
- Icon-only buttons have `aria-label` (e.g., `aria-label="Fermer"`)
- Status badges have accessible text (the visible text is sufficient — no additional hidden text needed)
- Form errors use `aria-describedby` linking the input to its error message
- Live regions for dynamic content: toast notifications use `role="alert" aria-live="polite"`
- Table headers use `<th scope="col">` and `<th scope="row">`
- Modals have `role="dialog"` and `aria-labelledby` pointing to the modal title

### 18.5 Colour Independence

**No situation where colour is the only differentiator:**

| Element | Colour | Additional indicator |
|---|---|---|
| Status badge | Colour | Text label |
| Required field | Red asterisk | Text "obligatoire" in helper |
| Error input | Red border | Error message below + `aria-invalid` |
| Active nav item | Brand blue | Bold text + left border |
| Unread notification | Background tint | Bold text |

### 18.6 Motion & Animation

- Animations are short: 150–300ms transitions only
- All animations respect `prefers-reduced-motion: reduce`:
  ```css
  @media (prefers-reduced-motion: reduce) {
    *, ::before, ::after {
      animation-duration: 0.01ms !important;
      transition-duration: 0.01ms !important;
    }
  }
  ```

### 18.7 Touch Targets

- Minimum 44×44px for all interactive elements (WCAG 2.1 AA 2.5.5 — AAA is 24×24px)
- Inline text links: wrap in a `<span>` with padding rather than using tiny link text

---

## 19. Mobile UX Rules

### 19.1 Mobile Navigation

**Customer portal (mobile):**
Top navigation collapses to a hamburger menu on `< md`. Menu slides in from the left as a drawer.

**IDS internal portal (mobile):**
Sidebar collapses. A bottom tab bar appears on `< lg` with the 4 most-used modules:

```
┌──────┬──────┬──────┬──────┐
│ 🏠   │ 📋   │ 💬   │ 📦   │
│ Bord │ RFQs │ Dev. │ Cmd. │
│  bord│      │      │      │
└──────┴──────┴──────┴──────┘
  active ↑
```

**Tab bar items** (always 4):

| IDS Role | Tab 1 | Tab 2 | Tab 3 | Tab 4 |
|---|---|---|---|---|
| IDS_SALES, IDS_MANAGER | Dashboard | RFQs | Devis | Commandes |
| IDS_WAREHOUSE | Dashboard | Commandes | — | — |
| IDS_ENGINEER | Dashboard | Catalogue | Conformité | — |
| Customer | Dashboard | Demandes | Devis | Commandes |

### 19.2 Mobile-Critical Workflows

These workflows must work completely on a phone:

**1. RFQ submission** (Riadh — factory floor)
- Form is single column, full width
- "Rechercher dans catalogue" opens a full-screen search sheet
- File upload uses native file picker (camera access for photos)
- Submit button is full-width, 56px height

**2. Quote acceptance** (Mehdi — on the go)
- Quote detail shows total, line items summary, expiry
- Accept/Reject buttons are full-width, 56px, sticky at bottom of screen
- Confirmation modal is full-screen on mobile

**3. Order tracking** (Karim — status check)
- Order list is card-based on mobile (not table)
- Event timeline is vertical, text-only (no table)

**4. Manager quote approval** (Leila — mobile)
- Approval queue accessible from mobile dashboard
- Approve/Return to draft buttons are prominent and accessible

### 19.3 Mobile Table Adaptation

Tables transform to card lists on `< md`:

```
Desktop table row:
┌───┬────────────────┬────────────┬────────────┬─────────┬────┐
│ ☐ │ RFQ-2026-001847│ 🔵 En cours│ EPI Q3 Sfax│ 25/07   │ ⋮  │

Mobile card:
┌────────────────────────────────────────────────────┐
│ RFQ-2026-001847                   🔵 En cours      │
│ EPI Q3 — Sfax Petrochemical       25 juillet 2026  │
│                                           [Voir →]  │
└────────────────────────────────────────────────────┘
```

### 19.4 Mobile Input Rules

- `type="email"` → email keyboard
- `type="tel"` → phone keyboard
- `type="number"` + `inputMode="decimal"` → numeric keyboard
- Date fields: use `<input type="date">` on mobile (native date picker), Radix calendar on desktop
- Dropdowns: use native `<select>` on mobile for better touch experience

### 19.5 No Hover-Only Content on Mobile

- Tooltips on hover: also accessible via tap (long press, or info icon that opens a brief modal)
- Row action menus: appear as tappable area, not on hover
- Table sort arrows: always visible (not only on column header hover)

---

## 20. Multilingual & RTL Considerations

### 20.1 Current State

**Primary language: French (fr)**

All UI strings must be defined as translation keys from day one — no hardcoded French strings in component files.

**Architecture requirement:** Use `next-intl` or `react-i18next`. Translation files live in `apps/web/src/lib/i18n/`:
```
locales/
  fr/
    common.json      ← shared labels, buttons, errors
    rfq.json         ← RFQ module strings
    quotes.json
    orders.json
    compliance.json
    dashboard.json
  ar/                ← placeholder, populated in V2
  en/                ← placeholder, populated in V2
```

### 20.2 Translation Key Conventions

```json
// locales/fr/rfq.json
{
  "list.title": "Demandes de devis",
  "list.empty.title": "Aucune demande",
  "list.empty.description": "Soumettez votre première demande pour recevoir une offre d'IDS.",
  "list.empty.cta": "Nouvelle demande",
  "status.draft": "Brouillon",
  "status.submitted": "Soumis",
  "status.in_review": "En cours d'examen",
  "status.quoted": "Devisé",
  "status.converted": "Converti",
  "status.cancelled": "Annulé",
  "actions.submit": "Soumettre la demande",
  "actions.submit.confirm.title": "Confirmer la soumission",
  "actions.submit.confirm.body": "Êtes-vous sûr de vouloir soumettre cette demande ?",
  "actions.cancel": "Annuler la demande"
}
```

### 20.3 RTL Architecture (Arabic — V2)

CSS Logical Properties must be used throughout instead of physical properties:

```css
/* ✅ Logical — works in both LTR and RTL */
margin-inline-start: 1rem;   /* = margin-left in LTR, margin-right in RTL */
padding-inline-end: 1rem;
border-inline-start: 3px solid;

/* ❌ Physical — breaks in RTL */
margin-left: 1rem;
padding-right: 1rem;
border-left: 3px solid;
```

**Tailwind logical property classes** (use these):
```
ms-4  (margin-inline-start)  ✅
me-4  (margin-inline-end)    ✅
ps-4  (padding-inline-start) ✅
pe-4  (padding-inline-end)   ✅
start-0  (inset-inline-start) ✅
```

Avoid `ml-`, `mr-`, `pl-`, `pr-`, `left-`, `right-` except in explicitly directional contexts (e.g. sidebar positioning handled separately for RTL).

### 20.4 RTL Layout Changes

| Component | LTR | RTL |
|---|---|---|
| Sidebar | Left side, 240px | Right side, 240px |
| Page breadcrumb | Left to right | Right to left |
| Table text alignment | Left | Right (for RTL text columns) |
| Table money/numbers | Right-aligned | Right-aligned (unchanged) |
| Navigation items | Icon + text (left icon) | Icon + text (right icon) |
| Form labels | Left-aligned | Right-aligned |
| Status dot | `dot text` | `text dot` |

**`dir="rtl"` attribute:** Set on `<html>` when Arabic is active. Tailwind's `rtl:` variant handles overrides:
```html
<html lang="ar" dir="rtl">
```

### 20.5 Number & Date Formatting

All numbers and dates must use the browser's `Intl` API with the active locale:

```typescript
// Numbers
new Intl.NumberFormat('fr-TN', { style: 'currency', currency: 'TND' }).format(12450.50)
// → "12 450,500 DT" (fr-TN format)

// Dates
new Intl.DateTimeFormat('fr-TN', { dateStyle: 'medium' }).format(new Date())
// → "28 juil. 2026"
```

**Arabic numerals:** Arabic locale uses Eastern Arabic-Indic numerals by default (`١٢٣`). IDS may choose Western numerals for consistency — configurable via `numberingSystem: 'latn'`.

### 20.6 Arabic Font

Arabic text requires a dedicated font. Add to `tailwind.config.ts`:
```
fontFamily: {
  arabic: ["Noto Sans Arabic", "Cairo", "Almarai", "system-ui"],
}
```

Apply `font-arabic` class to the `<html>` element when `lang="ar"`.

Arabic font size typically needs +2px increase relative to equivalent Latin text at the same point size.
