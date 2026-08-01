import type { Metadata } from "next";
import { Suspense } from "react";
import { PageLoader } from "@/components/ui/Spinner";
import { LocationDetailClient } from "./LocationDetailClient";

export const metadata: Metadata = {
  title: "Emplacement de stock | IDS SupplyOS",
};

export default function Page() {
  return (
    <Suspense fallback={<PageLoader />}>
      <LocationDetailClient />
    </Suspense>
  );
}
