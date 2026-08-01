"use client";
/**
 * LocationDetailClient — customer view of a single inventory location.
 *
 * Tabs:
 *   1. Articles     — items in this location with stock levels
 *   2. Historique   — consumption events (read-only)
 *   3. Réappro.     — replenishment panel + generate draft
 *
 * MANAGE actions (INVENTORY_MANAGE permission):
 *   - Record consumption / return
 *   - Physical stock count
 *   - Add item
 *   - Generate replenishment draft
 *
 * Tenant isolation: orgId from JWT, never from URL.
 */
import { useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { ArrowLeft, Plus, Package, ClipboardCheck, Minus, Settings } from "lucide-react";
import { useAuth } from "@/lib/auth/auth-context";
import { PageHeader, SectionTitle } from "@/components/ui/PageHeader";
import { Button } from "@/components/ui/Button";
import { Tabs, type TabItem } from "@/components/ui/Tabs";
import { DataTable, type Column } from "@/components/ui/DataTable";
import { Badge, StatusBadge } from "@/components/ui/Badge";
import { PermissionGate } from "@/components/ui/PermissionGate";
import {
  LoadingState,
  ErrorState,
  EmptyListState,
  NotFoundState,
} from "@/components/ui/StateViews";
import { Dialog } from "@/components/ui/Dialog";
import { Tooltip } from "@/components/ui/Tooltip";
import { formatDate, cn } from "@/lib/utils";
import {
  useInventoryLocation,
  useInventoryItems,
  useConsumptionEvents,
  InventoryItemCard,
  RecordConsumptionDialog,
  StockCountDialog,
  ReplenishmentPanel,
  AddItemForm,
  LocationForm,
  StockLevelBar,
  StockStatusBadge,
} from "@/features/inventory";
import { CONSUMPTION_EVENT_TYPE_LABELS } from "@/types/inventory";
import type { InventoryItem, ConsumptionEvent } from "@/types/inventory";

type ItemRow = InventoryItem & Record<string, unknown>;
type EventRow = ConsumptionEvent & Record<string, unknown>;
type ActiveTab = "items" | "history" | "replenishment";

interface ItemActionsProps {
  item: InventoryItem;
  orgId: string;
  onRefresh: () => void;
}

function ItemActions({ item, orgId, onRefresh }: ItemActionsProps) {
  const [consumeOpen, setConsumeOpen] = useState(false);
  const [countOpen, setCountOpen] = useState(false);

  return (
    <>
      <div className="flex gap-1">
        <Tooltip content="Enregistrer une consommation">
          <Button
            variant="ghost"
            size="sm"
            onClick={(e) => { e.stopPropagation(); setConsumeOpen(true); }}
            className="h-7 px-2"
            aria-label="Enregistrer consommation"
          >
            <Minus className="h-3.5 w-3.5" aria-hidden />
          </Button>
        </Tooltip>
        <Tooltip content="Comptage physique">
          <Button
            variant="ghost"
            size="sm"
            onClick={(e) => { e.stopPropagation(); setCountOpen(true); }}
            className="h-7 px-2"
            aria-label="Comptage physique"
          >
            <ClipboardCheck className="h-3.5 w-3.5" aria-hidden />
          </Button>
        </Tooltip>
      </div>

      <RecordConsumptionDialog
        item={item}
        orgId={orgId}
        open={consumeOpen}
        onClose={() => setConsumeOpen(false)}
        onSuccess={onRefresh}
      />
      <StockCountDialog
        item={item}
        orgId={orgId}
        open={countOpen}
        onClose={() => setCountOpen(false)}
        onSuccess={onRefresh}
      />
    </>
  );
}

export function LocationDetailClient() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const { user, can } = useAuth();

  const locationId = params.id;
  const orgId = user?.organization_id ?? "";

  const [activeTab, setActiveTab] = useState<ActiveTab>("items");
  const [showAddItem, setShowAddItem] = useState(false);
  const [showEditLocation, setShowEditLocation] = useState(false);
  const [selectedItemId, setSelectedItemId] = useState<string | null>(null);

  // Data
  const locationQuery = useInventoryLocation(locationId, orgId);
  const itemsQuery = useInventoryItems(
    orgId ? { organization_id: orgId, location_id: locationId } : null,
  );
  const eventsQuery = useConsumptionEvents(selectedItemId, orgId);

  const location = locationQuery.data;
  const items = itemsQuery.data?.items ?? [];
  const canManage = can("inventory:manage");

  // ---- Items table columns ---- //
  const ITEM_COLUMNS: Column<ItemRow>[] = [
    {
      key: "product_id",
      header: "Produit",
      cell: (row) => (
        <div>
          <p className="text-sm font-medium text-neutral-900">
            {row.product_id.slice(0, 8)}…
          </p>
          {!row.is_active && (
            <span className="text-[10px] text-neutral-400 uppercase">Inactif</span>
          )}
        </div>
      ),
    },
    {
      key: "stock",
      header: "Niveau de stock",
      cell: (row) => (
        <div className="min-w-[140px]">
          <StockLevelBar item={row as unknown as InventoryItem} showLabels />
        </div>
      ),
    },
    {
      key: "status_badge",
      header: "Statut",
      cell: (row) => <StockStatusBadge item={row as unknown as InventoryItem} />,
      width: "w-28",
      hideOn: "sm",
    },
    {
      key: "unit_of_measure",
      header: "UdM",
      cell: (row) => (
        <span className="text-xs text-neutral-500">{row.unit_of_measure}</span>
      ),
      width: "w-16",
      hideOn: "md",
    },
    {
      key: "last_count_at",
      header: "Dernier comptage",
      cell: (row) => (
        <span className="text-xs text-neutral-500">
          {row.last_count_at ? formatDate(row.last_count_at) : "—"}
        </span>
      ),
      hideOn: "md",
      width: "w-36",
    },
    ...(canManage
      ? [
          {
            key: "actions",
            header: "",
            cell: (row: ItemRow) => (
              <PermissionGate permission="inventory:manage">
                <ItemActions
                  item={row as unknown as InventoryItem}
                  orgId={orgId}
                  onRefresh={() => itemsQuery.refetch()}
                />
              </PermissionGate>
            ),
            width: "w-24",
          } as Column<ItemRow>,
        ]
      : []),
  ];

  // ---- Event columns ---- //
  const EVENT_COLUMNS: Column<EventRow>[] = [
    {
      key: "consumed_at",
      header: "Date",
      cell: (row) => (
        <span className="text-sm text-neutral-700">{formatDate(row.consumed_at)}</span>
      ),
      width: "w-36",
    },
    {
      key: "event_type",
      header: "Type",
      cell: (row) => (
        <Badge variant="default">
          {CONSUMPTION_EVENT_TYPE_LABELS[row.event_type as keyof typeof CONSUMPTION_EVENT_TYPE_LABELS] ?? row.event_type}
        </Badge>
      ),
      width: "w-40",
    },
    {
      key: "quantity_consumed",
      header: "Qté",
      cell: (row) => (
        <span className="text-sm font-mono">{row.quantity_consumed}</span>
      ),
      width: "w-24",
    },
    {
      key: "before_after",
      header: "Avant → Après",
      cell: (row) => (
        <span className="text-xs text-neutral-500">
          {row.quantity_before} → {row.quantity_after}
        </span>
      ),
      hideOn: "sm",
    },
    {
      key: "notes",
      header: "Notes",
      cell: (row) => (
        <span className="text-xs text-neutral-500 truncate max-w-[200px]">
          {row.notes ?? "—"}
        </span>
      ),
      hideOn: "md",
    },
  ];

  const TABS: TabItem[] = [
    { value: "items", label: "Articles" },
    { value: "history", label: "Historique" },
    { value: "replenishment", label: "Réapprovisionnement" },
  ];

  // ---- Loading / error states ---- //
  if (locationQuery.isLoading) {
    return <LoadingState message="Chargement de l'emplacement…" />;
  }
  if (locationQuery.error) {
    return (
      <ErrorState
        message="Impossible de charger l'emplacement."
        onRetry={() => locationQuery.refetch()}
      />
    );
  }
  if (!location) {
    return (
      <NotFoundState
        label="Emplacement introuvable."
        backHref="/managed-inventory"
        backLabel="Retour à l'inventaire"
      />
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <PageHeader
        title={location.name}
        subtitle={
          location.location_code
            ? `${location.location_type ?? "Emplacement"} · ${location.location_code}`
            : (location.location_type ?? "Emplacement")
        }
        backHref="/managed-inventory"
        backLabel="Inventaire"
        actions={
          <div className="flex gap-2">
            <PermissionGate permission="inventory:manage">
              <Button
                variant="outline"
                size="sm"
                onClick={() => setShowEditLocation(true)}
              >
                <Settings className="h-4 w-4 mr-1" aria-hidden />
                Modifier
              </Button>
              <Button size="sm" onClick={() => setShowAddItem(true)}>
                <Plus className="h-4 w-4 mr-1" aria-hidden />
                Ajouter un article
              </Button>
            </PermissionGate>
          </div>
        }
      />

      {/* Status badge + description */}
      <div className="flex flex-wrap items-center gap-3">
        <StatusBadge status={location.status} type="inventory" />
        {location.description && (
          <p className="text-sm text-neutral-500">{location.description}</p>
        )}
      </div>

      {/* Tabs */}
      <Tabs
        tabs={TABS}
        value={activeTab}
        onValueChange={(v) => {
          setActiveTab(v as ActiveTab);
          setSelectedItemId(null);
        }}
      />

      {/* ---- Items tab ---- */}
      {activeTab === "items" && (
        <>
          {itemsQuery.isLoading && <LoadingState message="Chargement des articles…" />}
          {itemsQuery.error && (
            <ErrorState
              message="Impossible de charger les articles."
              onRetry={() => itemsQuery.refetch()}
            />
          )}
          {!itemsQuery.isLoading && !itemsQuery.error && (
            items.length === 0 ? (
              <EmptyListState
                icon={Package}
                title="Aucun article dans cet emplacement"
                description="Ajoutez des articles pour commencer à suivre les niveaux de stock."
              />
            ) : (
              <DataTable<ItemRow>
                columns={ITEM_COLUMNS}
                data={items as ItemRow[]}
                onRowClick={(row) => {
                  setSelectedItemId(row.id);
                  setActiveTab("history");
                }}
              />
            )
          )}
        </>
      )}

      {/* ---- History tab ---- */}
      {activeTab === "history" && (
        <div className="space-y-4">
          {/* Item selector chips */}
          <div>
            <SectionTitle>Sélectionner un article</SectionTitle>
            <div className="flex flex-wrap gap-2">
              {items.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => setSelectedItemId(item.id)}
                  className={cn(
                    "rounded-md border px-3 py-1.5 text-xs font-medium transition-colors",
                    selectedItemId === item.id
                      ? "border-brand-500 bg-brand-50 text-brand-700"
                      : "border-neutral-200 bg-white text-neutral-600 hover:border-neutral-300",
                  )}
                >
                  {item.product_id.slice(0, 8)}…
                </button>
              ))}
            </div>
          </div>

          {/* Events table */}
          {selectedItemId ? (
            <>
              {eventsQuery.isLoading && <LoadingState message="Chargement de l'historique…" />}
              {eventsQuery.error && (
                <ErrorState
                  message="Impossible de charger l'historique."
                  onRetry={() => eventsQuery.refetch()}
                />
              )}
              {!eventsQuery.isLoading && !eventsQuery.error && (
                (eventsQuery.data ?? []).length === 0 ? (
                  <EmptyListState
                    icon={ClipboardCheck}
                    title="Aucun événement"
                    description="L'historique apparaîtra ici après enregistrement de consommations."
                  />
                ) : (
                  <DataTable<EventRow>
                    columns={EVENT_COLUMNS}
                    data={(eventsQuery.data ?? []) as EventRow[]}
                  />
                )
              )}
            </>
          ) : (
            <EmptyListState
              icon={ClipboardCheck}
              title="Sélectionnez un article"
              description="Cliquez sur un article ci-dessus pour voir son historique."
            />
          )}
        </div>
      )}

      {/* ---- Replenishment tab ---- */}
      {activeTab === "replenishment" && (
        <ReplenishmentPanel orgId={orgId} locationId={locationId} />
      )}

      {/* Add Item Dialog */}
      <Dialog
        open={showAddItem}
        onOpenChange={setShowAddItem}
        title="Ajouter un article à l'emplacement"
        size="lg"
      >
        <AddItemForm
          locationId={locationId}
          orgId={orgId}
          onSuccess={() => {
            setShowAddItem(false);
            itemsQuery.refetch();
          }}
          onCancel={() => setShowAddItem(false)}
        />
      </Dialog>

      {/* Edit Location Dialog */}
      <Dialog
        open={showEditLocation}
        onOpenChange={setShowEditLocation}
        title="Modifier l'emplacement"
        size="lg"
      >
        <LocationForm
          existing={location}
          orgId={orgId}
          onSuccess={() => {
            setShowEditLocation(false);
            locationQuery.refetch();
          }}
          onCancel={() => setShowEditLocation(false)}
        />
      </Dialog>
    </div>
  );
}
