import type { Metadata } from "next";
import { DashboardPageClient } from "./DashboardPageClient";

export const metadata: Metadata = {
  title: "Tableau de bord",
};

/**
 * Dashboard page — role-aware home for authenticated users.
 * Renders CustomerDashboard for customer users.
 * IDS internal dashboard is a future milestone.
 */
export default function DashboardPage() {
  return <DashboardPageClient />;
}
