/**
 * DataTable — generic, accessible table for paginated list data.
 * Features:
 *   - Typed column definitions with optional sort, cell renderers
 *   - Row click handler
 *   - Sticky header
 *   - Loading (skeleton rows), empty state, error state
 *   - Responsive: horizontal scroll on small viewports
 *   - WCAG: role="table", scope="col", aria-sort
 *
 * Per docs/UI_UX.md §13: dense but readable; pagination + search not infinite scroll.
 *
 * Usage:
 *   const columns: Column<RFQ>[] = [
 *     { key: "reference_number", header: "Référence", cell: (row) => <code>{row.reference_number}</code> },
 *     { key: "status", header: "Statut", cell: (row) => <StatusBadge status={row.status} type="rfq" /> },
 *   ];
 *   <DataTable columns={columns} data={rfqs} loading={isLoading} />
 */
"use client";

import { cn } from "@/lib/utils";
import { InlineLoader } from "./Spinner";
import { EmptyState, type EmptyStateProps } from "./EmptyState";
import { ErrorAlert } from "./Alert";
import { ChevronUp, ChevronDown } from "lucide-react";

// ------------------------------------------------------------------ //
// Types
// ------------------------------------------------------------------ //

export type SortDirection = "asc" | "desc" | null;

export interface Column<T> {
  /** Unique key — used as React key and sort key */
  key: string;
  /** Column header label */
  header: string;
  /** Custom cell renderer. If omitted, renders row[key] as string */
  cell?: (row: T, index: number) => React.ReactNode;
  /** Show sort icons if truthy — controlled externally via sortKey/sortDir/onSort */
  sortable?: boolean;
  /** Tailwind width class e.g. "w-48" */
  width?: string;
  /** Right-align (prices, quantities) */
  align?: "left" | "right" | "center";
  /** Hide below certain viewport */
  hideOn?: "sm" | "md" | "lg";
}

interface DataTableProps<T extends Record<string, unknown>> {
  columns: Column<T>[];
  data: T[];
  keyField?: keyof T;
  loading?: boolean;
  error?: string;
  emptyState?: Partial<EmptyStateProps>;
  /** Number of skeleton rows to show while loading */
  skeletonRows?: number;
  onRowClick?: (row: T) => void;
  className?: string;
  caption?: string;
  // Sorting (controlled)
  sortKey?: string;
  sortDir?: SortDirection;
  onSort?: (key: string) => void;
}

// ------------------------------------------------------------------ //
// Skeleton row
// ------------------------------------------------------------------ //

function SkeletonRow({ cols }: { cols: number }) {
  return (
    <tr>
      {Array.from({ length: cols }).map((_, i) => (
        <td key={i} className="px-4 py-3">
          <div className="h-4 rounded bg-neutral-200 animate-pulse" style={{ width: `${60 + (i * 13) % 40}%` }} />
        </td>
      ))}
    </tr>
  );
}

// ------------------------------------------------------------------ //
// Component
// ------------------------------------------------------------------ //

const HIDE_MAP: Record<string, string> = {
  sm: "hidden sm:table-cell",
  md: "hidden md:table-cell",
  lg: "hidden lg:table-cell",
};

const ALIGN_MAP: Record<string, string> = {
  left:   "text-left",
  right:  "text-right",
  center: "text-center",
};

export function DataTable<T extends Record<string, unknown>>({
  columns,
  data,
  keyField = "id" as keyof T,
  loading = false,
  error,
  emptyState,
  skeletonRows = 5,
  onRowClick,
  className,
  caption,
  sortKey,
  sortDir,
  onSort,
}: DataTableProps<T>) {
  const isClickable = !!onRowClick;

  return (
    <div className={cn("w-full overflow-x-auto rounded-lg border border-neutral-200 bg-white", className)}>
      <table
        className="w-full min-w-full border-collapse text-sm"
        role="table"
        aria-label={caption}
      >
        {caption && (
          <caption className="sr-only">{caption}</caption>
        )}

        {/* ---- Head ---- */}
        <thead>
          <tr className="border-b border-neutral-200 bg-neutral-50">
            {columns.map((col) => {
              const isSorted = sortKey === col.key;
              return (
                <th
                  key={col.key}
                  scope="col"
                  className={cn(
                    "px-4 py-3 text-left text-xs font-semibold uppercase tracking-wider text-neutral-500",
                    col.width,
                    col.hideOn && HIDE_MAP[col.hideOn],
                    col.align && ALIGN_MAP[col.align],
                    col.sortable && "cursor-pointer select-none hover:bg-neutral-100",
                  )}
                  aria-sort={
                    isSorted
                      ? sortDir === "asc"
                        ? "ascending"
                        : "descending"
                      : col.sortable
                      ? "none"
                      : undefined
                  }
                  onClick={col.sortable ? () => onSort?.(col.key) : undefined}
                >
                  <span className="flex items-center gap-1">
                    {col.header}
                    {col.sortable && (
                      <span className="flex flex-col" aria-hidden>
                        <ChevronUp
                          className={cn(
                            "h-2.5 w-2.5 -mb-1",
                            isSorted && sortDir === "asc"
                              ? "text-brand-600"
                              : "text-neutral-300",
                          )}
                        />
                        <ChevronDown
                          className={cn(
                            "h-2.5 w-2.5",
                            isSorted && sortDir === "desc"
                              ? "text-brand-600"
                              : "text-neutral-300",
                          )}
                        />
                      </span>
                    )}
                  </span>
                </th>
              );
            })}
          </tr>
        </thead>

        {/* ---- Body ---- */}
        <tbody>
          {/* Error state */}
          {error && !loading && (
            <tr>
              <td colSpan={columns.length} className="px-4 py-6">
                <ErrorAlert title="Erreur de chargement">{error}</ErrorAlert>
              </td>
            </tr>
          )}

          {/* Loading skeletons */}
          {loading &&
            Array.from({ length: skeletonRows }).map((_, i) => (
              <SkeletonRow key={i} cols={columns.length} />
            ))}

          {/* Empty state */}
          {!loading && !error && data.length === 0 && (
            <tr>
              <td colSpan={columns.length}>
                <EmptyState
                  title={emptyState?.title ?? "Aucun résultat"}
                  description={emptyState?.description}
                  icon={emptyState?.icon}
                  action={emptyState?.action}
                />
              </td>
            </tr>
          )}

          {/* Data rows */}
          {!loading &&
            !error &&
            data.map((row, rowIndex) => {
              const key = String(row[keyField] ?? rowIndex);
              return (
                <tr
                  key={key}
                  className={cn(
                    "border-b border-neutral-100 transition-colors duration-100",
                    isClickable
                      ? "cursor-pointer hover:bg-brand-50 focus-within:bg-brand-50"
                      : "hover:bg-neutral-50",
                  )}
                  onClick={isClickable ? () => onRowClick(row) : undefined}
                  tabIndex={isClickable ? 0 : undefined}
                  role={isClickable ? "button" : undefined}
                  onKeyDown={
                    isClickable
                      ? (e) => e.key === "Enter" && onRowClick(row)
                      : undefined
                  }
                >
                  {columns.map((col) => (
                    <td
                      key={col.key}
                      className={cn(
                        "px-4 py-3 text-neutral-800",
                        col.hideOn && HIDE_MAP[col.hideOn],
                        col.align && ALIGN_MAP[col.align],
                      )}
                    >
                      {col.cell
                        ? col.cell(row, rowIndex)
                        : String(row[col.key] ?? "—")}
                    </td>
                  ))}
                </tr>
              );
            })}
        </tbody>
      </table>
    </div>
  );
}
