"use client";
/**
 * useIDSDashboard — TanStack Query hooks for the IDS internal admin dashboard.
 *
 * The main `useIDSDashboardData` hook fetches aggregated KPIs from the
 * backend in a single call. Supporting hooks fetch paginated lists for
 * the pipeline / recent activity tables.
 *
 * Permission gate: only enabled when user has dashboard:internal.
 * IDS_SALES (dashboard:read only) sees a reduced view; the backend
 * returns 403 for customers.
 */
import { useQuery } from "@tanstack/react-query";
import { idsDashboardApi } from "@/lib/api/endpoints/idsDashboard";
import { rfqApi } from "@/lib/api/endpoints/rfq";
import { quotesApi } from "@/lib/api/endpoints/quotes";
import { ordersApi } from "@/lib/api/endpoints/orders";
import { useAuth } from "@/lib/auth/auth-context";
import type { IDSDashboardParams } from "@/lib/api/endpoints/idsDashboard";

// ------------------------------------------------------------------ //
// Query key factory
// ------------------------------------------------------------------ //

export const idsDashKeys = {
  all:       ["ids-dashboard"] as const,
  kpis:      (params: IDSDashboardParams) => ["ids-dashboard", "kpis", params] as const,
  rfqs:      (filters: Record<string, string>) => ["ids-dashboard", "rfqs", filters] as const,
  quotes:    (filters: Record<string, string>) => ["ids-dashboard", "quotes", filters] as const,
  orders:    (filters: Record<string, string>) => ["ids-dashboard", "orders", filters] as const,
  overdue:   ["ids-dashboard", "overdue-followups"] as const,
};

// ------------------------------------------------------------------ //
// Main KPI hook
// ------------------------------------------------------------------ //

export function useIDSDashboardKPIs(params: IDSDashboardParams = {}) {
  const { can } = useAuth();
  // At minimum dashboard:read is needed; backend will provide what the role allows
  const enabled = can("dashboard:read");

  return useQuery({
    queryKey: idsDashKeys.kpis(params),
    queryFn: () => idsDashboardApi.getInternal(params),
    enabled,
    staleTime: 3 * 60 * 1000,   // 3 minutes — KPIs are not real-time
    retry: 1,
  });
}

// ------------------------------------------------------------------ //
// Pipeline list hooks (paginated — small page_size for dashboard panels)
// ------------------------------------------------------------------ //

const PANEL_SIZE = 10;

export function useIDSRecentRFQs(filters: {
  status?: string;
  organization_id?: string;
  from_date?: string;
  to_date?: string;
} = {}) {
  const { can } = useAuth();
  return useQuery({
    queryKey: idsDashKeys.rfqs(filters as Record<string, string>),
    queryFn: () =>
      rfqApi.list({
        page: 1,
        page_size: PANEL_SIZE,
        status: filters.status,
        organization_id: filters.organization_id,
      }),
    enabled: can("rfq:read:all"),
    staleTime: 2 * 60 * 1000,
    placeholderData: (prev) => prev,
  });
}

export function useIDSRecentQuotes(filters: {
  status?: string;
  organization_id?: string;
} = {}) {
  const { can } = useAuth();
  return useQuery({
    queryKey: idsDashKeys.quotes(filters as Record<string, string>),
    queryFn: () =>
      quotesApi.list({
        page: 1,
        page_size: PANEL_SIZE,
        status: filters.status,
        organization_id: filters.organization_id,
      }),
    enabled: can("quote:read:all"),
    staleTime: 2 * 60 * 1000,
    placeholderData: (prev) => prev,
  });
}

export function useIDSRecentOrders(filters: {
  status?: string;
  organization_id?: string;
} = {}) {
  const { can } = useAuth();
  return useQuery({
    queryKey: idsDashKeys.orders(filters as Record<string, string>),
    queryFn: () =>
      ordersApi.list({
        page: 1,
        page_size: PANEL_SIZE,
        status: filters.status,
        organization_id: filters.organization_id,
      }),
    enabled: can("order:read:all"),
    staleTime: 2 * 60 * 1000,
    placeholderData: (prev) => prev,
  });
}
