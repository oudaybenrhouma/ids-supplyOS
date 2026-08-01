/**
 * RFQPipelineChart — horizontal bar chart of RFQ counts by status.
 * Pure display — no state. Data from backend aggregation.
 *
 * Uses CSS bars (no third-party chart library dependency).
 * Accessible: value labels, colour + text (never colour alone).
 */
import { cn } from "@/lib/utils";
import { SectionTitle } from "@/components/ui/PageHeader";
import { LoadingState, EmptyListState } from "@/components/ui/StateViews";
import { FileText } from "lucide-react";
import type { RFQPipelineItem } from "@/types/dashboard";

interface RFQPipelineChartProps {
  pipeline: RFQPipelineItem[];
  loading?: boolean;
  className?: string;
}

const STATUS_COLOR: Record<string, string> = {
  draft:     "bg-neutral-300",
  submitted: "bg-warning",
  in_review: "bg-brand-400",
  quoted:    "bg-brand-600",
  converted: "bg-success",
  cancelled: "bg-neutral-200",
};

const STATUS_TEXT_COLOR: Record<string, string> = {
  draft:     "text-neutral-600",
  submitted: "text-warning-dark",
  in_review: "text-brand-700",
  quoted:    "text-brand-700",
  converted: "text-success-dark",
  cancelled: "text-neutral-400",
};

export function RFQPipelineChart({
  pipeline,
  loading = false,
  className,
}: RFQPipelineChartProps) {
  if (loading) {
    return (
      <div className={cn("card p-4", className)}>
        <SectionTitle>Pipeline RFQ</SectionTitle>
        <LoadingState message="Chargement du pipeline…" />
      </div>
    );
  }

  const total = pipeline.reduce((s, r) => s + r.count, 0);
  const activeStatuses = pipeline.filter(
    (r) => !["cancelled", "draft"].includes(r.status),
  );

  return (
    <div className={cn("card p-4", className)}>
      <SectionTitle>Pipeline RFQ</SectionTitle>

      {pipeline.length === 0 || total === 0 ? (
        <EmptyListState
          icon={FileText}
          title="Aucune RFQ"
          description="Le pipeline est vide."
        />
      ) : (
        <div className="space-y-3 mt-2">
          {pipeline
            .sort((a, b) => b.count - a.count)
            .map((item) => {
              const pct = total > 0 ? Math.max(4, Math.round((item.count / total) * 100)) : 0;
              return (
                <div key={item.status} className="space-y-1">
                  <div className="flex items-center justify-between text-sm">
                    <span
                      className={cn(
                        "font-medium",
                        STATUS_TEXT_COLOR[item.status] ?? "text-neutral-700",
                      )}
                    >
                      {item.label}
                    </span>
                    <span className="font-bold tabular-nums text-neutral-900">
                      {item.count}
                    </span>
                  </div>
                  <div
                    className="h-2 w-full rounded-full bg-neutral-100 overflow-hidden"
                    role="progressbar"
                    aria-valuenow={item.count}
                    aria-valuemax={total}
                    aria-label={`${item.label}: ${item.count}`}
                  >
                    <div
                      className={cn(
                        "h-full rounded-full transition-all duration-500",
                        STATUS_COLOR[item.status] ?? "bg-neutral-300",
                      )}
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                </div>
              );
            })}

          {/* Summary line */}
          <p className="text-xs text-neutral-500 pt-1 border-t border-neutral-100">
            {activeStatuses.reduce((s, r) => s + r.count, 0)} RFQs actives sur{" "}
            <strong>{total}</strong> au total
          </p>
        </div>
      )}
    </div>
  );
}
