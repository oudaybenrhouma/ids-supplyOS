/**
 * IDSAlertsSection — compliance and inventory alert banners for IDS dashboard.
 *
 * Shows:
 *   - Compliance: expired + expiring-30 count across all customer orgs
 *   - Inventory: number of customer accounts with low-stock items
 *
 * Links lead to /admin/compliance and /admin/inventory with pre-filters.
 */
import { ShieldAlert, Package, ChevronRight } from "lucide-react";
import Link from "next/link";
import { cn } from "@/lib/utils";
import type { IDSDashboardKPIs } from "@/types/dashboard";

interface IDSAlertsSectionProps {
  kpis: IDSDashboardKPIs;
  loading?: boolean;
}

interface AlertCardProps {
  icon: React.ElementType;
  label: string;
  value: number;
  href: string;
  urgent?: boolean;
  loading?: boolean;
}

function AlertCard({ icon: Icon, label, value, href, urgent, loading }: AlertCardProps) {
  return (
    <Link
      href={href}
      className={cn(
        "flex items-center gap-4 rounded-lg border px-4 py-3",
        "transition-shadow duration-150 hover:shadow-card-hover",
        urgent && value > 0
          ? "border-error/40 bg-error-light/30"
          : value > 0
          ? "border-warning/40 bg-warning-light/30"
          : "border-neutral-200 bg-white",
      )}
    >
      <div
        className={cn(
          "flex h-9 w-9 flex-shrink-0 items-center justify-center rounded-lg",
          urgent && value > 0
            ? "bg-error-light text-error"
            : value > 0
            ? "bg-warning-light text-warning-dark"
            : "bg-neutral-100 text-neutral-400",
        )}
      >
        <Icon className="h-4 w-4" aria-hidden />
      </div>
      <div className="flex-1 min-w-0">
        <p className="text-xs font-medium uppercase tracking-wide text-neutral-500">
          {label}
        </p>
        {loading ? (
          <div className="mt-1 h-6 w-10 animate-pulse rounded bg-neutral-200" />
        ) : (
          <p
            className={cn(
              "text-2xl font-bold tabular-nums",
              urgent && value > 0 ? "text-error" : value > 0 ? "text-warning-dark" : "text-neutral-400",
            )}
          >
            {value}
          </p>
        )}
      </div>
      <ChevronRight className="h-4 w-4 flex-shrink-0 text-neutral-300" aria-hidden />
    </Link>
  );
}

export function IDSAlertsSection({ kpis, loading = false }: IDSAlertsSectionProps) {
  const totalCompliance = kpis.compliance_expired_count + kpis.compliance_expiring_30_count;

  return (
    <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
      <AlertCard
        icon={ShieldAlert}
        label="Conformités expirées"
        value={kpis.compliance_expired_count}
        href="/admin/compliance"
        urgent
        loading={loading}
      />
      <AlertCard
        icon={ShieldAlert}
        label="Expirent dans 30 j."
        value={kpis.compliance_expiring_30_count}
        href="/admin/compliance"
        loading={loading}
      />
      <AlertCard
        icon={Package}
        label="Comptes stock faible"
        value={kpis.low_stock_accounts}
        href="/admin/inventory"
        loading={loading}
      />
    </div>
  );
}
