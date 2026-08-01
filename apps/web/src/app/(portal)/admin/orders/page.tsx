import type { Metadata } from "next";
import { Suspense } from "react";
import { AdminOrdersClient } from "./AdminOrdersClient";
import { PageLoader } from "@/components/ui/Spinner";

export const metadata: Metadata = { title: "Gestion des commandes" };

export default function AdminOrdersPage() {
  return (
    <Suspense fallback={<PageLoader />}>
      <AdminOrdersClient />
    </Suspense>
  );
}
