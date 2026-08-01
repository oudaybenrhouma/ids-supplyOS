"use client";
/**
 * AdminInventoryClient — IDS internal view of all customer inventory.
 *
 * Purpose:
 *   - Browse managed inventory locations (filtered by org UUID)
 *   - View low-stock alerts per customer org
 *   - View replenishment draft orders pending IDS review
 *
 * Tenant isolation note:
 *   IDS staff can view ANY org's inventory by entering the org UUID.
 *   Backend RBAC enforces this (IDS internal roles have inventory:manage globally).
 *
 * No IoT integration — inventory is managed manually only.
 */
import { useState } from "react";
import { useRouter, useSearchParams, usePathname } from "next/navigation";
import { MapPin, Package, RefreshCw, AlertTriangle, Filter } from "lucide-react";
import { useAuth } from "@/lib/auth/auth-context";
import { PageHeader, SectionTitle } from "@/components/ui/PageHeader";
import { Button } from "@/components/ui/Button";
import { Tabs, type TabItem } from "@/components/ui/Tabs";
import { DataTable, type Column } from "@/components/ui/DataTable";
import { Pagination } from "@/components/ui/Pagination";
import { Badge, StatusBadge } from "@/components/ui/Badge";
import { FilterBar } from "@/components/ui/FilterBar";
import { IDSGate } from "@/components/ui/PermissionGate";
import { LoadingState, ErrorState, EmptyListState } from "@/components/ui/StateViews";
import { InfoAlert } from "@/components/ui/Alert";
import { formatDate } from "@/lib/utils";
import { DEFAULT_PAGE_SIZE } from "@/lib/constants";
import {
  useInventoryLocations,
  useLowStockItems,
  useReplenishmentOrders,
  InventoryItemCard,
} from "@/features/inventory";
import {
  INVENTORY_LOCATION_STATUS_LABELS,
  REPLENISHMENT_STATUS_LABELS,
} from "@/types/inventory";
import type { InventoryLocation, ReplenishmentOrder } from "@/types/inventory";

type LocationRow = InventoryLocation & Record<string, unknown>;
type OrderRow = ReplenishmentOrder & Record<string, unknown>;
type ActiveTab = "locations" | "low-stock" | "replenishment";

const STATUS_FILTER_OPTIONS = [
  { value: "", label: "Tous les statuts" },
  ...Object.entries(INVENTORY_LOCATION_STATUS_LABELS).map(([value, label]) => ({
    value,
    label,
  })),
];

const REPL_STATUS_OPTIONS = [
  { value: "", label: "Tous les statuts" },
  ...Object.entries(REPLENISHMENT_STATUS_LABELS).map(([value, label]) => ({
    value,
    label,
  })),
];

