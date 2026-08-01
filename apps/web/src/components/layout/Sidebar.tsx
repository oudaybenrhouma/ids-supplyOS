"use client";
/**
 * Sidebar — role-aware navigation.
 *
 * Nav items are filtered based on:
 *   1. isIDSInternal / isCustomer flags from AuthContext
 *   2. permission checks via can()
 *
 * Active state: left border + brand-100 background + bold text.
 * Per docs/UI_UX.md §9.3.
 *
 * User menu at bottom: avatar, name, email, profile link, logout.
 * Per docs/UI_UX.md §9.5.
 */
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  LayoutDashboard,
  Package,
  FileText,
  Receipt,
  ShoppingCart,
  ShieldCheck,
  Boxes,
  Settings,
  MessageSquare,
  LogOut,
  Bell,
  Building2,
  Package2,
  UserCog,
  ChevronDown,
  User,
  BarChart3,
} from "lucide-react";
import { useState } from "react";
import { cn } from "@/lib/utils";
import { getInitials } from "@/lib/utils";
import { useAuth } from "@/lib/auth/auth-context";
import { ConfirmDialog } from "@/components/ui/Dialog";
import { Avatar } from "@/components/ui/Avatar";
import { ROLE_LABELS } from "@/lib/constants";

// ------------------------------------------------------------------ //
// Nav item types
// ------------------------------------------------------------------ //

interface NavItem {
  label: string;
  href: string;
  icon: React.ElementType;
  permission?: string;
  idsOnly?: boolean;
  customerOnly?: boolean;
  badge?: number;
}

// ------------------------------------------------------------------ //
// Nav definitions (role-agnostic; filtered at render time)
// ------------------------------------------------------------------ //

const SHARED_NAV: NavItem[] = [
  {
    label: "Tableau de bord",
    href: "/dashboard",
    icon: LayoutDashboard,
    permission: "dashboard:read",
  },
  {
    label: "Catalogue",
    href: "/catalogue",
    icon: Package,
    permission: "catalogue:read",
  },
];

const CUSTOMER_NAV: NavItem[] = [
  { label: "Mes demandes",  href: "/rfqs",               icon: FileText,     permission: "rfq:read:own",   customerOnly: true },
  { label: "Mes devis",     href: "/quotes",             icon: Receipt,      permission: "quote:read:own", customerOnly: true },
  { label: "Mes commandes", href: "/orders",             icon: ShoppingCart, permission: "order:read:own", customerOnly: true },
  { label: "Conformité",    href: "/compliance",         icon: ShieldCheck,  permission: "compliance:read", customerOnly: true },
  { label: "Inventaire",   href: "/managed-inventory",  icon: Boxes,        permission: "inventory:read", customerOnly: true },
];

const IDS_NAV: NavItem[] = [
  { label: "Demandes", href: "/rfqs",              icon: FileText,     permission: "rfq:read:all",   idsOnly: true },
  { label: "Devis",    href: "/quotes",            icon: Receipt,      permission: "quote:read:all", idsOnly: true },
  { label: "Commandes",href: "/orders",            icon: ShoppingCart, permission: "order:read:all", idsOnly: true },
  { label: "Conformité",href: "/compliance",       icon: ShieldCheck,  permission: "compliance:read",idsOnly: true },
  { label: "CRM",      href: "/crm",               icon: MessageSquare,permission: "crm:read",       idsOnly: true },
  { label: "Inventaire",href: "/managed-inventory",icon: Boxes,        permission: "inventory:read", idsOnly: true },
];

const ADMIN_NAV: NavItem[] = [
  { label: "Dashboard",  href: "/admin/dashboard",  icon: BarChart3, permission: "dashboard:read",   idsOnly: true },
  { label: "Comptes",    href: "/admin/accounts",   icon: Building2, permission: "org:read",         idsOnly: true },
  { label: "Produits",   href: "/admin/products",   icon: Package2,  permission: "catalogue:manage", idsOnly: true },
  { label: "Utilisateurs",href: "/admin/users",     icon: UserCog,   permission: "user:manage",      idsOnly: true },
  { label: "Inventaire", href: "/admin/inventory",  icon: Boxes,     permission: "inventory:manage", idsOnly: true },
  { label: "Paramètres", href: "/admin/settings",   icon: Settings,  idsOnly: true },
];

// ------------------------------------------------------------------ //
// NavLink
// ------------------------------------------------------------------ //

function NavLink({ item }: { item: NavItem }) {
  const pathname = usePathname();
  const isActive =
    item.href === "/dashboard"
      ? pathname === "/dashboard"
      : pathname.startsWith(item.href);

  return (
    <Link
      href={item.href}
      className={cn(
        "flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium",
        "transition-colors duration-150",
        isActive
          ? "border-l-[3px] border-brand-600 bg-brand-50 text-brand-700"
          : "text-neutral-600 hover:bg-neutral-100 hover:text-neutral-900",
      )}
      aria-current={isActive ? "page" : undefined}
    >
      <item.icon
        className={cn("h-4 w-4 flex-shrink-0", isActive && "text-brand-600")}
        aria-hidden
      />
      <span className="flex-1 truncate">{item.label}</span>
      {item.badge !== undefined && item.badge > 0 && (
        <span
          className="ml-auto flex h-4 min-w-[1rem] items-center justify-center rounded-full bg-accent-500 px-1 text-[9px] font-bold text-white"
          aria-label={`${item.badge} éléments en attente`}
        >
          {item.badge > 99 ? "99+" : item.badge}
        </span>
      )}
    </Link>
  );
}

