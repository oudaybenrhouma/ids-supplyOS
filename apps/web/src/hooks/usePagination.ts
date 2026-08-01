/**
 * usePagination — manage page number + page_size in URL search params.
 * Syncs with Next.js router for bookmarkable, shareable paginated URLs.
 *
 * Usage:
 *   const { page, pageSize, onPageChange } = usePagination();
 */
"use client";

import { useCallback } from "react";
import { useRouter, useSearchParams, usePathname } from "next/navigation";
import { DEFAULT_PAGE_SIZE } from "@/lib/constants";

interface UsePaginationOptions {
  defaultPageSize?: number;
}

interface UsePaginationResult {
  page: number;
  pageSize: number;
  offset: number;
  onPageChange: (newPage: number) => void;
  onPageSizeChange: (newSize: number) => void;
}

export function usePagination({
  defaultPageSize = DEFAULT_PAGE_SIZE,
}: UsePaginationOptions = {}): UsePaginationResult {
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();

  const page = Math.max(1, Number(searchParams.get("page") ?? 1));
  const pageSize = Math.max(
    1,
    Number(searchParams.get("page_size") ?? defaultPageSize)
  );
  const offset = (page - 1) * pageSize;

  const updateParams = useCallback(
    (updates: Record<string, string | null>) => {
      const params = new URLSearchParams(searchParams.toString());
      Object.entries(updates).forEach(([key, val]) => {
        if (val === null) {
          params.delete(key);
        } else {
          params.set(key, val);
        }
      });
      router.push(`${pathname}?${params.toString()}`);
    },
    [router, pathname, searchParams]
  );

  const onPageChange = useCallback(
    (newPage: number) => {
      updateParams({ page: String(newPage) });
    },
    [updateParams]
  );

  const onPageSizeChange = useCallback(
    (newSize: number) => {
      updateParams({ page_size: String(newSize), page: "1" });
    },
    [updateParams]
  );

  return { page, pageSize, offset, onPageChange, onPageSizeChange };
}
