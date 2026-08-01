import type { Metadata } from "next";
import { Suspense } from "react";
import { QuoteDetailClient } from "./QuoteDetailClient";
import { PageLoader } from "@/components/ui/Spinner";

export const metadata: Metadata = { title: "Devis" };

interface Props { params: { id: string } }

export default function QuoteDetailPage({ params }: Props) {
  return (
    <Suspense fallback={<PageLoader />}>
      <QuoteDetailClient quoteId={params.id} />
    </Suspense>
  );
}
