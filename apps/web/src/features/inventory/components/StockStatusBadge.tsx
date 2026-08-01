/**
 * StockStatusBadge — coloured badge for stock urgency level.
 * Uses the shared Badge component from the design system.
 * Pure display — no state.
 */
import { Badge } from "@/components/ui/Badge";
import { getStockUrgency } from "@/types/inventory";
import type { InventoryItem } from "@/types/inventory";

interface StockStatusBadgeProps {
  item: InventoryItem;
  className?: string;
}

const URGENCY_LABEL: Record<string, string> = {
  out: "Épuisé",
  low: "Stock faible",
  ok:  "En stock",
};

const URGENCY_VARIANT: Record<
  string,
  "error" | "warning" | "success"
> = {
  out: "error",
  low: "warning",
  ok:  "success",
};

export function StockStatusBadge({ item, className }: StockStatusBadgeProps) {
  const urgency = getStockUrgency(item);
  return (
    <Badge
      variant={URGENCY_VARIANT[urgency]}
      dot
      className={className}
    >
      {URGENCY_LABEL[urgency]}
    </Badge>
  );
}
