"use client";
/**
 * LowStockAlerts — shows managed inventory items below their reorder threshold.
 * Only rendered for roles with inventory:read permission (CUSTOMER_MAINTENANCE).
 */
import { useRouter } from "next/navigation";
import { Package, AlertTriangle } from "lucide-react";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { SectionTitle } from "@/components/ui/PageHeader";
import { EmptyListState, LoadingState, ErrorState } from "@/components/ui/StateViews";
import { formatQuantity } from "@/lib/utils";
import type { InventoryItem } from "@/types/inventory";
import { useDashboardData } from "../hooks/useDashboardData";

interface StockRowProps {
  item: InventoryItem;
  onClick: () => void;
}

function StockRow({ item, onClick }: StockRowProps) {
  const isOut = parseFloat(item.current_quantity) === 0;

  return (
    <button
      type="button"
      onClick={onClick}
      className={cn(
        "flex w-full items-center gap-3 rounded-md border-l-4 p-3 text-left",
        "transition-opacity hover:opacity-80",
        isOut
          ? "border-l-error bg-error-light"
          : "border-l-warning bg-warning-light",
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
          {/* Product ID shown until catalogue name lookup is available */}
          Produit {item.product_id.slice(0, 8)}…
        </p>
        <p className="text-xs text-neutral-500 mt-0.5">
          Stock:{" "}
          <strong>
            {formatQuantity(item.current_quantity, item.unit_of_measure)}
          </strong>{" "}
          · Minimum:{" "}
          {formatQuantity(item.min_quantity, item.unit_of_measure)}
        </p>
      </div>
      <Badge variant={isOut ? "error" : "warning"} className="flex-shrink-0 text-[10px]">
        {isOut ? "Épuisé" : "Faible"}
      </Badge>
    </button>
  );
}

export function LowStockAlerts() {
  const router = useRouter();
  const { inventoryQuery } = useDashboardData();

  if (inventoryQuery.isLoading) {
    return (
      <div>
        <SectionTitle>Stocks faibles</SectionTitle>
        <LoadingState message="Chargement des stocks…" />
      </div>
    );
  }

  if (inventoryQuery.error) {
    return (
      <div>
        <SectionTitle>Stocks faibles</SectionTitle>
        <ErrorState
          message="Impossible de charger les alertes de stock."
          onRetry={() => inventoryQuery.refetch()}
        />
      </div>
    );
  }

  const items = inventoryQuery.data ?? [];
  const displayed = items.slice(0, 5);

  return (
    <div>
      <div className="flex items-center justify-between mb-3">
        <SectionTitle className="mb-0">Stocks faibles</SectionTitle>
        <Button
          variant="ghost"
          size="sm"
          onClick={() => router.push("/managed-inventory")}
        >
          Tout voir →
        </Button>
      </div>

      {items.length === 0 ? (
        <div className="card">
          <EmptyListState
            icon={Package}
            title="Tous les stocks sont suffisants"
            description="Aucun article n'est en dessous du seuil minimum."
          />
        </div>
      ) : (
        <div className="card p-3 flex flex-col gap-2">
          {displayed.map((item) => (
            <StockRow
              key={item.id}
              item={item}
              onClick={() => router.push(`/managed-inventory/${item.location_id}`)}
            />
          ))}
          {items.length > displayed.length && (
            <Button
              variant="ghost"
              size="sm"
              className="self-start text-neutral-500"
              onClick={() => router.push("/managed-inventory?filter=low-stock")}
            >
              + {items.length - displayed.length} autres
            </Button>
          )}
        </div>
      )}
    </div>
  );
}
