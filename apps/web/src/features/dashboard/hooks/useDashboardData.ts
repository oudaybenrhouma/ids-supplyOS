"use client";
/**
 * useDashboardData — TanStack Query hooks for customer dashboard.
 *
 * Each section fetches only what it needs — no single "dashboard" endpoint.
 * All queries are paginated with small page_size to keep responses fast.
 * Errors per section do not block other sections.
 *
 * API gap documentation:
 *   - No dedicated /dashboard/summary endpoint exists in the backend.
 *     Data is assembled client-side from individual list endpoints.
 *   - Inventory feature-flag: if org has no inventory, returns empty list.
 *   - Compliance expiry: uses /compliance/expiry which returns counts + items.
 */
import { useQuery } from "@tanstack/react-query";
import { rfqApi } from "@/lib/api/endpoints/rfq";
import { quotesApi } from "@/lib/api/endpoints/quotes";
import { ordersApi } from "@/lib/api/endpoints/orders";
import { complianceApi } from "@/lib/api/endpoints/compliance";
import { inventoryApi } from "@/lib/api/endpoints/inventory";
import { useAuth } from "@/lib/auth/auth-context";

// ------------------------------------------------------------------ //
// Query key factory (dashboard-specific)
// ------------------------------------------------------------------ //

export const dashboardKeys = {
  kpis:       (orgId: string) => ["dashboard", "kpis", orgId] as const,
  rfqs:       (orgId: string) => ["dashboard", "rfqs", orgId] as const,
  quotes:     (orgId: string) => ["dashboard", "quotes", orgId] as const,
  orders:     (orgId: string) => ["dashboard", "orders", orgId] as const,
  compliance: (orgId: string) => ["dashboard", "compliance", orgId] as const,
  inventory:  (orgId: string) => ["dashboard", "inventory", orgId] as const,
};

// How many items to show in each dashboard section
const SECTION_SIZE = 5;

// ------------------------------------------------------------------ //
// Hook: all dashboard data for customer users
// ------------------------------------------------------------------ //

export function useDashboardData() {
  const { user, can } = useAuth();
  const orgId = user?.organization_id ?? "";
  const enabled = !!orgId;

  // ---- Open RFQs (active statuses only) ----
  const rfqsQuery = useQuery({
    queryKey: dashboardKeys.rfqs(orgId),
    queryFn: () =>
      rfqApi.list({
        page: 1,
        page_size: SECTION_SIZE,
      }),
    enabled: enabled && can("rfq:read:own"),
    staleTime: 2 * 60 * 1000,
  });

  // ---- Quotes (sent + pending action) ----
  const quotesQuery = useQuery({
    queryKey: dashboardKeys.quotes(orgId),
    queryFn: () =>
      quotesApi.list({
        page: 1,
        page_size: SECTION_SIZE,
      }),
    enabled: enabled && can("quote:read:own"),
    staleTime: 2 * 60 * 1000,
  });

  // ---- Active orders ----
  const ordersQuery = useQuery({
    queryKey: dashboardKeys.orders(orgId),
    queryFn: () =>
      ordersApi.list({
        page: 1,
        page_size: SECTION_SIZE,
      }),
    enabled: enabled && can("order:read:own"),
    staleTime: 2 * 60 * 1000,
  });

  // ---- Compliance expiry (HSE + ADMIN only) ----
  const complianceQuery = useQuery({
    queryKey: dashboardKeys.compliance(orgId),
    queryFn: () => complianceApi.expirySummary(orgId),
    enabled: enabled && can("compliance:read"),
    staleTime: 5 * 60 * 1000,
    retry: false, // Compliance endpoint may not be active for all orgs
  });

  // ---- Low-stock inventory (MAINTENANCE only) ----
  const inventoryQuery = useQuery({
    queryKey: dashboardKeys.inventory(orgId),
    queryFn: () => inventoryApi.lowStock(orgId),
    enabled: enabled && can("inventory:read"),
    staleTime: 5 * 60 * 1000,
    retry: false,
  });

  return {
    rfqsQuery,
    quotesQuery,
    ordersQuery,
    complianceQuery,
    inventoryQuery,
    orgId,
  };
}

// ------------------------------------------------------------------ //
// Derived KPI counts from query data
// ------------------------------------------------------------------ //

export function useDashboardKPIs() {
  const {
    rfqsQuery,
    quotesQuery,
    ordersQuery,
    complianceQuery,
    inventoryQuery,
  } = useDashboardData();

  const openRFQs = rfqsQuery.data?.items.filter(
    (r) => !["cancelled", "converted"].includes(r.status),
  ).length ?? 0;

  const rfqsTotal = rfqsQuery.data?.total ?? 0;

  // Quotes awaiting customer action = status "sent"
  const actionableQuotes = quotesQuery.data?.items.filter(
    (q) => q.status === "sent",
  ).length ?? 0;

  const quotesTotal = quotesQuery.data?.total ?? 0;

  // Active orders = anything not delivered/cancelled
  const activeOrders = ordersQuery.data?.items.filter(
    (o) => !["delivered", "cancelled"].includes(o.status),
  ).length ?? 0;

  const ordersTotal = ordersQuery.data?.total ?? 0;

  // Compliance at risk = expired + expiring_30
  const complianceAtRisk =
    (complianceQuery.data?.expired_count ?? 0) +
    (complianceQuery.data?.expiring_30_count ?? 0);

  // Low-stock items
  const lowStockCount = inventoryQuery.data?.length ?? 0;

  return {
    openRFQs,
    rfqsTotal,
    actionableQuotes,
    quotesTotal,
    activeOrders,
    ordersTotal,
    complianceAtRisk,
    lowStockCount,
    isLoading:
      rfqsQuery.isLoading ||
      quotesQuery.isLoading ||
      ordersQuery.isLoading,
  };
}
