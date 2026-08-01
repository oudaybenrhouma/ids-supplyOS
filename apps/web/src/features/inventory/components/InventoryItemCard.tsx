/**
 * InventoryItemCard — compact display card for a single managed inventory item.
 * Shows: product ID, stock bar, min/current/max, stock badge, UoM.
 * Clickable if onClick is provided.
 *
 * NOTE: product name lookup is not yet available — product_id (truncated) is shown.
 * When the catalogue name-lookup endpoint is wired, swap product_id → product name here.
 */
import { Package } from "lucide-react";
import { cn } from "@/lib/utils";
import { formatQuantity, formatDate } from "@/lib/utils";
import { StockLevelBar } from "./StockLevelBar";
import { StockStatusBadge } from "./StockStatusBadge";
import { getStockUrgency } from "@/types/inventory";
import type { InventoryItem } from "@/types/inventory";

const URGENCY_BORDER: Record<string, string> = {
  out: "border-l-error",
  low: "border-l-warning",
  ok:  "border-l-success",
};

const URGENCY_BG: Record<string, string> = {
  out: "bg-error-light/30",
  low: "bg-warning-light/30",
  ok:  "",
};

interface InventoryItemCardProps {
  item: InventoryItem;
  onClick?: () => void;
  compact?: boolean;
  className?: string;
}

export function InventoryItemCard({
  item,
  onClick,
  compact = false,
  className,
}: InventoryItemCardProps) {
  const urgency = getStockUrgency(item);

  return (
    <button
      type="button"
      onClick={onClick}
      disabled={!onClick}
      className={cn(
        "flex w-full items-start gap-3 rounded-lg border-l-4 border border-neutral-200 px-4 py-3 text-left",
        "transition-colors duration-150",
        onClick && "hover:shadow-card-hover cursor-pointer",
        !onClick && "cursor-default",
        URGENCY_BORDER[urgency],
        URGENCY_BG[urgency],
        !item.is_active && "opacity-60",
        className,
      )}
    >
      {/* Icon */}
      <div className="mt-0.5 flex-shrink-0">
        <Package className="h-4 w-4 text-neutral-400" aria-hidden />
      </div>

      {/* Content */}
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-2 mb-1">
          <p className="text-sm font-semibold text-neutral-900 truncate max-w-[240px]">
            Produit {item.product_id.slice(0, 8)}…
          </p>
          <StockStatusBadge item={item} />
          {!item.is_active && (
            <span className="text-[10px] font-medium text-neutral-400 uppercase tracking-wide">
              Inactif
            </span>
          )}
        </div>

        {/* Stock bar */}
        <StockLevelBar item={item} showLabels className="mb-1" />

        {!compact && (
          <div className="mt-1.5 flex flex-wrap gap-x-4 gap-y-0.5 text-xs text-neutral-500">
            <span>
              À réapprovisionner:{" "}
              <strong>
                {formatQuantity(item.quantity_to_reorder, item.unit_of_measure)}
              </strong>
            </span>
            {item.last_count_at && (
              <span>Dernier comptage: {formatDate(item.last_count_at)}</span>
            )}
          </div>
        )}
      </div>
    </button>
  );
}
