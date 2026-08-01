import type { Metadata } from "next";
import { Suspense } from "react";
import { CataloguePageClient } from "./CataloguePageClient";
import { PageLoader } from "@/components/ui/Spinner";

export const metadata: Metadata = { title: "Catalogue produits" };

export default function CataloguePage() {
  return (
    <Suspense fallback={<PageLoader message="Chargement du catalogue…" />}>
      <CataloguePageClient />
    </Suspense>
  );
}
