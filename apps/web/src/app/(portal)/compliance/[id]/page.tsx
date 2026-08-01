import type { Metadata } from "next";
import { Suspense } from "react";
import { ComplianceDetailClient } from "./ComplianceDetailClient";
import { PageLoader } from "@/components/ui/Spinner";

export const metadata: Metadata = { title: "Élément de conformité" };

interface Props { params: { id: string } }

export default function ComplianceDetailPage({ params }: Props) {
  return (
    <Suspense fallback={<PageLoader />}>
      <ComplianceDetailClient itemId={params.id} />
    </Suspense>
  );
}
