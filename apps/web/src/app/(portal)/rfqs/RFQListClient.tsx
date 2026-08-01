"use client";
/**
 * RFQListClient — customer RFQ list with status filter + pagination.
 */
import { useSearchParams, useRouter, usePathname } from "next/navigation";
import { FileText, Plus } from "lucide-react";
import { PageHeader } from "@/components/ui/PageHeader";
import { DataTable, type Column } from "@/components/ui/DataTable";
import { Pagination } from "@/components/ui/Pagination";
import { FilterBar } from "@/components/ui/FilterBar";
import { StatusBadge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { EmptyListState } from "@/components/ui/StateViews";
import { formatDate } from "@/lib/utils";
import { RFQ_STATUS_LABELS, DEFAULT_PAGE_SIZE } from "@/lib/constants";
import { useRFQs } from "@/features/rfq/hooks/useRFQData";
import { useAuth } from "@/lib/auth/auth-context";
import type { RFQ } from "@/types";

type RFQRow = RFQ & Record<string, unknown>;

const COLUMNS: Column<RFQRow>[] = [
  {
    key: "reference_number",
    header: "Référence",
    cell: (row) => (
      <code className="font-mono text-xs text-neutral-700">
        {row.reference_number}
      </code>
    ),
    width: "w-44",
  },
  {
    key: "subject",
    header: "Objet",
    cell: (row) => (
      <p className="truncate max-w-[260px] text-sm font-medium text-neutral-900">
        {row.subject}
      </p>
    ),
  },
  {
    key: "status",
    header: "Statut",
    cell: (row) => <StatusBadge status={row.status} type="rfq" />,
    width: "w-36",
  },
  {
    key: "submitted_at",
    header: "Soumis le",
    cell: (row) => (
      <span className="text-xs text-neutral-500">
        {row.submitted_at ? formatDate(row.submitted_at) : "—"}
      </span>
    ),
    hideOn: "sm",
    width: "w-28",
  },
  {
    key: "created_at",
    header: "Créé le",
    cell: (row) => (
      <span className="text-xs text-neutral-500">
        {formatDate(row.created_at)}
      </span>
    ),
    hideOn: "md",
    width: "w-28",
  },
];

const STATUS_OPTIONS = Object.entries(RFQ_STATUS_LABELS).map(([value, label]) => ({
  value,
  label,
}));

export function RFQListClient() {
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const { can } = useAuth();

  const page     = Math.max(1, Number(searchParams.get("page") ?? 1));
  const pageSize = DEFAULT_PAGE_SIZE;
  const status   = searchParams.get("status") ?? undefined;
  const q        = searchParams.get("q") ?? "";

  const { data, isLoading, error } = useRFQs({
    page,
    page_size: pageSize,
    status,
  });

  const rfqs  = (data?.items ?? []) as RFQRow[];
  const total = data?.total ?? 0;

  const updateParams = (updates: Record<string, string | undefined>) => {
    const params = new URLSearchParams(searchParams.toString());
    Object.entries(updates).forEach(([k, v]) => {
      if (v) params.set(k, v);
      else params.delete(k);
    });
    params.delete("page");
    router.push(`${pathname}?${params.toString()}`);
  };

  return (
    <div>
      <PageHeader
        title="Mes demandes de devis"
        subtitle="Suivez vos demandes et leur avancement"
        actions={
          can("rfq:create") && (
            <Button onClick={() => router.push("/rfqs/new")}>
              <Plus className="h-4 w-4" aria-hidden />
              Nouvelle demande
            </Button>
          )
        }
      />

      <div className="mb-5">
        <FilterBar
          search={q}
          onSearchChange={(v) => updateParams({ q: v || undefined })}
          searchPlaceholder="Rechercher par référence, objet…"
          filters={[
            {
              key: "status",
              label: "Statut",
              value: status,
              options: STATUS_OPTIONS,
              onChange: (v) => updateParams({ status: v }),
              placeholder: "Tous les statuts",
            },
          ]}
          onClearAll={() => router.push(pathname)}
          actions={
            can("rfq:create") && (
              <Button
                size="sm"
                onClick={() => router.push("/rfqs/new")}
                className="sm:hidden"
              >
                <Plus className="h-4 w-4" aria-hidden />
              </Button>
            )
          }
        />
      </div>

      {!isLoading && !error && rfqs.length === 0 ? (
        <EmptyListState
          icon={FileText}
          title="Aucune demande"
          description={
            status
              ? `Aucune demande avec le statut "${RFQ_STATUS_LABELS[status] ?? status}".`
              : "Commencez par créer votre première demande de devis."
          }
          action={
            can("rfq:create")
              ? { label: "Nouvelle demande", onClick: () => router.push("/rfqs/new") }
              : undefined
          }
        />
      ) : (
        <>
          <DataTable
            columns={COLUMNS}
            data={rfqs}
            loading={isLoading}
            error={error ? "Impossible de charger les demandes." : undefined}
            onRowClick={(row) => router.push(`/rfqs/${row.id}`)}
            caption="Liste des demandes de devis"
          />
          {!isLoading && total > pageSize && (
            <div className="mt-4">
              <Pagination
                page={page}
                pageSize={pageSize}
                total={total}
                onPageChange={(p) => updateParams({ page: String(p) })}
              />
            </div>
          )}
        </>
      )}
    </div>
  );
}
