"use client";
/**
 * ProductDetailClient — customer-facing product detail page.
 * Shows: image, name, SKU, brand, price, description, specs, and documents.
 * Customer-safe: never shows cost_price or internal fields.
 */
import { useRouter } from "next/navigation";
import Image from "next/image";
import {
  Package,
  Tag,
  ArrowLeft,
  ShoppingCart,
  FileText,
  Info,
} from "lucide-react";
import { cn, formatCurrency, formatQuantity } from "@/lib/utils";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { Tabs, type TabItem } from "@/components/ui/Tabs";
import { PageLoader, InlineLoader } from "@/components/ui/Spinner";
import { NotFoundState, ErrorState } from "@/components/ui/StateViews";
import { DocumentList } from "@/components/ui/DocumentViewer";
import { PermissionGate, IDSGate } from "@/components/ui/PermissionGate";
import { ProductSpecsTable } from "@/features/catalogue/components/ProductSpecsTable";
import { useProduct } from "@/features/catalogue/hooks/useCatalogueData";
import { useAuth } from "@/lib/auth/auth-context";
import { PRODUCT_STATUS_LABELS, PRODUCT_VISIBILITY_LABELS } from "@/types/catalogue";
import type { ProductInternal } from "@/types/catalogue";

interface ProductDetailClientProps {
  productId: string;
}

