"use client";
/**
 * RFQ TanStack Query hooks.
 * One hook per data concern; each handles its own loading/error state.
 */
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { rfqApi, type ListRFQsParams, type CreateRFQPayload, type UpdateRFQPayload, type RFQItemInput } from "@/lib/api/endpoints/rfq";
import { sitesApi } from "@/lib/api/endpoints/sites";

// ------------------------------------------------------------------ //
// Query key factory
// ------------------------------------------------------------------ //

export const rfqKeys = {
  all:   ["rfqs"] as const,
  list:  (params?: ListRFQsParams) => ["rfqs", "list", params] as const,
  detail:(id: string) => ["rfqs", id] as const,
  sites: (orgId: string) => ["rfqs", "sites", orgId] as const,
};

// ------------------------------------------------------------------ //
// Read hooks
// ------------------------------------------------------------------ //

export function useRFQs(params?: ListRFQsParams) {
  return useQuery({
    queryKey: rfqKeys.list(params),
    queryFn: () => rfqApi.list(params),
    staleTime: 60 * 1000,
    placeholderData: (prev) => prev,
  });
}

export function useRFQ(id: string | null) {
  return useQuery({
    queryKey: rfqKeys.detail(id ?? ""),
    queryFn: () => rfqApi.get(id!),
    enabled: !!id,
    staleTime: 30 * 1000,
  });
}

export function useSites(orgId: string | null) {
  return useQuery({
    queryKey: rfqKeys.sites(orgId ?? ""),
    queryFn: () => sitesApi.list(orgId!),
    enabled: !!orgId,
    staleTime: 5 * 60 * 1000,
  });
}

// ------------------------------------------------------------------ //
// Mutation hooks
// ------------------------------------------------------------------ //

export function useCreateRFQ() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: CreateRFQPayload) => rfqApi.create(data),
    onSuccess: () => qc.invalidateQueries({ queryKey: rfqKeys.all }),
  });
}

export function useUpdateRFQ(id: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: UpdateRFQPayload) => rfqApi.update(id, data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: rfqKeys.detail(id) });
      qc.invalidateQueries({ queryKey: rfqKeys.all });
    },
  });
}

export function useSetRFQItems(id: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (items: RFQItemInput[]) => rfqApi.setItems(id, items),
    onSuccess: () => qc.invalidateQueries({ queryKey: rfqKeys.detail(id) }),
  });
}

export function useSubmitRFQ() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => rfqApi.submit(id),
    onSuccess: (data) => {
      qc.invalidateQueries({ queryKey: rfqKeys.detail(data.id) });
      qc.invalidateQueries({ queryKey: rfqKeys.all });
    },
  });
}

export function useCancelRFQ() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, reason }: { id: string; reason?: string }) =>
      rfqApi.cancel(id, reason),
    onSuccess: (data) => {
      qc.invalidateQueries({ queryKey: rfqKeys.detail(data.id) });
      qc.invalidateQueries({ queryKey: rfqKeys.all });
    },
  });
}

export function useAssignRFQ() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, assigneeId }: { id: string; assigneeId: string | null }) =>
      rfqApi.assign(id, assigneeId),
    onSuccess: (data) => {
      qc.invalidateQueries({ queryKey: rfqKeys.detail(data.id) });
      qc.invalidateQueries({ queryKey: rfqKeys.all });
    },
  });
}

export function useUpdateRFQStatus() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      id,
      status,
      internal_notes,
    }: {
      id: string;
      status: string;
      internal_notes?: string;
    }) => rfqApi.updateStatus(id, status, internal_notes),
    onSuccess: (data) => {
      qc.invalidateQueries({ queryKey: rfqKeys.detail(data.id) });
      qc.invalidateQueries({ queryKey: rfqKeys.all });
    },
  });
}

export function useAttachRFQDocument(rfqId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: {
      document_type: string;
      title: string;
      file_key: string;
      file_name: string;
      file_size_bytes?: number;
      mime_type?: string;
    }) => rfqApi.attachDocument(rfqId, data),
    onSuccess: () => qc.invalidateQueries({ queryKey: rfqKeys.detail(rfqId) }),
  });
}
