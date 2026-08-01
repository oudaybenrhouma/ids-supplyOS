import type { Metadata } from "next";
import { Suspense } from "react";
import { PageLoader } from "@/components/ui/Spinner";
import { IDSDashboard } from "@/features/idsDashboard";

export const metadata: Metadata = {
  title: "Tableau de bord — Admin | IDS SupplyOS",
  description: "Vue opérationnelle interne : RFQs, devis, commandes, clients, conformité.",
};

/**
 * /admin/dashboard — IDS internal operations dashboard.
 * Protected by IDSGuard in admin layout — only IDS internal roles can access.
 * Additional field-level gating via PermissionGate(dashboard:internal) for revenue.
 */
export default function AdminDashboardPage() {
  return (
    <Suspense fallback={<PageLoader />}>
      <IDSDashboard />
    </Suspense>
  );
}
