"use client";
/**
 * ComplianceAlerts — shows compliance items expiring soon or already expired.
 * Only rendered for roles with compliance:read permission.
 * Uses the ExpirySummary from /compliance/expiry.
 */
import { useRouter } from "next/navigation";
import { ShieldCheck, AlertTriangle, Clock } from "lucide-react";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { SectionTitle } from "@/components/ui/PageHeader";
import { EmptyListState, LoadingState, ErrorState } from "@/components/ui/StateViews";
import { formatDateOnly } from "@/lib/utils";
import type { ComplianceItem } from "@/lib/api/endpoints/compliance";
import { useDashboardData } from "../hooks/useDashboardData";

interface ComplianceRowProps {
  item: ComplianceItem;
  urgency: "expired" | "critical" | "warning";
  onClick: () => void;
}

function ComplianceRow({ item, urgency, onClick }: ComplianceRowProps) {
  const colors = {
    expired: "border-l-error bg-error-light",
    critical: "border-l-warning bg-warning-light",
    warning: "border-l-brand-300 bg-brand-50",
  };
  const icons = {
    expired: <AlertTriangle className="h-4 w-4 text-error flex-shrink-0" aria-hidden />,
    critical: <Clock className="h-4 w-4 text-warning flex-shrink-0" aria-hidden />,
    warning: <Clock className="h-4 w-4 text-brand-500 flex-shrink-0" aria-hidden />,
  };
  const labels = {
    expired: "Expiré",
    critical: `${item.days_until_expiry}j`,
    warning: `${item.days_until_expiry}j`,
  };
  const badgeVariants = {
    expired: "error" as const,
    critical: "warning" as const,
    warning: "primary" as const,
  };

  return (
    <button
      type="button"
      onClick={onClick}
      className={cn(
        "flex w-full items-start gap-3 rounded-md border-l-4 p-3 text-left",
        "transition-opacity hover:opacity-80",
        colors[urgency],
      )}
    >
      {icons[urgency]}
      <div className="min-w-0 flex-1">
        <p className="text-sm font-medium text-neutral-900 truncate">
          {item.title}
        </p>
        <p className="text-xs text-neutral-500 mt-0.5">
          {item.requirement_type}
          {item.expiry_date && (
            <> · Expire le {formatDateOnly(item.expiry_date)}</>
          )}
        </p>
      </div>
      <Badge variant={badgeVariants[urgency]} className="flex-shrink-0 text-[10px]">
        {labels[urgency]}
      </Badge>
    </button>
  );
}

export function ComplianceAlerts() {
  const router = useRouter();
  const { complianceQuery } = useDashboardData();

  if (complianceQuery.isLoading) {
    return (
      <div>
        <SectionTitle>Alertes conformité</SectionTitle>
        <LoadingState message="Chargement des alertes…" />
      </div>
    );
  }

  if (complianceQuery.error) {
    return (
      <div>
        <SectionTitle>Alertes conformité</SectionTitle>
        <ErrorState
          message="Impossible de charger les alertes conformité."
          onRetry={() => complianceQuery.refetch()}
        />
      </div>
    );
  }

  const summary = complianceQuery.data;
  if (!summary) return null;

  const totalAtRisk = summary.total_at_risk;

  // Combine expired + expiring_30 for the alert list (most urgent)
  const alertItems: Array<{ item: ComplianceItem; urgency: "expired" | "critical" | "warning" }> = [
    ...summary.expired.map((item) => ({
      item,
      urgency: "expired" as const,
    })),
    ...summary.expiring_30.map((item) => ({
      item,
      urgency: "critical" as const,
    })),
    ...summary.expiring_60.slice(0, 3).map((item) => ({
      item,
      urgency: "warning" as const,
    })),
  ].slice(0, 6);

  return (
    <div>
      <div className="flex items-center justify-between mb-3">
        <SectionTitle className="mb-0">Alertes conformité</SectionTitle>
        <Button
          variant="ghost"
          size="sm"
          onClick={() => router.push("/compliance")}
        >
          Tout voir →
        </Button>
      </div>

      {totalAtRisk === 0 ? (
        <div className="card">
          <EmptyListState
            icon={ShieldCheck}
            title="Conformité à jour"
            description="Aucun document expiré ou expirant dans les 30 prochains jours."
          />
        </div>
      ) : (
        <div className="card p-3 flex flex-col gap-2">
          {/* Summary row */}
          <div className="flex flex-wrap gap-2 mb-1">
            {summary.expired_count > 0 && (
              <Badge variant="error" dot>
                {summary.expired_count} expiré{summary.expired_count > 1 ? "s" : ""}
              </Badge>
            )}
            {summary.expiring_30_count > 0 && (
              <Badge variant="warning" dot>
                {summary.expiring_30_count} expire dans 30j
              </Badge>
            )}
            {summary.expiring_60_count > 0 && (
              <Badge variant="primary" dot>
                {summary.expiring_60_count} expire dans 60j
              </Badge>
            )}
          </div>

          {/* Alert items */}
          {alertItems.map(({ item, urgency }) => (
            <ComplianceRow
              key={item.id}
              item={item}
              urgency={urgency}
              onClick={() => router.push(`/compliance?item=${item.id}`)}
            />
          ))}

          {totalAtRisk > alertItems.length && (
            <Button
              variant="ghost"
              size="sm"
              className="self-start text-neutral-500"
              onClick={() => router.push("/compliance")}
            >
              + {totalAtRisk - alertItems.length} autres
            </Button>
          )}
        </div>
      )}
    </div>
  );
}
