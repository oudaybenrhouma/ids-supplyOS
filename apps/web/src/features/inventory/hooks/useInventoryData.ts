"use client";
/**
 * Managed Inventory TanStack Query hooks.
 * All hooks require organization_id — always sourced from JWT (never from URL).
 */
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { inventoryApi } from "@/lib/api/endpoints/inventory";
import { QUERY_KEYS } from "@/lib/constants";
import type { ListLocationsParams } from "@/lib/api/endpoints/inventory";
import type {
  CreateLocationPayload,
  UpdateLocationPayload,
  AddItemPayload,
  UpdateItemPayload,
  RecordConsumptionPayload,
  StockCountPayload,
} from "@/types/inventory";

const INV_ALL = ["inventory"] as const;

// ------------------------------------------------------------------ //
// Location queries
// ------------------------------------------------------------------ //

export function useInventoryLocations(params: ListLocationsParams | null) {
  return useQuery({
    queryKey: QUERY_KEYS.inventoryLocations(params?.organization_id ?? ""),
    queryFn: () => inventoryApi.listLocations(params!),
    enabled: !!params?.organization_id,
    staleTime: 2 * 60 * 1000,
    placeholderData: (prev) => prev,
  });
}

export function useInventoryLocation(locationId: string | null, orgId: string) {
  return useQuery({
    queryKey: QUERY_KEYS.inventoryLocation(locationId ?? "", orgId),
    queryFn: () => inventoryApi.getLocation(locationId!, orgId),
    enabled: !!locationId && !!orgId,
    staleTime: 60 * 1000,
  });
}

// ------------------------------------------------------------------ //
// Item queries
// ------------------------------------------------------------------ //

export function useInventoryItems(params: {
  organization_id: string;
  location_id?: string;
  page?: number;
  page_size?: number;
} | null) {
  return useQuery({
    queryKey: QUERY_KEYS.inventoryItems(
      params?.organization_id ?? "",
      params?.location_id,
    ),
    queryFn: () => inventoryApi.listItems(params!),
    enabled: !!params?.organization_id,
    staleTime: 60 * 1000,
    placeholderData: (prev) => prev,
  });
}

export function useInventoryItem(itemId: string | null, orgId: string) {
  return useQuery({
    queryKey: QUERY_KEYS.inventoryItem(itemId ?? "", orgId),
    queryFn: () => inventoryApi.getItem(itemId!, orgId),
    enabled: !!itemId && !!orgId,
    staleTime: 30 * 1000,
  });
}

export function useConsumptionEvents(
  itemId: string | null,
  orgId: string,
  params?: { limit?: number; offset?: number },
) {
  return useQuery({
    queryKey: QUERY_KEYS.inventoryEvents(itemId ?? "", orgId),
    queryFn: () => inventoryApi.listConsumptionEvents(itemId!, orgId, params),
    enabled: !!itemId && !!orgId,
    staleTime: 60 * 1000,
  });
}

export function useLowStockItems(orgId: string | null) {
  return useQuery({
    queryKey: QUERY_KEYS.inventoryLowStock(orgId ?? ""),
    queryFn: () => inventoryApi.lowStock(orgId!),
    enabled: !!orgId,
    staleTime: 60 * 1000,
  });
}

// ------------------------------------------------------------------ //
// Replenishment queries
// ------------------------------------------------------------------ //

export function useReplenishmentOrders(params: {
  organization_id: string;
  status?: string;
  page?: number;
  page_size?: number;
} | null) {
  return useQuery({
    queryKey: QUERY_KEYS.replenishmentOrders(params?.organization_id ?? ""),
    queryFn: () => inventoryApi.listReplenishmentOrders(params!),
    enabled: !!params?.organization_id,
    staleTime: 2 * 60 * 1000,
    placeholderData: (prev) => prev,
  });
}

export function useReplenishmentOrder(orderId: string | null, orgId: string) {
  return useQuery({
    queryKey: QUERY_KEYS.replenishmentOrder(orderId ?? "", orgId),
    queryFn: () => inventoryApi.getReplenishmentOrder(orderId!, orgId),
    enabled: !!orderId && !!orgId,
    staleTime: 60 * 1000,
  });
}

// ------------------------------------------------------------------ //
// Mutations — locations
// ------------------------------------------------------------------ //

export function useCreateLocation() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: CreateLocationPayload) => inventoryApi.createLocation(data),
    onSuccess: () => qc.invalidateQueries({ queryKey: INV_ALL }),
  });
}

export function useUpdateLocation(locationId: string, orgId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: UpdateLocationPayload) =>
      inventoryApi.updateLocation(locationId, orgId, data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: QUERY_KEYS.inventoryLocation(locationId, orgId) });
      qc.invalidateQueries({ queryKey: QUERY_KEYS.inventoryLocations(orgId) });
    },
  });
}

// ------------------------------------------------------------------ //
// Mutations — items
// ------------------------------------------------------------------ //

export function useAddItem() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: AddItemPayload) => inventoryApi.addItem(data),
    onSuccess: () => qc.invalidateQueries({ queryKey: INV_ALL }),
  });
}

export function useUpdateItem(itemId: string, orgId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: UpdateItemPayload) =>
      inventoryApi.updateItem(itemId, orgId, data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: QUERY_KEYS.inventoryItem(itemId, orgId) });
      qc.invalidateQueries({ queryKey: INV_ALL });
    },
  });
}

export function useRecordStockCount(itemId: string, orgId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: StockCountPayload) =>
      inventoryApi.recordStockCount(itemId, orgId, data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: QUERY_KEYS.inventoryItem(itemId, orgId) });
      qc.invalidateQueries({ queryKey: QUERY_KEYS.inventoryLowStock(orgId) });
      qc.invalidateQueries({ queryKey: INV_ALL });
    },
  });
}

export function useRecordConsumption(itemId: string, orgId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: RecordConsumptionPayload) =>
      inventoryApi.recordConsumption(itemId, orgId, data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: QUERY_KEYS.inventoryItem(itemId, orgId) });
      qc.invalidateQueries({ queryKey: QUERY_KEYS.inventoryEvents(itemId, orgId) });
      qc.invalidateQueries({ queryKey: QUERY_KEYS.inventoryLowStock(orgId) });
      qc.invalidateQueries({ queryKey: INV_ALL });
    },
  });
}

export function useDeactivateItem() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ itemId, orgId }: { itemId: string; orgId: string }) =>
      inventoryApi.deactivateItem(itemId, orgId),
    onSuccess: () => qc.invalidateQueries({ queryKey: INV_ALL }),
  });
}

// ------------------------------------------------------------------ //
// Mutations — replenishment
// ------------------------------------------------------------------ //

export function useGenerateReplenishment(orgId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (locationId?: string) =>
      inventoryApi.generateReplenishment(orgId, locationId),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: QUERY_KEYS.replenishmentOrders(orgId) });
      qc.invalidateQueries({ queryKey: QUERY_KEYS.inventoryLowStock(orgId) });
    },
  });
}
