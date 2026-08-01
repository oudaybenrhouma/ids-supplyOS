"use client";
/**
 * QuoteListClient — customer quote list with status filter.
 * Highlights quotes requiring action (status=sent).
 */
import { useSearchParams, useRouter, usePathname } from "next/navigation";
import { Receipt, ChevronRight } from "lucide-react";
import { PageHeader } from "@/components/ui/PageHeader";
import { DataTable, type Column } from "@/components/ui/DataTable";
import { Pagination } from "@/components/ui/Pagination";
import { FilterBar } from "@/components/ui/FilterBar";
import { StatusBadge, Badge } from "@/components/ui/Badge";
import { EmptyListState } from "@/components/ui/StateViews";
import { formatCurrency, formatDate } from "@/lib/utils";
import { QUOTE_STATUS_LABELS, DEFAULT_PAGE_SIZE } from "@/lib/constants";
import { useQuotes } from "@/features/quotes/hooks/useQuoteData";
import type { QuotePublic } from "@/types/quote";

type QuoteRow = QuotePublic & Record<string, unknown>;

const STATUS_OPTIONS = Object.entries(QUOTE_STATUS_LABELS).map(([v, l]) => ({
  value: v,
  label: l,
}));

const COLUMNS: Column<QuoteRow>[] = [
  {
    key: "reference_number",
    header: "Référence",
    cell: (row) => (
      <code className="font-mono text-xs text-neutral-700">
        {row.reference_number}
      </code>
    ),
    width: "w-40",
  },
  {
    key: "status",
    header: "Statut",
    cell: (row) => (
      <div className="flex items-center gap-2">
        <StatusBadge status={row.status} type="quote" />
        {row.status === "sent" && (
          <Badge variant="accent" className="text-[10px]">Action requise</Badge>
        )}
      </div>
    ),
    width: "w-52",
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
    key: "expires_at",
    header: "Expire le",
    cell: (row) =>
      row.expires_at ? (
        <span
          className={
            row.status === "sent"
              ? "text-xs font-medium text-warning-dark"
              : "text-xs text-neutral-500"
          }
        >
          {formatDate(row.expires_at)}
        </span>
      ) : (
        <span className="text-xs text-neutral-400">—</span>
      ),
    hideOn: "sm",
    width: "w-28",
  },
  {
    key: "sent_at",
    header: "Envoyé le",
    cell: (row) => (
      <span className="text-xs text-neutral-500">
        {row.sent_at ? formatDate(row.sent_at) : "—"}
      </span>
    ),
    hideOn: "md",
    width: "w-28",
  },
];

export function QuoteListClient() {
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
    if (value) params.set(key, value);
    else params.delete(key);
    params.delete("page");
    router.push(`${pathname}?${params.toString()}`);
  };

  // Sort: sent (action required) first
  const sorted = [...quotes].sort((a, b) => {
    if (a.status === "sent" && b.status !== "sent") return -1;
    if (b.status === "sent" && a.status !== "sent") return 1;
    return 0;
  });

  return (
    <div>
      <PageHeader
        title="Mes devis"
        subtitle="Consultez et validez les devis envoyés par IDS"
      />

      <div className="mb-5">
        <FilterBar
          filters={[
            {
              key: "status",
              label: "Statut",
              value: status,
              options: STATUS_OPTIONS,
              onChange: (v) => updateParam("status", v),
              placeholder: "Tous les statuts",
            },
          ]}
          onClearAll={() => router.push(pathname)}
        />
      </div>

      {!isLoading && !error && quotes.length === 0 ? (
        <EmptyListState
          icon={Receipt}
          title="Aucun devis"
          description={
            status
              ? `Aucun devis avec le statut "${QUOTE_STATUS_LABELS[status] ?? status}".`
              : "IDS vous enverra un devis après traitement de vos demandes."
          }
          action={{
            label: "Voir mes demandes",
            onClick: () => router.push("/rfqs"),
          }}
        />
      ) : (
        <>
          <DataTable
            columns={COLUMNS}
            data={sorted}
            loading={isLoading}
            error={error ? "Impossible de charger les devis." : undefined}
            onRowClick={(row) => router.push(`/quotes/${row.id}`)}
            caption="Liste des devis"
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
