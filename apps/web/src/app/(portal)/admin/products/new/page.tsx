import type { Metadata } from "next";
import { Suspense } from "react";
import { AdminProductNewClient } from "./AdminProductNewClient";
import { PageLoader } from "@/components/ui/Spinner";

export const metadata: Metadata = { title: "Nouveau produit" };

export default function AdminProductNewPage() {
  return (
    <Suspense fallback={<PageLoader />}>
      <AdminProductNewClient />
    </Suspense>
  );
}
