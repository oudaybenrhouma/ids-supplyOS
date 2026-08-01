"use client";
/**
 * RecentRFQs — shows the 5 most recent RFQs for the customer.
 * Links to the full list and to each RFQ's detail page.
 * Uses DataTable with a compact column set.
 */
import { useRouter } from "next/navigation";
import { FileText } from "lucide-react";
import { DataTable, type Column } from "@/components/ui/DataTable";
import { StatusBadge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { SectionTitle } from "@/components/ui/PageHeader";
import { EmptyListState } from "@/components/ui/StateViews";
import { formatDate } from "@/lib/utils";
import type { RFQ } from "@/types";
import { useDashboardData } from "../hooks/useDashboardData";

const COLUMNS: Column<RFQ & Record<string, unknown>>[] = [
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
    key: "subject",
    header: "Objet",
    cell: (row) => (
      <span className="truncate max-w-[200px] block" title={row.subject}>
        {row.subject}
      </span>
    ),
    hideOn: "sm",
  },
  {
    key: "status",
    header: "Statut",
    cell: (row) => <StatusBadge status={row.status} type="rfq" />,
  },
  {
    key: "created_at",
    header: "Date",
    cell: (row) => (
      <span className="text-xs text-neutral-500">
        {formatDate(row.created_at)}
      </span>
    ),
    hideOn: "sm",
  },
];

export function RecentRFQs() {
  const router = useRouter();
  const { rfqsQuery } = useDashboardData();
  const data = rfqsQuery.data?.items ?? [];

  return (
    <div>
      <div className="flex items-center justify-between mb-3">
        <SectionTitle className="mb-0">Mes dernières demandes</SectionTitle>
        <Button
          variant="ghost"
          size="sm"
          onClick={() => router.push("/rfqs")}
        >
          Tout voir →
        </Button>
      </div>

      {!rfqsQuery.isLoading && !rfqsQuery.error && data.length === 0 ? (
        <div className="card">
          <EmptyListState
            icon={FileText}
            title="Aucune demande"
            description="Soumettez votre première demande de devis pour commencer."
            action={{
              label: "Nouvelle demande",
              onClick: () => router.push("/rfqs/new"),
            }}
          />
        </div>
      ) : (
        <DataTable
          columns={COLUMNS}
          data={data as (RFQ & Record<string, unknown>)[]}
          loading={rfqsQuery.isLoading}
          error={
            rfqsQuery.error
              ? "Impossible de charger les demandes."
              : undefined
          }
          onRowClick={(row) => router.push(`/rfqs/${row.id}`)}
          caption="Dernières demandes de devis"
          emptyState={{
            title: "Aucune demande",
            description: "Aucune demande pour le moment.",
          }}
        />
      )}
    </div>
  );
}
