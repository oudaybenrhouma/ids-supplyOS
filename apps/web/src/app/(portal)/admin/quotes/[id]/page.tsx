import type { Metadata } from "next";
import { Suspense } from "react";
import { AdminQuoteDetailClient } from "./AdminQuoteDetailClient";
import { PageLoader } from "@/components/ui/Spinner";

export const metadata: Metadata = { title: "Devis — Gestion IDS" };

interface Props { params: { id: string } }

export default function AdminQuoteDetailPage({ params }: Props) {
  return (
    <Suspense fallback={<PageLoader />}>
      <AdminQuoteDetailClient quoteId={params.id} />
    </Suspense>
  );
}
