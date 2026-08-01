import type { Metadata } from "next";
import { Suspense } from "react";
import { RFQDetailClient } from "./RFQDetailClient";
import { PageLoader } from "@/components/ui/Spinner";

export const metadata: Metadata = { title: "Demande de devis" };

interface Props { params: { id: string } }

export default function RFQDetailPage({ params }: Props) {
  return (
    <Suspense fallback={<PageLoader />}>
      <RFQDetailClient rfqId={params.id} />
    </Suspense>
  );
}
