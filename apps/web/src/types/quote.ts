/**
 * Quote TypeScript types — mirrors backend QuotePublicSchema / QuoteInternalSchema.
 *
 * Security rules (identical to backend):
 *   QuotePublic   — customer-safe: NO unit_cost, line_margin, total_cost,
 *                   gross_margin, internal_notes, ai_draft_data, accepted_by, acceptance_ip
 *   QuoteInternal — IDS internal only: adds 🔴 fields
 */

// ------------------------------------------------------------------ //
// Sub-types
// ------------------------------------------------------------------ //

export interface QuoteDocument {
  id: string;
  quote_id: string;
  document_type: string;
  title: string;
  file_name: string;
  file_size_bytes: number | null;
  mime_type: string | null;
  is_customer_visible: boolean;
  uploaded_by: string | null;
  created_at: string;
}

/** Customer-safe line item */
export interface QuoteItemPublic {
  id: string;
  quote_id: string;
  rfq_item_id: string | null;
  product_id: string | null;
  product_description: string;
  quantity: string;
  unit_of_measure: string;
  unit_price: string;
  discount_pct: string;
  line_total: string;
  sort_order: number;
  notes: string | null;
  created_at: string;
}

/** IDS-internal line item — adds cost/margin */
export interface QuoteItemInternal extends QuoteItemPublic {
  unit_cost: string | null;      // 🔴 IDS only
  line_margin: string | null;    // 🔴 IDS only
}

// ------------------------------------------------------------------ //
// QuotePublic — customer-safe
// ------------------------------------------------------------------ //

export interface QuotePublic {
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
  items: QuoteItemPublic[];
  documents: QuoteDocument[];
  ai_draft: boolean;
  created_at: string;
  updated_at: string;
}

// ------------------------------------------------------------------ //
// QuoteInternal — IDS only
// ------------------------------------------------------------------ //

export interface QuoteInternal extends QuotePublic {
  total_cost: string | null;     // 🔴 IDS only
  gross_margin: string | null;   // 🔴 IDS only
  internal_notes: string | null; // 🔴 IDS only
  ai_draft_data: unknown | null; // 🔴 IDS only
  items: QuoteItemInternal[];    // 🔴 overrides with internal version
  accepted_by: string | null;    // 🔴 IDS only
}

// ------------------------------------------------------------------ //
// Admin create/update types
// ------------------------------------------------------------------ //

export interface QuoteLineInput {
  product_description: string;
  quantity: string;
  unit_price: string;
  unit_of_measure?: string;
  product_id?: string | null;
  rfq_item_id?: string | null;
  discount_pct?: string;
  notes?: string | null;
  sort_order?: number;
  unit_cost?: string | null;    // 🔴 IDS only
  line_margin?: string | null;  // 🔴 IDS only
}

export interface CreateQuotePayload {
  organization_id: string;
  rfq_id?: string | null;
  customer_reference?: string | null;
  currency?: string;
  tax_rate?: string;
  payment_terms?: string | null;
  delivery_terms?: string | null;
  delivery_days?: number | null;
  validity_days?: number;
  notes_to_customer?: string | null;
  internal_notes?: string | null;   // 🔴 IDS only
  lines?: QuoteLineInput[];
}

export interface UpdateQuotePayload {
  customer_reference?: string | null;
  currency?: string;
  tax_rate?: string;
  payment_terms?: string | null;
  delivery_terms?: string | null;
  delivery_days?: number | null;
  validity_days?: number;
  notes_to_customer?: string | null;
  internal_notes?: string | null;   // 🔴 IDS only
}

// ------------------------------------------------------------------ //
// List params
// ------------------------------------------------------------------ //

export interface ListQuotesParams {
  page?: number;
  page_size?: number;
  status?: string;
  organization_id?: string;
  rfq_id?: string;
}
