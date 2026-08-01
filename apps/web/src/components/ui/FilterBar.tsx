/**
 * FilterBar — search input + status/type filter chips for list pages.
 * Per docs/UI_UX.md §13: always visible filters, not hidden behind dropdowns.
 *
 * Usage:
 *   <FilterBar
 *     search={search}
 *     onSearchChange={setSearch}
 *     filters={[
 *       { key: "status", label: "Statut", value: status, options: STATUS_OPTIONS, onChange: setStatus },
 *     ]}
 *     actions={<Button>Nouvelle demande</Button>}
 *   />
 */
"use client";

import { Search, X } from "lucide-react";
import { cn } from "@/lib/utils";
import { Input } from "./Input";
import { Select, type SelectOption } from "./Select";
import { Button } from "./Button";

interface FilterDefinition {
  key: string;
  label: string;
  value: string | undefined;
  options: SelectOption[];
  onChange: (value: string | undefined) => void;
  placeholder?: string;
  /** Width override for this filter's Select */
  width?: string;
}

interface FilterBarProps {
  /** Controlled search string */
  search?: string;
  onSearchChange?: (value: string) => void;
  searchPlaceholder?: string;
  /** Filter definitions (each renders a Select) */
  filters?: FilterDefinition[];
  /** Slot for page-level primary CTA (e.g. "Nouveau devis" button) */
  actions?: React.ReactNode;
  className?: string;
  /** Show "Clear filters" button when any filter or search is active */
  onClearAll?: () => void;
}

export function FilterBar({
  search = "",
  onSearchChange,
  searchPlaceholder = "Rechercher…",
  filters = [],
  actions,
  className,
  onClearAll,
}: FilterBarProps) {
  const hasActiveFilters =
    search.length > 0 || filters.some((f) => f.value !== undefined && f.value !== "");

  return (
    <div
      className={cn(
        "flex flex-col gap-3 sm:flex-row sm:flex-wrap sm:items-center",
        className,
      )}
    >
      {/* Search */}
      {onSearchChange && (
        <div className="min-w-[180px] flex-1 sm:max-w-xs">
          <Input
            type="search"
            value={search}
            onChange={(e) => onSearchChange(e.target.value)}
            placeholder={searchPlaceholder}
            prefixIcon={<Search className="h-4 w-4" />}
            suffix={
              search ? (
                <button
                  type="button"
                  onClick={() => onSearchChange("")}
                  className="text-neutral-400 hover:text-neutral-600"
                  aria-label="Effacer la recherche"
                >
                  <X className="h-3.5 w-3.5" aria-hidden />
                </button>
              ) : undefined
            }
          />
        </div>
      )}

      {/* Filters */}
      {filters.map((f) => (
        <div key={f.key} className={cn("min-w-[140px]", f.width)}>
          <Select
            value={f.value ?? ""}
            onValueChange={(v) => f.onChange(v === "" ? undefined : v)}
            placeholder={f.placeholder ?? f.label}
            options={[
              { value: "", label: `Tous — ${f.label}` },
              ...f.options,
            ]}
          />
        </div>
      ))}

      {/* Clear all */}
      {hasActiveFilters && onClearAll && (
        <Button
          variant="ghost"
          size="sm"
          onClick={onClearAll}
          className="text-neutral-500"
        >
          <X className="h-3.5 w-3.5" aria-hidden />
          Effacer
        </Button>
      )}

      {/* Spacer + actions */}
      {actions && (
        <div className="ml-auto flex items-center gap-2 sm:ml-auto">
          {actions}
        </div>
      )}
    </div>
  );
}
