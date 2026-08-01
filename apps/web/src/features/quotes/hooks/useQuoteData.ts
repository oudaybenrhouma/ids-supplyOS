"use client";
/**
 * Quote + Order TanStack Query hooks.
 */
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { quotesApi } from "@/lib/api/endpoints/quotes";
import { ordersApi } from "@/lib/api/endpoints/orders";
import type {
  ListQuotesParams,
  CreateQuotePayload,
  UpdateQuotePayload,
  QuoteLineInput,
} from "@/types/quote";
import type { ListOrdersParams } from "@/lib/api/endpoints/orders";

// ------------------------------------------------------------------ //
// Quote query keys
// ------------------------------------------------------------------ //

export const quoteKeys = {
  all:    ["quotes"] as const,
  list:   (p?: ListQuotesParams) => ["quotes", "list", p] as const,
  detail: (id: string) => ["quotes", id] as const,
};

export const orderKeys = {
  all:    ["orders"] as const,
  list:   (p?: ListOrdersParams) => ["orders", "list", p] as const,
  detail: (id: string) => ["orders", id] as const,
};

// ------------------------------------------------------------------ //
// Quote hooks
// ------------------------------------------------------------------ //

export function useQuotes(params?: ListQuotesParams) {
  return useQuery({
    queryKey: quoteKeys.list(params),
    queryFn: () => quotesApi.list(params),
    staleTime: 60 * 1000,
    placeholderData: (prev) => prev,
  });
}

export function useQuote(id: string | null) {
  return useQuery({
    queryKey: quoteKeys.detail(id ?? ""),
    queryFn: () => quotesApi.get(id!),
    enabled: !!id,
    staleTime: 30 * 1000,
  });
}

export function useCreateQuote() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: CreateQuotePayload) => quotesApi.create(data),
    onSuccess: () => qc.invalidateQueries({ queryKey: quoteKeys.all }),
  });
}

export function useUpdateQuote(id: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: UpdateQuotePayload) => quotesApi.update(id, data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: quoteKeys.detail(id) });
      qc.invalidateQueries({ queryKey: quoteKeys.all });
    },
  });
}

export function useSetQuoteLines(id: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (lines: QuoteLineInput[]) => quotesApi.setLines(id, lines),
    onSuccess: () => qc.invalidateQueries({ queryKey: quoteKeys.detail(id) }),
  });
}

export function useSubmitQuoteApproval() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => quotesApi.submitApproval(id),
    onSuccess: (d) => {
      qc.invalidateQueries({ queryKey: quoteKeys.detail(d.id) });
      qc.invalidateQueries({ queryKey: quoteKeys.all });
    },
  });
}

export function useApproveQuote() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => quotesApi.approve(id),
    onSuccess: (d) => {
      qc.invalidateQueries({ queryKey: quoteKeys.detail(d.id) });
      qc.invalidateQueries({ queryKey: quoteKeys.all });
    },
  });
}

export function useSendQuote() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => quotesApi.send(id),
    onSuccess: (d) => {
      qc.invalidateQueries({ queryKey: quoteKeys.detail(d.id) });
      qc.invalidateQueries({ queryKey: quoteKeys.all });
    },
  });
}

export function useAcceptQuote() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => quotesApi.accept(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: quoteKeys.all });
      qc.invalidateQueries({ queryKey: orderKeys.all });
    },
  });
}

export function useRejectQuote() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, reason }: { id: string; reason?: string }) =>
      quotesApi.reject(id, reason),
    onSuccess: (d) => {
      qc.invalidateQueries({ queryKey: quoteKeys.detail(d.id) });
      qc.invalidateQueries({ queryKey: quoteKeys.all });
    },
  });
}

export function useCancelQuote() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, reason }: { id: string; reason?: string }) =>
      quotesApi.cancel(id, reason),
    onSuccess: (d) => {
      qc.invalidateQueries({ queryKey: quoteKeys.detail(d.id) });
      qc.invalidateQueries({ queryKey: quoteKeys.all });
    },
  });
}

// ------------------------------------------------------------------ //
// Order hooks
// ------------------------------------------------------------------ //

export function useOrders(params?: ListOrdersParams) {
  return useQuery({
    queryKey: orderKeys.list(params),
    queryFn: () => ordersApi.list(params),
    staleTime: 60 * 1000,
    placeholderData: (prev) => prev,
  });
}

export function useOrder(id: string | null) {
  return useQuery({
    queryKey: orderKeys.detail(id ?? ""),
    queryFn: () => ordersApi.get(id!),
    enabled: !!id,
    staleTime: 30 * 1000,
  });
}

export function useUpdateOrderStatus() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      id,
      status,
      tracking_number,
      carrier,
    }: {
      id: string;
      status: string;
      tracking_number?: string;
      carrier?: string;
    }) => ordersApi.updateStatus(id, status, { tracking_number, carrier }),
    onSuccess: (d) => {
      qc.invalidateQueries({ queryKey: orderKeys.detail(d.id) });
      qc.invalidateQueries({ queryKey: orderKeys.all });
    },
  });
}
