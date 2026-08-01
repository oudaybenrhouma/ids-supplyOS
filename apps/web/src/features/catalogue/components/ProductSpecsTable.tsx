/**
 * ProductSpecsTable — displays structured technical specifications.
 * Customer-safe: only renders spec_name, spec_value, spec_unit.
 * Grouped by sort_order for consistent display.
 */
import { cn } from "@/lib/utils";
import type { ProductSpec } from "@/types/catalogue";

interface ProductSpecsTableProps {
  specs: ProductSpec[];
  className?: string;
}

export function ProductSpecsTable({ specs, className }: ProductSpecsTableProps) {
  if (specs.length === 0) {
    return (
      <p className="text-sm text-neutral-400 italic">
        Aucune spécification technique disponible.
      </p>
    );
  }

  const sorted = [...specs].sort((a, b) => a.sort_order - b.sort_order);

  return (
    <div
      className={cn(
        "overflow-hidden rounded-md border border-neutral-200",
        className,
      )}
      role="table"
      aria-label="Spécifications techniques"
    >
      <div className="bg-neutral-50 px-3 py-2 text-[10px] font-semibold uppercase tracking-wider text-neutral-500">
        Spécifications techniques
      </div>
      {sorted.map((spec, i) => (
        <div
          key={spec.id}
          className={cn(
            "flex items-start justify-between gap-4 px-3 py-2 text-sm",
            i % 2 === 0 ? "bg-white" : "bg-neutral-50",
            i < sorted.length - 1 && "border-b border-neutral-100",
          )}
          role="row"
        >
          <span
            className="font-medium text-neutral-700 min-w-[140px] flex-shrink-0"
            role="cell"
          >
            {spec.spec_name}
          </span>
          <span className="text-neutral-900 text-right" role="cell">
            {spec.spec_value}
            {spec.spec_unit && (
              <span className="ml-1 text-neutral-500 text-xs">{spec.spec_unit}</span>
            )}
          </span>
        </div>
      ))}
    </div>
  );
}
