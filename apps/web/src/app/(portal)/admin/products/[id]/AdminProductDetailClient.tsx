"use client";
/**
 * AdminProductDetailClient — view + edit a product (IDS internal only).
 * Shows the ProductForm pre-filled with existing product data.
 * Also shows the specs editor.
 */
import { useRouter } from "next/navigation";
import { Package } from "lucide-react";
import { PageHeader } from "@/components/ui/PageHeader";
import { Tabs, type TabItem } from "@/components/ui/Tabs";
import { ProductForm } from "@/features/catalogue/components/ProductForm";
import { ProductSpecsTable } from "@/features/catalogue/components/ProductSpecsTable";
import { PageLoader } from "@/components/ui/Spinner";
import { ErrorState, NotFoundState } from "@/components/ui/StateViews";
import {
  useProduct,
  useCategories,
  useBrands,
  useProductSpecs,
  useUpdateProduct,
} from "@/features/catalogue/hooks/useCatalogueData";
import { useToast } from "@/hooks/useToast";
import type { ProductInternal, UpdateProductPayload } from "@/types/catalogue";
import { Badge } from "@/components/ui/Badge";
import { PRODUCT_STATUS_LABELS } from "@/types/catalogue";

interface AdminProductDetailClientProps {
  productId: string;
}

export function AdminProductDetailClient({ productId }: AdminProductDetailClientProps) {
  const router = useRouter();
  const { success } = useToast();
  const { data: product, isLoading, error } = useProduct(productId);
  const { data: specs = [] } = useProductSpecs(productId);
  const { data: categories = [] } = useCategories();
  const { data: brands = [] } = useBrands();
  const updateMutation = useUpdateProduct(productId);

  if (isLoading) return <PageLoader message="Chargement du produit…" />;
  if (error) return <ErrorState message="Impossible de charger ce produit." />;
  if (!product) {
    return (
      <NotFoundState
        label="Produit introuvable"
        backHref="/admin/products"
        backLabel="Retour au catalogue"
      />
    );
  }

  const internal = product as ProductInternal;

  const handleUpdate = async (payload: UpdateProductPayload) => {
    await updateMutation.mutateAsync(payload);
    success("Produit mis à jour", product.name);
  };

  const tabs: TabItem[] = [
    {
      value: "edit",
      label: "Modifier",
      content: (
        <div className="max-w-3xl">
          <ProductForm
            product={internal}
            categories={categories}
            brands={brands}
            onSubmit={handleUpdate}
            onCancel={() => router.push("/admin/products")}
          />
        </div>
      ),
    },
    {
      value: "specs",
      label: `Spécifications (${specs.length})`,
      content: (
        <div className="max-w-2xl">
          <ProductSpecsTable specs={specs} />
          <p className="mt-3 text-xs text-neutral-500">
            Pour modifier les spécifications, utilisez l&apos;API PUT /products/{productId}/specs.
          </p>
        </div>
      ),
    },
  ];

  return (
    <div>
      <PageHeader
        title={product.name}
        subtitle={product.sku}
        backHref="/admin/products"
        backLabel="Retour au catalogue"
        actions={
          <Badge
            variant={
              product.status === "active"
                ? "success"
                : product.status === "draft"
                ? "warning"
                : "default"
            }
          >
            {PRODUCT_STATUS_LABELS[product.status as keyof typeof PRODUCT_STATUS_LABELS] ?? product.status}
          </Badge>
        }
      />

      <Tabs tabs={tabs} defaultValue="edit" />
    </div>
  );
}
