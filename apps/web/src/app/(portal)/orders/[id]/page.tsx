import type { Metadata } from "next";
import { Suspense } from "react";
import { OrderDetailClient } from "./OrderDetailClient";
import { PageLoader } from "@/components/ui/Spinner";

export const metadata: Metadata = { title: "Commande" };

interface Props { params: { id: string } }

export default function OrderDetailPage({ params }: Props) {
  return (
    <Suspense fallback={<PageLoader />}>
      <OrderDetailClient orderId={params.id} />
    </Suspense>
  );
}
