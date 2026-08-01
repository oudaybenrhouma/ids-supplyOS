"use client";
/**
 * CatalogueFilters — search + category + brand filter bar for the catalogue.
 * Syncs with URL search params for bookmarkable, shareable URLs.
 */
import { useRouter, usePathname, useSearchParams } from "next/navigation";
import { useCallback } from "react";
import { FilterBar } from "@/components/ui/FilterBar";
import type { Category, Brand } from "@/types/catalogue";

interface CatalogueFiltersProps {
  categories: Category[];
  brands: Brand[];
  actions?: React.ReactNode;
}

export function CatalogueFilters({
  categories,
  brands,
  actions,
}: CatalogueFiltersProps) {
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();

  const search      = searchParams.get("q") ?? "";
  const categoryId  = searchParams.get("category_id") ?? undefined;
  const brandId     = searchParams.get("brand_id") ?? undefined;

  const updateParam = useCallback(
    (key: string, value: string | undefined) => {
      const params = new URLSearchParams(searchParams.toString());
      if (value) {
        params.set(key, value);
      } else {
        params.delete(key);
      }
      params.delete("page"); // Reset to page 1 on filter change
      router.push(`${pathname}?${params.toString()}`);
    },
    [router, pathname, searchParams],
  );

  const handleClearAll = useCallback(() => {
    router.push(pathname);
  }, [router, pathname]);

  const categoryOptions = categories
    .filter((c) => c.is_active)
    .map((c) => ({ value: c.id, label: c.name }));

  const brandOptions = brands
    .filter((b) => b.is_active)
    .map((b) => ({ value: b.id, label: b.name }));

  const hasFilters = !!search || !!categoryId || !!brandId;

  return (
    <FilterBar
      search={search}
      onSearchChange={(v) => updateParam("q", v || undefined)}
      searchPlaceholder="Rechercher par nom, SKU, description…"
      filters={[
        {
          key: "category",
          label: "Catégorie",
          value: categoryId,
          options: categoryOptions,
          onChange: (v) => updateParam("category_id", v),
          placeholder: "Toutes catégories",
          width: "min-w-[160px]",
        },
        ...(brandOptions.length > 0
          ? [
              {
                key: "brand",
                label: "Marque",
                value: brandId,
                options: brandOptions,
                onChange: (v: string | undefined) => updateParam("brand_id", v),
                placeholder: "Toutes marques",
                width: "min-w-[140px]",
              },
            ]
          : []),
      ]}
      onClearAll={hasFilters ? handleClearAll : undefined}
      actions={actions}
    />
  );
}
