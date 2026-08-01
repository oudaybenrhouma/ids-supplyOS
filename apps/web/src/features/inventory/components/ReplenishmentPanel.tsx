"use client";
/**
 * ReplenishmentPanel — shows low-stock items and allows generating a replenishment draft.
 * Displayed in the inventory detail view.
 *
 * AI/IoT note: no AI auto-submit. Replenishment is always DRAFT — an IDS sales rep
 * reviews and converts it to an RFQ manually (human-in-the-loop).
 */
import { useState } from "react";
import { RefreshCw, Package, CheckCircle, AlertTriangle } from "lucide-react";
import { cn } from "@/lib/utils";
import { formatQuantity } from "@/lib/utils";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { Alert, WarningAlert } from "@/components/ui/Alert";
import { SectionTitle } from "@/components/ui/PageHeader";
import { EmptyListState, LoadingState } from "@/components/ui/StateViews";
import { useGenerateReplenishment, useLowStockItems, useReplenishmentOrders } from "../hooks/useInventoryData";
import { getErrorMessage } from "@/lib/api/client";
import {
  REPLENISHMENT_STATUS_LABELS,
  type GenerateReplenishmentResponse,
} from "@/types/inventory";

interface ReplenishmentPanelProps {
  orgId: string;
  locationId?: string;
}

export function ReplenishmentPanel({ orgId, locationId }: ReplenishmentPanelProps) {
  const [lastResult, setLastResult] = useState<GenerateReplenishmentResponse | null>(null);
  const [genError, setGenError] = useState<string | null>(null);

  const { data: lowStockItems, isLoading: lowStockLoading } = useLowStockItems(orgId);
  const { data: ordersPage, isLoading: ordersLoading } = useReplenishmentOrders({
    organization_id: orgId,
    status: "draft",
    page: 1,
    page_size: 5,
  });

  const generateMutation = useGenerateReplenishment(orgId);

  const filteredLowStock = locationId
    ? (lowStockItems ?? []).filter((i) => i.location_id === locationId)
    : (lowStockItems ?? []);

  const draftOrders = ordersPage?.items ?? [];

  function handleGenerate() {
    setGenError(null);
    setLastResult(null);
    generateMutation.mutate(locationId, {
      onSuccess: (res) => setLastResult(res),
      onError: (err) => setGenError(getErrorMessage(err)),
    });
  }

  return (
    <div className="space-y-5">
      {/* Low-stock list */}
      <div>
        <SectionTitle>Articles en stock insuffisant</SectionTitle>

        {lowStockLoading ? (
          <LoadingState message="Chargement…" />
        ) : filteredLowStock.length === 0 ? (
          <div className="card py-6">
            <EmptyListState
              icon={CheckCircle}
              title="Aucun article en sous-stock"
              description="Tous les articles sont au-dessus du seuil de réapprovisionnement."
            />
          </div>
        ) : (
          <div className="space-y-2">
            {filteredLowStock.map((item) => {
              const current = parseFloat(item.current_quantity);
              const isOut = current === 0;
              return (
                <div
                  key={item.id}
                  className={cn(
                    "flex items-center gap-3 rounded-md border-l-4 px-4 py-3",
                    isOut
                      ? "border-l-error bg-error-light/30"
                      : "border-l-warning bg-warning-light/30",
                  )}
                >
                  <Package
                    className={cn(
                      "h-4 w-4 flex-shrink-0",
                      isOut ? "text-error" : "text-warning-dark",
                    )}
                    aria-hidden
                  />
                  <div className="min-w-0 flex-1">
                    <p className="text-sm font-medium text-neutral-900">
                      Produit {item.product_id.slice(0, 8)}…
                    </p>
                    <p className="text-xs text-neutral-500">
                      Actuel:{" "}
                      <strong>
                        {formatQuantity(item.current_quantity, item.unit_of_measure)}
                      </strong>{" "}
                      · Min:{" "}
                      {formatQuantity(item.min_quantity, item.unit_of_measure)} · À commander:{" "}
                      {formatQuantity(item.quantity_to_reorder, item.unit_of_measure)}
                    </p>
                  </div>
                  <Badge variant={isOut ? "error" : "warning"} className="flex-shrink-0 text-[10px]">
                    {isOut ? "Épuisé" : "Faible"}
                  </Badge>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Generate replenishment */}
      {filteredLowStock.length > 0 && (
        <div className="card p-4 space-y-3">
          <div className="flex items-start justify-between gap-3">
            <div>
              <p className="text-sm font-semibold text-neutral-900">
                Générer une recommandation de réapprovisionnement
              </p>
              <p className="text-xs text-neutral-500 mt-0.5">
                {"Un brouillon sera créé et transmis à l'équipe IDS pour traitement manuel. Aucune commande n'est passée automatiquement."}
              </p>
            </div>
            <Button
              onClick={handleGenerate}
              loading={generateMutation.isPending}
              disabled={generateMutation.isPending}
              size="sm"
              className="flex-shrink-0"
            >
              <RefreshCw className="h-4 w-4 mr-1" aria-hidden />
              Générer
            </Button>
          </div>

          {genError && <Alert variant="error">{genError}</Alert>}

          {lastResult && (
            <div className="rounded-md bg-success-light/40 border border-success/30 px-4 py-3 text-sm">
              <div className="flex items-center gap-2 font-medium text-success-dark mb-1">
                <CheckCircle className="h-4 w-4" aria-hidden />
                {lastResult.message}
              </div>
              <p className="text-xs text-neutral-600">
                {lastResult.lines.length} article(s) inclus dans le brouillon{" "}
                <span className="font-medium">#{lastResult.order.id.slice(0, 8)}…</span>
              </p>
            </div>
          )}
        </div>
      )}

      {/* Existing draft orders */}
      {draftOrders.length > 0 && (
        <div>
          <SectionTitle>Brouillons de réapprovisionnement</SectionTitle>
          {ordersLoading ? (
            <LoadingState message="Chargement…" />
          ) : (
            <div className="space-y-2">
              {draftOrders.map((order) => (
                <div
                  key={order.id}
                  className="flex items-center gap-3 rounded-md border border-neutral-200 px-4 py-3"
                >
                  <RefreshCw className="h-4 w-4 text-neutral-400 flex-shrink-0" aria-hidden />
                  <div className="min-w-0 flex-1">
                    <p className="text-sm font-medium text-neutral-900">
                      Réapprovisionnement #{order.id.slice(0, 8)}…
                    </p>
                    <p className="text-xs text-neutral-500">
                      {order.item_count} article(s)
                    </p>
                  </div>
                  <Badge variant="default">
                    {REPLENISHMENT_STATUS_LABELS[order.status] ?? order.status}
                  </Badge>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
