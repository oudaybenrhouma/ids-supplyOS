"use client";
/**
 * IDSDashboard — IDS internal management and operations dashboard.
 *
 * Layout (desktop):
 *   ┌─ Filters (date range) ──────────────────────────────────────┐
 *   ├─ Alert banners (compliance + inventory) ────────────────────┤
 *   ├─ KPI Grid (8 cards) ────────────────────────────────────────┤
 *   ├─────────────────────────┬───────────────────────────────────┤
 *   │ RFQ Pipeline chart      │ Quote Aging panel                 │
 *   ├─────────────────────────┼───────────────────────────────────┤
 *   │ Recent RFQs (work queue)│ Recent Quotes                     │
 *   ├─────────────────────────┴───────────────────────────────────┤
 *   │ Recent Orders                                               │
 *   └─────────────────────────────────────────────────────────────┘
 *
 * Security:
 *   - Entire component is only rendered by IDSGate in DashboardPageClient
 *   - Revenue KPIs additionally gated by PermissionGate(dashboard:internal)
 *   - No customer data is shown here — only IDS-side aggregates
 *   - Tenant isolation N/A for IDS (they see all orgs by design)
 */
import { useState } from "react";
import { RefreshCw } from "lucide-react";
import { useAuth } from "@/lib/auth/auth-context";
import { PageHeader } from "@/components/ui/PageHeader";
import { Button } from "@/components/ui/Button";
import { ErrorState } from "@/components/ui/StateViews";
import { SectionTitle } from "@/components/ui/PageHeader";
import { useIDSDashboardKPIs } from "./hooks/useIDSDashboard";
import { IDSKPISection } from "./components/IDSKPISection";
import { IDSAlertsSection } from "./components/IDSAlertsSection";
import { RFQPipelineChart } from "./components/RFQPipelineChart";
import { QuoteAgingPanel } from "./components/QuoteAgingPanel";
import { IDSRecentRFQsPanel } from "./components/IDSRecentRFQsPanel";
import { IDSRecentQuotesPanel } from "./components/IDSRecentQuotesPanel";
import { IDSRecentOrdersPanel } from "./components/IDSRecentOrdersPanel";
import { IDSDashboardFilters } from "./components/IDSDashboardFilters";
import { ROLE_LABELS } from "@/lib/constants";

interface FilterState {
  from_date: string;
  to_date: string;
}

export function IDSDashboard() {
  const { user } = useAuth();
  const [filters, setFilters] = useState<FilterState>({
    from_date: "",
    to_date: "",
  });

  const dashboardQuery = useIDSDashboardKPIs({
    from_date: filters.from_date || undefined,
    to_date: filters.to_date || undefined,
  });

  const kpis = dashboardQuery.data?.kpis;
  const pipeline = dashboardQuery.data?.rfq_pipeline ?? [];
  const aging = dashboardQuery.data?.quote_aging ?? [];
  const loading = dashboardQuery.isLoading;

  const roleName = user ? (ROLE_LABELS[user.role] ?? user.role) : "";

  return (
    <div className="space-y-6">
      {/* Header */}
      <PageHeader
        title="Tableau de bord IDS"
        subtitle={roleName ? `Vue opérationnelle — ${roleName}` : "Vue opérationnelle interne"}
        actions={
          <Button
            variant="outline"
            size="sm"
            onClick={() => dashboardQuery.refetch()}
            disabled={loading}
          >
            <RefreshCw
              className={`h-4 w-4 mr-1 ${loading ? "animate-spin" : ""}`}
              aria-hidden
            />
            Actualiser
          </Button>
        }
      />

      {/* Filters */}
      <div className="card p-4">
        <SectionTitle className="mb-3">Période</SectionTitle>
        <IDSDashboardFilters
          values={filters}
          onChange={(v) => setFilters(v)}
        />
      </div>

      {/* Error state */}
      {dashboardQuery.error && (
        <ErrorState
          message="Impossible de charger les métriques du tableau de bord."
          onRetry={() => dashboardQuery.refetch()}
        />
      )}

      {/* Alert banners */}
      {(kpis || loading) && (
        <IDSAlertsSection
          kpis={kpis ?? EMPTY_KPIS}
          loading={loading}
        />
      )}

      {/* KPI Cards */}
      {(kpis || loading) && (
        <IDSKPISection
          kpis={kpis ?? EMPTY_KPIS}
          loading={loading}
        />
      )}

      {/* Charts row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <RFQPipelineChart pipeline={pipeline} loading={loading} />
        <QuoteAgingPanel aging={aging} loading={loading} />
      </div>

      {/* Work queue row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <IDSRecentRFQsPanel />
        <IDSRecentQuotesPanel statusFilter="sent" />
      </div>

      {/* Orders row */}
      <IDSRecentOrdersPanel />
    </div>
  );
}

// ------------------------------------------------------------------ //
// Placeholder KPIs for skeleton loading state
// ------------------------------------------------------------------ //

const EMPTY_KPIS = {
  rfqs_submitted_total: 0,
  rfqs_unassigned: 0,
  rfqs_in_review: 0,
  quotes_open: 0,
  quotes_pending_approval: 0,
  quotes_sent: 0,
  quote_conversion_rate: null,
  accepted_quote_value: null,
  orders_pending: 0,
  orders_in_transit: 0,
  orders_delivered: 0,
  active_customers: 0,
  compliance_expired_count: 0,
  compliance_expiring_30_count: 0,
  low_stock_accounts: 0,
  from_date: null,
  to_date: null,
} as const;
