/**
 * IDSKPISection — 8-card KPI grid for IDS internal dashboard.
 *
 * Cards:
 *   1. RFQs soumis (total)
 *   2. RFQs non assignés (alert)
 *   3. Devis ouverts
 *   4. Devis en attente d'approbation
 *   5. Valeur devis acceptés (dashboard:internal only)
 *   6. Taux de conversion
 *   7. Commandes en transit
 *   8. Clients actifs
 *
 * Revenue/conversion fields: shown only when user has dashboard:internal.
 * Compliance / inventory alerts: shown in separate AlertsSection.
 *
 * Per docs: no cost/margin per-line exposure — only aggregated totals.
 */
import {
  FileText,
  AlertCircle,
  Receipt,
  Clock,
  TrendingUp,
  ShoppingCart,
  Building2,
  CheckCircle,
} from "lucide-react";
import { KPICard, KPIGrid } from "@/components/ui/KPICard";
import { PermissionGate } from "@/components/ui/PermissionGate";
import { formatCurrency } from "@/lib/utils";
import type { IDSDashboardKPIs } from "@/types/dashboard";

interface IDSKPISectionProps {
  kpis: IDSDashboardKPIs;
  loading?: boolean;
}

export function IDSKPISection({ kpis, loading = false }: IDSKPISectionProps) {
  return (
    <div className="space-y-4">
      {/* Row 1 — RFQ pipeline */}
      <KPIGrid cols={4}>
        <KPICard
          label="RFQs soumis"
          value={loading ? "—" : kpis.rfqs_submitted_total}
          icon={FileText}
          iconColor="bg-brand-100 text-brand-600"
          href="/rfqs"
          loading={loading}
        />
        <KPICard
          label="RFQs non assignés"
          value={loading ? "—" : kpis.rfqs_unassigned}
          icon={AlertCircle}
          iconColor={
            !loading && kpis.rfqs_unassigned > 0
              ? "bg-warning-light text-warning-dark"
              : "bg-neutral-100 text-neutral-400"
          }
          href="/rfqs?status=submitted"
          loading={loading}
        />
        <KPICard
          label="Devis ouverts"
          value={loading ? "—" : kpis.quotes_open}
          icon={Receipt}
          iconColor="bg-brand-100 text-brand-600"
          href="/quotes"
          loading={loading}
        />
        <KPICard
          label="En attente d'approbation"
          value={loading ? "—" : kpis.quotes_pending_approval}
          icon={Clock}
          iconColor={
            !loading && kpis.quotes_pending_approval > 0
              ? "bg-warning-light text-warning-dark"
              : "bg-neutral-100 text-neutral-400"
          }
          href="/quotes?status=pending_internal_approval"
          loading={loading}
        />
      </KPIGrid>

      {/* Row 2 — Revenue + operations */}
      <KPIGrid cols={4}>
        {/* Revenue card — dashboard:internal only */}
        <PermissionGate permission="dashboard:internal" fallback={
          <KPICard
            label="Valeur acceptée"
            value="—"
            icon={TrendingUp}
            iconColor="bg-neutral-100 text-neutral-300"
          />
        }>
          <KPICard
            label="Valeur devis acceptés"
            value={
              loading
                ? "—"
                : kpis.accepted_quote_value !== null
                ? formatCurrency(kpis.accepted_quote_value, "TND")
                : "—"
            }
            icon={TrendingUp}
            iconColor="bg-success-light text-success-dark"
            loading={loading}
          />
        </PermissionGate>

        {/* Conversion rate — dashboard:internal only */}
        <PermissionGate permission="dashboard:internal" fallback={
          <KPICard
            label="Taux de conversion"
            value="—"
            icon={CheckCircle}
            iconColor="bg-neutral-100 text-neutral-300"
          />
        }>
          <KPICard
            label="Taux de conversion"
            value={
              loading
                ? "—"
                : kpis.quote_conversion_rate !== null
                ? `${kpis.quote_conversion_rate}%`
                : "N/A"
            }
            icon={CheckCircle}
            iconColor="bg-success-light text-success-dark"
            loading={loading}
          />
        </PermissionGate>

        <KPICard
          label="Commandes en transit"
          value={loading ? "—" : kpis.orders_in_transit}
          icon={ShoppingCart}
          iconColor="bg-brand-100 text-brand-600"
          href="/orders?status=shipped"
          loading={loading}
        />
        <KPICard
          label="Clients actifs"
          value={loading ? "—" : kpis.active_customers}
          icon={Building2}
          iconColor="bg-brand-100 text-brand-600"
          href="/admin/accounts"
          loading={loading}
        />
      </KPIGrid>
    </div>
  );
}
