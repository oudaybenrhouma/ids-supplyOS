import type { Metadata } from "next";
import { Suspense } from "react";
import { NewRFQClient } from "./NewRFQClient";
import { PageLoader } from "@/components/ui/Spinner";

export const metadata: Metadata = { title: "Nouvelle demande de devis" };

export default function NewRFQPage() {
  return (
    <Suspense fallback={<PageLoader />}>
      <NewRFQClient />
    </Suspense>
  );
}
