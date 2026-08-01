import type { Metadata } from "next";
import { Suspense } from "react";
import { OrderListClient } from "./OrderListClient";
import { PageLoader } from "@/components/ui/Spinner";

export const metadata: Metadata = { title: "Mes commandes" };

export default function OrdersPage() {
  return (
    <Suspense fallback={<PageLoader />}>
      <OrderListClient />
    </Suspense>
  );
}
