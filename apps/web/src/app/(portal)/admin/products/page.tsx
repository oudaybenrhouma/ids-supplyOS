import type { Metadata } from "next";
import { Suspense } from "react";
import { AdminProductsClient } from "./AdminProductsClient";
import { PageLoader } from "@/components/ui/Spinner";

export const metadata: Metadata = { title: "Gestion catalogue" };

export default function AdminProductsPage() {
  return (
    <Suspense fallback={<PageLoader />}>
      <AdminProductsClient />
    </Suspense>
  );
}
