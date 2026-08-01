/**
 * Alert component — informational messages inline in page content.
 * Variants: info, success, warning, error.
 * Uses border-left accent for a strong industrial visual signal.
 */
import { AlertCircle, CheckCircle2, Info, XCircle } from "lucide-react";
import { cn } from "@/lib/utils";

type AlertVariant = "info" | "success" | "warning" | "error";

const VARIANT_CONFIG: Record<
  AlertVariant,
  { containerClass: string; iconClass: string; Icon: React.ElementType }
> = {
  info: {
    containerClass: "border-brand-300 bg-brand-50 text-brand-800",
    iconClass: "text-brand-600",
    Icon: Info,
  },
  success: {
    containerClass: "border-success bg-success-light text-success-dark",
    iconClass: "text-success",
    Icon: CheckCircle2,
  },
  warning: {
    containerClass: "border-warning bg-warning-light text-warning-dark",
    iconClass: "text-warning",
    Icon: AlertCircle,
  },
  error: {
    containerClass: "border-error bg-error-light text-error-dark",
    iconClass: "text-error",
    Icon: XCircle,
  },
};

export interface AlertProps {
  variant?: AlertVariant;
  title?: string;
  children?: React.ReactNode;
  className?: string;
}

export function Alert({
  variant = "info",
  title,
  children,
  className,
}: AlertProps) {
  const { containerClass, iconClass, Icon } = VARIANT_CONFIG[variant];

  return (
    <div
      role="alert"
      className={cn(
        "flex gap-3 rounded border-l-4 p-4 text-sm",
        containerClass,
        className
      )}
    >
      <Icon className={cn("mt-0.5 h-4 w-4 flex-shrink-0", iconClass)} aria-hidden />
      <div className="flex-1">
        {title && <p className="mb-1 font-semibold">{title}</p>}
        {children && <div>{children}</div>}
      </div>
    </div>
  );
}

// Convenience wrappers
export const InfoAlert = (props: Omit<AlertProps, "variant">) => (
  <Alert variant="info" {...props} />
);
export const SuccessAlert = (props: Omit<AlertProps, "variant">) => (
  <Alert variant="success" {...props} />
);
export const WarningAlert = (props: Omit<AlertProps, "variant">) => (
  <Alert variant="warning" {...props} />
);
export const ErrorAlert = (props: Omit<AlertProps, "variant">) => (
  <Alert variant="error" {...props} />
);
