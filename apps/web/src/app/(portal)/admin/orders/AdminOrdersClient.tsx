"use client";
/**
 * AdminOrdersClient — IDS internal order management list.
 */
import { useSearchParams, useRouter, usePathname } from "next/navigation";
import { ShoppingCart, Truck } from "lucide-react";
import { PageHeader } from "@/components/ui/PageHeader";
import { DataTable, type Column } from "@/components/ui/DataTable";
import { Pagination } from "@/components/ui/Pagination";
import { FilterBar } from "@/components/ui/FilterBar";
import { StatusBadge } from "@/components/ui/Badge";
import { EmptyListState } from "@/components/ui/StateViews";
import { formatCurrency, formatDate } from "@/lib/utils";
import { ORDER_STATUS_LABELS, DEFAULT_PAGE_SIZE } from "@/lib/constants";
import { useOrders } from "@/features/quotes/hooks/useQuoteData";
import type { Order } from "@/types";

type OrderRow = Order & Record<string, unknown>;

const COLUMNS: Column<OrderRow>[] = [
  {
    key: "reference_number",
    header: "Référence",
    cell: (row) => (
      <code className="font-mono text-xs text-neutral-700">{row.reference_number}</code>
    ),
    width: "w-40",
  },
  {
    key: "status",
    header: "Statut",
    cell: (row) => <StatusBadge status={row.status} type="order" />,
    width: "w-40",
  },
  {
    key: "total",
    header: "Total TTC",
    align: "right",
    cell: (row) => (
      <span className="font-mono text-sm font-semibold tabular-nums">
        {formatCurrency(row.total, row.currency)}
      </span>
    ),
    width: "w-36",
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
    width: "w-32",
  },
  {
    key: "created_at",
    header: "Créé le",
    cell: (row) => (
      <span className="text-xs text-neutral-500">{formatDate(row.created_at)}</span>
    ),
    hideOn: "sm",
    width: "w-28",
  },
];

export function AdminOrdersClient() {
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();

  const page   = Math.max(1, Number(searchParams.get("page") ?? 1));
  const status = searchParams.get("status") ?? undefined;

  const { data, isLoading, error } = useOrders({ page, page_size: DEFAULT_PAGE_SIZE, status });
  const orders = (data?.items ?? []) as OrderRow[];
  const total  = data?.total ?? 0;

  const updateParam = (key: string, value: string | undefined) => {
    const params = new URLSearchParams(searchParams.toString());
    if (value) params.set(key, value); else params.delete(key);
    params.delete("page");
    router.push(`${pathname}?${params.toString()}`);
  };

  return (
    <div>
      <PageHeader
        title="Gestion des commandes"
        subtitle="Toutes les commandes clients"
      />

      <div className="mb-5">
        <FilterBar
          filters={[
            {
              key: "status",
              label: "Statut",
              value: status,
              options: Object.entries(ORDER_STATUS_LABELS).map(([v, l]) => ({ value: v, label: l })),
              onChange: (v) => updateParam("status", v),
              placeholder: "Tous les statuts",
            },
          ]}
          onClearAll={() => router.push(pathname)}
        />
      </div>

      {!isLoading && !error && orders.length === 0 ? (
        <EmptyListState icon={ShoppingCart} title="Aucune commande" description="Les commandes apparaîtront ici après acceptation d'un devis." />
      ) : (
        <>
          <DataTable
            columns={COLUMNS}
            data={orders}
            loading={isLoading}
            error={error ? "Impossible de charger les commandes." : undefined}
            onRowClick={(row) => router.push(`/orders/${row.id}`)}
            caption="Gestion des commandes"
          />
          {!isLoading && total > DEFAULT_PAGE_SIZE && (
            <div className="mt-4">
              <Pagination
                page={page}
                pageSize={DEFAULT_PAGE_SIZE}
                total={total}
                onPageChange={(p) => updateParam("page", String(p))}
              />
            </div>
          )}
        </>
      )}
    </div>
  );
}
