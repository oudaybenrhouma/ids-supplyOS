"use client";
/**
 * ExpiryDashboard — KPI cards + urgency buckets for the compliance overview.
 * Shows expired items first, then expiring within 30/60/90 days.
 * Per docs/UI_UX.md §12: KPIs as hero of compliance dashboard.
 */
import { useRouter } from "next/navigation";
import { Shield, AlertTriangle, Clock, CheckCircle2 } from "lucide-react";
import { cn } from "@/lib/utils";
import { KPICard, KPIGrid } from "@/components/ui/KPICard";
import { Button } from "@/components/ui/Button";
import { LoadingState, ErrorState } from "@/components/ui/StateViews";
import { ComplianceItemCard } from "./ComplianceItemCard";
import { useExpirySummary } from "../hooks/useComplianceData";
import type { ExpirySummary } from "@/types/compliance";

interface ExpirySectionProps {
  title: string;
  items: ReturnType<typeof useExpirySummary>["data"] extends ExpirySummary
    ? ExpirySummary["expired"]
    : never[];
  urgency: "expired" | "critical" | "warning";
  orgId: string;
}

function ExpirySection({ title, items, urgency, orgId }: {
  title: string;
  items: ExpirySummary["expired"] | ExpirySummary["expiring_30"];
  urgency: "expired" | "critical" | "warning";
  orgId: string;
}) {
  const router = useRouter();
  if (items.length === 0) return null;

  const colors = {
    expired:  "text-error-dark",
    critical: "text-warning-dark",
    warning:  "text-brand-700",
  };

  return (
    <div>
      <div className="flex items-center justify-between mb-2">
        <h3 className={cn("text-sm font-semibold", colors[urgency])}>
          {title} ({items.length})
        </h3>
      </div>
      <div className="space-y-2">
        {items.slice(0, 5).map((item) => (
          <ComplianceItemCard
            key={item.id}
            item={item}
            compact
            onClick={() => router.push(`/compliance/${item.id}?org=${orgId}`)}
          />
        ))}
        {items.length > 5 && (
          <p className="text-xs text-neutral-500 pl-4">
            + {items.length - 5} autres
          </p>
        )}
      </div>
    </div>
  );
}

interface ExpiryDashboardProps {
  orgId: string;
  className?: string;
}

export function ExpiryDashboard({ orgId, className }: ExpiryDashboardProps) {
  const { data: summary, isLoading, error, refetch } = useExpirySummary(orgId);

  if (isLoading) return <LoadingState message="Chargement des alertes conformité…" />;
  if (error) return (
    <ErrorState
      message="Impossible de charger les alertes conformité."
      onRetry={() => refetch()}
    />
  );
  if (!summary) return null;

  return (
    <div className={cn("space-y-6", className)}>
      {/* KPI cards */}
      <KPIGrid cols={4}>
        <KPICard
          label="Expirés"
          value={summary.expired_count}
          icon={AlertTriangle}
          iconColor={
            summary.expired_count > 0
              ? "bg-error-light text-error"
              : "bg-neutral-100 text-neutral-400"
          }
          href={`/compliance?status=expired&org=${orgId}`}
        />
        <KPICard
          label="Expirent dans 30j"
          value={summary.expiring_30_count}
          icon={AlertTriangle}
          iconColor={
            summary.expiring_30_count > 0
              ? "bg-warning-light text-warning"
              : "bg-neutral-100 text-neutral-400"
          }
        />
        <KPICard
          label="Expirent dans 60j"
          value={summary.expiring_60_count}
          icon={Clock}
          iconColor="bg-brand-100 text-brand-600"
        />
        <KPICard
          label="Expirent dans 90j"
          value={summary.expiring_90_count}
          icon={Clock}
          iconColor="bg-neutral-100 text-neutral-500"
        />
      </KPIGrid>

      {/* All-clear */}
      {summary.total_at_risk === 0 && (
        <div className="flex items-center gap-3 rounded-lg bg-success-light px-4 py-3">
          <CheckCircle2 className="h-5 w-5 text-success flex-shrink-0" aria-hidden />
          <div>
            <p className="text-sm font-semibold text-success-dark">
              Conformité à jour
            </p>
            <p className="text-xs text-success-dark/80 mt-0.5">
              Aucun document expiré ou expirant dans les 90 prochains jours.
            </p>
          </div>
        </div>
      )}

      {/* Urgency buckets */}
      {summary.total_at_risk > 0 && (
        <div className="grid gap-6 md:grid-cols-2">
          <ExpirySection
            title="Expirés"
            items={summary.expired}
            urgency="expired"
            orgId={orgId}
          />
          <ExpirySection
            title="Expirent dans 30 jours"
            items={summary.expiring_30}
            urgency="critical"
            orgId={orgId}
          />
          <ExpirySection
            title="Expirent dans 31–60 jours"
            items={summary.expiring_60}
            urgency="warning"
            orgId={orgId}
          />
          <ExpirySection
            title="Expirent dans 61–90 jours"
            items={summary.expiring_90}
            urgency="warning"
            orgId={orgId}
          />
        </div>
      )}
    </div>
  );
}
