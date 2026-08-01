import type { Metadata } from "next";
import { Suspense } from "react";
import { NewComplianceClient } from "./NewComplianceClient";
import { PageLoader } from "@/components/ui/Spinner";

export const metadata: Metadata = { title: "Nouvel élément de conformité" };

export default function NewCompliancePage() {
  return (
    <Suspense fallback={<PageLoader />}>
      <NewComplianceClient />
    </Suspense>
  );
}
