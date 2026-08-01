"use client";
/**
 * CataloguePageClient — customer product catalogue with search/filter/pagination.
 * Reads all params from URL search params (bookmarkable URLs).
 * Backend automatically shows only customer-visible products.
 */
import { useSearchParams } from "next/navigation";
import { useRouter } from "next/navigation";
import { PageHeader } from "@/components/ui/PageHeader";
import { Pagination } from "@/components/ui/Pagination";
import { EmptyListState, ErrorState } from "@/components/ui/StateViews";
import { useProducts, useCategories, useBrands } from "@/features/catalogue/hooks/useCatalogueData";
import { ProductGrid } from "@/features/catalogue/components/ProductCard";
import { CatalogueFilters } from "@/features/catalogue/components/CatalogueFilters";
import { useAuth } from "@/lib/auth/auth-context";
import { PermissionGate } from "@/components/ui/PermissionGate";
import { Button } from "@/components/ui/Button";
import { Package, Plus } from "lucide-react";
import { DEFAULT_PAGE_SIZE } from "@/lib/constants";

export function CataloguePageClient() {
  const searchParams = useSearchParams();
  const router = useRouter();
  const { isIDSInternal } = useAuth();

  const page       = Math.max(1, Number(searchParams.get("page") ?? 1));
  const pageSize   = Math.max(1, Number(searchParams.get("page_size") ?? DEFAULT_PAGE_SIZE));
  const q          = searchParams.get("q") ?? undefined;
  const categoryId = searchParams.get("category_id") ?? undefined;
  const brandId    = searchParams.get("brand_id") ?? undefined;

  const { data, isLoading, error, refetch } = useProducts({
    page,
    page_size: pageSize,
    q,
    category_id: categoryId,
    brand_id: brandId,
  });

  const { data: categories = [] } = useCategories();
  const { data: brands = [] }     = useBrands();

  const products = data?.items ?? [];
  const total    = data?.total ?? 0;

  const handlePageChange = (newPage: number) => {
    const params = new URLSearchParams(searchParams.toString());
    params.set("page", String(newPage));
    router.push(`/catalogue?${params.toString()}`);
  };

  return (
    <div>
      <PageHeader
        title="Catalogue produits"
        subtitle="Parcourez notre gamme de produits industriels"
        actions={
          <PermissionGate permission="catalogue:manage">
            <Button
              size="sm"
              onClick={() => router.push("/admin/products/new")}
            >
              <Plus className="h-4 w-4" aria-hidden />
              Nouveau produit
            </Button>
          </PermissionGate>
        }
      />

      {/* Filters */}
      <div className="mb-5">
        <CatalogueFilters categories={categories} brands={brands} />
      </div>

      {/* Result count */}
      {!isLoading && !error && (
        <p className="mb-4 text-xs text-neutral-500">
          {total === 0
            ? "Aucun résultat"
            : `${total} produit${total > 1 ? "s" : ""} trouvé${total > 1 ? "s" : ""}`}
        </p>
      )}

      {/* Error */}
      {error && (
        <ErrorState
          message="Impossible de charger le catalogue. Vérifiez votre connexion."
          onRetry={() => refetch()}
        />
      )}

      {/* Empty */}
      {!isLoading && !error && products.length === 0 && (
        <EmptyListState
          icon={Package}
          title="Aucun produit"
          description={
            q
              ? `Aucun résultat pour "${q}". Essayez un autre terme.`
              : "Le catalogue est vide pour le moment."
          }
          action={
            q
              ? { label: "Effacer la recherche", onClick: () => router.push("/catalogue") }
              : undefined
          }
        />
      )}

      {/* Product grid */}
      {(isLoading || products.length > 0) && (
        <ProductGrid
          products={products}
          loading={isLoading}
          href={(p) => `/catalogue/${p.id}`}
          showStatus={isIDSInternal}
        />
      )}

      {/* Pagination */}
      {!isLoading && total > pageSize && (
        <div className="mt-6">
          <Pagination
            page={page}
            pageSize={pageSize}
            total={total}
            onPageChange={handlePageChange}
          />
        </div>
      )}
    </div>
  );
}
