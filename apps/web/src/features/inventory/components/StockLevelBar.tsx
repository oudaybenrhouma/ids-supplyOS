/**
 * StockLevelBar — visual min/current/max progress bar for a single inventory item.
 * Pure display — no side effects.
 *
 * Layout:
 *   [Min label] [████░░░░░░ 40%] [Max label]
 *
 * Color:
 *   - Red bar   → stock = 0 ("out")
 *   - Amber bar → is_low_stock = true ("low")
 *   - Green bar → normal
 */
import { cn } from "@/lib/utils";
import { formatQuantity } from "@/lib/utils";
import { getStockFillPercent, getStockUrgency } from "@/types/inventory";
import type { InventoryItem } from "@/types/inventory";

interface StockLevelBarProps {
  item: InventoryItem;
  showLabels?: boolean;
  className?: string;
}

const BAR_COLOR: Record<string, string> = {
  out: "bg-error",
  low: "bg-warning",
  ok:  "bg-success",
};

const TEXT_COLOR: Record<string, string> = {
  out: "text-error",
  low: "text-warning-dark",
  ok:  "text-success-dark",
};

export function StockLevelBar({
  item,
  showLabels = true,
  className,
}: StockLevelBarProps) {
  const urgency = getStockUrgency(item);
  const pct     = getStockFillPercent(item);

  return (
    <div className={cn("w-full", className)}>
      {/* Progress bar */}
      <div
        className="relative h-2 w-full rounded-full bg-neutral-200 overflow-hidden"
        role="progressbar"
        aria-valuenow={pct}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label={`Stock: ${pct}% de la capacité maximale`}
      >
        <div
          className={cn(
            "h-full rounded-full transition-all duration-300",
            BAR_COLOR[urgency],
          )}
          style={{ width: `${pct}%` }}
        />
      </div>

      {/* Labels */}
      {showLabels && (
        <div className="mt-1 flex items-center justify-between text-[11px] text-neutral-500">
          <span>
            Min:{" "}
            <span className="font-medium">
              {formatQuantity(item.min_quantity, item.unit_of_measure)}
            </span>
          </span>
          <span className={cn("font-semibold", TEXT_COLOR[urgency])}>
            {formatQuantity(item.current_quantity, item.unit_of_measure)}
          </span>
          <span>
            Max:{" "}
            <span className="font-medium">
              {formatQuantity(item.max_quantity, item.unit_of_measure)}
            </span>
          </span>
        </div>
      )}
    </div>
  );
}
