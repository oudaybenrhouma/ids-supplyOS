/**
 * Pagination — page controls for DataTable and list pages.
 * Shows prev/next buttons + page numbers with ellipsis for large ranges.
 * Accessible: aria-label, aria-current on active page.
 */
"use client";

import { ChevronLeft, ChevronRight, ChevronsLeft, ChevronsRight } from "lucide-react";
import { cn } from "@/lib/utils";
import { Button } from "./Button";
import { Select } from "./Select";
import { DEFAULT_PAGE_SIZE } from "@/lib/constants";

interface PaginationProps {
  page: number;
  pageSize: number;
  total: number;
  onPageChange: (page: number) => void;
  onPageSizeChange?: (size: number) => void;
  pageSizeOptions?: number[];
  className?: string;
  /** Show "X–Y of N results" summary */
  showSummary?: boolean;
}

const PAGE_SIZE_OPTIONS = [10, 25, 50, 100].map((n) => ({
  value: String(n),
  label: `${n} / page`,
}));

export function Pagination({
  page,
  pageSize,
  total,
  onPageChange,
  onPageSizeChange,
  pageSizeOptions,
  className,
  showSummary = true,
}: PaginationProps) {
  const totalPages = Math.max(1, Math.ceil(total / pageSize));
  const from = Math.min((page - 1) * pageSize + 1, total);
  const to   = Math.min(page * pageSize, total);

  const options = (pageSizeOptions ?? [10, 25, 50, 100]).map((n) => ({
    value: String(n),
    label: `${n} / page`,
  }));

  // Build page number range with ellipsis
  const getPages = (): (number | "…")[] => {
    if (totalPages <= 7) return Array.from({ length: totalPages }, (_, i) => i + 1);
    const pages: (number | "…")[] = [1];
    if (page > 4)  pages.push("…");
    for (let p = Math.max(2, page - 2); p <= Math.min(totalPages - 1, page + 2); p++) {
      pages.push(p);
    }
    if (page < totalPages - 3) pages.push("…");
    pages.push(totalPages);
    return pages;
  };

  if (total === 0) return null;

  return (
    <div className={cn("flex flex-wrap items-center justify-between gap-3 py-3", className)}>
      {/* Summary */}
      {showSummary && (
        <p className="text-xs text-neutral-500">
          {from}–{to} sur {total} résultat{total !== 1 ? "s" : ""}
        </p>
      )}

      {/* Controls */}
      <div className="flex items-center gap-2">
        {/* Page size */}
        {onPageSizeChange && (
          <Select
            value={String(pageSize)}
            onValueChange={(v) => {
              onPageSizeChange(Number(v));
              onPageChange(1);
            }}
            options={options}
            triggerClassName="w-32 text-xs"
          />
        )}

        {/* First */}
        <Button
          variant="outline"
          size="icon-sm"
          onClick={() => onPageChange(1)}
          disabled={page === 1}
          aria-label="Première page"
        >
          <ChevronsLeft className="h-3.5 w-3.5" aria-hidden />
        </Button>

        {/* Prev */}
        <Button
          variant="outline"
          size="icon-sm"
          onClick={() => onPageChange(page - 1)}
          disabled={page === 1}
          aria-label="Page précédente"
        >
          <ChevronLeft className="h-3.5 w-3.5" aria-hidden />
        </Button>

        {/* Page numbers */}
        <div className="flex items-center gap-1">
          {getPages().map((p, i) =>
            p === "…" ? (
              <span key={`ellipsis-${i}`} className="px-1 text-xs text-neutral-400">
                …
              </span>
            ) : (
              <button
                key={p}
                onClick={() => onPageChange(p)}
                aria-label={`Page ${p}`}
                aria-current={p === page ? "page" : undefined}
                className={cn(
                  "h-7 w-7 rounded text-xs font-medium transition-colors",
                  p === page
                    ? "bg-brand-600 text-white"
                    : "text-neutral-700 hover:bg-neutral-100",
                )}
              >
                {p}
              </button>
            ),
          )}
        </div>

        {/* Next */}
        <Button
          variant="outline"
          size="icon-sm"
          onClick={() => onPageChange(page + 1)}
          disabled={page === totalPages}
          aria-label="Page suivante"
        >
          <ChevronRight className="h-3.5 w-3.5" aria-hidden />
        </Button>

        {/* Last */}
        <Button
          variant="outline"
          size="icon-sm"
          onClick={() => onPageChange(totalPages)}
          disabled={page === totalPages}
          aria-label="Dernière page"
        >
          <ChevronsRight className="h-3.5 w-3.5" aria-hidden />
        </Button>
      </div>
    </div>
  );
}
