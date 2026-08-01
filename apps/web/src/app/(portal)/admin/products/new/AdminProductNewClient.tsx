"use client";
/**
 * AdminProductNewClient — create a new product (IDS internal only).
 */
import { useRouter } from "next/navigation";
import { PageHeader } from "@/components/ui/PageHeader";
import { ProductForm } from "@/features/catalogue/components/ProductForm";
import { useCreateProduct, useCategories, useBrands } from "@/features/catalogue/hooks/useCatalogueData";
import { useToast } from "@/hooks/useToast";
import type { CreateProductPayload } from "@/types/catalogue";

export function AdminProductNewClient() {
  const router = useRouter();
  const { success, error: toastError } = useToast();
  const createMutation = useCreateProduct();
  const { data: categories = [] } = useCategories();
  const { data: brands = [] } = useBrands();

  const handleSubmit = async (payload: CreateProductPayload) => {
    const product = await createMutation.mutateAsync(payload);
    success("Produit créé", payload.name);
    router.push(`/admin/products/${product.id}`);
  };

  return (
    <div className="max-w-3xl">
      <PageHeader
        title="Nouveau produit"
        subtitle="Créer un produit dans le catalogue IDS"
        backHref="/admin/products"
        backLabel="Retour au catalogue"
      />
      <ProductForm
        categories={categories}
        brands={brands}
        onSubmit={handleSubmit}
        onCancel={() => router.push("/admin/products")}
        isCreating
      />
    </div>
  );
}
