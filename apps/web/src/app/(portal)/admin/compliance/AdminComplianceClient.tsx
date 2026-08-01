"use client";
/**
 * AdminComplianceClient — IDS internal compliance management.
 * Can browse all customer organizations' compliance items (with org filter).
 * Can archive items and view all statuses.
 */
import { useSearchParams, useRouter, usePathname } from "next/navigation";
import { ShieldCheck } from "lucide-react";
import { PageHeader } from "@/components/ui/PageHeader";
import { DataTable, type Column } from "@/components/ui/DataTable";
import { Pagination } from "@/components/ui/Pagination";
import { FilterBar } from "@/components/ui/FilterBar";
import { EmptyListState } from "@/components/ui/StateViews";
import { formatDateOnly } from "@/lib/utils";
import { DEFAULT_PAGE_SIZE } from "@/lib/constants";
import { ComplianceStatusBadge, ExpiryBadge } from "@/features/compliance/components/ComplianceStatusBadge";
import { useComplianceItems } from "@/features/compliance/hooks/useComplianceData";
import { COMPLIANCE_STATUS_LABELS } from "@/types/compliance";
import type { ComplianceItem } from "@/types/compliance";

type ItemRow = ComplianceItem & Record<string, unknown>;

const STATUS_OPTIONS = Object.entries(COMPLIANCE_STATUS_LABELS).map(([v, l]) => ({
  value: v,
  label: l,
}));

const COLUMNS: Column<ItemRow>[] = [
  {
    key: "title",
    header: "Élément",
    cell: (row) => (
      <div>
        <p className="font-medium text-neutral-900 truncate max-w-[200px]">{row.title}</p>
        <p className="text-xs text-neutral-500">{row.requirement_type}</p>
      </div>
    ),
  },
  {
    key: "organization_id",
    header: "Organisation",
    hideOn: "md",
    cell: (row) => (
      <code className="font-mono text-xs text-neutral-500">
        {String(row.organization_id).slice(0, 8)}…
      </code>
    ),
    width: "w-32",
  },
  {
    key: "status",
    header: "Statut",
    cell: (row) => <ComplianceStatusBadge status={row.status} size="sm" />,
    width: "w-32",
  },
  {
    key: "expiry_date",
    header: "Expiration",
    cell: (row) => (
      <div className="flex items-center gap-2">
        <span className="text-xs text-neutral-500">
          {row.expiry_date ? formatDateOnly(row.expiry_date) : "—"}
        </span>
        {row.days_until_expiry !== null && (
          <ExpiryBadge
            daysUntilExpiry={row.days_until_expiry}
            expiryDate={row.expiry_date}
          />
        )}
      </div>
    ),
    hideOn: "sm",
    width: "w-40",
  },
  {
    key: "has_document",
    header: "Doc",
    cell: (row) => (
      <span className={row.has_document ? "text-xs text-success" : "text-xs text-neutral-400"}>
        {row.has_document ? "✓" : "✗"}
      </span>
    ),
    width: "w-16",
  },
];

export function AdminComplianceClient() {
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();

  const page   = Math.max(1, Number(searchParams.get("page") ?? 1));
  const status = searchParams.get("status") ?? undefined;
  const orgId  = searchParams.get("org") ?? "";

  // For admin: org filter may be blank — show all if IDS internal
  const { data, isLoading, error } = useComplianceItems({
    organization_id: orgId || "all",
    page,
    page_size: DEFAULT_PAGE_SIZE,
    status,
  });

  const items = (data?.items ?? []) as ItemRow[];
  const total = data?.total ?? 0;

  const updateParam = (key: string, value: string | undefined) => {
    const params = new URLSearchParams(searchParams.toString());
    if (value) params.set(key, value); else params.delete(key);
    params.delete("page");
    router.push(`${pathname}?${params.toString()}`);
  };

  return (
    <div>
      <PageHeader
        title="Gestion conformité"
        subtitle="Supervision des éléments de conformité clients"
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

      {!isLoading && !error && items.length === 0 ? (
        <EmptyListState
          icon={ShieldCheck}
          title="Aucun élément de conformité"
          description="Les éléments de conformité des clients apparaîtront ici."
        />
      ) : (
        <>
          <DataTable
            columns={COLUMNS}
            data={items}
            loading={isLoading}
            error={error ? "Impossible de charger les données." : undefined}
            onRowClick={(row) =>
              router.push(`/compliance/${row.id}?org=${row.organization_id}`)
            }
            caption="Éléments de conformité — vue admin"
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
