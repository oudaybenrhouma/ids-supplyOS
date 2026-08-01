/**
 * QuoteItemsTable — displays quote line items.
 * Customer variant: shows unit_price, discount, line_total.
 * IDS variant: additionally shows unit_cost + line_margin (🔴 internal).
 * Uses the `showInternal` prop — never render internal fields for customers.
 */
import { cn, formatCurrency, formatQuantity } from "@/lib/utils";
import type { QuoteItemPublic, QuoteItemInternal } from "@/types/quote";

interface QuoteItemsTableProps {
  items: QuoteItemPublic[] | QuoteItemInternal[];
  currency: string;
  showInternal?: boolean;
  className?: string;
}

export function QuoteItemsTable({
  items,
  currency,
  showInternal = false,
  className,
}: QuoteItemsTableProps) {
  if (items.length === 0) {
    return (
      <p className="text-sm text-neutral-400 italic">Aucun article dans ce devis.</p>
    );
  }

  const sorted = [...items].sort((a, b) => a.sort_order - b.sort_order);

  return (
    <div className={cn("overflow-x-auto", className)}>
      <table className="w-full min-w-full border-collapse text-sm">
        <thead>
          <tr className="border-b border-neutral-200 bg-neutral-50">
            <th className="px-3 py-2 text-left text-xs font-semibold uppercase tracking-wide text-neutral-500">
              #
            </th>
            <th className="px-3 py-2 text-left text-xs font-semibold uppercase tracking-wide text-neutral-500">
              Désignation
            </th>
            <th className="px-3 py-2 text-right text-xs font-semibold uppercase tracking-wide text-neutral-500">
              Qté
            </th>
            <th className="px-3 py-2 text-right text-xs font-semibold uppercase tracking-wide text-neutral-500 hidden sm:table-cell">
              Prix unit.
            </th>
            <th className="px-3 py-2 text-right text-xs font-semibold uppercase tracking-wide text-neutral-500 hidden sm:table-cell">
              Remise
            </th>
            {showInternal && (
              <th className="px-3 py-2 text-right text-xs font-semibold uppercase tracking-wide text-orange-600 hidden md:table-cell">
                🔴 Coût
              </th>
            )}
            <th className="px-3 py-2 text-right text-xs font-semibold uppercase tracking-wide text-neutral-500">
              Total
            </th>
          </tr>
        </thead>
        <tbody>
          {sorted.map((item, i) => {
            const internal = item as QuoteItemInternal;
            const discPct = parseFloat(item.discount_pct) * 100;

            return (
              <tr
                key={item.id}
                className={cn(
                  "border-b border-neutral-100",
                  i % 2 === 0 ? "bg-white" : "bg-neutral-50",
                )}
              >
                <td className="px-3 py-2.5 text-xs text-neutral-400">{i + 1}</td>
                <td className="px-3 py-2.5">
                  <p className="font-medium text-neutral-900">{item.product_description}</p>
                  {item.notes && (
                    <p className="text-xs text-neutral-400 mt-0.5 italic">{item.notes}</p>
                  )}
                </td>
                <td className="px-3 py-2.5 text-right font-mono text-xs">
                  {formatQuantity(item.quantity, item.unit_of_measure)}
                </td>
                <td className="px-3 py-2.5 text-right font-mono text-xs hidden sm:table-cell">
                  {formatCurrency(item.unit_price, currency)}
                </td>
                <td className="px-3 py-2.5 text-right text-xs text-neutral-500 hidden sm:table-cell">
                  {discPct > 0 ? `-${discPct.toFixed(1)}%` : "—"}
                </td>
                {showInternal && (
                  <td className="px-3 py-2.5 text-right font-mono text-xs text-orange-700 hidden md:table-cell">
                    {internal.unit_cost
                      ? formatCurrency(internal.unit_cost, currency)
                      : "—"}
                  </td>
                )}
                <td className="px-3 py-2.5 text-right font-mono text-sm font-semibold text-neutral-900">
                  {formatCurrency(item.line_total, currency)}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
