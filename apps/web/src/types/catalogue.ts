/**
 * Catalogue TypeScript types — mirrors backend ProductPublicSchema
 * and ProductInternalSchema.
 *
 * Security rules (identical to backend):
 *   ProductPublic   — customer-safe: NO cost_price, supplier_id,
 *                     supplier_sku, lead_time_days, created_by, updated_by
 *   ProductInternal — IDS internal only: adds 🔴 fields
 */

// ------------------------------------------------------------------ //
// Shared sub-types
// ------------------------------------------------------------------ //

export interface ProductSpec {
  id: string;
  product_id: string;
  spec_name: string;
  spec_value: string;
  spec_unit: string | null;
  sort_order: number;
}

export interface Category {
  id: string;
  name: string;
  slug: string;
  description: string | null;
  parent_id: string | null;
  sort_order: number;
  is_active: boolean;
  created_at: string;
  children?: Category[];
}

export interface Brand {
  id: string;
  name: string;
  slug: string;
  logo_url: string | null;
  website: string | null;
  country_of_origin: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

// ------------------------------------------------------------------ //
// ProductPublic — customer-safe
// ------------------------------------------------------------------ //

export interface ProductPublic {
  id: string;
  sku: string;
  name: string;
  slug: string;
  short_description: string | null;
  description: string | null;
  category_id: string | null;
  brand_id: string | null;
  brand_name: string | null;             // denormalised from brand_rel
  manufacturer_part_number: string | null;
  tags: string[] | null;
  status: string;
  visibility: string;
  list_price: string | null;
  currency: string;
  is_quote_based: boolean;
  unit_of_measure: string;
  min_order_quantity: string | null;
  weight_kg: string | null;
  primary_image_url: string | null;
  attributes: Record<string, unknown> | null;
  is_ai_indexable: boolean;
  specs: ProductSpec[];
  created_at: string;
  updated_at: string;
}

// ------------------------------------------------------------------ //
// ProductInternal — IDS only, extends Public
// ------------------------------------------------------------------ //

export interface ProductInternal extends ProductPublic {
  cost_price: string | null;       // 🔴 INTERNAL ONLY
  supplier_id: string | null;      // 🔴 INTERNAL ONLY
  supplier_sku: string | null;     // 🔴 INTERNAL ONLY
  lead_time_days: number | null;   // 🔴 INTERNAL ONLY
  created_by: string | null;
  updated_by: string | null;
}

// ------------------------------------------------------------------ //
// Product visibility / status enum values (mirrors backend)
// ------------------------------------------------------------------ //

export type ProductStatus = "draft" | "active" | "archived";
export type ProductVisibility = "internal_only" | "customer_visible" | "public";

export const PRODUCT_STATUS_LABELS: Record<ProductStatus, string> = {
  draft:    "Brouillon",
  active:   "Actif",
  archived: "Archivé",
};

export const PRODUCT_VISIBILITY_LABELS: Record<ProductVisibility, string> = {
  internal_only:     "Interne uniquement",
  customer_visible:  "Visible clients",
  public:            "Public",
};

// ------------------------------------------------------------------ //
// Create/Update request types (IDS admin only)
// ------------------------------------------------------------------ //

export interface CreateProductPayload {
  sku: string;
  name: string;
  short_description?: string | null;
  description?: string | null;
  category_id?: string | null;
  brand_id?: string | null;
  manufacturer_part_number?: string | null;
  tags?: string[] | null;
  status?: ProductStatus;
  visibility?: ProductVisibility;
  list_price?: string | null;
  currency?: string;
  is_quote_based?: boolean;
  unit_of_measure?: string;
  min_order_quantity?: string | null;
  weight_kg?: string | null;
  primary_image_url?: string | null;
  attributes?: Record<string, unknown> | null;
  // 🔴 IDS internal only
  cost_price?: string | null;
  supplier_id?: string | null;
  supplier_sku?: string | null;
  lead_time_days?: number | null;
}

export type UpdateProductPayload = Partial<CreateProductPayload>;

// ------------------------------------------------------------------ //
// List params
// ------------------------------------------------------------------ //

export interface ListProductsParams {
  page?: number;
  page_size?: number;
  q?: string;
  category_id?: string;
  brand_id?: string;
  status?: string;
  visibility?: string;
}
