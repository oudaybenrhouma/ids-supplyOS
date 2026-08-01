import type { Metadata } from "next";
import { Suspense } from "react";
import { ProductDetailClient } from "./ProductDetailClient";
import { PageLoader } from "@/components/ui/Spinner";

export const metadata: Metadata = { title: "Détail produit" };

interface Props {
  params: { productId: string };
}

export default function ProductDetailPage({ params }: Props) {
  return (
    <Suspense fallback={<PageLoader message="Chargement du produit…" />}>
      <ProductDetailClient productId={params.productId} />
    </Suspense>
  );
}
