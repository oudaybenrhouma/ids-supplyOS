import type { Metadata } from "next";
import { Suspense } from "react";
import { CompliancePageClient } from "./CompliancePageClient";
import { PageLoader } from "@/components/ui/Spinner";

export const metadata: Metadata = { title: "Conformité" };

export default function CompliancePage() {
  return (
    <Suspense fallback={<PageLoader />}>
      <CompliancePageClient />
    </Suspense>
  );
}
