"use client";
/**
 * ProductCard — compact product display for the catalogue grid.
 * Customer-safe: never renders cost_price or internal fields.
 * Two variants: grid card (default) and list row.
 *
 * Per docs/UI_UX.md: industrial feel — focus on SKU, specs, price.
 */
import Image from "next/image";
import Link from "next/link";
import { Package, Tag, ArrowRight } from "lucide-react";
import { cn, formatCurrency } from "@/lib/utils";
import { Badge } from "@/components/ui/Badge";
import type { ProductPublic } from "@/types/catalogue";

// ------------------------------------------------------------------ //
// Helpers
// ------------------------------------------------------------------ //

function ProductImage({
  src,
  alt,
  className,
}: {
  src: string | null;
  alt: string;
  className?: string;
}) {
  if (src) {
    return (
      <div className={cn("relative overflow-hidden bg-neutral-100", className)}>
        <Image
          src={src}
          alt={alt}
          fill
          sizes="(max-width: 640px) 100vw, (max-width: 1024px) 50vw, 25vw"
          className="object-contain p-3"
        />
      </div>
    );
  }
  return (
    <div
      className={cn(
        "flex items-center justify-center bg-neutral-100",
        className,
      )}
      aria-hidden
    >
      <Package className="h-10 w-10 text-neutral-300" />
    </div>
  );
}

// ------------------------------------------------------------------ //
// Grid card
// ------------------------------------------------------------------ //

interface ProductCardProps {
  product: ProductPublic;
  href: string;
  showStatus?: boolean;
  className?: string;
}

export function ProductCard({
  product,
  href,
  showStatus = false,
  className,
}: ProductCardProps) {
  const hasPrice = product.list_price !== null && !product.is_quote_based;

  return (
    <Link
      href={href}
      className={cn(
        "card group flex flex-col overflow-hidden",
        "transition-all duration-150 hover:shadow-card-hover hover:-translate-y-0.5",
        "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-600 focus-visible:ring-offset-2",
        className,
      )}
      aria-label={`${product.name} — ${product.sku}`}
    >
      {/* Image */}
      <ProductImage
        src={product.primary_image_url}
        alt={product.name}
        className="h-44 w-full"
      />

      {/* Content */}
      <div className="flex flex-1 flex-col gap-2 p-4">
        {/* SKU + status */}
        <div className="flex items-center justify-between gap-2">
          <code className="text-[10px] font-mono text-neutral-400 tracking-wide">
            {product.sku}
          </code>
          {showStatus && (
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
              {product.status === "active"
                ? "Actif"
                : product.status === "draft"
                ? "Brouillon"
                : "Archivé"}
            </Badge>
          )}
        </div>

        {/* Name */}
        <h3 className="text-sm font-semibold text-neutral-900 leading-snug line-clamp-2 group-hover:text-brand-700 transition-colors">
          {product.name}
        </h3>

        {/* Brand */}
        {product.brand_name && (
          <p className="text-xs text-neutral-500">{product.brand_name}</p>
        )}

        {/* Short description */}
        {product.short_description && (
          <p className="text-xs text-neutral-600 line-clamp-2 flex-1">
            {product.short_description}
          </p>
        )}

        {/* Tags */}
        {product.tags && product.tags.length > 0 && (
          <div className="flex flex-wrap gap-1">
            {product.tags.slice(0, 3).map((tag) => (
              <span
                key={tag}
                className="inline-flex items-center gap-0.5 rounded bg-neutral-100 px-1.5 py-0.5 text-[10px] text-neutral-600"
              >
                <Tag className="h-2.5 w-2.5" aria-hidden />
                {tag}
              </span>
            ))}
          </div>
        )}

        {/* Price / quote-based */}
        <div className="mt-auto pt-2 border-t border-neutral-100">
          {product.is_quote_based ? (
            <p className="text-xs text-brand-600 font-medium">
              Sur devis
            </p>
          ) : hasPrice ? (
            <p className="text-sm font-semibold text-neutral-900 tabular-nums">
              {formatCurrency(product.list_price, product.currency)}
              <span className="ml-1 text-xs font-normal text-neutral-500">
                / {product.unit_of_measure}
              </span>
            </p>
          ) : (
            <p className="text-xs text-neutral-400">Prix sur demande</p>
          )}
        </div>
      </div>

      {/* Hover arrow */}
      <div className="flex items-center justify-end px-4 pb-3 opacity-0 group-hover:opacity-100 transition-opacity">
        <span className="flex items-center gap-1 text-xs text-brand-600 font-medium">
          Voir détails
          <ArrowRight className="h-3 w-3" aria-hidden />
        </span>
      </div>
    </Link>
  );
}

// ------------------------------------------------------------------ //
// ProductCardSkeleton — loading placeholder
// ------------------------------------------------------------------ //

export function ProductCardSkeleton() {
  return (
    <div className="card overflow-hidden" aria-hidden="true">
      <div className="h-44 w-full animate-pulse bg-neutral-200" />
      <div className="flex flex-col gap-2 p-4">
        <div className="h-3 w-16 animate-pulse rounded bg-neutral-200" />
        <div className="h-4 w-3/4 animate-pulse rounded bg-neutral-200" />
        <div className="h-3 w-24 animate-pulse rounded bg-neutral-200" />
        <div className="h-8 animate-pulse rounded bg-neutral-200" />
        <div className="h-4 w-20 animate-pulse rounded bg-neutral-200 mt-auto" />
      </div>
    </div>
  );
}

// ------------------------------------------------------------------ //
// ProductGrid — responsive grid of ProductCards
// ------------------------------------------------------------------ //

interface ProductGridProps {
  products: ProductPublic[];
  loading?: boolean;
  href?: (p: ProductPublic) => string;
  showStatus?: boolean;
}

export function ProductGrid({
  products,
  loading = false,
  href = (p) => `/catalogue/${p.id}`,
  showStatus = false,
}: ProductGridProps) {
  if (loading) {
    return (
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
        {Array.from({ length: 8 }).map((_, i) => (
          <ProductCardSkeleton key={i} />
        ))}
      </div>
    );
  }

  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
      {products.map((p) => (
        <ProductCard
          key={p.id}
          product={p}
          href={href(p)}
          showStatus={showStatus}
        />
      ))}
    </div>
  );
}
