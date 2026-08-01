"use client";
/**
 * ManagedInventoryClient — customer managed-inventory list page.
 *
 * Tabs:
 *   1. Emplacements — list of inventory locations for the org
 *   2. Stock faible — low-stock items across all locations
 *   3. Réapprovisionnement — replenishment draft orders
 */
import { useState } from "react";
import { useRouter, useSearchParams, usePathname } from "next/navigation";
import { Plus, MapPin, Package, RefreshCw } from "lucide-react";
import { useAuth } from "@/lib/auth/auth-context";
import { PageHeader } from "@/components/ui/PageHeader";
import { Button } from "@/components/ui/Button";
import { Tabs, type TabItem } from "@/components/ui/Tabs";
import { DataTable, type Column } from "@/components/ui/DataTable";
import { Pagination } from "@/components/ui/Pagination";
import { StatusBadge } from "@/components/ui/Badge";
import { PermissionGate } from "@/components/ui/PermissionGate";
import { LoadingState, ErrorState, EmptyListState } from "@/components/ui/StateViews";
import { Dialog } from "@/components/ui/Dialog";
import { formatDate } from "@/lib/utils";
import { DEFAULT_PAGE_SIZE } from "@/lib/constants";
import {
  useInventoryLocations,
  useLowStockItems,
  useReplenishmentOrders,
  LocationForm,
  InventoryItemCard,
} from "@/features/inventory";
import type { InventoryLocation, ReplenishmentOrder } from "@/types/inventory";

type LocationRow = InventoryLocation & Record<string, unknown>;
type OrderRow = ReplenishmentOrder & Record<string, unknown>;
type ActiveTab = "locations" | "low-stock" | "replenishment";

