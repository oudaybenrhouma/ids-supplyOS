# IDS SupplyOS — Production Database Schema

> **Version:** 2.1
> **Status:** Authoritative design reference — use this to generate SQLAlchemy models and Alembic migrations
> **Created:** 2026-07-28
> **Last Updated:** 2026-07-28
> **PostgreSQL version:** 16

## Implementation Notes (Milestone 3 — 2026-07-28)

### Roles / Permissions Design Decision

The design document listed `roles`, `permissions`, and `user_roles` as tables to implement. These were **intentionally not added as database tables** in Milestone 3.

**Reason:** IDS SupplyOS uses code-level RBAC enforced in `app/core/permissions.py`. The `users.role` column stores a single `UserRole` enum value per user. This design:
- Has zero DB round-trips for permission checks
- Is already tested by 31 unit tests
- Cannot drift out of sync with the permission map
- Is the standard approach for modular monolith B2B platforms at this scale

**When DB role tables would be added:**
- V3: If admin users need to dynamically assign custom permissions per user (not just roles)
- In that case: a `user_permission_overrides` table (not a full RBAC schema) would be added

### New Mixin: UserTrackingMixin

`UserTrackingMixin` was added to `base.py` alongside the existing mixins. It provides:
- `created_by: UUID | None` — actor who created the record
- `updated_by: UUID | None` — actor who last modified the record

Both columns are nullable (no FK constraint) — see SECURITY.md for rationale.

### Migration Sequence (Updated)

| # | Description | Status |
|---|---|---|
| 0001 | Initial schema — all MVP tables | ✅ Implemented |
| 0002 | Add `brands` table | ✅ Implemented |
| 0003 | Add `product_specs` table; add `brand_id` FK + `is_ai_indexable` + `min_order_quantity` + `lead_time_days` to products | ✅ Implemented (Milestone 6) |
| 0004 | Add `file_objects` + `document_records` tables | ✅ Implemented (Milestone 7) |
| 0005 | Add `suppliers`, `supplier_products`, `price_lists`, `customer_prices` | Planned |

---

## Table of Contents