// ------------------------------------------------------------------ //
// NavSection
// ------------------------------------------------------------------ //

function NavSection({
  title,
  items,
}: {
  title?: string;
  items: NavItem[];
}) {
  const { can, isIDSInternal, isCustomer } = useAuth();

  const visible = items.filter((item) => {
    if (item.idsOnly && !isIDSInternal) return false;
    if (item.customerOnly && !isCustomer) return false;
    if (item.permission && !can(item.permission as never)) return false;
    return true;
  });

  if (visible.length === 0) return null;

  return (
    <div className="mb-4">
      {title && (
        <p className="mb-1 px-3 text-[10px] font-semibold uppercase tracking-widest text-neutral-400">
          {title}
        </p>
      )}
      <nav className="flex flex-col gap-0.5" aria-label={title}>
        {visible.map((item) => (
          <NavLink key={item.href} item={item} />
        ))}
      </nav>
    </div>
  );
}

// ------------------------------------------------------------------ //
// Sidebar
// ------------------------------------------------------------------ //

export function Sidebar({ className }: { className?: string }) {
  const { user, logout, isIDSInternal } = useAuth();
  const [logoutOpen, setLogoutOpen] = useState(false);
  const [userMenuOpen, setUserMenuOpen] = useState(false);

  return (
    <aside
      className={cn(
        "flex h-full w-56 flex-col border-r border-neutral-200 bg-white",
        className,
      )}
    >
      {/* ---- Brand ---- */}
      <div className="flex h-14 items-center border-b border-neutral-200 px-4">
        <div className="flex items-center gap-2">
          <div className="flex h-8 w-8 items-center justify-center rounded bg-brand-600">
            <span className="text-sm font-bold text-white">IDS</span>
          </div>
          <div className="leading-tight">
            <p className="text-sm font-semibold text-neutral-900">SupplyOS</p>
            <p className="text-[10px] text-neutral-500">
              {isIDSInternal ? "Interface IDS" : "Portail Client"}
            </p>
          </div>
        </div>
      </div>

      {/* ---- Navigation ---- */}
      <div className="flex-1 overflow-y-auto px-3 py-4">
        <NavSection items={SHARED_NAV} />

        {isIDSInternal ? (
          <>
            <NavSection title="Opérations" items={IDS_NAV} />
            <NavSection title="Administration" items={ADMIN_NAV} />
          </>
        ) : (
          <NavSection title="Mon espace" items={CUSTOMER_NAV} />
        )}
      </div>

      {/* ---- User footer ---- */}
      {user && (
        <div className="border-t border-neutral-200 p-3">
          <button
            type="button"
            onClick={() => setUserMenuOpen((o) => !o)}
            className="flex w-full items-center gap-2 rounded-md px-2 py-2 hover:bg-neutral-50 transition-colors"
            aria-expanded={userMenuOpen}
            aria-haspopup="menu"
          >
            <Avatar
              name={user.full_name}
              src={user.avatar_url}
              size="sm"
            />
            <div className="min-w-0 flex-1 text-left">
              <p className="truncate text-xs font-medium text-neutral-900">
                {user.full_name}
              </p>
              <p className="truncate text-[10px] text-neutral-500">
                {ROLE_LABELS[user.role] ?? user.role}
              </p>
            </div>
            <ChevronDown
              className={cn(
                "h-3.5 w-3.5 flex-shrink-0 text-neutral-400 transition-transform",
                userMenuOpen && "rotate-180",
              )}
              aria-hidden
            />
          </button>

          {userMenuOpen && (
            <div
              className="mt-1 rounded-md border border-neutral-200 bg-white shadow-card-hover"
              role="menu"
            >
              <div className="border-b border-neutral-100 px-3 py-2">
                <p className="text-xs font-medium text-neutral-900">{user.full_name}</p>
                <p className="text-[10px] text-neutral-500 truncate">{user.email}</p>
              </div>
              <Link
                href="/profile"
                className="flex items-center gap-2 px-3 py-2 text-xs text-neutral-700 hover:bg-neutral-50 transition-colors"
                role="menuitem"
                onClick={() => setUserMenuOpen(false)}
              >
                <User className="h-3.5 w-3.5" aria-hidden />
                Mon profil
              </Link>
              <button
                type="button"
                onClick={() => {
                  setUserMenuOpen(false);
                  setLogoutOpen(true);
                }}
                className="flex w-full items-center gap-2 px-3 py-2 text-xs text-error hover:bg-error-light transition-colors"
                role="menuitem"
              >
                <LogOut className="h-3.5 w-3.5" aria-hidden />
                Déconnexion
              </button>
            </div>
          )}
        </div>
      )}

      {/* ---- Logout confirmation ---- */}
      <ConfirmDialog
        open={logoutOpen}
        onOpenChange={setLogoutOpen}
        title="Se déconnecter ?"
        description="Vous serez redirigé vers la page de connexion."
        confirmLabel="Se déconnecter"
        cancelLabel="Annuler"
        onConfirm={logout}
      />
    </aside>
  );
}