export function ManagedInventoryClient() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const pathname = usePathname();
  const { user } = useAuth();

  const orgId = user?.organization_id ?? "";

  const tabParam = (searchParams.get("tab") as ActiveTab | null) ?? "locations";
  const [activeTab, setActiveTab] = useState<ActiveTab>(tabParam);
  const page = Math.max(1, Number(searchParams.get("page") ?? 1));
  const [showCreateDialog, setShowCreateDialog] = useState(false);

  // Data
  const locationsQuery = useInventoryLocations(
    orgId ? { organization_id: orgId, page, page_size: DEFAULT_PAGE_SIZE } : null,
  );
  const lowStockQuery = useLowStockItems(orgId || null);
  const replenishQuery = useReplenishmentOrders(
    orgId ? { organization_id: orgId, page: 1, page_size: DEFAULT_PAGE_SIZE } : null,
  );

  function switchTab(tab: ActiveTab) {
    setActiveTab(tab);
    const params = new URLSearchParams(searchParams.toString());
    params.set("tab", tab);
    params.delete("page");
    router.push(`${pathname}?${params.toString()}`);
  }

  function setPage(p: number) {
    const params = new URLSearchParams(searchParams.toString());
    params.set("page", p.toString());
    router.push(`${pathname}?${params.toString()}`);
  }

  // ---- Locations table columns ---- //
  const LOCATION_COLUMNS: Column<LocationRow>[] = [
    {
      key: "name",
      header: "Nom",
      cell: (row) => (
        <div>
          <p className="font-medium text-neutral-900">{row.name}</p>
          {row.location_code && (
            <p className="text-xs text-neutral-500">{row.location_code}</p>
          )}
        </div>
      ),
    },
    {
      key: "location_type",
      header: "Type",
      cell: (row) => (
        <span className="text-sm text-neutral-600">{row.location_type ?? "—"}</span>
      ),
      hideOn: "sm",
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
        <span className="text-xs text-neutral-500">{formatDate(row.updated_at)}</span>
      ),
      hideOn: "md",
      width: "w-32",
    },
  ];

  // ---- Replenishment table columns ---- //
  const REPL_COLUMNS: Column<OrderRow>[] = [
    {
      key: "id",
      header: "Référence",
      cell: (row) => (
        <span className="font-mono text-sm text-neutral-700">
          #{row.id.slice(0, 8)}…
        </span>
      ),
      width: "w-36",
    },
    {
      key: "item_count",
      header: "Articles",
      cell: (row) => <span className="text-sm">{row.item_count}</span>,
      width: "w-24",
    },
    {
      key: "status",
      header: "Statut",
      cell: (row) => <StatusBadge status={row.status} type="inventory" />,
      width: "w-28",
    },
    {
      key: "generated_at",
      header: "Généré le",
      cell: (row) => (
        <span className="text-xs text-neutral-500">
          {row.generated_at ? formatDate(row.generated_at) : "—"}
        </span>
      ),
      hideOn: "sm",
      width: "w-36",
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
    { value: "replenishment", label: "Réapprovisionnement" },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Inventaire géré"
        subtitle="Emplacements de stock, niveaux min/max et réapprovisionnement."
        actions={
          <PermissionGate permission="inventory:manage">
            <Button onClick={() => setShowCreateDialog(true)}>
              <Plus className="h-4 w-4 mr-1" aria-hidden />
              Nouvel emplacement
            </Button>
          </PermissionGate>
        }
      />

      <Tabs
        tabs={TABS}
        value={activeTab}
        onValueChange={(v) => switchTab(v as ActiveTab)}
      />

      {/* --- Locations tab --- */}
      {activeTab === "locations" && (
        <>
          {locationsQuery.isLoading && <LoadingState message="Chargement des emplacements…" />}
          {locationsQuery.error && (
            <ErrorState
              message="Impossible de charger les emplacements."
              onRetry={() => locationsQuery.refetch()}
            />
          )}
          {!locationsQuery.isLoading && !locationsQuery.error && (
            <>
              {(locationsQuery.data?.items ?? []).length === 0 ? (
                <EmptyListState
                  icon={MapPin}
                  title="Aucun emplacement"
                  description="Créez un premier emplacement de stock pour commencer."
                />
              ) : (
                <DataTable<LocationRow>
                  columns={LOCATION_COLUMNS}
                  data={(locationsQuery.data?.items ?? []) as LocationRow[]}
                  onRowClick={(row) => router.push(`/managed-inventory/${row.id}`)}
                />
              )}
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

      {/* --- Low-stock tab --- */}
      {activeTab === "low-stock" && (
        <>
          {lowStockQuery.isLoading && (
            <LoadingState message="Chargement des alertes de stock…" />
          )}
          {lowStockQuery.error && (
            <ErrorState
              message="Impossible de charger les alertes de stock."
              onRetry={() => lowStockQuery.refetch()}
            />
          )}
          {!lowStockQuery.isLoading && !lowStockQuery.error && (
            (lowStockQuery.data ?? []).length === 0 ? (
              <EmptyListState
                icon={Package}
                title="Aucun article en sous-stock"
                description="Tous les articles sont au-dessus du seuil minimum."
              />
            ) : (
              <div className="space-y-2">
                {(lowStockQuery.data ?? []).map((item) => (
                  <InventoryItemCard
                    key={item.id}
                    item={item}
                    onClick={() => router.push(`/managed-inventory/${item.location_id}`)}
                  />
                ))}
              </div>
            )
          )}
        </>
      )}

      {/* --- Replenishment tab --- */}
      {activeTab === "replenishment" && (
        <>
          {replenishQuery.isLoading && (
            <LoadingState message="Chargement des réapprovisionnements…" />
          )}
          {replenishQuery.error && (
            <ErrorState
              message="Impossible de charger les réapprovisionnements."
              onRetry={() => replenishQuery.refetch()}
            />
          )}
          {!replenishQuery.isLoading && !replenishQuery.error && (
            (replenishQuery.data?.items ?? []).length === 0 ? (
              <EmptyListState
                icon={RefreshCw}
                title="Aucune recommandation de réapprovisionnement"
                description="Les brouillons apparaissent ici après génération depuis un emplacement."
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
            )
          )}
        </>
      )}

      {/* Create Location Dialog */}
      <Dialog
        open={showCreateDialog}
        onOpenChange={setShowCreateDialog}
        title="Créer un emplacement de stock"
        size="lg"
      >
        <LocationForm
          orgId={orgId}
          siteId={user?.site_id ?? undefined}
          onSuccess={(loc) => {
            setShowCreateDialog(false);
            router.push(`/managed-inventory/${loc.id}`);
          }}
          onCancel={() => setShowCreateDialog(false)}
        />
      </Dialog>
    </div>
  );
}
