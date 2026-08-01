import type { Metadata } from "next";
import { Suspense } from "react";
import { RFQListClient } from "./RFQListClient";
import { PageLoader } from "@/components/ui/Spinner";

export const metadata: Metadata = { title: "Mes demandes de devis" };

export default function RFQsPage() {
  return (
    <Suspense fallback={<PageLoader />}>
      <RFQListClient />
    </Suspense>
  );
}
