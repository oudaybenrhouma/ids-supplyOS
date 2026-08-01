"use client";
/**
 * IDSRecentOrdersPanel — recent orders for IDS dashboard.
 * Shows active orders (pending, confirmed, in transit).
 */
import { useRouter } from "next/navigation";
import { ShoppingCart } from "lucide-react";
import { cn, formatCurrency, formatDate } from "@/lib/utils";
import { SectionTitle } from "@/components/ui/PageHeader";
import { Button } from "@/components/ui/Button";
import { StatusBadge } from "@/components/ui/Badge";
import { LoadingState, ErrorState, EmptyListState } from "@/components/ui/StateViews";
import { useIDSRecentOrders } from "../hooks/useIDSDashboard";

interface IDSRecentOrdersPanelProps {
  statusFilter?: string;
  className?: string;
}

export function IDSRecentOrdersPanel({
  statusFilter,
  className,
}: IDSRecentOrdersPanelProps) {
  const router = useRouter();
  const { data, isLoading, error, refetch } = useIDSRecentOrders({
    status: statusFilter,
  });

  const orders = data?.items ?? [];

  return (
    <div className={cn("card p-4", className)}>
      <div className="flex items-center justify-between mb-3">
        <SectionTitle className="mb-0">Commandes récentes</SectionTitle>
        <Button variant="ghost" size="sm" onClick={() => router.push("/orders")}>
          Tout voir →
        </Button>
      </div>

      {isLoading && <LoadingState message="Chargement…" />}
      {error && (
        <ErrorState
          message="Impossible de charger les commandes."
          onRetry={() => refetch()}
        />
      )}
      {!isLoading && !error && orders.length === 0 && (
        <EmptyListState
          icon={ShoppingCart}
          title="Aucune commande"
          description="Aucune commande récente."
        />
      )}
      {!isLoading && !error && orders.length > 0 && (
        <div className="space-y-2">
          {orders.map((o) => (
            <button
              key={o.id}
              type="button"
              onClick={() => router.push(`/orders/${o.id}`)}
              className={cn(
                "flex w-full items-center gap-3 rounded-md border border-neutral-100 px-3 py-2.5 text-left",
                "transition-colors duration-150 hover:bg-neutral-50",
              )}
            >
              <ShoppingCart className="h-4 w-4 flex-shrink-0 text-neutral-400" aria-hidden />
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-2">
                  <p className="text-sm font-medium text-neutral-900 truncate max-w-[160px]">
                    {o.reference_number}
                  </p>
                  <StatusBadge status={o.status} type="order" />
                </div>
                <p className="text-xs text-neutral-500 mt-0.5">
                  {formatDate(o.created_at)}
                </p>
              </div>
              <span className="text-sm font-semibold text-neutral-900 tabular-nums flex-shrink-0">
                {formatCurrency(o.total, o.currency)}
              </span>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
