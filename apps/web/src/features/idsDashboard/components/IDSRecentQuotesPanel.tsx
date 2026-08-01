"use client";
/**
 * IDSRecentQuotesPanel — recent quotes panel for IDS dashboard.
 * Shows quotes requiring attention (pending_internal_approval, sent).
 * Revenue values (total) shown — IDS internal panel only.
 *
 * Security: this component must only be rendered inside IDSGate.
 * total field is from QuotePublic which IDS staff can see.
 * (gross_margin / total_cost are NOT in this component — those are QuoteInternal only.)
 */
import { useRouter } from "next/navigation";
import { Receipt } from "lucide-react";
import { cn, formatCurrency, formatDate } from "@/lib/utils";
import { SectionTitle } from "@/components/ui/PageHeader";
import { Button } from "@/components/ui/Button";
import { StatusBadge } from "@/components/ui/Badge";
import { LoadingState, ErrorState, EmptyListState } from "@/components/ui/StateViews";
import { useIDSRecentQuotes } from "../hooks/useIDSDashboard";

interface IDSRecentQuotesPanelProps {
  statusFilter?: string;
  className?: string;
}

export function IDSRecentQuotesPanel({
  statusFilter,
  className,
}: IDSRecentQuotesPanelProps) {
  const router = useRouter();
  const { data, isLoading, error, refetch } = useIDSRecentQuotes({
    status: statusFilter,
  });

  const quotes = data?.items ?? [];

  return (
    <div className={cn("card p-4", className)}>
      <div className="flex items-center justify-between mb-3">
        <SectionTitle className="mb-0">Devis récents</SectionTitle>
        <Button variant="ghost" size="sm" onClick={() => router.push("/quotes")}>
          Tout voir →
        </Button>
      </div>

      {isLoading && <LoadingState message="Chargement…" />}
      {error && (
        <ErrorState
          message="Impossible de charger les devis."
          onRetry={() => refetch()}
        />
      )}
      {!isLoading && !error && quotes.length === 0 && (
        <EmptyListState
          icon={Receipt}
          title="Aucun devis"
          description="Aucun devis récent."
        />
      )}
      {!isLoading && !error && quotes.length > 0 && (
        <div className="space-y-2">
          {quotes.map((q) => (
            <button
              key={q.id}
              type="button"
              onClick={() => router.push(`/quotes/${q.id}`)}
              className={cn(
                "flex w-full items-center gap-3 rounded-md border border-neutral-100 px-3 py-2.5 text-left",
                "transition-colors duration-150 hover:bg-neutral-50",
              )}
            >
              <Receipt className="h-4 w-4 flex-shrink-0 text-neutral-400" aria-hidden />
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-2">
                  <p className="text-sm font-medium text-neutral-900 truncate max-w-[160px]">
                    {q.reference_number}
                  </p>
                  <StatusBadge status={q.status} type="quote" />
                </div>
                <p className="text-xs text-neutral-500 mt-0.5">
                  {q.sent_at ? `Envoyé ${formatDate(q.sent_at)}` : `Créé ${formatDate(q.created_at)}`}
                </p>
              </div>
              <span className="text-sm font-semibold text-neutral-900 tabular-nums flex-shrink-0">
                {formatCurrency(q.total, q.currency)}
              </span>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
