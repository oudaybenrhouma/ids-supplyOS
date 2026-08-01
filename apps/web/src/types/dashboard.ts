/**
 * IDS Internal Dashboard TypeScript types.
 * Mirrors backend IDSDashboardResponse schema.
 *
 * Security: NEVER import or use these types in customer-facing pages.
 * All fields are IDS-internal. Revenue fields additionally require
 * dashboard:internal permission (only IDS_ADMIN and IDS_MANAGER).
 */

export interface RFQPipelineItem {
  status: string;
  count: number;
  label: string;
}

export interface QuoteAgingItem {
  bucket: string;      // "0-7d" | "8-30d" | "31-60d" | ">60d"
  label: string;
  count: number;
  total_value: string; // Decimal as string
}

export interface IDSDashboardKPIs {
  // RFQ
  rfqs_submitted_total: number;
  rfqs_unassigned: number;
  rfqs_in_review: number;

  // Quotes
  quotes_open: number;
  quotes_pending_approval: number;
  quotes_sent: number;
  quote_conversion_rate: string | null;   // percentage, e.g. "67.5"

  // Revenue — IDS_ADMIN / IDS_MANAGER only (dashboard:internal)
  accepted_quote_value: string | null;    // 🔴 IDS only — never show to customers

  // Orders
  orders_pending: number;
  orders_in_transit: number;
  orders_delivered: number;

  // Customers
  active_customers: number;

  // Compliance
  compliance_expired_count: number;
  compliance_expiring_30_count: number;

  // Inventory
  low_stock_accounts: number;

  // Window
  from_date: string | null;
  to_date: string | null;
}

export interface IDSDashboardResponse {
  kpis: IDSDashboardKPIs;
  rfq_pipeline: RFQPipelineItem[];
  quote_aging: QuoteAgingItem[];
}

// ------------------------------------------------------------------ //
// Display helpers
// ------------------------------------------------------------------ //

export const RFQ_PIPELINE_STATUS_LABELS: Record<string, string> = {
  draft:     "Brouillon",
  submitted: "Soumis",
  in_review: "En cours",
  quoted:    "Devisé",
  converted: "Converti",
  cancelled: "Annulé",
};

export const QUOTE_AGING_LABELS: Record<string, string> = {
  "0-7d":   "< 7 jours",
  "8-30d":  "8–30 jours",
  "31-60d": "31–60 jours",
  ">60d":   "> 60 jours",
};
