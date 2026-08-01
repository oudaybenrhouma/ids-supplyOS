import type { Metadata } from "next";
import { Suspense } from "react";
import { AdminProductDetailClient } from "./AdminProductDetailClient";
import { PageLoader } from "@/components/ui/Spinner";

export const metadata: Metadata = { title: "Modifier le produit" };

interface Props {
  params: { id: string };
}

export default function AdminProductDetailPage({ params }: Props) {
  return (
    <Suspense fallback={<PageLoader />}>
      <AdminProductDetailClient productId={params.id} />
    </Suspense>
  );
}
