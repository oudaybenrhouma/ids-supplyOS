"use client";
/**
 * Compliance TanStack Query hooks.
 */
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { complianceApi } from "@/lib/api/endpoints/compliance";
import type { ListComplianceParams, ListAssetsParams } from "@/lib/api/endpoints/compliance";
import type {
  CreateComplianceItemPayload,
  UpdateComplianceItemPayload,
  LinkDocumentPayload,
} from "@/types/compliance";

// ------------------------------------------------------------------ //
// Query keys
// ------------------------------------------------------------------ //

export const complianceKeys = {
  all:        ["compliance"] as const,
  items:      (p?: ListComplianceParams) => ["compliance", "items", p] as const,
  item:       (id: string, orgId: string) => ["compliance", "item", id, orgId] as const,
  events:     (id: string, orgId: string) => ["compliance", "events", id, orgId] as const,
  expiry:     (orgId: string) => ["compliance", "expiry", orgId] as const,
  expiring:   (orgId: string, days?: number) => ["compliance", "expiring", orgId, days] as const,
  auditPack:  (orgId: string) => ["compliance", "audit-pack", orgId] as const,
  assets:     (p?: ListAssetsParams) => ["compliance", "assets", p] as const,
};

// ------------------------------------------------------------------ //
// Read hooks
// ------------------------------------------------------------------ //

export function useComplianceItems(params: ListComplianceParams) {
  return useQuery({
    queryKey: complianceKeys.items(params),
    queryFn: () => complianceApi.listItems(params),
    staleTime: 2 * 60 * 1000,
    placeholderData: (prev) => prev,
  });
}

export function useComplianceItem(id: string | null, orgId: string) {
  return useQuery({
    queryKey: complianceKeys.item(id ?? "", orgId),
    queryFn: () => complianceApi.getItem(id!, orgId),
    enabled: !!id && !!orgId,
    staleTime: 60 * 1000,
  });
}

export function useComplianceEvents(itemId: string | null, orgId: string) {
  return useQuery({
    queryKey: complianceKeys.events(itemId ?? "", orgId),
    queryFn: () => complianceApi.listEvents(itemId!, orgId),
    enabled: !!itemId && !!orgId,
    staleTime: 60 * 1000,
  });
}

export function useExpirySummary(orgId: string | null) {
  return useQuery({
    queryKey: complianceKeys.expiry(orgId ?? ""),
    queryFn: () => complianceApi.expirySummary(orgId!),
    enabled: !!orgId,
    staleTime: 3 * 60 * 1000,
  });
}

export function useExpiringItems(
  orgId: string | null,
  within_days = 90,
  include_expired = true,
) {
  return useQuery({
    queryKey: complianceKeys.expiring(orgId ?? "", within_days),
    queryFn: () =>
      complianceApi.expiring({ organization_id: orgId!, within_days, include_expired }),
    enabled: !!orgId,
    staleTime: 3 * 60 * 1000,
  });
}

export function useAuditPack(orgId: string | null) {
  return useQuery({
    queryKey: complianceKeys.auditPack(orgId ?? ""),
    queryFn: () => complianceApi.auditPack({ organization_id: orgId! }),
    enabled: !!orgId,
    staleTime: 5 * 60 * 1000,
  });
}

export function useAssets(params: ListAssetsParams | null) {
  return useQuery({
    queryKey: complianceKeys.assets(params ?? undefined),
    queryFn: () => complianceApi.listAssets(params!),
    enabled: !!params,
    staleTime: 5 * 60 * 1000,
  });
}

// ------------------------------------------------------------------ //
// Mutations
// ------------------------------------------------------------------ //

export function useCreateComplianceItem() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: CreateComplianceItemPayload) => complianceApi.createItem(data),
    onSuccess: () => qc.invalidateQueries({ queryKey: complianceKeys.all }),
  });
}

export function useUpdateComplianceItem(itemId: string, orgId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: UpdateComplianceItemPayload) =>
      complianceApi.updateItem(itemId, orgId, data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: complianceKeys.item(itemId, orgId) });
      qc.invalidateQueries({ queryKey: complianceKeys.all });
    },
  });
}

export function useArchiveComplianceItem() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, orgId }: { id: string; orgId: string }) =>
      complianceApi.archiveItem(id, orgId),
    onSuccess: () => qc.invalidateQueries({ queryKey: complianceKeys.all }),
  });
}

export function useLinkDocument(itemId: string, orgId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: LinkDocumentPayload) =>
      complianceApi.linkDocument(itemId, orgId, data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: complianceKeys.item(itemId, orgId) });
    },
  });
}

export function useCreateComplianceEvent(itemId: string, orgId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: {
      event_type: string;
      description?: string;
      due_date?: string;
    }) => complianceApi.createEvent(itemId, orgId, data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: complianceKeys.events(itemId, orgId) });
    },
  });
}

export function useCompleteEvent(orgId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (eventId: string) => complianceApi.completeEvent(eventId, orgId),
    onSuccess: () => qc.invalidateQueries({ queryKey: complianceKeys.all }),
  });
}
