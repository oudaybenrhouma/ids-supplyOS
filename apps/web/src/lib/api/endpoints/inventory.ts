/**
 * Managed Inventory API endpoints.
 * Maps to /api/v1/inventory/* backend routes.
 * Tenant isolation: organization_id always injected by caller (from JWT).
 */
import { apiGet, apiPost, apiPatch, apiDelete } from "@/lib/api/client";
import type { PaginatedResponse } from "@/types";
import type {
  InventoryLocation,
  InventoryItem,
  ConsumptionEvent,
  ReplenishmentOrder,
  GenerateReplenishmentResponse,
  RecordConsumptionResponse,
  StockCountResponse,
  CreateLocationPayload,
  UpdateLocationPayload,
  AddItemPayload,
  UpdateItemPayload,
  RecordConsumptionPayload,
  StockCountPayload,
} from "@/types/inventory";

// ------------------------------------------------------------------ //
// Locations
// ------------------------------------------------------------------ //

export interface ListLocationsParams {
  organization_id: string;
  site_id?: string;
  status?: string;
  page?: number;
  page_size?: number;
}

export const inventoryApi = {
  // ---- Locations ---- //

  listLocations: (params: ListLocationsParams): Promise<PaginatedResponse<InventoryLocation>> =>
    apiGet<PaginatedResponse<InventoryLocation>>("/inventory/locations", { params }),

  getLocation: (locationId: string, organization_id: string): Promise<InventoryLocation> =>
    apiGet<InventoryLocation>(`/inventory/locations/${locationId}`, {
      params: { organization_id },
    }),

  createLocation: (data: CreateLocationPayload): Promise<InventoryLocation> =>
    apiPost<InventoryLocation>("/inventory/locations", data),

  updateLocation: (
    locationId: string,
    organization_id: string,
    data: UpdateLocationPayload,
  ): Promise<InventoryLocation> =>
    apiPatch<InventoryLocation>(`/inventory/locations/${locationId}`, data, {
      params: { organization_id },
    }),

  // ---- Items ---- //

  listItems: (params: {
    organization_id: string;
    location_id?: string;
    page?: number;
    page_size?: number;
  }): Promise<PaginatedResponse<InventoryItem>> =>
    apiGet<PaginatedResponse<InventoryItem>>("/inventory/items", { params }),

  getItem: (itemId: string, organization_id: string): Promise<InventoryItem> =>
    apiGet<InventoryItem>(`/inventory/items/${itemId}`, {
      params: { organization_id },
    }),

  addItem: (data: AddItemPayload): Promise<InventoryItem> =>
    apiPost<InventoryItem>("/inventory/items", data),

  updateItem: (
    itemId: string,
    organization_id: string,
    data: UpdateItemPayload,
  ): Promise<InventoryItem> =>
    apiPatch<InventoryItem>(`/inventory/items/${itemId}`, data, {
      params: { organization_id },
    }),

  recordStockCount: (
    itemId: string,
    organization_id: string,
    data: StockCountPayload,
  ): Promise<StockCountResponse> =>
    apiPost<StockCountResponse>(`/inventory/items/${itemId}/count`, data, {
      params: { organization_id },
    }),

  recordConsumption: (
    itemId: string,
    organization_id: string,
    data: RecordConsumptionPayload,
  ): Promise<RecordConsumptionResponse> =>
    apiPost<RecordConsumptionResponse>(`/inventory/items/${itemId}/consume`, data, {
      params: { organization_id },
    }),

  deactivateItem: (itemId: string, organization_id: string): Promise<void> =>
    apiDelete<void>(`/inventory/items/${itemId}`, { params: { organization_id } }),

  listConsumptionEvents: (
    itemId: string,
    organization_id: string,
    params?: { limit?: number; offset?: number },
  ): Promise<ConsumptionEvent[]> =>
    apiGet<ConsumptionEvent[]>(`/inventory/items/${itemId}/events`, {
      params: { organization_id, ...params },
    }),

  // ---- Low-stock ---- //

  lowStock: (organization_id: string): Promise<InventoryItem[]> =>
    apiGet<InventoryItem[]>("/inventory/low-stock", { params: { organization_id } }),

  // ---- Replenishment ---- //

  generateReplenishment: (
    organization_id: string,
    location_id?: string,
  ): Promise<GenerateReplenishmentResponse> =>
    apiPost<GenerateReplenishmentResponse>(
      "/inventory/replenish",
      {},
      { params: { organization_id, ...(location_id ? { location_id } : {}) } },
    ),

  listReplenishmentOrders: (params: {
    organization_id: string;
    status?: string;
    page?: number;
    page_size?: number;
  }): Promise<PaginatedResponse<ReplenishmentOrder>> =>
    apiGet<PaginatedResponse<ReplenishmentOrder>>("/inventory/replenishment-orders", {
      params,
    }),

  getReplenishmentOrder: (
    orderId: string,
    organization_id: string,
  ): Promise<ReplenishmentOrder> =>
    apiGet<ReplenishmentOrder>(`/inventory/replenishment-orders/${orderId}`, {
      params: { organization_id },
    }),
};