export function ProductDetailClient({ productId }: ProductDetailClientProps) {
  const router = useRouter();
  const { isIDSInternal } = useAuth();
  const { data: product, isLoading, error } = useProduct(productId);

  if (isLoading) return <PageLoader message="Chargement du produit…" />;

  if (error) {
    return (
      <ErrorState
        message="Impossible de charger ce produit."
        onRetry={() => router.refresh()}
      />
    );
  }

  if (!product) {
    return (
      <NotFoundState
        label="Produit introuvable"
        description="Ce produit n'existe pas ou n'est pas accessible."
        backHref="/catalogue"
        backLabel="Retour au catalogue"
      />
    );
  }

  const internal = product as ProductInternal;
  const hasPrice = product.list_price !== null && !product.is_quote_based;

  const tabs: TabItem[] = [
    {
      value: "description",
      label: "Description",
      content: (
        <div className="prose prose-sm max-w-none text-neutral-700">
          {product.description ? (
            <p className="whitespace-pre-wrap">{product.description}</p>
          ) : (
            <p className="text-neutral-400 italic">
              Aucune description détaillée disponible.
            </p>
          )}
        </div>
      ),
    },
    {
      value: "specs",
      label: `Spécifications (${product.specs.length})`,
      content: <ProductSpecsTable specs={product.specs} />,
    },
    {
      value: "documents",
      label: "Documents",
      content: (
        <div className="text-sm text-neutral-500 italic">
          Téléchargement de documents disponible via le formulaire de demande.
        </div>
      ),
    },
  ];

  return (
    <div>
      {/* Back */}
      <button
        type="button"
        onClick={() => router.back()}
        className="mb-4 flex items-center gap-1 text-sm text-neutral-500 hover:text-neutral-700 transition-colors"
      >
        <ArrowLeft className="h-3.5 w-3.5" aria-hidden />
        Retour
      </button>

      {/* Main product layout */}
      <div className="grid gap-8 lg:grid-cols-2">
        {/* Left: image */}
        <div className="relative aspect-square overflow-hidden rounded-lg border border-neutral-200 bg-neutral-50">
          {product.primary_image_url ? (
            <Image
              src={product.primary_image_url}
              alt={product.name}
              fill
              sizes="(max-width: 1024px) 100vw, 50vw"
              className="object-contain p-6"
              priority
            />
          ) : (
            <div className="flex h-full items-center justify-center" aria-hidden>
              <Package className="h-24 w-24 text-neutral-200" />
            </div>
          )}
        </div>

        {/* Right: info */}
        <div className="flex flex-col gap-4">
          {/* SKU + status badges */}
          <div className="flex flex-wrap items-center gap-2">
            <code className="text-xs font-mono text-neutral-400">{product.sku}</code>
            {isIDSInternal && (
              <>
                <Badge
                  variant={
                    product.status === "active"
                      ? "success"
                      : product.status === "draft"
                      ? "warning"
                      : "default"
                  }
                  className="text-[10px]"
                >
                  {PRODUCT_STATUS_LABELS[product.status as keyof typeof PRODUCT_STATUS_LABELS] ?? product.status}
                </Badge>
                <Badge variant="outline" className="text-[10px]">
                  {PRODUCT_VISIBILITY_LABELS[product.visibility as keyof typeof PRODUCT_VISIBILITY_LABELS] ?? product.visibility}
                </Badge>
              </>
            )}
          </div>

          {/* Name */}
          <h1 className="text-2xl font-bold text-neutral-900 leading-snug">
            {product.name}
          </h1>

          {/* Brand */}
          {product.brand_name && (
            <p className="text-sm text-neutral-500">Marque: <strong>{product.brand_name}</strong></p>
          )}

          {/* Short description */}
          {product.short_description && (
            <p className="text-sm text-neutral-700 leading-relaxed">
              {product.short_description}
            </p>
          )}

          {/* Tags */}
          {product.tags && product.tags.length > 0 && (
            <div className="flex flex-wrap gap-1.5">
              {product.tags.map((tag) => (
                <span
                  key={tag}
                  className="inline-flex items-center gap-1 rounded-full bg-neutral-100 px-2.5 py-0.5 text-xs text-neutral-600"
                >
                  <Tag className="h-3 w-3" aria-hidden />
                  {tag}
                </span>
              ))}
            </div>
          )}

          {/* Price block */}
          <div className="rounded-lg border border-neutral-200 bg-neutral-50 p-4">
            {product.is_quote_based ? (
              <div>
                <p className="text-sm text-neutral-600">Prix sur devis</p>
                <p className="mt-0.5 text-xs text-neutral-500">
                  Soumettez une demande de devis pour obtenir un prix personnalisé.
                </p>
              </div>
            ) : hasPrice ? (
              <div>
                <p className="text-2xl font-bold text-neutral-900 tabular-nums">
                  {formatCurrency(product.list_price, product.currency)}
                </p>
                <p className="text-xs text-neutral-500">
                  par {product.unit_of_measure}
                  {product.min_order_quantity && (
                    <> · Min. {formatQuantity(product.min_order_quantity, product.unit_of_measure)}</>
                  )}
                </p>
              </div>
            ) : (
              <p className="text-sm text-neutral-500">Prix sur demande</p>
            )}
          </div>

          {/* IDS internal info */}
          <IDSGate>
            {internal.cost_price && (
              <div className="rounded-md border border-orange-200 bg-orange-50 px-3 py-2 text-xs text-orange-800">
                <strong>🔴 Interne:</strong>{" "}
                Coût: {formatCurrency(internal.cost_price, product.currency)}
                {internal.lead_time_days !== null && (
                  <> · Délai: {internal.lead_time_days}j</>
                )}
                {internal.supplier_id && (
                  <> · Fournisseur: {internal.supplier_id}</>
                )}
              </div>
            )}
          </IDSGate>

          {/* Actions */}
          <div className="flex flex-wrap gap-3 mt-auto">
            <PermissionGate permission="rfq:create">
              <Button
                variant="primary"
                onClick={() =>
                  router.push(
                    `/rfqs/new?product_id=${product.id}&product_name=${encodeURIComponent(product.name)}`,
                  )
                }
              >
                <ShoppingCart className="h-4 w-4" aria-hidden />
                Demander un devis
              </Button>
            </PermissionGate>
            <PermissionGate permission="catalogue:manage">
              <Button
                variant="outline"
                onClick={() => router.push(`/admin/products/${product.id}`)}
              >
                Modifier le produit
              </Button>
            </PermissionGate>
          </div>
        </div>
      </div>

      {/* Tabs: description, specs, documents */}
      <div className="mt-8">
        <Tabs tabs={tabs} defaultValue="description" />
      </div>
    </div>
  );
}
