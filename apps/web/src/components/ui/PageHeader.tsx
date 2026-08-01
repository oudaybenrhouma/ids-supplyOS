/**
 * PageHeader — consistent page title + optional subtitle + action slot.
 * Used at the top of every page below the topbar.
 *
 * Per docs/UI_UX.md §5.2: page container has px-6 py-8 on desktop.
 * The header lives inside the page container so it shares the padding.
 *
 * Usage:
 *   <PageHeader
 *     title="Demandes de devis"
 *     subtitle="Gérez vos demandes"
 *     actions={<Button>Nouvelle demande</Button>}
 *     backHref="/dashboard"
 *   />
 */
import Link from "next/link";
import { ArrowLeft } from "lucide-react";
import { cn } from "@/lib/utils";

interface PageHeaderProps {
  title: string;
  subtitle?: string;
  /** Optional back-navigation link */
  backHref?: string;
  backLabel?: string;
  /** Right-side slot (primary CTA, action buttons) */
  actions?: React.ReactNode;
  /** Additional className on the outer wrapper */
  className?: string;
}

export function PageHeader({
  title,
  subtitle,
  backHref,
  backLabel = "Retour",
  actions,
  className,
}: PageHeaderProps) {
  return (
    <div className={cn("mb-6", className)}>
      {/* Back link */}
      {backHref && (
        <Link
          href={backHref}
          className="mb-3 inline-flex items-center gap-1 text-sm text-neutral-500 hover:text-neutral-700 transition-colors"
        >
          <ArrowLeft className="h-3.5 w-3.5" aria-hidden />
          {backLabel}
        </Link>
      )}

      {/* Title row */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-neutral-900">{title}</h1>
          {subtitle && (
            <p className="mt-0.5 text-sm text-neutral-500">{subtitle}</p>
          )}
        </div>

        {actions && (
          <div className="flex flex-wrap items-center gap-2">{actions}</div>
        )}
      </div>
    </div>
  );
}

// ------------------------------------------------------------------ //
// Divider — horizontal rule with optional label
// ------------------------------------------------------------------ //

export function Divider({
  label,
  className,
}: {
  label?: string;
  className?: string;
}) {
  if (label) {
    return (
      <div className={cn("flex items-center gap-3", className)}>
        <div className="h-px flex-1 bg-neutral-200" />
        <span className="text-xs text-neutral-400">{label}</span>
        <div className="h-px flex-1 bg-neutral-200" />
      </div>
    );
  }
  return <hr className={cn("border-neutral-200", className)} />;
}

// ------------------------------------------------------------------ //
// SectionTitle — sub-section heading within a page
// ------------------------------------------------------------------ //

export function SectionTitle({
  children,
  className,
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <h2
      className={cn(
        "mb-3 text-sm font-semibold uppercase tracking-wide text-neutral-500",
        className,
      )}
    >
      {children}
    </h2>
  );
}
