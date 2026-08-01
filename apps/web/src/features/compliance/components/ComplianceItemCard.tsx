/**
 * ComplianceItemCard — compact display card for a single compliance item.
 * Used in list views and expiry dashboard.
 * Shows: urgency left-border, title, type, expiry badge, document indicator.
 */
import { cn, formatDateOnly } from "@/lib/utils";
import { FileText, FileX, Calendar, Shield } from "lucide-react";
import { ComplianceStatusBadge, ExpiryBadge } from "./ComplianceStatusBadge";
import { getExpiryUrgency } from "@/types/compliance";
import type { ComplianceItem } from "@/types/compliance";

interface ComplianceItemCardProps {
  item: ComplianceItem;
  onClick?: () => void;
  compact?: boolean;
  className?: string;
}

const URGENCY_BORDER: Record<string, string> = {
  expired:   "border-l-error",
  critical:  "border-l-warning",
  warning:   "border-l-brand-300",
  ok:        "border-l-success",
  "no-expiry": "border-l-neutral-200",
};

const URGENCY_BG: Record<string, string> = {
  expired:   "bg-error-light/40",
  critical:  "bg-warning-light/40",
  warning:   "bg-brand-50/60",
  ok:        "",
  "no-expiry": "",
};

export function ComplianceItemCard({
  item,
  onClick,
  compact = false,
  className,
}: ComplianceItemCardProps) {
  const urgency = getExpiryUrgency(item.days_until_expiry);

  return (
    <button
      type="button"
      onClick={onClick}
      disabled={!onClick}
      className={cn(
        "flex w-full items-start gap-3 rounded-lg border-l-4 border border-neutral-200 px-4 py-3 text-left",
        "transition-colors duration-150",
        onClick && "hover:shadow-card-hover cursor-pointer",
        !onClick && "cursor-default",
        URGENCY_BORDER[urgency],
        URGENCY_BG[urgency],
        className,
      )}
    >
      {/* Icon */}
      <div className="mt-0.5 flex-shrink-0">
        <Shield className="h-4 w-4 text-neutral-400" aria-hidden />
      </div>

      {/* Content */}
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-2 mb-1">
          <p className="text-sm font-semibold text-neutral-900 truncate max-w-[260px]">
            {item.title}
          </p>
          <ComplianceStatusBadge status={item.status} size="sm" />
          {item.days_until_expiry !== null && (
            <ExpiryBadge
              daysUntilExpiry={item.days_until_expiry}
              expiryDate={item.expiry_date}
            />
          )}
        </div>

        <p className="text-xs text-neutral-500">
          {item.requirement_type}
          {item.standard && <> · {item.standard}</>}
          {item.issuing_body && <> · {item.issuing_body}</>}
        </p>

        {!compact && item.expiry_date && (
          <div className="mt-1.5 flex items-center gap-1 text-xs text-neutral-500">
            <Calendar className="h-3 w-3" aria-hidden />
            Expire le {formatDateOnly(item.expiry_date)}
          </div>
        )}

        {!compact && (
          <div className="mt-1 flex items-center gap-1 text-xs">
            {item.has_document ? (
              <span className="flex items-center gap-1 text-success">
                <FileText className="h-3 w-3" aria-hidden />
                Document lié
              </span>
            ) : (
              <span className="flex items-center gap-1 text-neutral-400">
                <FileX className="h-3 w-3" aria-hidden />
                Sans document
              </span>
            )}
          </div>
        )}
      </div>
    </button>
  );
}
