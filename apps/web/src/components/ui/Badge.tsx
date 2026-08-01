/**
 * Badge / StatusBadge components — IDS SupplyOS design system.
 *
 * StatusBadge: renders correct French label + colour for every workflow status.
 * Uses colour + text (never colour alone) for accessibility.
 */
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";
import {
  RFQ_STATUS_LABELS,
  QUOTE_STATUS_LABELS,
  ORDER_STATUS_LABELS,
} from "@/lib/constants";

// ------------------------------------------------------------------ //
// Generic badge
// ------------------------------------------------------------------ //

const badgeVariants = cva(
  "inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium",
  {
    variants: {
      variant: {
        default:   "bg-neutral-100 text-neutral-700",
        primary:   "bg-brand-100 text-brand-700",
        success:   "bg-success-light text-success-dark",
        warning:   "bg-warning-light text-warning-dark",
        error:     "bg-error-light text-error-dark",
        accent:    "bg-orange-100 text-orange-700",
        outline:   "border border-neutral-200 text-neutral-700",
      },
    },
    defaultVariants: {
      variant: "default",
    },
  }
);

export interface BadgeProps
  extends React.HTMLAttributes<HTMLSpanElement>,
    VariantProps<typeof badgeVariants> {
  dot?: boolean;
}

export function Badge({ className, variant, dot, children, ...props }: BadgeProps) {
  return (
    <span className={cn(badgeVariants({ variant }), className)} {...props}>
      {dot && (
        <span
          className={cn(
            "inline-block h-1.5 w-1.5 rounded-full",
            variant === "success" && "bg-success",
            variant === "warning" && "bg-warning",
            variant === "error" && "bg-error",
            variant === "primary" && "bg-brand-600",
            variant === "accent" && "bg-accent-500",
            (!variant || variant === "default" || variant === "outline") &&
              "bg-neutral-400"
          )}
          aria-hidden="true"
        />
      )}
      {children}
    </span>
  );
}

// ------------------------------------------------------------------ //
// StatusBadge — knows workflow status → colour mapping
// ------------------------------------------------------------------ //

type StatusType = "rfq" | "quote" | "order" | "compliance" | "inventory";

const STATUS_VARIANT_MAP: Record<
  string,
  VariantProps<typeof badgeVariants>["variant"]
> = {
  // RFQ
  draft:        "default",
  submitted:    "warning",
  in_review:    "primary",
  quoted:       "primary",
  converted:    "success",
  cancelled:    "default",
  // Quote
  pending_internal_approval: "warning",
  approved:     "primary",
  sent:         "primary",
  accepted:     "success",
  rejected:     "error",
  expired:      "default",
  // Orders
  pending:      "warning",
  confirmed:    "primary",
  processing:   "primary",
  partially_shipped: "accent",
  shipped:      "success",
  delivered:    "success",
  // Compliance doc status
  active:       "success",
  archived:     "default",
  superseded:   "default",
  pending_review: "warning",
};

const STATUS_LABELS: Record<string, Record<string, string>> = {
  rfq:        RFQ_STATUS_LABELS,
  quote:      QUOTE_STATUS_LABELS,
  order:      ORDER_STATUS_LABELS,
  compliance: {
    active:         "Actif",
    expired:        "Expiré",
    superseded:     "Remplacé",
    pending_review: "En révision",
    archived:       "Archivé",
  },
  inventory: {
    proposed:  "Proposé",
    active:    "Actif",
    paused:    "Pausé",
    cancelled: "Annulé",
  },
};

export interface StatusBadgeProps {
  status: string;
  type?: StatusType;
  className?: string;
}

export function StatusBadge({ status, type = "rfq", className }: StatusBadgeProps) {
  const variant = STATUS_VARIANT_MAP[status] ?? "default";
  const label =
    (type && STATUS_LABELS[type]?.[status]) ??
    RFQ_STATUS_LABELS[status] ??
    QUOTE_STATUS_LABELS[status] ??
    ORDER_STATUS_LABELS[status] ??
    status;

  return (
    <Badge variant={variant} dot className={className}>
      {label}
    </Badge>
  );
}
