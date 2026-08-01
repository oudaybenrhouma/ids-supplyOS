"use client";
/**
 * WelcomeBanner — personalised greeting at the top of the dashboard.
 * Shows the user's name, role, and a context-aware message.
 * Different messages per role to orient the user immediately.
 */
import { useAuth } from "@/lib/auth/auth-context";
import { ROLE_LABELS } from "@/lib/constants";
import type { UserRole } from "@/lib/auth/types";

function getGreeting(name: string, role: UserRole): { title: string; subtitle: string } {
  const firstName = name.split(" ")[0] ?? name;
  const hour = new Date().getHours();
  const tod = hour < 12 ? "Bonjour" : hour < 18 ? "Bon après-midi" : "Bonsoir";

  const subtitles: Partial<Record<UserRole, string>> = {
    CUSTOMER_ADMIN:       "Gérez vos demandes, devis et commandes en cours.",
    CUSTOMER_BUYER:       "Soumettez et suivez vos demandes de devis.",
    CUSTOMER_APPROVER:    "Des devis attendent votre validation.",
    CUSTOMER_HSE:         "Vérifiez l'état de vos documents de conformité.",
    CUSTOMER_MAINTENANCE: "Consultez les alertes de stock et planifiez vos commandes.",
  };

  return {
    title: `${tod}, ${firstName} !`,
    subtitle: subtitles[role] ?? "Bienvenue sur votre portail IDS SupplyOS.",
  };
}

export function WelcomeBanner() {
  const { user } = useAuth();
  if (!user) return null;

  const { title, subtitle } = getGreeting(user.full_name, user.role);

  return (
    <div className="mb-6">
      <h1 className="text-xl font-bold text-neutral-900 sm:text-2xl">{title}</h1>
      <p className="mt-1 text-sm text-neutral-500">
        {subtitle}
      </p>
      <p className="mt-0.5 text-xs text-neutral-400">
        {ROLE_LABELS[user.role]}
      </p>
    </div>
  );
}
