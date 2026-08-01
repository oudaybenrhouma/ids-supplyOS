"use client";
/**
 * Portal layout — auth guard + AppShell.
 * Uses the AppShell component which composes Sidebar + Topbar.
 * MobileNav provides bottom navigation on small screens.
 */
import { AuthGuard } from "@/components/layout/AuthGuard";
import { AppShell } from "@/components/layout/AppShell";
import { MobileNav } from "@/components/layout/MobileNav";

export default function PortalLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <AuthGuard>
      {/* Add bottom padding on mobile so content doesn't hide behind MobileNav */}
      <div className="pb-14 sm:pb-0">
        <AppShell unreadCount={0}>
          {children}
        </AppShell>
      </div>
      <MobileNav unreadCount={0} />
    </AuthGuard>
  );
}
