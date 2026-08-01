import type { Metadata } from "next";
import { Suspense } from "react";
import { PageLoader } from "@/components/ui/Spinner";
import { AdminInventoryClient } from "./AdminInventoryClient";

export const metadata: Metadata = {
  title: "Inventaire géré — Admin | IDS SupplyOS",
  description: "Vue IDS des stocks clients, alertes et demandes de réapprovisionnement.",
};

export default function Page() {
  return (
    <Suspense fallback={<PageLoader />}>
      <AdminInventoryClient />
    </Suspense>
  );
}
