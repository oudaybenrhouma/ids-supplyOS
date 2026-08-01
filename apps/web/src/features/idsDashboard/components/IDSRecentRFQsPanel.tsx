"use client";
/**
 * IDSRecentRFQsPanel — recent RFQ work queue for IDS dashboard.
 * Shows unassigned + in-review RFQs — the IDS sales team's action items.
 * Filterable by status.
 */
import { useRouter } from "next/navigation";
import { FileText, AlertCircle } from "lucide-react";
import { cn } from "@/lib/utils";
import { formatDate } from "@/lib/utils";
import { SectionTitle } from "@/components/ui/PageHeader";
import { Button } from "@/components/ui/Button";
import { StatusBadge, Badge } from "@/components/ui/Badge";
import { LoadingState, ErrorState, EmptyListState } from "@/components/ui/StateViews";
import { useIDSRecentRFQs } from "../hooks/useIDSDashboard";
import type { RFQ } from "@/types";

interface IDSRecentRFQsPanelProps {
  statusFilter?: string;
  className?: string;
}

export function IDSRecentRFQsPanel({
  statusFilter,
  className,
}: IDSRecentRFQsPanelProps) {
  const router = useRouter();
  const { data, isLoading, error, refetch } = useIDSRecentRFQs({
    status: statusFilter,
  });

  const rfqs = data?.items ?? [];

  return (
    <div className={cn("card p-4", className)}>
      <div className="flex items-center justify-between mb-3">
        <SectionTitle className="mb-0">Demandes récentes</SectionTitle>
        <Button
          variant="ghost"
          size="sm"
          onClick={() => router.push("/rfqs")}
        >
          Tout voir →
        </Button>
      </div>

      {isLoading && <LoadingState message="Chargement…" />}
      {error && (
        <ErrorState
          message="Impossible de charger les demandes."
          onRetry={() => refetch()}
        />
      )}
      {!isLoading && !error && rfqs.length === 0 && (
        <EmptyListState
          icon={FileText}
          title="Aucune demande"
          description="La file de travail est vide."
        />
      )}
      {!isLoading && !error && rfqs.length > 0 && (
        <div className="space-y-2">
          {rfqs.map((rfq) => {
            const isUnassigned = !rfq.assigned_to && rfq.status !== "draft";
            return (
              <button
                key={rfq.id}
                type="button"
                onClick={() => router.push(`/rfqs/${rfq.id}`)}
                className={cn(
                  "flex w-full items-start gap-3 rounded-md border-l-4 px-3 py-2.5 text-left",
                  "transition-colors duration-150 hover:bg-neutral-50",
                  isUnassigned
                    ? "border-l-accent-500 bg-orange-50/40"
                    : "border-l-neutral-200 bg-white border-y border-r border-neutral-100",
                )}
              >
                <FileText
                  className={cn(
                    "mt-0.5 h-4 w-4 flex-shrink-0",
                    isUnassigned ? "text-accent-500" : "text-neutral-400",
                  )}
                  aria-hidden
                />
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <p className="text-sm font-medium text-neutral-900 truncate max-w-[160px]">
                      {rfq.reference_number}
                    </p>
                    <StatusBadge status={rfq.status} type="rfq" />
                    {isUnassigned && (
                      <Badge variant="accent" className="text-[10px]">
                        Non assigné
                      </Badge>
                    )}
                  </div>
                  <p className="text-xs text-neutral-500 mt-0.5 truncate">
                    {rfq.subject}
                  </p>
                </div>
                <span className="text-[11px] text-neutral-400 flex-shrink-0">
                  {rfq.submitted_at ? formatDate(rfq.submitted_at) : "—"}
                </span>
              </button>
            );
          })}
        </div>
      )}
    </div>
  );
}
