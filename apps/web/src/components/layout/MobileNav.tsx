/**
 * MobileNav — bottom navigation bar for mobile viewports (<sm).
 * Shows the 4-5 most important nav items as icon + label tabs.
 * Visible ONLY on mobile (hidden from sm: up where the sidebar takes over).
 *
 * Per docs/UI_UX.md §19: mobile UX — bottom nav for primary actions.
 * Active state: accent colour dot + bold label.
 */
"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard,
  FileText,
  Receipt,
  ShieldCheck,
  Bell,
  Package,
  ShoppingCart,
  Boxes,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { useAuth } from "@/lib/auth/auth-context";

interface MobileNavItem {
  href: string;
  label: string;
  icon: React.ElementType;
  badge?: number;
}

const IDS_MOBILE_ITEMS: MobileNavItem[] = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/rfqs",      label: "Demandes",  icon: FileText },
  { href: "/quotes",    label: "Devis",     icon: Receipt },
  { href: "/orders",    label: "Commandes", icon: ShoppingCart },
];

const CUSTOMER_MOBILE_ITEMS: MobileNavItem[] = [
  { href: "/dashboard",  label: "Accueil",    icon: LayoutDashboard },
  { href: "/rfqs",       label: "Demandes",   icon: FileText },
  { href: "/quotes",     label: "Devis",      icon: Receipt },
  { href: "/compliance", label: "Conformité", icon: ShieldCheck },
];

export function MobileNav({ unreadCount = 0 }: { unreadCount?: number }) {
  const { isIDSInternal } = useAuth();
  const pathname = usePathname();
  const items = isIDSInternal ? IDS_MOBILE_ITEMS : CUSTOMER_MOBILE_ITEMS;

  return (
    <nav
      className="fixed bottom-0 left-0 right-0 z-20 flex items-center border-t border-neutral-200 bg-white sm:hidden"
      aria-label="Navigation mobile"
    >
      {items.map((item) => {
        const isActive =
          item.href === "/dashboard"
            ? pathname === "/dashboard"
            : pathname.startsWith(item.href);

        return (
          <Link
            key={item.href}
            href={item.href}
            className={cn(
              "relative flex flex-1 flex-col items-center gap-0.5 py-2 text-[10px] font-medium",
              "transition-colors duration-150",
              isActive
                ? "text-brand-600"
                : "text-neutral-500 hover:text-neutral-700",
            )}
            aria-current={isActive ? "page" : undefined}
          >
            <item.icon
              className={cn("h-5 w-5", isActive && "text-brand-600")}
              aria-hidden
            />
            {item.label}
            {item.badge !== undefined && item.badge > 0 && (
              <span
                className="absolute right-3 top-1.5 flex h-3.5 min-w-[14px] items-center justify-center rounded-full bg-accent-500 px-0.5 text-[8px] font-bold text-white"
                aria-hidden
              >
                {item.badge > 9 ? "9+" : item.badge}
              </span>
            )}
          </Link>
        );
      })}
    </nav>
  );
}
