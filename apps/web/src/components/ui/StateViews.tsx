/**
 * StateViews — Loading, Error, and Empty state components.
 * Canonical empty/loading/error patterns per docs/UI_UX.md §17.
 *
 * Exported:
 *   LoadingState   — full-section loader (not just a spinner)
 *   ErrorState     — in-page error with retry
 *   EmptyListState — contextual empty list with optional CTA
 *   NotFoundState  — 404-style "item not found"
 *
 * Note: PageLoader (full-screen) is in Spinner.tsx.
 *       ErrorBoundary (render-error) is in ErrorBoundary.tsx.
 */
import { type LucideIcon, RefreshCw, FileSearch, AlertCircle, Package } from "lucide-react";
import { cn } from "@/lib/utils";
import { Button } from "./Button";
import { Spinner } from "./Spinner";

// ------------------------------------------------------------------ //
// LoadingState — centred spinner with message for section-level loading
// ------------------------------------------------------------------ //

interface LoadingStateProps {
  message?: string;
  className?: string;
}

export function LoadingState({
  message = "Chargement en cours…",
  className,
}: LoadingStateProps) {
  return (
    <div
      className={cn(
        "flex flex-col items-center justify-center gap-3 py-16",
        className,
      )}
      role="status"
      aria-label={message}
    >
      <Spinner size="lg" />
      <p className="text-sm text-neutral-500">{message}</p>
    </div>
  );
}

// ------------------------------------------------------------------ //
// ErrorState — in-page error with retry button
// ------------------------------------------------------------------ //

interface ErrorStateProps {
  title?: string;
  message?: string;
  onRetry?: () => void;
  retryLabel?: string;
  className?: string;
}

export function ErrorState({
  title = "Erreur de chargement",
  message = "Impossible de récupérer les données. Veuillez réessayer.",
  onRetry,
  retryLabel = "Réessayer",
  className,
}: ErrorStateProps) {
  return (
    <div
      className={cn(
        "flex flex-col items-center justify-center gap-4 py-16 text-center",
        className,
      )}
      role="alert"
    >
      <div className="flex h-14 w-14 items-center justify-center rounded-full bg-error-light">
        <AlertCircle className="h-7 w-7 text-error" aria-hidden />
      </div>
      <div>
        <p className="font-semibold text-neutral-900">{title}</p>
        <p className="mt-1 text-sm text-neutral-500">{message}</p>
      </div>
      {onRetry && (
        <Button variant="outline" size="sm" onClick={onRetry}>
          <RefreshCw className="h-3.5 w-3.5" aria-hidden />
          {retryLabel}
        </Button>
      )}
    </div>
  );
}

// ------------------------------------------------------------------ //
// EmptyListState — no data in a list/table
// ------------------------------------------------------------------ //

interface EmptyListStateProps {
  icon?: LucideIcon;
  title: string;
  description?: string;
  action?: { label: string; onClick: () => void };
  className?: string;
}

export function EmptyListState({
  icon: Icon = FileSearch,
  title,
  description,
  action,
  className,
}: EmptyListStateProps) {
  return (
    <div
      className={cn(
        "flex flex-col items-center justify-center gap-4 py-16 text-center",
        className,
      )}
    >
      <div className="flex h-14 w-14 items-center justify-center rounded-full bg-neutral-100">
        <Icon className="h-7 w-7 text-neutral-400" aria-hidden />
      </div>
      <div>
        <p className="font-semibold text-neutral-800">{title}</p>
        {description && (
          <p className="mt-1 max-w-sm text-sm text-neutral-500">{description}</p>
        )}
      </div>
      {action && (
        <Button size="default" onClick={action.onClick}>
          {action.label}
        </Button>
      )}
    </div>
  );
}

// ------------------------------------------------------------------ //
// NotFoundState — 404-style for detail page "item not found"
// ------------------------------------------------------------------ //

export function NotFoundState({
  label = "Ressource introuvable",
  description = "Cet élément n'existe pas ou vous n'avez pas accès.",
  backHref,
  backLabel = "Retour",
  className,
}: {
  label?: string;
  description?: string;
  backHref?: string;
  backLabel?: string;
  className?: string;
}) {
  return (
    <div
      className={cn(
        "flex flex-col items-center justify-center gap-4 py-16 text-center",
        className,
      )}
    >
      <div className="flex h-16 w-16 items-center justify-center rounded-full bg-neutral-100">
        <span className="text-2xl font-bold text-neutral-300">404</span>
      </div>
      <div>
        <p className="font-semibold text-neutral-900">{label}</p>
        <p className="mt-1 text-sm text-neutral-500">{description}</p>
      </div>
      {backHref && (
        <a
          href={backHref}
          className="text-sm text-brand-600 underline hover:text-brand-500"
        >
          {backLabel}
        </a>
      )}
    </div>
  );
}
