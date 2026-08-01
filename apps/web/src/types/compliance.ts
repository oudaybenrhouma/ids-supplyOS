/**
 * Compliance TypeScript types — mirrors backend ComplianceItemSchema,
 * CustomerAssetSchema, ComplianceEventSchema, AuditPackEntrySchema.
 *
 * All fields are customer-safe (no internal IDS fields in compliance module).
 */

// ------------------------------------------------------------------ //
// Customer Asset
// ------------------------------------------------------------------ //

export interface CustomerAsset {
  id: string;
  organization_id: string;
  site_id: string | null;
  product_id: string | null;
  name: string;
  asset_code: string | null;
  asset_type: string;
  description: string | null;
  manufacturer: string | null;
  model_number: string | null;
  serial_number: string | null;
  location_detail: string | null;
  is_active: boolean;
  commissioned_date: string | null;
  decommissioned_date: string | null;
  notes: string | null;
  created_by: string | null;
  created_at: string;
  updated_at: string;
}

// ------------------------------------------------------------------ //
// Compliance Item
// ------------------------------------------------------------------ //

export interface ComplianceItem {
  id: string;
  organization_id: string;
  asset_id: string | null;
  site_id: string | null;
  product_id: string | null;
  order_id: string | null;
  requirement_type: string;
  category: string | null;
  title: string;
  reference_number: string | null;
  issuing_body: string | null;
  standard: string | null;
  description: string | null;
  status: string;                   // active | expired | pending_review | superseded | archived
  issued_date: string | null;       // YYYY-MM-DD
  expiry_date: string | null;       // YYYY-MM-DD
  renewal_frequency_days: number | null;
  renewal_reminder_days: number;
  // Document link (file_key never exposed to client)
  has_document: boolean;
  document_file_name: string | null;
  document_mime_type: string | null;
  document_file_size_bytes: number | null;
  // Computed server-side
  days_until_expiry: number | null;
  notes: string | null;
  created_by: string | null;
  reviewed_by: string | null;
  reviewed_at: string | null;
  created_at: string;
  updated_at: string;
}

// ------------------------------------------------------------------ //
// Compliance Event
// ------------------------------------------------------------------ //

export interface ComplianceEvent {
  id: string;
  compliance_item_id: string;
  event_type: string;
  description: string | null;
  actor_user_id: string | null;
  is_completed: boolean;
  completed_at: string | null;
  completed_by: string | null;
  due_date: string | null;
  created_at: string;
}

// ------------------------------------------------------------------ //
// Expiry Summary (from /compliance/expiry)
// ------------------------------------------------------------------ //

export interface ExpirySummary {
  organization_id: string;
  as_of_date: string;
  expired_count: number;
  expiring_30_count: number;
  expiring_60_count: number;
  expiring_90_count: number;
  total_at_risk: number;
  expired: ComplianceItem[];
  expiring_30: ComplianceItem[];
  expiring_60: ComplianceItem[];
  expiring_90: ComplianceItem[];
}

// ------------------------------------------------------------------ //
// Audit Pack
// ------------------------------------------------------------------ //

export interface AuditPackEntry {
  compliance_item_id: string;
  title: string;
  requirement_type: string;
  standard: string | null;
  status: string;
  expiry_date: string | null;
  days_until_expiry: number | null;
  has_document: boolean;
  document_file_name: string | null;
  asset_id: string | null;
  site_id: string | null;
}

export interface AuditPackResponse {
  organization_id: string;
  generated_at: string;
  entry_count: number;
  entries: AuditPackEntry[];
}

// ------------------------------------------------------------------ //
// Create/Update payloads
// ------------------------------------------------------------------ //

export interface CreateComplianceItemPayload {
  organization_id: string;
  requirement_type: string;
  title: string;
  asset_id?: string | null;
  site_id?: string | null;
  product_id?: string | null;
  category?: string | null;
  reference_number?: string | null;
  issuing_body?: string | null;
  standard?: string | null;
  description?: string | null;
  issued_date?: string | null;
  expiry_date?: string | null;
  renewal_frequency_days?: number | null;
  renewal_reminder_days?: number;
  notes?: string | null;
}

export interface UpdateComplianceItemPayload {
  title?: string;
  requirement_type?: string;
  category?: string | null;
  reference_number?: string | null;
  issuing_body?: string | null;
  standard?: string | null;
  description?: string | null;
  issued_date?: string | null;
  expiry_date?: string | null;
  renewal_frequency_days?: number | null;
  renewal_reminder_days?: number;
  status?: string;
  notes?: string | null;
}

export interface LinkDocumentPayload {
  document_file_key: string;
  document_file_name: string;
  document_mime_type?: string | null;
  document_file_size_bytes?: number | null;
}

// ------------------------------------------------------------------ //
// Status constants
// ------------------------------------------------------------------ //

export type ComplianceStatus =
  | "active"
  | "expired"
  | "pending_review"
  | "superseded"
  | "archived";

export const COMPLIANCE_STATUS_LABELS: Record<ComplianceStatus, string> = {
  active:         "Actif",
  expired:        "Expiré",
  pending_review: "En révision",
  superseded:     "Remplacé",
  archived:       "Archivé",
};

// Urgency classification
export function getExpiryUrgency(
  daysUntilExpiry: number | null,
): "expired" | "critical" | "warning" | "ok" | "no-expiry" {
  if (daysUntilExpiry === null) return "no-expiry";
  if (daysUntilExpiry < 0)  return "expired";
  if (daysUntilExpiry <= 30) return "critical";
  if (daysUntilExpiry <= 90) return "warning";
  return "ok";
}
