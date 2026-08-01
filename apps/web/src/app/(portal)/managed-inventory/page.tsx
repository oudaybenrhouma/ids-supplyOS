import type { Metadata } from "next";
import { Suspense } from "react";
import { PageLoader } from "@/components/ui/Spinner";
import { ManagedInventoryClient } from "./ManagedInventoryClient";

export const metadata: Metadata = {
  title: "Inventaire géré | IDS SupplyOS",
  description: "Gérez les emplacements de stock, les niveaux min/max et le réapprovisionnement.",
};

export default function Page() {
  return (
    <Suspense fallback={<PageLoader />}>
      <ManagedInventoryClient />
    </Suspense>
  );
}
