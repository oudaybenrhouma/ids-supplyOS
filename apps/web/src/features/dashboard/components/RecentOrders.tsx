"use client";
/**
 * RecentOrders — shows recent customer orders with tracking information.
 */
import { useRouter } from "next/navigation";
import { ShoppingCart, Truck } from "lucide-react";
import { DataTable, type Column } from "@/components/ui/DataTable";
import { StatusBadge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { SectionTitle } from "@/components/ui/PageHeader";
import { EmptyListState } from "@/components/ui/StateViews";
import { formatCurrency, formatDate } from "@/lib/utils";
import type { Order } from "@/types";
import { useDashboardData } from "../hooks/useDashboardData";

const COLUMNS: Column<Order & Record<string, unknown>>[] = [
  {
    key: "reference_number",
    header: "Référence",
    cell: (row) => (
      <code className="font-mono text-xs text-neutral-700">
        {row.reference_number}
      </code>
    ),
  },
  {
    key: "status",
    header: "Statut",
    cell: (row) => <StatusBadge status={row.status} type="order" />,
  },
  {
    key: "total",
    header: "Total",
    align: "right",
    cell: (row) => (
      <span className="font-medium tabular-nums">
        {formatCurrency(row.total, row.currency)}
      </span>
    ),
    hideOn: "sm",
  },
  {
    key: "tracking_number",
    header: "Suivi",
    hideOn: "md",
    cell: (row) =>
      row.tracking_number ? (
        <div className="flex items-center gap-1 text-xs text-brand-600">
          <Truck className="h-3 w-3" aria-hidden />
          {row.tracking_number}
        </div>
      ) : (
        <span className="text-xs text-neutral-400">—</span>
      ),
  },
];

export function RecentOrders() {
  const router = useRouter();
  const { ordersQuery } = useDashboardData();
  const data = ordersQuery.data?.items ?? [];

  return (
    <div>
      <div className="flex items-center justify-between mb-3">
        <SectionTitle className="mb-0">Commandes récentes</SectionTitle>
        <Button
          variant="ghost"
          size="sm"
          onClick={() => router.push("/orders")}
        >
          Tout voir →
        </Button>
      </div>

      {!ordersQuery.isLoading && !ordersQuery.error && data.length === 0 ? (
        <div className="card">
          <EmptyListState
            icon={ShoppingCart}
            title="Aucune commande"
            description="Acceptez un devis pour créer votre première commande."
            action={{
              label: "Voir mes devis",
              onClick: () => router.push("/quotes"),
            }}
          />
        </div>
      ) : (
        <DataTable
          columns={COLUMNS}
          data={data as (Order & Record<string, unknown>)[]}
          loading={ordersQuery.isLoading}
          error={
            ordersQuery.error
              ? "Impossible de charger les commandes."
              : undefined
          }
          onRowClick={(row) => router.push(`/orders/${row.id}`)}
          caption="Commandes récentes"
        />
      )}
    </div>
  );
}