export function AdminInventoryClient() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const pathname = usePathname();

  const [orgFilter, setOrgFilter] = useState(searchParams.get("org") ?? "");
  const [orgInput, setOrgInput] = useState(searchParams.get("org") ?? "");
  const [statusFilter, setStatusFilter] = useState(searchParams.get("status") ?? "");
  const [replStatusFilter, setReplStatusFilter] = useState(
    searchParams.get("repl_status") ?? "",
  );
  const [activeTab, setActiveTab] = useState<ActiveTab>(
    (searchParams.get("tab") as ActiveTab | null) ?? "locations",
  );

  const page = Math.max(1, Number(searchParams.get("page") ?? 1));

  function updateParams(updates: Record<string, string>) {
    const params = new URLSearchParams(searchParams.toString());
    Object.entries(updates).forEach(([k, v]) => {
      if (v) params.set(k, v);
      else params.delete(k);
    });
    params.delete("page");
    router.push(`${pathname}?${params.toString()}`);
  }

  function applyOrgFilter() {
    setOrgFilter(orgInput);
    updateParams({ org: orgInput });
  }

  function setPage(p: number) {
    const params = new URLSearchParams(searchParams.toString());
    params.set("page", p.toString());
    router.push(`${pathname}?${params.toString()}`);
  }

  // Data — only fetch when org is set
  const locationsQuery = useInventoryLocations(
    orgFilter
      ? {
          organization_id: orgFilter,
          status: statusFilter || undefined,
          page,
          page_size: DEFAULT_PAGE_SIZE,
        }
      : null,
  );

  const lowStockQuery = useLowStockItems(orgFilter || null);

  const replenishQuery = useReplenishmentOrders(
    orgFilter
      ? {
          organization_id: orgFilter,
          status: replStatusFilter || undefined,
          page,
          page_size: DEFAULT_PAGE_SIZE,
        }
      : null,
  );

  // ---- Locations table ---- //
  const LOC_COLUMNS: Column<LocationRow>[] = [
    {
      key: "name",
      header: "Emplacement",
      cell: (row) => (
        <div>
          <p className="font-medium text-neutral-900">{row.name}</p>
          {row.location_code && (
            <p className="text-xs font-mono text-neutral-500">{row.location_code}</p>
          )}
        </div>
      ),
    },
    {
      key: "location_type",
      header: "Type",
      cell: (row) => (
        <span className="text-sm text-neutral-500">{row.location_type ?? "—"}</span>
      ),
      hideOn: "md",
    },
    {
      key: "status",
      header: "Statut",
      cell: (row) => <StatusBadge status={row.status} type="inventory" />,
      width: "w-28",
    },
    {
      key: "updated_at",
      header: "Mis à jour",
      cell: (row) => (
        <span className="text-xs text-neutral-400">{formatDate(row.updated_at)}</span>
      ),
      hideOn: "md",
      width: "w-32",
    },
  ];

  // ---- Replenishment table ---- //
  const REPL_COLUMNS: Column<OrderRow>[] = [
    {
      key: "id",
      header: "Référence",
      cell: (row) => (
        <span className="font-mono text-sm">#{row.id.slice(0, 8)}…</span>
      ),
      width: "w-36",
    },
    {
      key: "item_count",
      header: "Articles",
      cell: (row) => <span className="text-sm">{row.item_count}</span>,
      width: "w-20",
    },
    {
      key: "status",
      header: "Statut",
      cell: (row) => (
        <Badge
          variant={
            row.status === "draft"
              ? "warning"
              : row.status === "submitted"
              ? "primary"
              : "success"
          }
        >
          {REPLENISHMENT_STATUS_LABELS[row.status as keyof typeof REPLENISHMENT_STATUS_LABELS] ?? row.status}
        </Badge>
      ),
      width: "w-28",
    },
    {
      key: "generated_at",
      header: "Généré le",
      cell: (row) => (
        <span className="text-xs text-neutral-400">
          {row.generated_at ? formatDate(row.generated_at) : "—"}
        </span>
      ),
      hideOn: "md",
      width: "w-36",
    },
    {
      key: "rfq_id",
      header: "RFQ lié",
      cell: (row) =>
        row.rfq_id ? (
          <Button
            variant="ghost"
            size="sm"
            onClick={(e) => {
              e.stopPropagation();
              router.push(`/rfqs/${row.rfq_id}`);
            }}
            className="h-6 px-2 text-xs"
          >
            Voir RFQ
          </Button>
        ) : (
          <span className="text-xs text-neutral-400">—</span>
        ),
      hideOn: "sm",
      width: "w-28",
    },
  ];

  const lowStockCount = lowStockQuery.data?.length ?? 0;

  const TABS: TabItem[] = [
    { value: "locations", label: "Emplacements" },
    {
      value: "low-stock",
      label: lowStockCount > 0 ? `Stock faible (${lowStockCount})` : "Stock faible",
      badge: lowStockCount > 0 ? lowStockCount : undefined,
    },
    { value: "replenishment", label: "Réapprovisionnements" },
  ];

  return (
    <IDSGate>
      <div className="space-y-6">
        <PageHeader
          title="Inventaire géré — Vue admin"
          subtitle="Surveillez les stocks clients, les alertes et les réapprovisionnements."
        />

        {/* Org filter */}
        <div className="card p-4 space-y-3">
          <SectionTitle className="mb-0">Filtrer par organisation cliente</SectionTitle>
          <div className="flex gap-3 flex-wrap">
            <div className="flex-1 min-w-[280px]">
              <input
                type="text"
                className="w-full rounded-md border border-neutral-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
                placeholder="UUID organisation (ex: a1b2c3d4-…)"
                value={orgInput}
                onChange={(e) => setOrgInput(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && applyOrgFilter()}
              />
            </div>
            <Button variant="outline" size="sm" onClick={applyOrgFilter}>
              <Filter className="h-4 w-4 mr-1" aria-hidden />
              Appliquer
            </Button>
          </div>
          {!orgFilter && (
            <InfoAlert>
              {"Saisissez un UUID d'organisation pour afficher ses données d'inventaire."}
            </InfoAlert>
          )}
        </div>

        {/* Tabs */}
        <Tabs
          tabs={TABS}
          value={activeTab}
          onValueChange={(v) => {
            setActiveTab(v as ActiveTab);
            updateParams({ tab: v });
          }}
        />

        {/* ---- Locations tab ---- */}
        {activeTab === "locations" && (
          <>
            {orgFilter && (
              <FilterBar
                filters={[
                  {
                    key: "status",
                    label: "Statut",
                    options: STATUS_FILTER_OPTIONS,
                    value: statusFilter,
                    onChange: (v) => {
                      setStatusFilter(v ?? "");
                      updateParams({ status: v ?? "" });
                    },
                  },
                ]}
              />
            )}

            {!orgFilter ? null : locationsQuery.isLoading ? (
              <LoadingState message="Chargement des emplacements…" />
            ) : locationsQuery.error ? (
              <ErrorState
                message="Impossible de charger les emplacements."
                onRetry={() => locationsQuery.refetch()}
              />
            ) : (locationsQuery.data?.items ?? []).length === 0 ? (
              <EmptyListState
                icon={MapPin}
                title="Aucun emplacement"
                description="Aucun emplacement de stock pour cette organisation."
              />
            ) : (
              <>
                <DataTable<LocationRow>
                  columns={LOC_COLUMNS}
                  data={(locationsQuery.data?.items ?? []) as LocationRow[]}
                />
                {(locationsQuery.data?.total ?? 0) > DEFAULT_PAGE_SIZE && (
                  <Pagination
                    page={page}
                    pageSize={DEFAULT_PAGE_SIZE}
                    total={locationsQuery.data?.total ?? 0}
                    onPageChange={setPage}
                  />
                )}
              </>
            )}
          </>
        )}

        {/* ---- Low-stock tab ---- */}
        {activeTab === "low-stock" && (
          <>
            {!orgFilter ? (
              <InfoAlert>
                Sélectionnez une organisation pour voir les alertes de stock.
              </InfoAlert>
            ) : lowStockQuery.isLoading ? (
              <LoadingState message="Chargement des alertes…" />
            ) : lowStockQuery.error ? (
              <ErrorState
                message="Impossible de charger les alertes de stock."
                onRetry={() => lowStockQuery.refetch()}
              />
            ) : (lowStockQuery.data ?? []).length === 0 ? (
              <EmptyListState
                icon={Package}
                title="Aucun article en sous-stock"
                description="Tous les stocks sont au-dessus du seuil minimum pour cette organisation."
              />
            ) : (
              <div className="space-y-2">
                {(lowStockQuery.data ?? []).map((item) => (
                  <InventoryItemCard key={item.id} item={item} />
                ))}
              </div>
            )}
          </>
        )}

        {/* ---- Replenishment tab ---- */}
        {activeTab === "replenishment" && (
          <>
            {orgFilter && (
              <FilterBar
                filters={[
                  {
                    key: "repl_status",
                    label: "Statut",
                    options: REPL_STATUS_OPTIONS,
                    value: replStatusFilter,
                    onChange: (v) => {
                      setReplStatusFilter(v ?? "");
                      updateParams({ repl_status: v ?? "" });
                    },
                  },
                ]}
              />
            )}

            {!orgFilter ? (
              <InfoAlert>
                Sélectionnez une organisation pour voir ses réapprovisionnements.
              </InfoAlert>
            ) : replenishQuery.isLoading ? (
              <LoadingState message="Chargement des réapprovisionnements…" />
            ) : replenishQuery.error ? (
              <ErrorState
                message="Impossible de charger les réapprovisionnements."
                onRetry={() => replenishQuery.refetch()}
              />
            ) : (replenishQuery.data?.items ?? []).length === 0 ? (
              <EmptyListState
                icon={RefreshCw}
                title="Aucune demande de réapprovisionnement"
                description="Les brouillons générés par les clients apparaissent ici."
              />
            ) : (
              <>
                <DataTable<OrderRow>
                  columns={REPL_COLUMNS}
                  data={(replenishQuery.data?.items ?? []) as OrderRow[]}
                />
                {(replenishQuery.data?.total ?? 0) > DEFAULT_PAGE_SIZE && (
                  <Pagination
                    page={page}
                    pageSize={DEFAULT_PAGE_SIZE}
                    total={replenishQuery.data?.total ?? 0}
                    onPageChange={setPage}
                  />
                )}
              </>
            )}
          </>
        )}
      </div>
    </IDSGate>
  );
}
