/**
 * TypeScript type re-exports and shared domain types.
 *
 * - api.d.ts is AUTO-GENERATED from the OpenAPI spec.
 *   Run `pnpm generate:api` from apps/web to regenerate.
 *   Never edit api.d.ts manually.
 *
 * - Manual types and domain interfaces live in this file.
 */

// Re-export generated API types (after running pnpm generate:api)
// export type * from "./api";

// ------------------------------------------------------------------ //
// Shared pagination
// ------------------------------------------------------------------ //

export interface PaginatedResponse<T> {
  items: T[];
  page: number;
  page_size: number;
  total: number;
}

// ------------------------------------------------------------------ //
// Shared domain types (mirrors backend schemas)
// ------------------------------------------------------------------ //

export interface Organization {
  id: string;
  name: string;
  slug: string;
  tax_id: string | null;
  industry: string | null;
  country: string;
  city: string | null;
  is_active: boolean;
  created_at: string;
}

export interface OrganizationSite {
  id: string;
  organization_id: string;
  name: string;
  site_code: string | null;
  address: string | null;
  is_active: boolean;
}

export interface Product {
  id: string;
  sku: string;
  name: string;
  slug: string;
  short_description: string | null;
  category_id: string | null;
  brand_id: string | null;
  status: string;
  visibility: string;
  list_price: string | null;
  currency: string;
  is_quote_based: boolean;
  unit_of_measure: string;
  primary_image_url: string | null;
  created_at: string;
  updated_at: string;
}

export interface RFQItem {
  id: string;
  rfq_id: string;
  product_id: string | null;
  product_description: string;
  manufacturer_part_number: string | null;
  quantity: string;
  unit_of_measure: string;
  target_price: string | null;
  notes: string | null;
  sort_order: number;
  created_at: string;
}

export interface RFQDocument {
  id: string;
  rfq_id: string;
  document_type: string;
  title: string;
  file_name: string;
  file_size_bytes: number | null;
  mime_type: string | null;
  uploaded_by: string | null;
  created_at: string;
}

export interface RFQ {
  id: string;
  organization_id: string;
  site_id: string | null;
  created_by: string;
  assigned_to: string | null;
  reference_number: string;
  customer_reference: string | null;
  status: string;
  subject: string;
  description: string | null;
  required_delivery_date: string | null;
  delivery_address: string | null;
  special_requirements: string | null;
  submitted_at: string | null;
  reviewed_at: string | null;
  quoted_at: string | null;
  closed_at: string | null;
  ai_extracted: boolean;
  items: RFQItem[];
  documents: RFQDocument[];
  created_at: string;
  updated_at: string;
}

export interface QuoteItem {
  id: string;
  quote_id: string;
  product_id: string | null;
  product_description: string;
  quantity: string;
  unit_of_measure: string;
  unit_price: string;
  discount_pct: string;
  line_total: string;
  sort_order: number;
  notes: string | null;
}

export interface Quote {
  id: string;
  organization_id: string;
  rfq_id: string | null;
  created_by: string;
  approved_by: string | null;
  reference_number: string;
  customer_reference: string | null;
  status: string;
  currency: string;
  subtotal: string;
  tax_rate: string;
  tax_amount: string;
  total: string;
  payment_terms: string | null;
  delivery_terms: string | null;
  delivery_days: number | null;
  validity_days: number;
  notes_to_customer: string | null;
  approved_at: string | null;
  sent_at: string | null;
  expires_at: string | null;
  accepted_at: string | null;
  rejected_at: string | null;
  rejection_reason: string | null;
  items: QuoteItem[];
  ai_draft: boolean;
  created_at: string;
  updated_at: string;
}

export interface OrderItem {
  id: string;
  order_id: string;
  product_id: string | null;
  product_description: string;
  quantity: string;
  quantity_shipped: string;
  unit_of_measure: string;
  unit_price: string;
  line_total: string;
  sort_order: number;
}

export interface OrderEvent {
  id: string;
  order_id: string;
  event_type: string;
  description: string | null;
  is_customer_visible: boolean;
  created_at: string;
}

export interface Order {
  id: string;
  organization_id: string;
  quote_id: string | null;
  reference_number: string;
  customer_po_number: string | null;
  status: string;
  currency: string;
  subtotal: string;
  tax_amount: string;
  total: string;
  tracking_number: string | null;
  carrier: string | null;
  notes: string | null;
  confirmed_at: string | null;
  shipped_at: string | null;
  delivered_at: string | null;
  cancelled_at: string | null;
  items: OrderItem[];
  events: OrderEvent[];
  created_at: string;
  updated_at: string;
}

// ------------------------------------------------------------------ //
// Form value types (not API — used in React Hook Form)
// ------------------------------------------------------------------ //

export interface CreateRFQFormValues {
  subject: string;
  organization_id: string;
  site_id: string;
  customer_reference: string;
  description: string;
  required_delivery_date: string;
  delivery_address: string;
  special_requirements: string;
}
