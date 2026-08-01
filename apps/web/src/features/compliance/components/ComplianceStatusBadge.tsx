/**
 * ComplianceStatusBadge + ExpiryBadge — consistent compliance status display.
 * Always uses colour + text + icon (never colour alone — WCAG).
 *
 * ComplianceStatusBadge: shows lifecycle status (active/expired/pending_review…)
 * ExpiryBadge:           shows urgency based on days_until_expiry
 */
import { AlertTriangle, CheckCircle2, Clock, Archive, RefreshCw } from "lucide-react";
import { cn } from "@/lib/utils";
import type { ComplianceStatus } from "@/types/compliance";
import { COMPLIANCE_STATUS_LABELS, getExpiryUrgency } from "@/types/compliance";

// ------------------------------------------------------------------ //
// ComplianceStatusBadge
// ------------------------------------------------------------------ //

const STATUS_CONFIG: Record<
  ComplianceStatus,
  { bg: string; text: string; Icon: React.ElementType }
> = {
  active:         { bg: "bg-success-light", text: "text-success-dark", Icon: CheckCircle2 },
  expired:        { bg: "bg-error-light",   text: "text-error-dark",   Icon: AlertTriangle },
  pending_review: { bg: "bg-warning-light", text: "text-warning-dark", Icon: Clock },
  superseded:     { bg: "bg-neutral-100",   text: "text-neutral-600",  Icon: RefreshCw },
  archived:       { bg: "bg-neutral-100",   text: "text-neutral-500",  Icon: Archive },
};

interface ComplianceStatusBadgeProps {
  status: string;
  size?: "sm" | "default";
  className?: string;
}

export function ComplianceStatusBadge({
  status,
  size = "default",
  className,
}: ComplianceStatusBadgeProps) {
  const config =
    STATUS_CONFIG[status as ComplianceStatus] ?? STATUS_CONFIG.archived;
  const { bg, text, Icon } = config;
  const label = COMPLIANCE_STATUS_LABELS[status as ComplianceStatus] ?? status;

  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-full font-medium",
        size === "sm" ? "px-2 py-0.5 text-[10px]" : "px-2.5 py-1 text-xs",
        bg,
        text,
        className,
      )}
    >
      <Icon className={size === "sm" ? "h-2.5 w-2.5" : "h-3 w-3"} aria-hidden />
      {label}
    </span>
  );
}

// ------------------------------------------------------------------ //
// ExpiryBadge
// ------------------------------------------------------------------ //

interface ExpiryBadgeProps {
  daysUntilExpiry: number | null;
  expiryDate?: string | null;
  className?: string;
}

export function ExpiryBadge({
  daysUntilExpiry,
  expiryDate,
  className,
}: ExpiryBadgeProps) {
  const urgency = getExpiryUrgency(daysUntilExpiry);

  if (urgency === "no-expiry") return null;

  const configs = {
    expired:  { bg: "bg-error-light",   text: "text-error-dark",   Icon: AlertTriangle, label: "Expiré" },
    critical: { bg: "bg-warning-light", text: "text-warning-dark", Icon: AlertTriangle, label: `${daysUntilExpiry}j` },
    warning:  { bg: "bg-brand-50",      text: "text-brand-700",    Icon: Clock,         label: `${daysUntilExpiry}j` },
    ok:       { bg: "bg-success-light", text: "text-success-dark", Icon: CheckCircle2,  label: `${daysUntilExpiry}j` },
  };

  const { bg, text, Icon, label } = configs[urgency];

  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-semibold",
        bg,
        text,
        className,
      )}
      title={expiryDate ? `Expire le ${expiryDate}` : undefined}
    >
      <Icon className="h-2.5 w-2.5" aria-hidden />
      {label}
    </span>
  );
}
