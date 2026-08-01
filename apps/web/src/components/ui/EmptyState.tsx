/**
 * EmptyState — every list/table that can be empty needs one.
 * Per docs/UI_UX.md §17: contextual title, description, optional CTA.
 * Never auto-creates records; requires explicit user action.
 */
import { type LucideIcon, FileSearch, PackageSearch } from "lucide-react";
import { Button } from "./Button";
import { cn } from "@/lib/utils";

export interface EmptyStateProps {
  icon?: LucideIcon;
  title: string;
  description?: string;
  action?: {
    label: string;
    onClick: () => void;
  };
  className?: string;
}

export function EmptyState({
  icon: Icon = FileSearch,
  title,
  description,
  action,
  className,
}: EmptyStateProps) {
  return (
    <div
      className={cn(
        "flex flex-col items-center justify-center py-16 text-center",
        className
      )}
    >
      <div className="mb-6 flex h-16 w-16 items-center justify-center rounded-full bg-neutral-100">
        <Icon className="h-8 w-8 text-neutral-400" aria-hidden />
      </div>
      <h3 className="mb-2 text-base font-semibold text-neutral-800">{title}</h3>
      {description && (
        <p className="mb-6 max-w-sm text-sm text-neutral-500">{description}</p>
      )}
      {action && (
        <Button onClick={action.onClick} size="default">
          {action.label}
        </Button>
      )}
    </div>
  );
}

// ------------------------------------------------------------------ //
// Pre-built contextual empty states
// ------------------------------------------------------------------ //

export function NoRFQsEmpty({ onNew }: { onNew?: () => void }) {
  return (
    <EmptyState
      icon={PackageSearch}
      title="Aucune demande de devis"
      description="Soumettez votre première demande pour recevoir une offre d'IDS."
      action={
        onNew ? { label: "Nouvelle demande", onClick: onNew } : undefined
      }
    />
  );
}

export function NoQuotesEmpty({ onViewRFQs }: { onViewRFQs?: () => void }) {
  return (
    <EmptyState
      icon={FileSearch}
      title="Aucun devis disponible"
      description="IDS vous enverra un devis après réception de votre demande."
      action={
        onViewRFQs
          ? { label: "Voir mes demandes", onClick: onViewRFQs }
          : undefined
      }
    />
  );
}

export function NoOrdersEmpty() {
  return (
    <EmptyState
      title="Aucune commande"
      description="Vos commandes apparaîtront ici après l'acceptation d'un devis."
    />
  );
}

export function NoResultsEmpty({ onClear }: { onClear?: () => void }) {
  return (
    <EmptyState
      title="Aucun résultat"
      description="Essayez de modifier ou de supprimer vos filtres."
      action={
        onClear ? { label: "Effacer les filtres", onClick: onClear } : undefined
      }
    />
  );
}
