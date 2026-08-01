"use client";
/**
 * RecentQuotes — shows recent quotes, highlighting those requiring action (status=sent).
 * Sent quotes are displayed with an accent border to draw attention.
 */
import { useRouter } from "next/navigation";
import { Receipt, ArrowRight } from "lucide-react";
import { DataTable, type Column } from "@/components/ui/DataTable";
import { StatusBadge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { SectionTitle } from "@/components/ui/PageHeader";
import { EmptyListState } from "@/components/ui/StateViews";
import { formatCurrency, formatDate } from "@/lib/utils";
import type { QuotePublic } from "@/types/quote";
import { useDashboardData } from "../hooks/useDashboardData";

const COLUMNS: Column<QuotePublic & Record<string, unknown>>[] = [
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
    cell: (row) => <StatusBadge status={row.status} type="quote" />,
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
    key: "expires_at",
    header: "Expire le",
    cell: (row) =>
      row.expires_at ? (
        <span
          className={
            row.status === "sent" ? "text-warning font-medium text-xs" : "text-xs text-neutral-500"
          }
        >
          {formatDate(row.expires_at)}
        </span>
      ) : (
        <span className="text-xs text-neutral-400">—</span>
      ),
    hideOn: "sm",
  },
];

export function RecentQuotes() {
  const router = useRouter();
  const { quotesQuery } = useDashboardData();
  const data = quotesQuery.data?.items ?? [];

  // Sort: sent (action required) first, then by date desc
  const sorted = [...data].sort((a, b) => {
    if (a.status === "sent" && b.status !== "sent") return -1;
    if (b.status === "sent" && a.status !== "sent") return 1;
    return new Date(b.created_at).getTime() - new Date(a.created_at).getTime();
  });

  return (
    <div>
      <div className="flex items-center justify-between mb-3">
        <SectionTitle className="mb-0">Devis récents</SectionTitle>
        <Button
          variant="ghost"
          size="sm"
          onClick={() => router.push("/quotes")}
        >
          Tout voir →
        </Button>
      </div>

      {!quotesQuery.isLoading && !quotesQuery.error && data.length === 0 ? (
        <div className="card">
          <EmptyListState
            icon={Receipt}
            title="Aucun devis"
            description="Vos devis apparaîtront ici après traitement de vos demandes."
            action={{
              label: "Voir mes demandes",
              onClick: () => router.push("/rfqs"),
            }}
          />
        </div>
      ) : (
        <DataTable
          columns={COLUMNS}
          data={sorted as (QuotePublic & Record<string, unknown>)[]}
          loading={quotesQuery.isLoading}
          error={
            quotesQuery.error
              ? "Impossible de charger les devis."
              : undefined
          }
          onRowClick={(row) => router.push(`/quotes/${row.id}`)}
          caption="Devis récents"
        />
      )}
    </div>
  );
}
