"use client";
/**
 * AdminQuotesClient — IDS internal quote list with all statuses.
 */
import { useSearchParams, useRouter, usePathname } from "next/navigation";
import { Receipt, Plus } from "lucide-react";
import { PageHeader } from "@/components/ui/PageHeader";
import { DataTable, type Column } from "@/components/ui/DataTable";
import { Pagination } from "@/components/ui/Pagination";
import { FilterBar } from "@/components/ui/FilterBar";
import { StatusBadge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { EmptyListState } from "@/components/ui/StateViews";
import { formatCurrency, formatDate } from "@/lib/utils";
import { QUOTE_STATUS_LABELS, DEFAULT_PAGE_SIZE } from "@/lib/constants";
import { useQuotes } from "@/features/quotes/hooks/useQuoteData";
import { PermissionGate } from "@/components/ui/PermissionGate";
import type { QuotePublic } from "@/types/quote";

type QuoteRow = QuotePublic & Record<string, unknown>;

const COLUMNS: Column<QuoteRow>[] = [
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
    cell: (row) => <StatusBadge status={row.status} type="quote" />,
    width: "w-48",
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
    key: "rfq_id",
    header: "Lié à RFQ",
    hideOn: "md",
    cell: (row) =>
      row.rfq_id ? (
        <code className="font-mono text-xs text-neutral-500">{String(row.rfq_id).slice(0, 8)}…</code>
      ) : (
        <span className="text-xs text-neutral-400">—</span>
      ),
    width: "w-28",
  },
  {
    key: "sent_at",
    header: "Envoyé",
    cell: (row) => (
      <span className="text-xs text-neutral-500">
        {row.sent_at ? formatDate(row.sent_at) : "—"}
      </span>
    ),
    hideOn: "sm",
    width: "w-28",
  },
];

export function AdminQuotesClient() {
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();

  const page   = Math.max(1, Number(searchParams.get("page") ?? 1));
  const status = searchParams.get("status") ?? undefined;

  const { data, isLoading, error } = useQuotes({ page, page_size: DEFAULT_PAGE_SIZE, status });
  const quotes = (data?.items ?? []) as QuoteRow[];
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
        title="Gestion des devis"
        subtitle="Tous les devis IDS (brouillons, approbation, envoyés…)"
        actions={
          <PermissionGate permission="quote:create">
            <Button onClick={() => router.push("/admin/quotes/new")}>
              <Plus className="h-4 w-4" aria-hidden />
              Nouveau devis
            </Button>
          </PermissionGate>
        }
      />

      <div className="mb-5">
        <FilterBar
          filters={[
            {
              key: "status",
              label: "Statut",
              value: status,
              options: Object.entries(QUOTE_STATUS_LABELS).map(([v, l]) => ({ value: v, label: l })),
              onChange: (v) => updateParam("status", v),
              placeholder: "Tous les statuts",
            },
          ]}
          onClearAll={() => router.push(pathname)}
        />
      </div>

      {!isLoading && !error && quotes.length === 0 ? (
        <EmptyListState icon={Receipt} title="Aucun devis" description="Créez le premier devis." />
      ) : (
        <>
          <DataTable
            columns={COLUMNS}
            data={quotes}
            loading={isLoading}
            error={error ? "Impossible de charger les devis." : undefined}
            onRowClick={(row) => router.push(`/admin/quotes/${row.id}`)}
            caption="Gestion des devis"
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
