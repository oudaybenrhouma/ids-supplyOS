/**
 * Topbar — page header with breadcrumb, notification bell, and mobile menu trigger.
 * Positioned above page content in the portal layout.
 */
"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Bell, Menu } from "lucide-react";
import { cn } from "@/lib/utils";
import { useAuth } from "@/lib/auth/auth-context";
import { getInitials } from "@/lib/utils";

interface TopbarProps {
  onMenuToggle?: () => void;
  /** Unread notification count for the bell badge */
  unreadCount?: number;
}

/**
 * Simple breadcrumb from pathname segments.
 * /rfqs/abc → ["Demandes", "Détail"]
 */
function useBreadcrumb(): { label: string; href: string }[] {
  const pathname = usePathname();
  const SEGMENT_LABELS: Record<string, string> = {
    dashboard: "Tableau de bord",
    rfqs:       "Demandes de devis",
    quotes:     "Devis",
    orders:     "Commandes",
    catalogue:  "Catalogue",
    compliance: "Conformité",
    crm:        "CRM",
    profile:    "Mon profil",
    admin:      "Admin",
    accounts:   "Comptes",
    products:   "Produits",
    users:      "Utilisateurs",
    settings:   "Paramètres",
    "managed-inventory": "Inventaire",
    new:        "Nouveau",
    edit:       "Modifier",
    approve:    "Approbation",
    notifications: "Notifications",
  };

  const segments = pathname.split("/").filter(Boolean);
  let cumulative = "";
  return segments.map((seg) => {
    cumulative += `/${seg}`;
    // UUID segments → show as "Détail"
    const isUUID =
      /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(seg);
    return {
      label: isUUID ? "Détail" : (SEGMENT_LABELS[seg] ?? seg),
      href: cumulative,
    };
  });
}

export function Topbar({ onMenuToggle, unreadCount = 0 }: TopbarProps) {
  const { user } = useAuth();
  const breadcrumb = useBreadcrumb();

  return (
    <header className="flex h-14 items-center justify-between border-b border-neutral-200 bg-white px-4 sm:px-6">
      {/* Left: mobile menu + breadcrumb */}
      <div className="flex items-center gap-3 min-w-0">
        {onMenuToggle && (
          <button
            onClick={onMenuToggle}
            className="rounded p-1.5 text-neutral-500 hover:bg-neutral-100 lg:hidden"
            aria-label="Ouvrir le menu"
          >
            <Menu className="h-5 w-5" aria-hidden />
          </button>
        )}

        {/* Breadcrumb */}
        <nav aria-label="Fil d'Ariane" className="hidden sm:flex items-center gap-1 text-sm">
          {breadcrumb.map((crumb, i) => (
            <span key={crumb.href} className="flex items-center gap-1">
              {i > 0 && <span className="text-neutral-300">/</span>}
              {i === breadcrumb.length - 1 ? (
                <span className="font-medium text-neutral-900 truncate max-w-[200px]">
                  {crumb.label}
                </span>
              ) : (
                <Link
                  href={crumb.href}
                  className="text-neutral-500 hover:text-neutral-700 truncate max-w-[160px]"
                >
                  {crumb.label}
                </Link>
              )}
            </span>
          ))}
        </nav>
      </div>

      {/* Right: bell + avatar */}
      <div className="flex items-center gap-2">
        <Link
          href="/notifications"
          className="relative rounded-full p-2 text-neutral-500 hover:bg-neutral-100"
          aria-label={`Notifications${unreadCount > 0 ? ` (${unreadCount} non lues)` : ""}`}
        >
          <Bell className="h-5 w-5" aria-hidden />
          {unreadCount > 0 && (
            <span
              className="absolute right-1 top-1 flex h-4 w-4 items-center justify-center rounded-full bg-accent-500 text-[9px] font-bold text-white"
              aria-hidden
            >
              {unreadCount > 99 ? "99+" : unreadCount}
            </span>
          )}
        </Link>

        {user && (
          <Link
            href="/profile"
            className="flex h-8 w-8 items-center justify-center rounded-full bg-brand-100 text-xs font-semibold text-brand-700 hover:bg-brand-200 transition-colors"
            aria-label={`Profil de ${user.full_name}`}
          >
            {getInitials(user.full_name)}
          </Link>
        )}
      </div>
    </header>
  );
}
