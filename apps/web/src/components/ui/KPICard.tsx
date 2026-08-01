/**
 * KPICard — metric card for dashboards.
 * Shows: icon, label, value, optional trend indicator, optional link.
 * Per docs/UI_UX.md §12: KPIs are the hero of the dashboard.
 *
 * Usage:
 *   <KPICard
 *     label="Demandes actives"
 *     value={12}
 *     icon={FileText}
 *     trend={{ value: 3, label: "cette semaine" }}
 *     href="/rfqs"
 *   />
 */
import Link from "next/link";
import { type LucideIcon, TrendingUp, TrendingDown } from "lucide-react";
import { cn } from "@/lib/utils";

interface KPICardProps {
  label: string;
  value: string | number;
  /** Unit suffix e.g. "TND" */
  unit?: string;
  icon?: LucideIcon;
  /** Icon background colour class */
  iconColor?: string;
  /** Positive = green arrow, negative = red arrow */
  trend?: {
    value: number;
    label?: string;
  };
  /** Clickable — wraps entire card in <Link> */
  href?: string;
  loading?: boolean;
  className?: string;
}

function KPICardInner({
  label,
  value,
  unit,
  icon: Icon,
  iconColor = "bg-brand-100 text-brand-600",
  trend,
  loading,
}: Omit<KPICardProps, "href" | "className">) {
  const trendPositive = (trend?.value ?? 0) >= 0;

  return (
    <div className="flex items-start justify-between gap-3">
      <div className="flex-1 min-w-0">
        <p className="text-xs font-medium uppercase tracking-wide text-neutral-500 truncate">
          {label}
        </p>

        {loading ? (
          <div className="mt-1.5 h-7 w-20 animate-pulse rounded bg-neutral-200" />
        ) : (
          <div className="mt-1 flex items-baseline gap-1">
            <p className="text-2xl font-bold text-neutral-900 tabular-nums">
              {value}
            </p>
            {unit && (
              <span className="text-sm text-neutral-500">{unit}</span>
            )}
          </div>
        )}

        {trend && !loading && (
          <div
            className={cn(
              "mt-1 flex items-center gap-1 text-xs",
              trendPositive ? "text-success" : "text-error",
            )}
          >
            {trendPositive ? (
              <TrendingUp className="h-3 w-3" aria-hidden />
            ) : (
              <TrendingDown className="h-3 w-3" aria-hidden />
            )}
            <span>
              {trendPositive ? "+" : ""}
              {trend.value}
              {trend.label ? ` ${trend.label}` : ""}
            </span>
          </div>
        )}
      </div>

      {Icon && (
        <div
          className={cn(
            "flex h-10 w-10 flex-shrink-0 items-center justify-center rounded-lg",
            iconColor,
          )}
        >
          <Icon className="h-5 w-5" aria-hidden />
        </div>
      )}
    </div>
  );
}

export function KPICard({ href, className, ...rest }: KPICardProps) {
  const base = cn(
    "card p-5 transition-shadow duration-150",
    href && "hover:shadow-card-hover cursor-pointer",
    className,
  );

  if (href) {
    return (
      <Link href={href} className={base}>
        <KPICardInner {...rest} />
      </Link>
    );
  }

  return (
    <div className={base}>
      <KPICardInner {...rest} />
    </div>
  );
}

// ------------------------------------------------------------------ //
// KPIGrid — 2/3/4-col responsive grid of KPICards
// ------------------------------------------------------------------ //

export function KPIGrid({
  children,
  cols = 4,
  className,
}: {
  children: React.ReactNode;
  cols?: 2 | 3 | 4;
  className?: string;
}) {
  const COLS = {
    2: "grid-cols-1 sm:grid-cols-2",
    3: "grid-cols-1 sm:grid-cols-2 lg:grid-cols-3",
    4: "grid-cols-1 sm:grid-cols-2 lg:grid-cols-4",
  };
  return (
    <div className={cn("grid gap-4", COLS[cols], className)}>
      {children}
    </div>
  );
}
