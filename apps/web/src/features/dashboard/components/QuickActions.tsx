"use client";
/**
 * QuickActions — primary action buttons for the customer dashboard.
 * Actions shown depend on user role and permissions.
 * Per docs/UI_UX.md §12: prominent but not cluttering.
 */
import { useRouter } from "next/navigation";
import { Plus, Package, Upload, MessageSquare, RefreshCw } from "lucide-react";
import { cn } from "@/lib/utils";
import { useAuth } from "@/lib/auth/auth-context";
import { SectionTitle } from "@/components/ui/PageHeader";

interface QuickActionCardProps {
  icon: React.ElementType;
  label: string;
  description: string;
  onClick: () => void;
  accentColor?: string;
}

function QuickActionCard({
  icon: Icon,
  label,
  description,
  onClick,
  accentColor = "bg-brand-100 text-brand-600",
}: QuickActionCardProps) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={cn(
        "card flex items-start gap-3 p-4 text-left",
        "transition-all duration-150 hover:shadow-card-hover hover:-translate-y-0.5",
        "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-600",
        "w-full",
      )}
    >
      <div
        className={cn(
          "flex h-9 w-9 flex-shrink-0 items-center justify-center rounded-md",
          accentColor,
        )}
      >
        <Icon className="h-4 w-4" aria-hidden />
      </div>
      <div className="min-w-0">
        <p className="text-sm font-semibold text-neutral-900">{label}</p>
        <p className="text-xs text-neutral-500 mt-0.5 leading-snug">
          {description}
        </p>
      </div>
    </button>
  );
}

export function QuickActions() {
  const router = useRouter();
  const { can } = useAuth();

  const actions = [
    can("rfq:create") && {
      icon: Plus,
      label: "Nouvelle demande",
      description: "Soumettre une demande de devis",
      accentColor: "bg-brand-600 text-white",
      onClick: () => router.push("/rfqs/new"),
    },
    can("order:read:own") && {
      icon: RefreshCw,
      label: "Renouveler",
      description: "Renouveler une commande précédente",
      accentColor: "bg-brand-100 text-brand-600",
      onClick: () => router.push("/orders"),
    },
    can("documents:write") && {
      icon: Upload,
      label: "Déposer un document",
      description: "Certificat, rapport, SDS…",
      accentColor: "bg-neutral-100 text-neutral-600",
      onClick: () => router.push("/compliance/new"),
    },
    {
      icon: MessageSquare,
      label: "Contacter IDS",
      description: "Demande d'assistance ou d'information",
      accentColor: "bg-neutral-100 text-neutral-600",
      onClick: () => {
        window.location.href = "mailto:support@ids.tn?subject=Assistance+IDS+SupplyOS";
      },
    },
  ].filter(Boolean) as QuickActionCardProps[];

  if (actions.length === 0) return null;

  return (
    <div>
      <SectionTitle className="mb-3">Actions rapides</SectionTitle>
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {actions.map((action) => (
          <QuickActionCard key={action.label} {...action} />
        ))}
      </div>
    </div>
  );
}
