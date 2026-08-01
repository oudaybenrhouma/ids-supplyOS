import type { Metadata } from "next";
import { Suspense } from "react";
import { AdminComplianceClient } from "./AdminComplianceClient";
import { PageLoader } from "@/components/ui/Spinner";

export const metadata: Metadata = { title: "Gestion conformité" };

export default function AdminCompliancePage() {
  return (
    <Suspense fallback={<PageLoader />}>
      <AdminComplianceClient />
    </Suspense>
  );
}
