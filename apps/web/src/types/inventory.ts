/**
 * Managed Inventory TypeScript types.
 * Mirrors backend schemas exactly — customer-safe only.
 * No cost/margin/internal_notes fields.
 */

// ------------------------------------------------------------------ //
// Location
// ------------------------------------------------------------------ //

export interface InventoryLocation {
  id: string;
  organization_id: string;
  site_id: string;
  name: string;
  location_code: string | null;
  description: string | null;
  location_type: string | null;
  status: InventoryLocationStatus;
  managed_by_user_id: string | null;
  notes: string | null;
  created_by: string | null;
  created_at: string;
  updated_at: string;
}

export type InventoryLocationStatus = "proposed" | "active" | "paused" | "cancelled";

export interface CreateLocationPayload {
  organization_id: string;
  site_id: string;
  name: string;
  location_code?: string | null;
  description?: string | null;
  location_type?: string | null;
  managed_by_user_id?: string | null;
  notes?: string | null;
}

export interface UpdateLocationPayload {
  name?: string;
  location_code?: string | null;
  description?: string | null;
  location_type?: string | null;
  status?: InventoryLocationStatus;
  managed_by_user_id?: string | null;
  notes?: string | null;
}

// ------------------------------------------------------------------ //
// Item
// ------------------------------------------------------------------ //

export interface InventoryItem {
  id: string;
  location_id: string;
  organization_id: string;
  product_id: string;
  current_quantity: string;
  min_quantity: string;
  max_quantity: string;
  unit_of_measure: string;
  reorder_point: string | null;
  reorder_quantity: string | null;
  is_active: boolean;
  is_low_stock: boolean;
  quantity_to_reorder: string;
  last_count_at: string | null;
  last_count_by: string | null;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface AddItemPayload {
  location_id: string;
  organization_id: string;
  product_id: string;
  min_quantity: string;
  max_quantity: string;
  unit_of_measure?: string;
  current_quantity?: string;
  reorder_point?: string | null;
  reorder_quantity?: string | null;
  notes?: string | null;
}

export interface UpdateItemPayload {
  min_quantity?: string;
  max_quantity?: string;
  reorder_point?: string | null;
  reorder_quantity?: string | null;
  unit_of_measure?: string;
  is_active?: boolean;
  notes?: string | null;
}

export interface StockCountPayload {
  new_quantity: string;
  notes?: string | null;
}

// ------------------------------------------------------------------ //
// Consumption Event
// ------------------------------------------------------------------ //

export type ConsumptionEventType =
  | "consumption"
  | "adjustment"
  | "count_correction"
  | "return";

export interface ConsumptionEvent {
  id: string;
  inventory_item_id: string;
  organization_id: string;
  quantity_consumed: string;
  quantity_before: string;
  quantity_after: string;
  event_type: ConsumptionEventType;
  recorded_by: string | null;
  notes: string | null;
  reference_id: string | null;
  reference_type: string | null;
  consumed_at: string;
  created_at: string;
}

export interface RecordConsumptionPayload {
  quantity: string;
  event_type?: ConsumptionEventType;
  notes?: string | null;
  reference_id?: string | null;
  reference_type?: string | null;
}

export interface RecordConsumptionResponse {
  item: InventoryItem;
  event: ConsumptionEvent;
  low_stock_alert: boolean;
  message: string;
}

export interface StockCountResponse {
  item: InventoryItem;
  event: ConsumptionEvent;
  message: string;
}

// ------------------------------------------------------------------ //
// Replenishment
// ------------------------------------------------------------------ //

export type ReplenishmentStatus = "draft" | "submitted" | "fulfilled" | "cancelled";

export interface ReplenishmentLineItem {
  inventory_item_id: string;
  product_id: string;
  location_id: string;
  current_quantity: string;
  min_quantity: string;
  max_quantity: string;
  reorder_quantity: string;
  unit_of_measure: string;
}

export interface ReplenishmentOrder {
  id: string;
  organization_id: string;
  location_id: string | null;
  rfq_id: string | null;
  status: ReplenishmentStatus;
  item_count: number;
  notes: string | null;
  generated_by: string | null;
  generated_at: string | null;
  submitted_at: string | null;
  fulfilled_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface GenerateReplenishmentResponse {
  order: ReplenishmentOrder;
  lines: ReplenishmentLineItem[];
  message: string;
}

// ------------------------------------------------------------------ //
// Display helpers
// ------------------------------------------------------------------ //

export const INVENTORY_LOCATION_STATUS_LABELS: Record<InventoryLocationStatus, string> = {
  proposed:  "Proposé",
  active:    "Actif",
  paused:    "Suspendu",
  cancelled: "Annulé",
};

export const CONSUMPTION_EVENT_TYPE_LABELS: Record<ConsumptionEventType, string> = {
  consumption:      "Consommation",
  adjustment:       "Ajustement",
  count_correction: "Correction de comptage",
  return:           "Retour",
};

export const REPLENISHMENT_STATUS_LABELS: Record<ReplenishmentStatus, string> = {
  draft:     "Brouillon",
  submitted: "Soumis",
  fulfilled: "Traité",
  cancelled: "Annulé",
};

/**
 * Stock level urgency derived from current vs min quantities.
 * Returns: "out" | "low" | "ok"
 */
export function getStockUrgency(item: InventoryItem): "out" | "low" | "ok" {
  const current = parseFloat(item.current_quantity);
  if (current === 0) return "out";
  if (item.is_low_stock) return "low";
  return "ok";
}

/**
 * Stock fill percentage (0–100) for progress bar display.
 * Capped at 100.
 */
export function getStockFillPercent(item: InventoryItem): number {
  const current = parseFloat(item.current_quantity);
  const max = parseFloat(item.max_quantity);
  if (max <= 0) return 0;
  return Math.min(100, Math.round((current / max) * 100));
}
