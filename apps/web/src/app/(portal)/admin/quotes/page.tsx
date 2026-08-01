import type { Metadata } from "next";
import { Suspense } from "react";
import { AdminQuotesClient } from "./AdminQuotesClient";
import { PageLoader } from "@/components/ui/Spinner";

export const metadata: Metadata = { title: "Gestion des devis" };

export default function AdminQuotesPage() {
  return (
    <Suspense fallback={<PageLoader />}>
      <AdminQuotesClient />
    </Suspense>
  );
}
