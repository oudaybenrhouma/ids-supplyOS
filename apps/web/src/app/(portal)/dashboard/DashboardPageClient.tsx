"use client";
/**
 * DashboardPageClient — selects the correct dashboard based on user role.
 *
 * Customer roles → CustomerDashboard
 * IDS internal   → IDSDashboard (full ops view)
 *
 * Security: IDSGate and CustomerGate enforce role separation at component level.
 * Backend enforces it at API level — no customer data flows into IDS components.
 */
import { useAuth } from "@/lib/auth/auth-context";
import { CustomerDashboard } from "@/features/dashboard/CustomerDashboard";
import { IDSDashboard } from "@/features/idsDashboard";
import { PageLoader } from "@/components/ui/Spinner";
import { IDSGate, CustomerGate } from "@/components/ui/PermissionGate";

export function DashboardPageClient() {
  const { isLoading } = useAuth();

  if (isLoading) {
    return <PageLoader message="Chargement du tableau de bord…" />;
  }

  return (
    <>
      <CustomerGate>
        <CustomerDashboard />
      </CustomerGate>
      <IDSGate>
        <IDSDashboard />
      </IDSGate>
    </>
  );
}
