/**
 * QuoteAgingPanel — shows open quotes bucketed by age.
 * Revenue values (total_value) are IDS-internal — gated by dashboard:internal.
 *
 * Colour coding:
 *   0-7d   → green (healthy)
 *   8-30d  → amber (watch)
 *   31-60d → orange (aging)
 *   >60d   → red (stale)
 */
import { Receipt } from "lucide-react";
import { cn } from "@/lib/utils";
import { SectionTitle } from "@/components/ui/PageHeader";
import { PermissionGate } from "@/components/ui/PermissionGate";
import { LoadingState, EmptyListState } from "@/components/ui/StateViews";
import { formatCurrency } from "@/lib/utils";
import type { QuoteAgingItem } from "@/types/dashboard";

interface QuoteAgingPanelProps {
  aging: QuoteAgingItem[];
  loading?: boolean;
  className?: string;
}

const BUCKET_COLOR: Record<string, string> = {
  "0-7d":   "bg-success",
  "8-30d":  "bg-warning",
  "31-60d": "bg-accent-500",
  ">60d":   "bg-error",
};

const BUCKET_BG: Record<string, string> = {
  "0-7d":   "bg-success-light/40 border-success/30",
  "8-30d":  "bg-warning-light/40 border-warning/30",
  "31-60d": "bg-orange-50 border-orange-200",
  ">60d":   "bg-error-light/40 border-error/30",
};

const BUCKET_TEXT: Record<string, string> = {
  "0-7d":   "text-success-dark",
  "8-30d":  "text-warning-dark",
  "31-60d": "text-orange-700",
  ">60d":   "text-error",
};

export function QuoteAgingPanel({
  aging,
  loading = false,
  className,
}: QuoteAgingPanelProps) {
  if (loading) {
    return (
      <div className={cn("card p-4", className)}>
        <SectionTitle>Vieillissement des devis</SectionTitle>
        <LoadingState message="Chargement…" />
      </div>
    );
  }

  const hasData = aging.some((b) => b.count > 0);

  return (
    <div className={cn("card p-4", className)}>
      <SectionTitle>Vieillissement des devis ouverts</SectionTitle>

      {!hasData ? (
        <EmptyListState
          icon={Receipt}
          title="Aucun devis ouvert"
          description="Tous les devis sont traités ou clôturés."
        />
      ) : (
        <div className="space-y-2 mt-2">
          {aging.map((bucket) => (
            <div
              key={bucket.bucket}
              className={cn(
                "flex items-center gap-3 rounded-md border px-4 py-3",
                BUCKET_BG[bucket.bucket] ?? "border-neutral-200 bg-white",
              )}
            >
              {/* Colour dot */}
              <div
                className={cn(
                  "h-2.5 w-2.5 flex-shrink-0 rounded-full",
                  BUCKET_COLOR[bucket.bucket] ?? "bg-neutral-300",
                )}
                aria-hidden
              />

              {/* Label + count */}
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-neutral-900">{bucket.label}</p>
              </div>

              {/* Count */}
              <span
                className={cn(
                  "text-lg font-bold tabular-nums",
                  BUCKET_TEXT[bucket.bucket] ?? "text-neutral-700",
                )}
              >
                {bucket.count}
              </span>

              {/* Value — IDS:internal only */}
              <PermissionGate permission="dashboard:internal">
                <span className="text-xs text-neutral-500 min-w-[80px] text-right">
                  {formatCurrency(bucket.total_value, "TND")}
                </span>
              </PermissionGate>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
