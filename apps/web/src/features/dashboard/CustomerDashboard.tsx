"use client";
/**
 * CustomerDashboard — role-aware customer portal home page.
 *
 * Layout strategy:
 *   - All roles: WelcomeBanner + QuickActions + KPI cards
 *   - Buyers / Admins: Recent RFQs + Recent Quotes + Recent Orders
 *   - Approvers: Recent Quotes (prominent) + Recent Orders
 *   - HSE: Compliance Alerts (prominent) + Recent Orders
 *   - Maintenance: Low-Stock Alerts + Recent RFQs
 *
 * Mobile: single-column stack; lg: 2-column grid for secondary sections.
 *
 * Each section handles its own loading/error/empty state — one section
 * failing does not prevent others from rendering.
 */
import { useAuth } from "@/lib/auth/auth-context";
import { WelcomeBanner } from "./components/WelcomeBanner";
import { DashboardKPIs } from "./components/DashboardKPIs";
import { QuickActions } from "./components/QuickActions";
import { RecentRFQs } from "./components/RecentRFQs";
import { RecentQuotes } from "./components/RecentQuotes";
import { RecentOrders } from "./components/RecentOrders";
import { ComplianceAlerts } from "./components/ComplianceAlerts";
import { LowStockAlerts } from "./components/LowStockAlerts";

export function CustomerDashboard() {
  const { can, user } = useAuth();
  const role = user?.role;

  const showRFQs       = can("rfq:read:own");
  const showQuotes     = can("quote:read:own");
  const showOrders     = can("order:read:own");
  const showCompliance = can("compliance:read");
  const showInventory  = can("inventory:read");

  // HSE users: compliance is the priority section
  const isHSE = role === "CUSTOMER_HSE";
  // Approvers: quotes are the priority section
  const isApprover = role === "CUSTOMER_APPROVER";
  // Maintenance: inventory is the priority section
  const isMaintenance = role === "CUSTOMER_MAINTENANCE";

  return (
    <div className="space-y-8">
      {/* ── Greeting ── */}
      <WelcomeBanner />

      {/* ── Quick actions ── */}
      <QuickActions />

      {/* ── KPI cards ── */}
      <DashboardKPIs />

      {/* ── HSE: Compliance first ── */}
      {isHSE && showCompliance && (
        <div className="grid gap-6 lg:grid-cols-2">
          <ComplianceAlerts />
          {showOrders && <RecentOrders />}
        </div>
      )}

      {/* ── Approver: Quotes first ── */}
      {isApprover && showQuotes && (
        <div className="grid gap-6 lg:grid-cols-2">
          <RecentQuotes />
          {showOrders && <RecentOrders />}
        </div>
      )}

      {/* ── Maintenance: Inventory first ── */}
      {isMaintenance && (
        <div className="grid gap-6 lg:grid-cols-2">
          {showInventory && <LowStockAlerts />}
          {showRFQs && <RecentRFQs />}
        </div>
      )}

      {/* ── Buyer / Admin: Full view ── */}
      {!isHSE && !isApprover && !isMaintenance && (
        <>
          {/* Row 1: RFQs + Quotes */}
          {(showRFQs || showQuotes) && (
            <div className="grid gap-6 lg:grid-cols-2">
              {showRFQs && <RecentRFQs />}
              {showQuotes && <RecentQuotes />}
            </div>
          )}

          {/* Row 2: Orders + Compliance */}
          <div className="grid gap-6 lg:grid-cols-2">
            {showOrders && <RecentOrders />}
            {showCompliance && <ComplianceAlerts />}
          </div>

          {/* Row 3: Inventory (if accessible) */}
          {showInventory && (
            <LowStockAlerts />
          )}
        </>
      )}
    </div>
  );
}
