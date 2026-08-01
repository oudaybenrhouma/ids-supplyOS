import type { Metadata } from "next";
import { Suspense } from "react";
import { QuoteListClient } from "./QuoteListClient";
import { PageLoader } from "@/components/ui/Spinner";

export const metadata: Metadata = { title: "Mes devis" };

export default function QuotesPage() {
  return (
    <Suspense fallback={<PageLoader />}>
      <QuoteListClient />
    </Suspense>
  );
}