1. [Global Conventions](#1-global-conventions)
2. [Entity Relationship Overview](#2-entity-relationship-overview)
3. [Tenant & Identity Tables](#3-tenant--identity-tables)
4. [Product Catalogue Tables](#4-product-catalogue-tables)
5. [Commerce Tables — RFQ](#5-commerce-tables--rfq)
6. [Commerce Tables — Quote](#6-commerce-tables--quote)
7. [Commerce Tables — Order](#7-commerce-tables--order)
8. [Inventory & Stock Tables](#8-inventory--stock-tables)
9. [Managed Inventory Tables](#9-managed-inventory-tables)
10. [Compliance Tables](#10-compliance-tables)
11. [CRM & Activity Tables](#11-crm--activity-tables)
12. [Notification & File Tables](#12-notification--file-tables)
13. [AI & Knowledge Tables](#13-ai--knowledge-tables)
14. [Audit & Integration Tables](#14-audit--integration-tables)
15. [Index Strategy](#15-index-strategy)
16. [Tenant Isolation Strategy](#16-tenant-isolation-strategy)
17. [Audit Strategy](#17-audit-strategy)
18. [Migration Strategy](#18-migration-strategy)
19. [Seed Data Strategy](#19-seed-data-strategy)
20. [Data Retention Considerations](#20-data-retention-considerations)

---

## 1. Global Conventions

### Data Types

| Concern | Type | Notes |
|---|---|---|
| Primary keys | `UUID` | `DEFAULT gen_random_uuid()` — never sequential integers |
| Foreign keys | `UUID` | Explicit `ON DELETE` action on every FK |
| Timestamps | `TIMESTAMPTZ` | Always timezone-aware; stored in UTC; displayed in Africa/Tunis |
| Money amounts | `NUMERIC(18,4)` | **Never FLOAT or REAL** — exact arithmetic for TND financial data |
| Percentages/rates | `NUMERIC(5,4)` | e.g. `0.1900` = 19% TVA; `0.2500` = 25% margin |
| Status fields | `VARCHAR(50)` | String value of Python `StrEnum` — not PostgreSQL native ENUM |
| Short strings | `VARCHAR(N)` | Explicit lengths on all string columns |
| Long text | `TEXT` | Descriptions, notes, bodies |
| Booleans | `BOOLEAN` | `NOT NULL DEFAULT false` or `DEFAULT true` |
| Unstructured data | `JSONB` | Only for genuinely variable schema — justified per table below |

### Column Naming

| Pattern | Meaning |
|---|---|
| `id` | UUID primary key |
| `{entity}_id` | Foreign key to `{entity}` table |
| `organization_id` | Tenant scope anchor — always present on customer-data tables |
| `created_at` | `TIMESTAMPTZ NOT NULL DEFAULT now()` — immutable after insert |
| `updated_at` | `TIMESTAMPTZ NOT NULL DEFAULT now()` — updated on every write |
| `created_by` | UUID of the user who created the record |
| `updated_by` | UUID of the user who last modified the record |
| `is_active` | Boolean for soft-disabling reference data |
| `status` | `VARCHAR` holding lifecycle enum value for business records |
| `is_deleted` | Soft-delete flag for records where hard delete is too risky |
| `reference_number` | Human-readable auto-generated identifier (e.g. `RFQ-2026-001847`) |

### Status Enum Values (Authoritative)

**RFQ:**  `draft` | `submitted` | `in_review` | `quoted` | `converted` | `cancelled`

**Quote:** `draft` | `pending_internal_approval` | `approved` | `sent` | `accepted` | `rejected` | `expired` | `cancelled`

**Order:** `pending` | `confirmed` | `processing` | `partially_shipped` | `shipped` | `delivered` | `cancelled`

**Managed Inventory:** `proposed` | `active` | `paused` | `cancelled`

**Document Status:** `active` | `expired` | `superseded` | `pending_review` | `archived`

**Product Status:** `draft` | `active` | `archived`

**Product Visibility:** `public` | `customer_visible` | `internal_only` | `inactive` | `discontinued`

**Stock Movement Type:** `receipt` | `issue` | `adjustment` | `transfer` | `return` | `count`

**CRM Activity Type:** `call` | `email` | `visit` | `demo` | `follow_up` | `note` | `other`

**AI Feature:** `rfq_extraction` | `quote_draft` | `compliance_search` | `reorder_prediction` | `product_recommendation`

**AI Human Action:** `accepted` | `rejected` | `modified` | `pending`

**Integration Event Status:** `pending` | `sent` | `acknowledged` | `failed` | `retrying`

### Security Classification

Fields in **🔴 INTERNAL ONLY** columns must never appear in customer-facing API responses, logs, or AI prompts visible to customer users. They are enforced at the Pydantic schema layer and tested in integration tests.

---

## 2. Entity Relationship Overview

```
TENANT & IDENTITY
  organizations (1) ──< organization_sites (M)
  organizations (1) ──< users (M)
  users (1) ──< user_sessions (M)

CATALOGUE
  product_categories (hierarchical, self-ref)
  brands (1) ──< products (M)
  product_categories (1) ──< products (M)
  products (1) ──< product_specs (M)
  products (1) ──< product_documents (M)
  suppliers (1) ──< supplier_products (M) >──< products
  price_lists (1) ──< customer_prices (M) linked to organizations

COMMERCE — RFQ
  organizations (1) ──< rfqs (M)
  rfqs (1) ──< rfq_lines (M) → products (optional)
  rfqs (1) ──< rfq_documents (M) → file_objects

COMMERCE — QUOTE
  rfqs (1) ──○ quotes (M)                    [optional link]
  organizations (1) ──< quotes (M)
  quotes (1) ──< quote_lines (M) → products
  quotes (1) ──< quote_documents (M) → file_objects

COMMERCE — ORDER
  quotes (1) ──○ orders (M)                  [optional link]
  organizations (1) ──< orders (M)
  orders (1) ──< order_lines (M) → products
  orders (1) ──< order_events (M)            [immutable log]

INVENTORY
  organization_sites (1) ──< stock_locations (M)
  products (1) ──< stock_items (M) → stock_locations
  stock_items (1) ──< stock_movements (M)

MANAGED INVENTORY
  organizations (1) ──< managed_inventory_contracts (M)
  managed_inventory_contracts (1) ──< managed_inventory_lines (M) → products
  managed_inventory_lines (1) ──< consumption_events (M)
  managed_inventory_lines (1) ──< replenishment_orders (M) → rfqs

COMPLIANCE
  organizations (1) ──< compliance_documents (M)
  compliance_documents linked to: sites (0..1), products (0..1), orders (0..1)
  compliance_documents (1) ──< compliance_events (M)   [expiry, alerts]

CRM
  organizations (1) ──< crm_activities (M)
  crm_activities linked to: rfqs (0..1), quotes (0..1), orders (0..1)

CUSTOMER ASSETS
  organizations (1) ──< customer_assets (M)
  customer_assets linked to: sites, products, compliance_documents

KNOWLEDGE & AI
  knowledge_documents (global, IDS-owned, AI-indexed)
  ai_interactions (1) ──< ai_recommendations (M)

SYSTEM
  file_objects (global storage metadata)
  audit_logs (append-only, system-wide)
  notifications (M) → users
  integration_events (outbound event log)
```

---

## 3. Tenant & Identity Tables

---

### `organizations`

The tenant anchor. Every customer is an organization. IDS itself is also an organization (`is_ids_tenant = true`). All customer data scopes to this table.

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `name` | VARCHAR(255) | NOT NULL | — | Display name |
| `slug` | VARCHAR(120) | NOT NULL | — | URL-safe unique identifier |
| `tax_id` | VARCHAR(50) | NULL | — | Matricule fiscal (MF) — Tunisia |
| `industry` | VARCHAR(100) | NULL | — | e.g. Agroalimentaire, Pétrochimie |
| `country` | VARCHAR(3) | NOT NULL | `'TN'` | ISO 3166-1 alpha-2 |
| `city` | VARCHAR(100) | NULL | — | |
| `address` | TEXT | NULL | — | Full street address |
| `postal_code` | VARCHAR(20) | NULL | — | |
| `phone` | VARCHAR(30) | NULL | — | |
| `website` | VARCHAR(255) | NULL | — | |
| `logo_url` | VARCHAR(500) | NULL | — | Object storage URL |
| `is_ids_tenant` | BOOLEAN | NOT NULL | `false` | True only for IDS internal org |
| `is_active` | BOOLEAN | NOT NULL | `true` | Soft-disable without deleting |
| `notes` | TEXT | NULL | — | 🔴 IDS internal only |
| `created_at` | TIMESTAMPTZ | NOT NULL | `now()` | |
| `updated_at` | TIMESTAMPTZ | NOT NULL | `now()` | |

**Constraints:** `UNIQUE (slug)`, `UNIQUE (tax_id)` where not null

**Indexes:** `ix_organizations_slug`, `ix_organizations_name`, `ix_organizations_is_active`, `ix_organizations_tax_id`

---

### `organization_sites`

Physical factory/site locations. A customer may have multiple sites. Compliance documents, orders, and managed inventory are site-scoped.

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `organization_id` | UUID | NOT NULL | — | FK → organizations ON DELETE CASCADE |
| `name` | VARCHAR(255) | NOT NULL | — | e.g. "Usine Monastir — Site 2" |
| `site_code` | VARCHAR(50) | NULL | — | Customer's internal site reference |
| `address` | TEXT | NULL | — | |
| `city` | VARCHAR(100) | NULL | — | |
| `postal_code` | VARCHAR(20) | NULL | — | |
| `contact_name` | VARCHAR(200) | NULL | — | On-site contact person |
| `contact_email` | VARCHAR(254) | NULL | — | |
| `contact_phone` | VARCHAR(30) | NULL | — | |
| `is_active` | BOOLEAN | NOT NULL | `true` | |
| `notes` | TEXT | NULL | — | |
| `created_at` | TIMESTAMPTZ | NOT NULL | `now()` | |
| `updated_at` | TIMESTAMPTZ | NOT NULL | `now()` | |

**Indexes:** `ix_organization_sites_org` → `(organization_id, is_active)`

---

### `users`

All platform users — both IDS internal and customer contacts. IDS users point to the IDS organization; customer users point to their company organization.

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `organization_id` | UUID | NOT NULL | — | FK → organizations ON DELETE RESTRICT |
| `email` | VARCHAR(254) | NOT NULL | — | UNIQUE — login identifier |
| `hashed_password` | VARCHAR(255) | NOT NULL | — | 🔴 bcrypt hash — NEVER returned or logged |
| `first_name` | VARCHAR(100) | NOT NULL | — | |
| `last_name` | VARCHAR(100) | NOT NULL | — | |
| `role` | VARCHAR(50) | NOT NULL | — | UserRole enum: `IDS_ADMIN`, `CUSTOMER_BUYER`, etc. |
| `phone` | VARCHAR(30) | NULL | — | |
| `job_title` | VARCHAR(150) | NULL | — | |
| `site_id` | UUID | NULL | — | FK → organization_sites ON DELETE SET NULL — optional site restriction |
| `is_active` | BOOLEAN | NOT NULL | `true` | Soft-disable; deactivated users cannot log in |
| `is_email_verified` | BOOLEAN | NOT NULL | `false` | |
| `mfa_enabled` | BOOLEAN | NOT NULL | `false` | |
| `mfa_secret` | VARCHAR(100) | NULL | — | 🔴 TOTP secret — NEVER returned or logged |
| `last_login_at` | TIMESTAMPTZ | NULL | — | Updated on successful login |
| `password_changed_at` | TIMESTAMPTZ | NULL | — | |
| `preferred_language` | VARCHAR(5) | NOT NULL | `'fr'` | BCP-47: `fr`, `ar`, `en` |
| `avatar_url` | VARCHAR(500) | NULL | — | |
| `notes` | TEXT | NULL | — | 🔴 IDS internal only |
| `created_at` | TIMESTAMPTZ | NOT NULL | `now()` | |
| `updated_at` | TIMESTAMPTZ | NOT NULL | `now()` | |

**Constraints:** `UNIQUE (email)`

**Indexes:** `ix_users_email`, `ix_users_org_role → (organization_id, role)`, `ix_users_is_active`

---

### `user_sessions`

Server-side refresh token tracking. Enables session revocation without invalidating all tokens. Refresh tokens are stored as SHA-256 hashes.

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `user_id` | UUID | NOT NULL | — | FK → users ON DELETE CASCADE |
| `refresh_token_hash` | VARCHAR(255) | NOT NULL | — | 🔴 SHA-256 of the token — UNIQUE |
| `ip_address` | VARCHAR(45) | NULL | — | IPv4 or IPv6 |
| `user_agent` | VARCHAR(500) | NULL | — | Browser/client identifier |
| `expires_at` | TIMESTAMPTZ | NOT NULL | — | Session expiry |
| `revoked_at` | TIMESTAMPTZ | NULL | — | Set on explicit logout or rotation |
| `is_revoked` | BOOLEAN | NOT NULL | `false` | |
| `created_at` | TIMESTAMPTZ | NOT NULL | `now()` | |
| `updated_at` | TIMESTAMPTZ | NOT NULL | `now()` | |

**Constraints:** `UNIQUE (refresh_token_hash)`

**Indexes:** `ix_user_sessions_user_id`, `ix_user_sessions_token_hash`, `ix_user_sessions_expires_at`

**Purge policy:** Purge `is_revoked = true OR expires_at < now() - interval '90 days'` in nightly job.

---

## 4. Product Catalogue Tables

---

### `brands`

Product brands/manufacturers. Normalised to avoid string duplication across products and enable brand-level filtering.

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `name` | VARCHAR(200) | NOT NULL | — | Brand display name e.g. "3M", "Honeywell" |
| `slug` | VARCHAR(200) | NOT NULL | — | URL-safe unique |
| `logo_url` | VARCHAR(500) | NULL | — | |
| `website` | VARCHAR(255) | NULL | — | |
| `country_of_origin` | VARCHAR(3) | NULL | — | ISO 3166-1 alpha-2 |
| `is_active` | BOOLEAN | NOT NULL | `true` | |
| `created_at` | TIMESTAMPTZ | NOT NULL | `now()` | |
| `updated_at` | TIMESTAMPTZ | NOT NULL | `now()` | |

**Constraints:** `UNIQUE (slug)`

**Indexes:** `ix_brands_slug`, `ix_brands_name`

---

### `product_categories`

Hierarchical (up to 3 levels). Self-referential with `parent_id`. e.g. Sécurité > EPI > Casques.

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `parent_id` | UUID | NULL | — | FK → product_categories ON DELETE SET NULL |
| `name` | VARCHAR(200) | NOT NULL | — | Display name |
| `slug` | VARCHAR(200) | NOT NULL | — | UNIQUE — used in URL paths |
| `description` | TEXT | NULL | — | |
| `sort_order` | INTEGER | NOT NULL | `0` | Display ordering within parent |
| `is_active` | BOOLEAN | NOT NULL | `true` | |
| `created_at` | TIMESTAMPTZ | NOT NULL | `now()` | |
| `updated_at` | TIMESTAMPTZ | NOT NULL | `now()` | |

**Constraints:** `UNIQUE (slug)`

**Indexes:** `ix_product_categories_parent_id`, `ix_product_categories_slug`

---

### `products`

Core product catalogue. Shared across all tenants (IDS owns the catalogue). Internal cost fields are strictly protected.

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `sku` | VARCHAR(100) | NOT NULL | — | UNIQUE — IDS internal stock reference |
| `name` | VARCHAR(500) | NOT NULL | — | Full product name |
| `slug` | VARCHAR(500) | NOT NULL | — | UNIQUE — URL path |
| `short_description` | VARCHAR(1000) | NULL | — | One-line summary |
| `description` | TEXT | NULL | — | Full HTML or Markdown description |
| `category_id` | UUID | NULL | — | FK → product_categories ON DELETE SET NULL |
| `brand_id` | UUID | NULL | — | FK → brands ON DELETE SET NULL |
| `manufacturer_part_number` | VARCHAR(200) | NULL | — | Manufacturer's reference |
| `tags` | TEXT[] | NULL | — | PostgreSQL array of keyword tags |
| `status` | VARCHAR(30) | NOT NULL | `'draft'` | ProductStatus enum |
| `visibility` | VARCHAR(30) | NOT NULL | `'internal_only'` | ProductVisibility enum |
| `unit_of_measure` | VARCHAR(30) | NOT NULL | `'pcs'` | e.g. pcs, kg, m, l, box |
| `min_order_quantity` | NUMERIC(18,4) | NULL | — | Minimum purchase quantity |
| `weight_kg` | NUMERIC(10,4) | NULL | — | |
| `primary_image_url` | VARCHAR(500) | NULL | — | Object storage URL |
| `is_quote_based` | BOOLEAN | NOT NULL | `true` | True = no fixed public price |
| `list_price` | NUMERIC(18,4) | NULL | — | Optional customer-visible list price |
| `currency` | VARCHAR(3) | NOT NULL | `'TND'` | Currency enum |
| `cost_price` | NUMERIC(18,4) | NULL | — | 🔴 IDS purchase cost — INTERNAL ONLY |
| `supplier_id` | UUID | NULL | — | 🔴 FK → suppliers ON DELETE SET NULL — INTERNAL ONLY |
| `supplier_sku` | VARCHAR(200) | NULL | — | 🔴 Supplier's part number — INTERNAL ONLY |
| `lead_time_days` | INTEGER | NULL | — | 🔴 Typical sourcing lead time — INTERNAL ONLY |
| `attributes` | JSONB | NULL | — | Variable product specs (used for search facets) — JUSTIFIED: varies by product type |
| `is_ai_indexable` | BOOLEAN | NOT NULL | `false` | Whether product data is included in RAG pipeline |
| `created_by` | UUID | NULL | — | FK → users — IDS engineer who created it |
| `updated_by` | UUID | NULL | — | FK → users — last IDS engineer to edit |
| `created_at` | TIMESTAMPTZ | NOT NULL | `now()` | |
| `updated_at` | TIMESTAMPTZ | NOT NULL | `now()` | |

**Constraints:** `UNIQUE (sku)`, `UNIQUE (slug)`

**Indexes:**
- `ix_products_sku`, `ix_products_slug`
- `ix_products_status_visibility → (status, visibility)`
- `ix_products_brand_id → (brand_id)`
- `ix_products_category_id → (category_id)`
- `ix_products_name_trgm → USING GIN (name gin_trgm_ops)` — full-text search
- `ix_products_tags_gin → USING GIN (tags)` — tag search

---

### `product_specs`

Structured technical specifications. Normalised key-value pairs per product, enabling faceted filtering (e.g. "protection class = IP67"). Supplements `products.attributes` JSONB for indexable specs.

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `product_id` | UUID | NOT NULL | — | FK → products ON DELETE CASCADE |
| `spec_name` | VARCHAR(200) | NOT NULL | — | e.g. "Classe de protection", "Taille" |
| `spec_value` | VARCHAR(500) | NOT NULL | — | e.g. "IP67", "XL" |
| `spec_unit` | VARCHAR(50) | NULL | — | e.g. "mm", "kg", "°C" |
| `sort_order` | INTEGER | NOT NULL | `0` | Display ordering |
| `created_at` | TIMESTAMPTZ | NOT NULL | `now()` | |

**Indexes:** `ix_product_specs_product_id`, `ix_product_specs_name → (spec_name)`

---

### `product_documents`

Files attached to a product (datasheets, safety data sheets, certificates, manuals). Files stored in object storage; metadata stored here.

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `product_id` | UUID | NOT NULL | — | FK → products ON DELETE CASCADE |
| `document_type` | VARCHAR(50) | NOT NULL | — | DocumentType enum |
| `title` | VARCHAR(500) | NOT NULL | — | |
| `language` | VARCHAR(5) | NOT NULL | `'fr'` | BCP-47 |
| `version` | VARCHAR(50) | NULL | — | e.g. "Rev. 3", "2026-01" |
| `file_object_id` | UUID | NOT NULL | — | FK → file_objects ON DELETE RESTRICT |
| `is_public` | BOOLEAN | NOT NULL | `false` | Public = no auth needed; false = authenticated only |
| `is_ai_indexable` | BOOLEAN | NOT NULL | `false` | Whether ingested into RAG pipeline |
| `uploaded_by` | UUID | NULL | — | FK → users |
| `created_at` | TIMESTAMPTZ | NOT NULL | `now()` | |
| `updated_at` | TIMESTAMPTZ | NOT NULL | `now()` | |

**Indexes:** `ix_product_documents_product_id`, `ix_product_documents_type → (document_type)`

---

### `suppliers`

IDS's supply chain partners. Internal records only — never visible to customer users.

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `name` | VARCHAR(255) | NOT NULL | — | 🔴 INTERNAL ONLY |
| `slug` | VARCHAR(120) | NOT NULL | — | |
| `tax_id` | VARCHAR(50) | NULL | — | |
| `country` | VARCHAR(3) | NULL | — | |
| `city` | VARCHAR(100) | NULL | — | |
| `address` | TEXT | NULL | — | |
| `contact_name` | VARCHAR(200) | NULL | — | |
| `contact_email` | VARCHAR(254) | NULL | — | |
| `contact_phone` | VARCHAR(30) | NULL | — | |
| `currency` | VARCHAR(3) | NOT NULL | `'EUR'` | Supplier invoices in this currency |
| `payment_terms` | VARCHAR(200) | NULL | — | 🔴 e.g. "30 jours net" |
| `notes` | TEXT | NULL | — | 🔴 |
| `is_active` | BOOLEAN | NOT NULL | `true` | |
| `created_at` | TIMESTAMPTZ | NOT NULL | `now()` | |
| `updated_at` | TIMESTAMPTZ | NOT NULL | `now()` | |

**Constraints:** `UNIQUE (slug)`

**Indexes:** `ix_suppliers_name`, `ix_suppliers_is_active`

---

### `supplier_products`

Maps IDS catalogue products to supplier products with supplier-specific pricing. All fields are internal only.

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `supplier_id` | UUID | NOT NULL | — | FK → suppliers ON DELETE CASCADE |
| `product_id` | UUID | NOT NULL | — | FK → products ON DELETE CASCADE |
| `supplier_sku` | VARCHAR(200) | NOT NULL | — | 🔴 Supplier's part number |
| `supplier_name` | VARCHAR(500) | NULL | — | 🔴 Supplier's product name (may differ) |
| `unit_cost` | NUMERIC(18,4) | NOT NULL | — | 🔴 Purchase price per UOM |
| `currency` | VARCHAR(3) | NOT NULL | `'EUR'` | Supplier currency |
| `min_order_qty` | NUMERIC(18,4) | NULL | — | 🔴 Supplier's MOQ |
| `lead_time_days` | INTEGER | NULL | — | 🔴 |
| `is_preferred` | BOOLEAN | NOT NULL | `false` | 🔴 Primary source for this product |
| `valid_from` | DATE | NULL | — | 🔴 Price validity |
| `valid_until` | DATE | NULL | — | 🔴 |
| `created_at` | TIMESTAMPTZ | NOT NULL | `now()` | |
| `updated_at` | TIMESTAMPTZ | NOT NULL | `now()` | |

**Constraints:** `UNIQUE (supplier_id, product_id)`

**Indexes:** `ix_supplier_products_supplier → (supplier_id)`, `ix_supplier_products_product → (product_id)`

---

### `price_lists`

Named price lists that can be applied to specific customers or customer groups. Enables differentiated pricing without exposing internal cost.

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `name` | VARCHAR(255) | NOT NULL | — | 🔴 e.g. "Tarif Grande Industrie 2026" |
| `description` | TEXT | NULL | — | 🔴 |
| `currency` | VARCHAR(3) | NOT NULL | `'TND'` | |
| `valid_from` | DATE | NULL | — | |
| `valid_until` | DATE | NULL | — | |
| `is_active` | BOOLEAN | NOT NULL | `true` | |
| `created_by` | UUID | NULL | — | FK → users |
| `created_at` | TIMESTAMPTZ | NOT NULL | `now()` | |
| `updated_at` | TIMESTAMPTZ | NOT NULL | `now()` | |

**Indexes:** `ix_price_lists_is_active`

---

### `customer_prices`

Customer-specific or price-list-specific pricing for products. Overrides list price in quote creation. All INTERNAL ONLY — used by IDS_SALES to pre-populate quotes.

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `price_list_id` | UUID | NULL | — | FK → price_lists ON DELETE CASCADE — NULL = org-specific price |
| `organization_id` | UUID | NULL | — | FK → organizations ON DELETE CASCADE — NULL = price list applies to all |
| `product_id` | UUID | NOT NULL | — | FK → products ON DELETE CASCADE |
| `unit_price` | NUMERIC(18,4) | NOT NULL | — | 🔴 Agreed customer price |
| `currency` | VARCHAR(3) | NOT NULL | `'TND'` | |
| `discount_pct` | NUMERIC(5,4) | NOT NULL | `0` | 🔴 Discount vs list price |
| `min_quantity` | NUMERIC(18,4) | NULL | — | Minimum qty to qualify |
| `valid_from` | DATE | NULL | — | |
| `valid_until` | DATE | NULL | — | |
| `created_at` | TIMESTAMPTZ | NOT NULL | `now()` | |
| `updated_at` | TIMESTAMPTZ | NOT NULL | `now()` | |

**Constraints:** `UNIQUE (price_list_id, organization_id, product_id)` (partial — where not null)

**Indexes:** `ix_customer_prices_org_product → (organization_id, product_id)`, `ix_customer_prices_price_list → (price_list_id)`

---

## 5. Commerce Tables — RFQ

---

### `rfqs`

Customer requests for quotation. The entry point of the procurement workflow.

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `organization_id` | UUID | NOT NULL | — | FK → organizations ON DELETE RESTRICT — TENANT SCOPE |
| `site_id` | UUID | NULL | — | FK → organization_sites ON DELETE SET NULL |
| `created_by` | UUID | NOT NULL | — | FK → users ON DELETE RESTRICT — customer who submitted |
| `assigned_to` | UUID | NULL | — | FK → users ON DELETE SET NULL — IDS sales rep |
| `reference_number` | VARCHAR(100) | NOT NULL | — | Auto-gen: `RFQ-2026-001847` UNIQUE |
| `customer_reference` | VARCHAR(200) | NULL | — | Customer's internal reference number |
| `status` | VARCHAR(30) | NOT NULL | `'draft'` | RFQStatus enum |
| `subject` | VARCHAR(500) | NOT NULL | — | Brief description of the request |
| `description` | TEXT | NULL | — | Additional context |
| `required_delivery_date` | TIMESTAMPTZ | NULL | — | Customer's requested delivery deadline |
| `delivery_address` | TEXT | NULL | — | If different from organization address |
| `special_requirements` | TEXT | NULL | — | Technical or commercial conditions |
| `submitted_at` | TIMESTAMPTZ | NULL | — | Timestamp when status → submitted |
| `reviewed_at` | TIMESTAMPTZ | NULL | — | Timestamp when status → in_review |
| `quoted_at` | TIMESTAMPTZ | NULL | — | Timestamp when status → quoted |
| `closed_at` | TIMESTAMPTZ | NULL | — | Timestamp when status → converted or cancelled |
| `ai_extracted` | BOOLEAN | NOT NULL | `false` | True if line items were AI-extracted |
| `ai_extraction_data` | JSONB | NULL | — | AI extraction metadata — JUSTIFIED: variable per extraction |
| `internal_notes` | TEXT | NULL | — | 🔴 IDS-only notes — NEVER returned to customers |
| `created_at` | TIMESTAMPTZ | NOT NULL | `now()` | |
| `updated_at` | TIMESTAMPTZ | NOT NULL | `now()` | |

**Constraints:** `UNIQUE (reference_number)`

**Indexes:**
- `ix_rfqs_org_status → (organization_id, status)`
- `ix_rfqs_assigned_status → (assigned_to, status)` — for "my open RFQs" dashboard
- `ix_rfqs_reference_number`
- `ix_rfqs_submitted_at → (submitted_at)` — for SLA monitoring

---

### `rfq_lines`

Individual line items within an RFQ. A line may reference a catalogue product or describe one that doesn't exist in the catalogue yet.

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `rfq_id` | UUID | NOT NULL | — | FK → rfqs ON DELETE CASCADE |
| `product_id` | UUID | NULL | — | FK → products ON DELETE SET NULL — null = unmatched |
| `product_description` | VARCHAR(1000) | NOT NULL | — | Customer's description (free text) |
| `manufacturer_part_number` | VARCHAR(200) | NULL | — | Customer-provided MPN if known |
| `quantity` | NUMERIC(18,4) | NOT NULL | — | |
| `unit_of_measure` | VARCHAR(30) | NOT NULL | `'pcs'` | |
| `target_price` | NUMERIC(18,4) | NULL | — | Customer's budget indicator — optional |
| `currency` | VARCHAR(3) | NOT NULL | `'TND'` | |
| `notes` | TEXT | NULL | — | Per-line customer notes |
| `sort_order` | INTEGER | NOT NULL | `0` | Line ordering |
| `ai_match_confidence` | NUMERIC(5,4) | NULL | — | AI product match confidence 0–1 |
| `created_at` | TIMESTAMPTZ | NOT NULL | `now()` | |
| `updated_at` | TIMESTAMPTZ | NOT NULL | `now()` | |

**Indexes:** `ix_rfq_lines_rfq_id`, `ix_rfq_lines_product_id`

---

### `rfq_documents`

Attachments uploaded with an RFQ (drawings, photos, specs). References `file_objects` for storage metadata.

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `rfq_id` | UUID | NOT NULL | — | FK → rfqs ON DELETE CASCADE |
| `file_object_id` | UUID | NOT NULL | — | FK → file_objects ON DELETE RESTRICT |
| `document_type` | VARCHAR(50) | NOT NULL | `'other'` | DocumentType enum |
| `title` | VARCHAR(500) | NOT NULL | — | |
| `uploaded_by` | UUID | NULL | — | FK → users |
| `created_at` | TIMESTAMPTZ | NOT NULL | `now()` | |

**Indexes:** `ix_rfq_documents_rfq_id`

---

## 6. Commerce Tables — Quote

---

### `quotes`

Commercial quotations generated by IDS. Must go through the internal approval workflow before reaching customers. Cost and margin fields are strictly internal.

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `organization_id` | UUID | NOT NULL | — | FK → organizations ON DELETE RESTRICT — TENANT SCOPE |
| `rfq_id` | UUID | NULL | — | FK → rfqs ON DELETE SET NULL — optional source RFQ |
| `created_by` | UUID | NOT NULL | — | FK → users ON DELETE RESTRICT — IDS sales rep |
| `approved_by` | UUID | NULL | — | FK → users ON DELETE SET NULL — IDS manager |
| `reference_number` | VARCHAR(100) | NOT NULL | — | Auto-gen: `QT-2026-004231` UNIQUE |
| `customer_reference` | VARCHAR(200) | NULL | — | Customer's PO or reference |
| `status` | VARCHAR(50) | NOT NULL | `'draft'` | QuoteStatus enum |
| `currency` | VARCHAR(3) | NOT NULL | `'TND'` | |
| `subtotal` | NUMERIC(18,4) | NOT NULL | `0` | Sum of line totals |
| `tax_rate` | NUMERIC(5,4) | NOT NULL | `0.1900` | TVA — configurable per quote |
| `tax_amount` | NUMERIC(18,4) | NOT NULL | `0` | Calculated: subtotal × tax_rate |
| `total` | NUMERIC(18,4) | NOT NULL | `0` | subtotal + tax_amount |
| `payment_terms` | VARCHAR(500) | NULL | — | e.g. "30 jours fin de mois" |
| `delivery_terms` | VARCHAR(500) | NULL | — | e.g. "DAP Tunis" |
| `delivery_days` | INTEGER | NULL | — | Estimated delivery lead time |
| `validity_days` | INTEGER | NOT NULL | `30` | Days before quote expires |
| `notes_to_customer` | TEXT | NULL | — | Customer-visible notes |
| `total_cost` | NUMERIC(18,4) | NULL | — | 🔴 IDS total cost — INTERNAL ONLY |
| `gross_margin` | NUMERIC(5,4) | NULL | — | 🔴 (total - total_cost) / total — INTERNAL ONLY |
| `internal_notes` | TEXT | NULL | — | 🔴 INTERNAL ONLY |
| `approved_at` | TIMESTAMPTZ | NULL | — | When IDS approved |
| `sent_at` | TIMESTAMPTZ | NULL | — | When sent to customer |
| `expires_at` | TIMESTAMPTZ | NULL | — | sent_at + validity_days |
| `accepted_at` | TIMESTAMPTZ | NULL | — | Customer acceptance timestamp |
| `rejected_at` | TIMESTAMPTZ | NULL | — | Customer rejection timestamp |
| `accepted_by` | UUID | NULL | — | User who accepted (audit) |
| `acceptance_ip` | VARCHAR(45) | NULL | — | Client IP at acceptance (audit) |
| `rejection_reason` | TEXT | NULL | — | 🔴 Customer's stated reason |
| `idempotency_key` | VARCHAR(100) | NULL | — | UNIQUE — prevents duplicate creation on retry |
| `ai_draft` | BOOLEAN | NOT NULL | `false` | True if created by AI copilot |
| `ai_draft_data` | JSONB | NULL | — | AI draft metadata — JUSTIFIED: variable AI output structure |
| `created_at` | TIMESTAMPTZ | NOT NULL | `now()` | |
| `updated_at` | TIMESTAMPTZ | NOT NULL | `now()` | |

**Constraints:** `UNIQUE (reference_number)`, `UNIQUE (idempotency_key)`

**Indexes:**
- `ix_quotes_org_status → (organization_id, status)`
- `ix_quotes_rfq_id → (rfq_id)`
- `ix_quotes_expires_at → (expires_at)` — for daily expiry check job
- `ix_quotes_sent_at → (sent_at)` — for aging dashboard
- `ix_quotes_reference_number`

---

### `quote_lines`

Individual line items on a quote. Mirrors the accepted RFQ line but with IDS pricing. Internal cost fields are strictly protected.

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `quote_id` | UUID | NOT NULL | — | FK → quotes ON DELETE CASCADE |
| `rfq_line_id` | UUID | NULL | — | FK → rfq_lines ON DELETE SET NULL — source line |
| `product_id` | UUID | NULL | — | FK → products ON DELETE SET NULL |
| `product_description` | VARCHAR(1000) | NOT NULL | — | Description shown to customer |
| `quantity` | NUMERIC(18,4) | NOT NULL | — | |
| `unit_of_measure` | VARCHAR(30) | NOT NULL | `'pcs'` | |
| `unit_price` | NUMERIC(18,4) | NOT NULL | — | Customer-visible price per UOM |
| `discount_pct` | NUMERIC(5,4) | NOT NULL | `0` | Discount applied on this line |
| `line_total` | NUMERIC(18,4) | NOT NULL | — | quantity × unit_price × (1 - discount_pct) |
| `sort_order` | INTEGER | NOT NULL | `0` | |
| `notes` | TEXT | NULL | — | Per-line notes visible to customer |
| `unit_cost` | NUMERIC(18,4) | NULL | — | 🔴 IDS cost per UOM — INTERNAL ONLY |
| `line_margin` | NUMERIC(5,4) | NULL | — | 🔴 (unit_price - unit_cost) / unit_price — INTERNAL ONLY |
| `created_at` | TIMESTAMPTZ | NOT NULL | `now()` | |
| `updated_at` | TIMESTAMPTZ | NOT NULL | `now()` | |

**Indexes:** `ix_quote_lines_quote_id`, `ix_quote_lines_product_id`

---

### `quote_documents`

Documents attached to a quote (signed quote PDF, technical specs, delivery terms). Visibility flag controls customer access.

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `quote_id` | UUID | NOT NULL | — | FK → quotes ON DELETE CASCADE |
| `file_object_id` | UUID | NOT NULL | — | FK → file_objects ON DELETE RESTRICT |
| `document_type` | VARCHAR(50) | NOT NULL | — | DocumentType enum |
| `title` | VARCHAR(500) | NOT NULL | — | |
| `is_customer_visible` | BOOLEAN | NOT NULL | `true` | False = IDS internal document |
| `uploaded_by` | UUID | NULL | — | FK → users |
| `created_at` | TIMESTAMPTZ | NOT NULL | `now()` | |

**Indexes:** `ix_quote_documents_quote_id`

---

## 7. Commerce Tables — Order

---

### `orders`

Customer orders created from accepted quotes. Once confirmed, line items are immutable. Internal notes never visible to customers.

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `organization_id` | UUID | NOT NULL | — | FK → organizations ON DELETE RESTRICT — TENANT SCOPE |
| `site_id` | UUID | NULL | — | FK → organization_sites ON DELETE SET NULL — delivery site |
| `quote_id` | UUID | NULL | — | FK → quotes ON DELETE SET NULL — source quote |
| `created_by` | UUID | NOT NULL | — | FK → users ON DELETE RESTRICT — who placed the order |
| `managed_by` | UUID | NULL | — | FK → users ON DELETE SET NULL — IDS warehouse owner |
| `reference_number` | VARCHAR(100) | NOT NULL | — | Auto-gen: `ORD-2026-007341` UNIQUE |
| `customer_po_number` | VARCHAR(200) | NULL | — | Customer's purchase order reference |
| `status` | VARCHAR(30) | NOT NULL | `'pending'` | OrderStatus enum |
| `currency` | VARCHAR(3) | NOT NULL | `'TND'` | |
| `subtotal` | NUMERIC(18,4) | NOT NULL | — | |
| `tax_amount` | NUMERIC(18,4) | NOT NULL | — | |
| `total` | NUMERIC(18,4) | NOT NULL | — | |
| `delivery_address` | TEXT | NULL | — | Delivery address (copied from quote or site) |
| `requested_delivery_date` | TIMESTAMPTZ | NULL | — | Customer's requested date |
| `confirmed_delivery_date` | TIMESTAMPTZ | NULL | — | IDS confirmed delivery date |
| `actual_delivery_date` | TIMESTAMPTZ | NULL | — | Recorded on delivery |
| `tracking_number` | VARCHAR(200) | NULL | — | Carrier tracking reference |
| `carrier` | VARCHAR(100) | NULL | — | e.g. "DHL", "TNT", "Aramex" |
| `confirmed_at` | TIMESTAMPTZ | NULL | — | |
| `shipped_at` | TIMESTAMPTZ | NULL | — | |
| `delivered_at` | TIMESTAMPTZ | NULL | — | |
| `cancelled_at` | TIMESTAMPTZ | NULL | — | |
| `notes` | TEXT | NULL | — | Customer-visible order notes |
| `internal_notes` | TEXT | NULL | — | 🔴 IDS warehouse notes — INTERNAL ONLY |
| `created_at` | TIMESTAMPTZ | NOT NULL | `now()` | |
| `updated_at` | TIMESTAMPTZ | NOT NULL | `now()` | |

**Constraints:** `UNIQUE (reference_number)`

**Indexes:**
- `ix_orders_org_status → (organization_id, status)`
- `ix_orders_quote_id → (quote_id)`
- `ix_orders_managed_by → (managed_by)` — warehouse queue
- `ix_orders_reference_number`
- `ix_orders_confirmed_delivery → (confirmed_delivery_date)` — delivery calendar

---

### `order_lines`

Line items on an order. Mirrors the accepted quote lines. Quantity shipped tracks partial deliveries.

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `order_id` | UUID | NOT NULL | — | FK → orders ON DELETE CASCADE |
| `product_id` | UUID | NULL | — | FK → products ON DELETE SET NULL |
| `quote_line_id` | UUID | NULL | — | FK → quote_lines ON DELETE SET NULL — source line |
| `product_description` | VARCHAR(1000) | NOT NULL | — | |
| `quantity` | NUMERIC(18,4) | NOT NULL | — | Ordered quantity |
| `quantity_shipped` | NUMERIC(18,4) | NOT NULL | `0` | Cumulative shipped (partial shipments) |
| `unit_of_measure` | VARCHAR(30) | NOT NULL | `'pcs'` | |
| `unit_price` | NUMERIC(18,4) | NOT NULL | — | Price agreed in quote |
| `line_total` | NUMERIC(18,4) | NOT NULL | — | |
| `sort_order` | INTEGER | NOT NULL | `0` | |
| `created_at` | TIMESTAMPTZ | NOT NULL | `now()` | |
| `updated_at` | TIMESTAMPTZ | NOT NULL | `now()` | |

**Indexes:** `ix_order_lines_order_id`, `ix_order_lines_product_id`

---

### `order_events`

Immutable timestamped event log for an order. Customer-visible events form the delivery tracking timeline. Internal events are hidden from customer portal.

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `order_id` | UUID | NOT NULL | — | FK → orders ON DELETE CASCADE |
| `event_type` | VARCHAR(100) | NOT NULL | — | e.g. `order_confirmed`, `order_shipped`, `order_delivered` |
| `description` | TEXT | NULL | — | Human-readable description (in French) |
| `actor_user_id` | UUID | NULL | — | FK → users (no delete constraint — log is immutable) |
| `is_customer_visible` | BOOLEAN | NOT NULL | `true` | False = IDS internal event |
| `metadata` | JSONB | NULL | — | Tracking info, carrier data — JUSTIFIED: variable per event type |
| `created_at` | TIMESTAMPTZ | NOT NULL | `now()` | Immutable — never updated |

**Note:** `updated_at` is intentionally absent — these rows are never modified.

**Indexes:** `ix_order_events_order_id`, `ix_order_events_created_at → (order_id, created_at)`

---

## 8. Inventory & Stock Tables

These tables track IDS's own warehouse stock. They are INTERNAL ONLY. V2 feature.

---

### `stock_locations`

Logical or physical storage locations within an IDS warehouse or customer site (for managed inventory).

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `organization_id` | UUID | NOT NULL | — | FK → organizations (IDS org for warehouse; customer org for managed inv) |
| `site_id` | UUID | NULL | — | FK → organization_sites ON DELETE SET NULL |
| `name` | VARCHAR(255) | NOT NULL | — | e.g. "Zone A - Étagère 3" |
| `location_code` | VARCHAR(50) | NULL | — | Barcode/reference |
| `location_type` | VARCHAR(50) | NOT NULL | `'warehouse'` | `warehouse` | `customer_site` | `transit` |
| `is_active` | BOOLEAN | NOT NULL | `true` | |
| `created_at` | TIMESTAMPTZ | NOT NULL | `now()` | |
| `updated_at` | TIMESTAMPTZ | NOT NULL | `now()` | |

**Indexes:** `ix_stock_locations_org_site → (organization_id, site_id)`

---

### `stock_items`

Current stock level per product per location. Denormalised for fast lookup; updated by stock movements.

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `product_id` | UUID | NOT NULL | — | FK → products ON DELETE RESTRICT |
| `stock_location_id` | UUID | NOT NULL | — | FK → stock_locations ON DELETE RESTRICT |
| `quantity_on_hand` | NUMERIC(18,4) | NOT NULL | `0` | Current stock level |
| `quantity_reserved` | NUMERIC(18,4) | NOT NULL | `0` | Allocated to confirmed orders |
| `quantity_available` | NUMERIC(18,4) | NOT NULL | `0` | on_hand - reserved (computed) |
| `unit_of_measure` | VARCHAR(30) | NOT NULL | `'pcs'` | |
| `reorder_point` | NUMERIC(18,4) | NULL | — | 🔴 Alert threshold |
| `last_counted_at` | TIMESTAMPTZ | NULL | — | Last physical count timestamp |
| `created_at` | TIMESTAMPTZ | NOT NULL | `now()` | |
| `updated_at` | TIMESTAMPTZ | NOT NULL | `now()` | |

**Constraints:** `UNIQUE (product_id, stock_location_id)`

**Indexes:** `ix_stock_items_product → (product_id)`, `ix_stock_items_location → (stock_location_id)`

---

### `stock_movements`

Immutable log of every change to stock (receipts, issues, adjustments, counts). The source of truth for reconciliation.

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `product_id` | UUID | NOT NULL | — | FK → products |
| `stock_location_id` | UUID | NOT NULL | — | FK → stock_locations |
| `movement_type` | VARCHAR(30) | NOT NULL | — | StockMovementType enum |
| `quantity` | NUMERIC(18,4) | NOT NULL | — | Positive = in; negative = out |
| `unit_of_measure` | VARCHAR(30) | NOT NULL | `'pcs'` | |
| `unit_cost` | NUMERIC(18,4) | NULL | — | 🔴 Cost at time of movement |
| `order_id` | UUID | NULL | — | FK → orders (if movement is from a sale) |
| `reference_number` | VARCHAR(200) | NULL | — | Delivery note, PO, or batch ref |
| `notes` | TEXT | NULL | — | |
| `performed_by` | UUID | NOT NULL | — | FK → users |
| `created_at` | TIMESTAMPTZ | NOT NULL | `now()` | Immutable |

**Note:** `updated_at` is absent — movements are immutable.

**Indexes:**
- `ix_stock_movements_product → (product_id, created_at)`
- `ix_stock_movements_location → (stock_location_id)`
- `ix_stock_movements_order → (order_id)`

---

## 9. Managed Inventory Tables

Customer-facing managed inventory contracts. V2 scope per PRD.

---

### `managed_inventory_contracts`

An agreement between IDS and a customer to maintain stock of specified products at the customer's site.

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `organization_id` | UUID | NOT NULL | — | FK → organizations ON DELETE RESTRICT — TENANT SCOPE |
| `site_id` | UUID | NULL | — | FK → organization_sites — delivery/storage site |
| `created_by` | UUID | NOT NULL | — | FK → users (IDS_SALES who proposed) |
| `approved_by` | UUID | NULL | — | FK → users (CUSTOMER_APPROVER who accepted) |
| `reference_number` | VARCHAR(100) | NOT NULL | — | Auto-gen: `MGD-2026-000012` UNIQUE |
| `status` | VARCHAR(30) | NOT NULL | `'proposed'` | ManagedInventoryStatus enum |
| `pricing_model` | VARCHAR(50) | NOT NULL | `'standard'` | `standard` | `consignment` | `subscription` |
| `review_frequency_days` | INTEGER | NOT NULL | `30` | How often stock is reviewed |
| `contract_start_date` | DATE | NULL | — | |
| `contract_end_date` | DATE | NULL | — | |
| `notes` | TEXT | NULL | — | 🔴 Contract terms |
| `proposed_at` | TIMESTAMPTZ | NULL | — | |
| `approved_at` | TIMESTAMPTZ | NULL | — | Customer approval timestamp |
| `created_at` | TIMESTAMPTZ | NOT NULL | `now()` | |
| `updated_at` | TIMESTAMPTZ | NOT NULL | `now()` | |

**Constraints:** `UNIQUE (reference_number)`

**Indexes:** `ix_managed_contracts_org_status → (organization_id, status)`

---

### `managed_inventory_lines`

Products under a managed inventory contract with min/max thresholds.

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `contract_id` | UUID | NOT NULL | — | FK → managed_inventory_contracts ON DELETE CASCADE |
| `product_id` | UUID | NOT NULL | — | FK → products ON DELETE RESTRICT |
| `minimum_threshold` | NUMERIC(18,4) | NOT NULL | — | Reorder trigger level |
| `target_level` | NUMERIC(18,4) | NOT NULL | — | Level to replenish to |
| `current_stock` | NUMERIC(18,4) | NOT NULL | `0` | Last reported stock level |
| `unit_of_measure` | VARCHAR(30) | NOT NULL | `'pcs'` | |
| `last_reported_at` | TIMESTAMPTZ | NULL | — | When current_stock was last updated |
| `last_reported_by` | UUID | NULL | — | FK → users who reported |
| `is_active` | BOOLEAN | NOT NULL | `true` | |
| `created_at` | TIMESTAMPTZ | NOT NULL | `now()` | |
| `updated_at` | TIMESTAMPTZ | NOT NULL | `now()` | |

**Constraints:** `UNIQUE (contract_id, product_id)`

**Indexes:** `ix_managed_inv_lines_contract → (contract_id)`, `ix_managed_inv_lines_product → (product_id)`

---

### `consumption_events`

Customer-reported or system-detected consumption of managed inventory items. Input for reorder prediction.

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `managed_inventory_line_id` | UUID | NOT NULL | — | FK → managed_inventory_lines ON DELETE CASCADE |
| `quantity_consumed` | NUMERIC(18,4) | NOT NULL | — | Amount used since last report |
| `stock_after` | NUMERIC(18,4) | NOT NULL | — | Stock level after consumption |
| `reported_by` | UUID | NOT NULL | — | FK → users |
| `notes` | TEXT | NULL | — | |
| `created_at` | TIMESTAMPTZ | NOT NULL | `now()` | Immutable |

**Indexes:** `ix_consumption_events_line → (managed_inventory_line_id, created_at)`

---

### `replenishment_orders`

Links a managed inventory line to the RFQ (and eventually order) that replenishes it.

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `managed_inventory_line_id` | UUID | NOT NULL | — | FK → managed_inventory_lines ON DELETE CASCADE |
| `rfq_id` | UUID | NULL | — | FK → rfqs ON DELETE SET NULL — draft or submitted |
| `order_id` | UUID | NULL | — | FK → orders ON DELETE SET NULL — after acceptance |
| `triggered_at` | TIMESTAMPTZ | NOT NULL | `now()` | When threshold was breached |
| `trigger_stock_level` | NUMERIC(18,4) | NOT NULL | — | Stock level that triggered this |
| `created_at` | TIMESTAMPTZ | NOT NULL | `now()` | |

**Indexes:** `ix_replenishment_orders_line → (managed_inventory_line_id)`

---

## 10. Compliance Tables

---

### `compliance_documents`

Compliance document library. Core differentiator — tracked with expiry alerts.

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `organization_id` | UUID | NOT NULL | — | FK → organizations ON DELETE RESTRICT — TENANT SCOPE |
| `site_id` | UUID | NULL | — | FK → organization_sites ON DELETE SET NULL — site scope |
| `product_id` | UUID | NULL | — | FK → products ON DELETE SET NULL — product link |
| `order_id` | UUID | NULL | — | FK → orders ON DELETE SET NULL — order link |
| `customer_asset_id` | UUID | NULL | — | FK → customer_assets ON DELETE SET NULL — asset link |
| `document_type` | VARCHAR(50) | NOT NULL | — | DocumentType enum |
| `status` | VARCHAR(30) | NOT NULL | `'active'` | DocumentStatus enum |
| `title` | VARCHAR(500) | NOT NULL | — | |
| `reference_number` | VARCHAR(200) | NULL | — | Issuing body's certificate number |
| `issuing_body` | VARCHAR(300) | NULL | — | e.g. "Bureau Veritas", "INNORPI" |
| `standard` | VARCHAR(200) | NULL | — | e.g. "EN 397:2012", "ISO 9001" |
| `language` | VARCHAR(5) | NOT NULL | `'fr'` | |
| `file_object_id` | UUID | NOT NULL | — | FK → file_objects ON DELETE RESTRICT |
| `issued_date` | DATE | NULL | — | Certificate issue date |
| `expiry_date` | DATE | NULL | — | Expiry — null = perpetual validity |
| `renewal_reminder_days` | INTEGER | NOT NULL | `30` | Alert X days before expiry |
| `last_reminder_sent_at` | TIMESTAMPTZ | NULL | — | Prevents alert spam |
| `notes` | TEXT | NULL | — | |
| `uploaded_by` | UUID | NULL | — | FK → users |
| `reviewed_by` | UUID | NULL | — | FK → users — IDS engineer who reviewed |
| `reviewed_at` | TIMESTAMPTZ | NULL | — | |
| `is_ai_indexable` | BOOLEAN | NOT NULL | `false` | Whether ingested into compliance RAG |
| `created_at` | TIMESTAMPTZ | NOT NULL | `now()` | |
| `updated_at` | TIMESTAMPTZ | NOT NULL | `now()` | |

**Indexes:**
- `ix_compliance_org_status → (organization_id, status)`
- `ix_compliance_expiry → (expiry_date, status)` — daily expiry check job
- `ix_compliance_type → (document_type)`
- `ix_compliance_product → (product_id)`
- `ix_compliance_site → (site_id)`

---

### `compliance_events`

Immutable log of compliance lifecycle events: uploads, downloads, expiry alerts sent, manual reviews.

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `compliance_document_id` | UUID | NOT NULL | — | FK → compliance_documents ON DELETE CASCADE |
| `organization_id` | UUID | NOT NULL | — | Denormalised for tenant queries |
| `event_type` | VARCHAR(100) | NOT NULL | — | `uploaded`, `downloaded`, `expiry_alert_sent`, `reviewed`, `expired`, `renewed` |
| `actor_user_id` | UUID | NULL | — | NULL for system-generated events |
| `description` | TEXT | NULL | — | |
| `created_at` | TIMESTAMPTZ | NOT NULL | `now()` | Immutable |

**Indexes:** `ix_compliance_events_doc → (compliance_document_id, created_at)`, `ix_compliance_events_org → (organization_id)`

---

### `customer_assets`

Physical assets at the customer's site that require compliance tracking (e.g. lifting equipment, pressure vessels, safety gear). Linked to compliance documents for traceability.

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `organization_id` | UUID | NOT NULL | — | FK → organizations ON DELETE RESTRICT — TENANT SCOPE |
| `site_id` | UUID | NULL | — | FK → organization_sites ON DELETE SET NULL |
| `product_id` | UUID | NULL | — | FK → products (if sourced from IDS) |
| `asset_tag` | VARCHAR(100) | NULL | — | Physical tag/serial number on the asset |
| `name` | VARCHAR(500) | NOT NULL | — | e.g. "Élingue chaîne 10T — Zone levage A" |
| `description` | TEXT | NULL | — | |
| `manufacturer` | VARCHAR(200) | NULL | — | |
| `model` | VARCHAR(200) | NULL | — | |
| `serial_number` | VARCHAR(200) | NULL | — | |
| `purchase_date` | DATE | NULL | — | |
| `commissioned_date` | DATE | NULL | — | |
| `next_inspection_date` | DATE | NULL | — | For proactive compliance alerts |
| `status` | VARCHAR(30) | NOT NULL | `'active'` | `active` | `retired` | `under_inspection` |
| `notes` | TEXT | NULL | — | |
| `created_at` | TIMESTAMPTZ | NOT NULL | `now()` | |
| `updated_at` | TIMESTAMPTZ | NOT NULL | `now()` | |

**Indexes:**
- `ix_customer_assets_org_site → (organization_id, site_id)`
- `ix_customer_assets_next_inspection → (next_inspection_date, status)`

---

## 11. CRM & Activity Tables

---

### `crm_activities`

Sales CRM activity log. IDS internal only — customers never see this data.

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `organization_id` | UUID | NOT NULL | — | FK → organizations ON DELETE RESTRICT — TENANT SCOPE |
| `created_by` | UUID | NOT NULL | — | FK → users (IDS sales rep) ON DELETE RESTRICT |
| `activity_type` | VARCHAR(50) | NOT NULL | — | CRM Activity Type enum |
| `contact_user_id` | UUID | NULL | — | FK → users (customer contact) ON DELETE SET NULL |
| `rfq_id` | UUID | NULL | — | Optional link (no FK — loose coupling) |
| `quote_id` | UUID | NULL | — | Optional link |
| `order_id` | UUID | NULL | — | Optional link |
| `subject` | VARCHAR(500) | NOT NULL | — | |
| `description` | TEXT | NULL | — | |
| `outcome` | TEXT | NULL | — | Result of the activity |
| `activity_date` | TIMESTAMPTZ | NOT NULL | — | When the activity occurred |
| `follow_up_date` | TIMESTAMPTZ | NULL | — | Scheduled follow-up |
| `follow_up_completed` | BOOLEAN | NOT NULL | `false` | Marks follow-up as done |
| `created_at` | TIMESTAMPTZ | NOT NULL | `now()` | |
| `updated_at` | TIMESTAMPTZ | NOT NULL | `now()` | |

**Indexes:**
- `ix_crm_activities_org_type → (organization_id, activity_type)`
- `ix_crm_activities_actor_date → (created_by, activity_date)`
- `ix_crm_activities_follow_up → (follow_up_date, follow_up_completed)` — overdue follow-up dashboard

---

## 12. Notification & File Tables

---

### `notifications`

In-app notification inbox. One record per user per event.

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `user_id` | UUID | NOT NULL | — | FK → users ON DELETE CASCADE |
| `organization_id` | UUID | NOT NULL | — | Denormalised for tenant queries |
| `notification_type` | VARCHAR(100) | NOT NULL | — | e.g. `rfq_submitted`, `quote_sent`, `compliance_expiring` |
| `title` | VARCHAR(500) | NOT NULL | — | Short display title |
| `body` | TEXT | NULL | — | Optional body text |
| `action_url` | VARCHAR(500) | NULL | — | Deep link to the relevant record |
| `entity_type` | VARCHAR(100) | NULL | — | e.g. `rfq`, `quote`, `order` |
| `entity_id` | VARCHAR(100) | NULL | — | UUID of the linked entity |
| `is_read` | BOOLEAN | NOT NULL | `false` | |
| `read_at` | TIMESTAMPTZ | NULL | — | |
| `metadata` | JSONB | NULL | — | Additional context — JUSTIFIED: varies by notification type |
| `created_at` | TIMESTAMPTZ | NOT NULL | `now()` | |
| `updated_at` | TIMESTAMPTZ | NOT NULL | `now()` | |

**Indexes:**
- `ix_notifications_user_unread → (user_id, is_read)`
- `ix_notifications_org → (organization_id)`
- `ix_notifications_created_at → (user_id, created_at)` — inbox pagination

**Purge policy:** Purge `is_read = true AND read_at < now() - interval '90 days'` nightly.

---

### `file_objects`

Centralised metadata store for all uploaded files across the platform. The actual file lives in object storage (MinIO/S3); this table stores its metadata and access key.

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `organization_id` | UUID | NULL | — | FK → organizations — null = global (IDS-owned) |
| `uploaded_by` | UUID | NULL | — | FK → users |
| `bucket` | VARCHAR(100) | NOT NULL | — | Storage bucket name |
| `storage_key` | VARCHAR(1000) | NOT NULL | — | Full object path in the bucket |
| `original_filename` | VARCHAR(500) | NOT NULL | — | Original filename from upload |
| `content_type` | VARCHAR(100) | NOT NULL | — | MIME type (verified by server, not from user) |
| `file_size_bytes` | BIGINT | NOT NULL | — | |
| `checksum_sha256` | VARCHAR(64) | NULL | — | File integrity check |
| `is_public` | BOOLEAN | NOT NULL | `false` | Public access via unsigned URL |
| `is_deleted` | BOOLEAN | NOT NULL | `false` | Soft-delete |
| `deleted_at` | TIMESTAMPTZ | NULL | — | |
| `created_at` | TIMESTAMPTZ | NOT NULL | `now()` | |

**Constraints:** `UNIQUE (bucket, storage_key)`

**Indexes:**
- `ix_file_objects_org → (organization_id)`
- `ix_file_objects_storage_key`
- `ix_file_objects_is_deleted`

---

## 13. AI & Knowledge Tables

All V2 — designed now to avoid a schema migration breaking running workloads.

---

### `knowledge_documents`

IDS-owned content indexed into the RAG knowledge base. Approved by IDS before being made available for AI queries.

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `title` | VARCHAR(500) | NOT NULL | — | |
| `document_type` | VARCHAR(50) | NOT NULL | — | DocumentType enum |
| `language` | VARCHAR(5) | NOT NULL | `'fr'` | |
| `file_object_id` | UUID | NOT NULL | — | FK → file_objects ON DELETE RESTRICT |
| `is_approved_for_ai` | BOOLEAN | NOT NULL | `false` | Must be explicitly approved |
| `approved_by` | UUID | NULL | — | FK → users (IDS_ADMIN/ENGINEER) |
| `approved_at` | TIMESTAMPTZ | NULL | — | |
| `ai_indexed_at` | TIMESTAMPTZ | NULL | — | When embeddings were last generated |
| `ai_index_version` | VARCHAR(50) | NULL | — | Embedding model version used |
| `tags` | TEXT[] | NULL | — | Keyword tags for scoping |
| `notes` | TEXT | NULL | — | |
| `created_by` | UUID | NULL | — | FK → users |
| `created_at` | TIMESTAMPTZ | NOT NULL | `now()` | |
| `updated_at` | TIMESTAMPTZ | NOT NULL | `now()` | |

**Indexes:** `ix_knowledge_documents_type → (document_type)`, `ix_knowledge_documents_approved → (is_approved_for_ai)`

---

### `document_chunks`

Chunked text segments from product documents, compliance documents, and knowledge documents. Stores embeddings for pgvector similarity search. Used for RAG retrieval.

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `organization_id` | UUID | NULL | — | FK → organizations — null = global (IDS catalogue). TENANT ISOLATION CRITICAL. |
| `source_type` | VARCHAR(50) | NOT NULL | — | `product_document` | `compliance_document` | `knowledge_document` |
| `source_id` | UUID | NOT NULL | — | ID of the source document record |
| `chunk_index` | INTEGER | NOT NULL | — | Chunk sequence within document |
| `chunk_text` | TEXT | NOT NULL | — | Raw text of the chunk |
| `embedding` | vector(1536) | NULL | — | Requires pgvector extension; 1536 = OpenAI text-embedding-3-small |
| `token_count` | INTEGER | NULL | — | Approximate token count |
| `embedding_model` | VARCHAR(100) | NULL | — | e.g. `text-embedding-3-small` |
| `embedded_at` | TIMESTAMPTZ | NULL | — | |
| `created_at` | TIMESTAMPTZ | NOT NULL | `now()` | |

**Indexes:**
- `ix_chunks_source → (source_type, source_id)`
- `ix_chunks_org → (organization_id)` — TENANT ISOLATION ON VECTOR QUERIES
- `ix_chunks_embedding → USING ivfflat (embedding vector_cosine_ops)` — pgvector ANN index

**Critical note:** Vector similarity queries MUST include `WHERE organization_id = :org_id` or `WHERE organization_id IS NULL` (global documents). Cross-tenant retrieval is a security violation.

---

### `ai_interactions`

Audit log of every AI-assisted action. Input is stored as a hash only (privacy). Output is summarised, not full-text. Human review decision is mandatory for commercial/safety features.

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `organization_id` | UUID | NOT NULL | — | TENANT SCOPE |
| `user_id` | UUID | NOT NULL | — | FK → users (no delete constraint — audit is immutable) |
| `feature` | VARCHAR(50) | NOT NULL | — | AI Feature enum |
| `input_hash` | TEXT | NOT NULL | — | SHA-256 of raw prompt input |
| `output_summary` | TEXT | NULL | — | Truncated AI response (max 500 chars) |
| `model_used` | VARCHAR(100) | NULL | — | e.g. `gpt-4o`, `text-embedding-3-small` |
| `confidence` | NUMERIC(5,4) | NULL | — | 0–1 confidence score where applicable |
| `documents_used` | JSONB | NULL | — | List of source document/chunk IDs — JUSTIFIED: variable list |
| `entity_type` | VARCHAR(100) | NULL | — | Target entity: `rfq`, `quote`, `compliance_document` |
| `entity_id` | UUID | NULL | — | UUID of the entity affected |
| `human_action` | VARCHAR(20) | NULL | — | AI Human Action enum |
| `human_action_at` | TIMESTAMPTZ | NULL | — | When the human accepted/rejected |
| `human_actor_id` | UUID | NULL | — | Who made the human decision |
| `created_at` | TIMESTAMPTZ | NOT NULL | `now()` | Immutable |

**Indexes:**
- `ix_ai_interactions_org → (organization_id, created_at)`
- `ix_ai_interactions_feature → (feature)`
- `ix_ai_interactions_entity → (entity_type, entity_id)`

---

### `ai_recommendations`

AI-generated suggestions (product recommendations, reorder predictions). Linked to an AI interaction. Presented to users as suggestions — never applied automatically.

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `ai_interaction_id` | UUID | NOT NULL | — | FK → ai_interactions ON DELETE CASCADE |
| `organization_id` | UUID | NOT NULL | — | TENANT SCOPE |
| `recommendation_type` | VARCHAR(50) | NOT NULL | — | `product` | `reorder` | `compliance_renewal` |
| `product_id` | UUID | NULL | — | FK → products (for product recommendations) |
| `recommended_quantity` | NUMERIC(18,4) | NULL | — | For reorder suggestions |
| `confidence` | NUMERIC(5,4) | NULL | — | |
| `reason` | TEXT | NULL | — | Human-readable explanation |
| `was_acted_on` | BOOLEAN | NULL | — | NULL = pending, true = acted, false = dismissed |
| `acted_on_at` | TIMESTAMPTZ | NULL | — | |
| `dismissed_at` | TIMESTAMPTZ | NULL | — | |
| `created_at` | TIMESTAMPTZ | NOT NULL | `now()` | |

**Indexes:**
- `ix_ai_recommendations_org_type → (organization_id, recommendation_type)`
- `ix_ai_recommendations_interaction → (ai_interaction_id)`

---

## 14. Audit & Integration Tables

---

### `audit_logs`

Immutable, append-only business event log. Never updated or deleted. The source of truth for compliance, security, and operational audits.

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `actor_user_id` | UUID | NULL | — | No FK constraint — must survive user deletion |
| `actor_role` | VARCHAR(50) | NULL | — | Role at the time of the action |
| `organization_id` | UUID | NULL | — | No FK constraint — tenant scope |
| `entity_type` | VARCHAR(100) | NOT NULL | — | e.g. `rfq`, `quote`, `user`, `compliance_document` |
| `entity_id` | VARCHAR(100) | NULL | — | UUID of the affected record (stored as text for flexibility) |
| `action` | VARCHAR(100) | NOT NULL | — | e.g. `created`, `submitted`, `accepted`, `login_failed` |
| `description` | TEXT | NULL | — | Human-readable summary |
| `before_state` | JSONB | NULL | — | Snapshot before change — JUSTIFIED: variable schema per entity |
| `after_state` | JSONB | NULL | — | Snapshot after change — JUSTIFIED |
| `metadata` | JSONB | NULL | — | Extra context (IP, user agent, etc.) — JUSTIFIED |
| `request_id` | VARCHAR(100) | NULL | — | Correlation ID from X-Request-ID |
| `ip_address` | VARCHAR(45) | NULL | — | Client IP |
| `created_at` | TIMESTAMPTZ | NOT NULL | `now()` | Immutable |

**Note:** No `updated_at` — audit rows are never modified. No FK constraints on `actor_user_id` or `organization_id` — audit logs must survive entity deletion.

**Indexes:**
- `ix_audit_entity → (entity_type, entity_id)` — query all events for an entity
- `ix_audit_actor_org → (actor_user_id, organization_id)`
- `ix_audit_action_time → (action, created_at)` — security monitoring queries
- `ix_audit_org_time → (organization_id, created_at)` — tenant audit export

---

### `integration_events`

Outbound integration event log. Tracks events sent to external systems (ERP, WhatsApp, carrier APIs). Enables retry on failure and deduplication.

| Column | Type | Nullable | Default | Notes |
|---|---|---|---|---|
| `id` | UUID | NOT NULL | `gen_random_uuid()` | PK |
| `event_type` | VARCHAR(100) | NOT NULL | — | e.g. `order_confirmed_to_erp`, `quote_sent_whatsapp` |
| `target_system` | VARCHAR(50) | NOT NULL | — | e.g. `odoo`, `whatsapp`, `carrier_dhl` |
| `status` | VARCHAR(30) | NOT NULL | `'pending'` | IntegrationEventStatus enum |
| `payload` | JSONB | NOT NULL | — | Outbound payload — JUSTIFIED: varies per target system |
| `response_body` | TEXT | NULL | — | Response received from target |
| `response_status_code` | INTEGER | NULL | — | HTTP status or equivalent |
| `entity_type` | VARCHAR(100) | NULL | — | Source entity type |
| `entity_id` | VARCHAR(100) | NULL | — | Source entity UUID |
| `organization_id` | UUID | NULL | — | Tenant scope |
| `idempotency_key` | VARCHAR(200) | NULL | — | UNIQUE — prevents duplicate sends on retry |
| `attempt_count` | INTEGER | NOT NULL | `0` | |
| `last_attempted_at` | TIMESTAMPTZ | NULL | — | |
| `next_retry_at` | TIMESTAMPTZ | NULL | — | Exponential backoff |
| `succeeded_at` | TIMESTAMPTZ | NULL | — | |
| `failed_at` | TIMESTAMPTZ | NULL | — | After max retries |
| `error_message` | TEXT | NULL | — | |
| `created_at` | TIMESTAMPTZ | NOT NULL | `now()` | |
| `updated_at` | TIMESTAMPTZ | NOT NULL | `now()` | |

**Constraints:** `UNIQUE (idempotency_key)` (partial where not null)

**Indexes:**
- `ix_integration_events_status → (status, next_retry_at)` — retry queue
- `ix_integration_events_entity → (entity_type, entity_id)`
- `ix_integration_events_org → (organization_id)`

---

## 15. Index Strategy

### Index Philosophy

1. **Every foreign key column has an index.** Without this, joins and cascades cause full table scans.
2. **Composite indexes are created for the most common query patterns** — not speculatively.
3. **Partial indexes** reduce index size and improve scan performance where status or boolean filtering is always applied.
4. **GIN indexes** for JSONB, text arrays, and trigram full-text search.
5. **ivfflat index** for pgvector approximate nearest neighbour search (embedding similarity).

### Critical Composite Indexes

| Table | Index | Purpose |
|---|---|---|
| `rfqs` | `(organization_id, status)` | Customer portal RFQ list |
| `rfqs` | `(assigned_to, status)` | IDS sales rep's open queue |
| `quotes` | `(organization_id, status)` | Customer quotes list |
| `quotes` | `(expires_at)` WHERE `status = 'sent'` | Daily expiry check job |
| `orders` | `(organization_id, status)` | Customer order list |
| `orders` | `(managed_by)` | Warehouse order queue |
| `compliance_documents` | `(organization_id, status)` | Compliance library |
| `compliance_documents` | `(expiry_date, status)` | Daily expiry check |
| `audit_logs` | `(entity_type, entity_id)` | Entity audit trail |
| `audit_logs` | `(organization_id, created_at)` | Tenant audit export |
| `notifications` | `(user_id, is_read)` | Unread notification count |
| `crm_activities` | `(follow_up_date, follow_up_completed)` | Overdue follow-ups |
| `stock_movements` | `(product_id, created_at)` | Stock history |
| `document_chunks` | `(organization_id)` | RAG tenant isolation |
| `ai_interactions` | `(organization_id, created_at)` | AI audit per org |

### Full-Text Search Indexes

```sql
-- Product name trigram (pg_trgm)
CREATE INDEX ix_products_name_trgm ON products USING GIN (name gin_trgm_ops);
CREATE INDEX ix_products_description_trgm ON products USING GIN (short_description gin_trgm_ops);

-- Product tags array
CREATE INDEX ix_products_tags_gin ON products USING GIN (tags);

-- Compliance document title
CREATE INDEX ix_compliance_title_trgm ON compliance_documents USING GIN (title gin_trgm_ops);

-- pgvector ANN index (after embeddings are populated)
CREATE INDEX ix_chunks_embedding ON document_chunks USING ivfflat (embedding vector_cosine_ops)
  WITH (lists = 100);
```

---

## 16. Tenant Isolation Strategy

### Rule

Every table that stores customer data includes `organization_id`. Every query against such a table in a customer-facing context MUST filter by `organization_id`.

### Classification

| Table Group | Tenant-Scoped? | Scope Column |
|---|---|---|
| `organizations`, `organization_sites` | No — they ARE the tenant | N/A |
| `users` | Yes | `organization_id` |
| `rfqs`, `rfq_lines`, `rfq_documents` | Yes | `organization_id` |
| `quotes`, `quote_lines`, `quote_documents` | Yes | `organization_id` |
| `orders`, `order_lines`, `order_events` | Yes | `organization_id` (via order) |
| `compliance_documents`, `compliance_events` | Yes | `organization_id` |
| `customer_assets` | Yes | `organization_id` |
| `managed_inventory_contracts`, lines, etc. | Yes | `organization_id` |
| `crm_activities` | Yes | `organization_id` — IDS internal only |
| `notifications` | Yes | `organization_id` (user → org) |
| `products`, `product_categories`, `brands` | **No** — global catalogue | N/A |
| `product_documents`, `product_specs` | **No** — IDS-owned global | N/A |
| `suppliers`, `supplier_products` | **No** — IDS internal global | N/A |
| `price_lists` | **No** — IDS global | N/A |
| `customer_prices` | Yes (partial) | `organization_id` |
| `stock_locations`, `stock_items`, `stock_movements` | Yes | `organization_id` |
| `knowledge_documents` | **No** — IDS global | N/A |
| `document_chunks` | Mixed | `organization_id` (null = global) |
| `ai_interactions`, `ai_recommendations` | Yes | `organization_id` |
| `audit_logs` | Mixed (no FK) | `organization_id` (nullable) |
| `integration_events` | Mixed | `organization_id` (nullable) |
| `file_objects` | Mixed | `organization_id` (null = global) |

### Enforcement Layers

1. **Repository layer:** Methods are named `get_by_id_for_org(id, org_id)` vs `get_by_id(id)` — IDS internal uses the unscoped version.
2. **Service layer:** Services receive `CurrentUser` which carries `organization_id` from JWT. Services validate that the queried record's `organization_id` matches the user's `organization_id` before returning.
3. **Schema layer:** Customer-facing Pydantic schemas exclude internal fields (`cost_price`, `gross_margin`, `internal_notes`, `supplier_id`, etc.).
4. **Integration test:** `test_tenant_isolation.py` verifies that a user from Organization A cannot access Organization B's RFQs, quotes, orders, or compliance documents.

### Cross-Tenant Violation Response

If a service detects that a queried record belongs to a different organization than the current user's:
```
Raise TenantIsolationError → HTTP 403 TENANT_ISOLATION_VIOLATION
Log to audit_logs: action = "tenant_isolation_violation_attempt"
```

---

## 17. Audit Strategy

### Mandatory Audit Events

The following actions ALWAYS create an `audit_log` record:

| Domain | Actions |
|---|---|
| **Auth** | `login_success`, `login_failed`, `logout`, `logout_all`, `password_changed`, `mfa_enabled` |
| **Users** | `user_created`, `user_deactivated`, `user_reactivated`, `user_role_changed` |
| **RFQ** | `rfq_created`, `rfq_submitted`, `rfq_in_review`, `rfq_assigned`, `rfq_quoted`, `rfq_converted`, `rfq_cancelled` |
| **Quote** | `quote_created`, `quote_pending_approval`, `quote_approved`, `quote_returned_to_draft`, `quote_sent`, `quote_accepted`, `quote_rejected`, `quote_expired`, `quote_cancelled` |
| **Order** | `order_created`, `order_confirmed`, `order_processing`, `order_shipped`, `order_delivered`, `order_cancelled` |
| **Compliance** | `compliance_doc_uploaded`, `compliance_doc_downloaded`, `compliance_doc_reviewed`, `compliance_expiry_alert_sent`, `compliance_doc_expired`, `compliance_doc_archived` |
| **AI** | `ai_extraction_accepted`, `ai_extraction_rejected`, `ai_draft_accepted`, `ai_draft_modified`, `ai_draft_rejected` |
| **Security** | `tenant_isolation_violation_attempt`, `unauthorized_access_attempt` |
| **Managed Inventory** | `managed_inventory_proposed`, `managed_inventory_approved`, `managed_inventory_paused`, `managed_inventory_cancelled`, `replenishment_triggered` |

### Audit Record Integrity

- `audit_logs` has no FK constraints on `actor_user_id` or `organization_id` — logs persist even if users or organisations are deleted.
- Application code must NEVER issue `UPDATE audit_logs` or `DELETE FROM audit_logs`.
- PostgreSQL row-level security (V2 hardening) can prevent direct DB deletion.
- Retention: 5 years minimum; compliance-related events: 7 years.

### Before/After State Snapshots

For status transitions, `before_state` and `after_state` are populated:

```json
// Quote acceptance audit record
{
  "before_state": { "status": "sent", "sent_at": "2026-07-28T10:00:00Z" },
  "after_state": { "status": "accepted", "accepted_at": "2026-07-28T14:32:00Z", "accepted_by": "uuid...", "acceptance_ip": "196.200.x.x" }
}
```

Sensitive data (cost, margin, passwords) is never included in snapshots.

---

## 18. Migration Strategy

### Tooling

- **Migration tool:** Alembic (async-compatible via psycopg2 for migration operations)
- **Application driver:** asyncpg (async)
- **Naming:** `{seq:04}_{short_description}.py` — e.g. `0002_add_managed_inventory.py`

### Migration Rules

1. **One schema change = one migration file.** Never batch unrelated changes.
2. **Never edit a migration that has been applied to any environment.**
3. **Both `upgrade()` and `downgrade()` must be fully implemented.**
4. **Backward-compatible only.** Avoid destructive changes in a single step:
   - Column rename: Add new → migrate data → drop old (3 separate migrations).
   - Column removal: Mark nullable first → confirm no reads → drop.
5. **CI validates migrations:** Every PR runs `alembic upgrade head` and `alembic downgrade -1` against a clean PostgreSQL 16 container.
6. **Pre-production backup:** Always take a DB backup before running migrations in staging or production.

### Migration Sequence Plan

| # | Description | Phase |
|---|---|---|
| 0001 | Initial schema — all MVP tables | Milestone 1 ✅ |
| 0002 | Add `brands` table; add `brand_id` to products | Milestone 2 |
| 0003 | Add `product_specs`, `suppliers`, `supplier_products`, `price_lists`, `customer_prices` | Milestone 2 |
| 0004 | Add `file_objects`; migrate file columns to FK | Milestone 2 |
| 0005 | Add `customer_assets`, `compliance_events` | Milestone 4 |
| 0006 | Add `stock_locations`, `stock_items`, `stock_movements` | V2 |
| 0007 | Add `managed_inventory_contracts`, `managed_inventory_lines`, `consumption_events`, `replenishment_orders` | V2 |
| 0008 | Add `crm_activities.follow_up_completed` | Milestone 4 |
| 0009 | Add `integration_events` | Milestone 5 |
| 0010 | Enable pgvector; add `knowledge_documents`, `document_chunks`, `ai_interactions`, `ai_recommendations` | V2 AI |

---

## 19. Seed Data Strategy

### Environments

| Environment | Seed Data |
|---|---|
| Development | Full seed via `infra/scripts/seed_dev.py` |
| Staging | Minimal seed — IDS org + 1 test customer org + 1 IDS admin user |
| Production | Manual — IDS org created by IDS_ADMIN during onboarding |

### Development Seed Script (`infra/scripts/seed_dev.py`)

The seed script creates:

1. **IDS organization** — `is_ids_tenant = true`, slug = `ids`
2. **IDS users** — one per role: `IDS_ADMIN`, `IDS_MANAGER`, `IDS_SALES`, `IDS_ENGINEER`, `IDS_WAREHOUSE`, `IDS_SUPPORT`
3. **Demo customer organization** — slug = `usine-demo`, 2 sites
4. **Demo customer users** — one per role: `CUSTOMER_ADMIN`, `CUSTOMER_BUYER`, `CUSTOMER_APPROVER`, `CUSTOMER_HSE`, `CUSTOMER_MAINTENANCE`
5. **Product categories** — 3-level hierarchy: 5 root categories, 15 sub-categories
6. **Brands** — 10 industrial brands (3M, Honeywell, Stanley, etc.)
7. **Products** — 50 products across categories; mix of quote-based and list-price
8. **RFQs** — 5 in various statuses (draft, submitted, in_review, quoted, converted)
9. **Quotes** — 3 quotes linked to above RFQs (draft, sent, accepted)
10. **Orders** — 2 orders (confirmed, shipped)
11. **Compliance documents** — 10 documents; 2 expiring within 30 days
12. **CRM activities** — 5 activities with 2 overdue follow-ups

All seed passwords: `DevPassword1!` — **never use in production.**

### Required PostgreSQL Extensions (from init.sql)

```sql
CREATE EXTENSION IF NOT EXISTS "pgcrypto";    -- gen_random_uuid()
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";   -- uuid_generate_v4() fallback
CREATE EXTENSION IF NOT EXISTS "pg_trgm";     -- trigram full-text search
-- V2 addition:
CREATE EXTENSION IF NOT EXISTS "vector";      -- pgvector for AI embeddings
```

---

## 20. Data Retention Considerations

### Retention Policy by Table

| Table / Data Type | Minimum Retention | Hard Delete Permitted? |
|---|---|---|
| `audit_logs` | 5 years | ❌ Never — regulatory obligation |
| `compliance_documents` | 7 years (per Tunisian regulation on safety certification) | ❌ Archive only |
| `compliance_events` | 7 years (linked to above) | ❌ Never |
| `rfqs`, `quotes`, `orders` | Indefinite (commercial history) | ❌ Status = cancelled/archived |
| `rfq_lines`, `quote_lines`, `order_lines` | Same as parent | ❌ |
| `order_events` | Same as order | ❌ Immutable |
| `stock_movements` | 5 years (financial record) | ❌ |
| `ai_interactions` | 2 years | ✅ After retention period |
| `user_sessions` | 90 days from expiry | ✅ Nightly purge job |
| `notifications` | 90 days from read | ✅ Nightly purge job |
| `document_chunks` | Purged when source document archived | ✅ Cascade |
| `integration_events` | 1 year | ✅ After retention period |
| `crm_activities` | Indefinite (sales history) | ❌ Soft-delete |

### GDPR Alignment

When a customer requests data deletion (right to erasure):
1. **Cannot erase:** `audit_logs`, `compliance_documents` (regulatory hold), financial records (`quotes`, `orders`).
2. **Can anonymise:** `users.email` → `deleted_{uuid}@deleted.ids`, names → `[Deleted User]`, `users.hashed_password` → `[DELETED]`.
3. **Can export:** All customer data as CSV + file archive (via `IDS_ADMIN`-triggered background job).
4. **Process:** IDS_ADMIN triggers a data export + anonymisation job for the specific organization. Export is delivered as a secure download link. Anonymisation is then applied to the relevant user records.

### Nightly Purge Jobs

```
celery.beat schedule: daily at 02:00 Africa/Tunis

Tasks:
  - purge_expired_user_sessions: DELETE FROM user_sessions WHERE expires_at < now() - interval '90 days'
  - purge_read_notifications: DELETE FROM notifications WHERE is_read = true AND read_at < now() - interval '90 days'
  - mark_expired_compliance_documents: UPDATE compliance_documents SET status = 'expired' WHERE expiry_date < CURRENT_DATE AND status = 'active'
  - expire_stale_quotes: UPDATE quotes SET status = 'expired' WHERE expires_at < now() AND status = 'sent'
```
