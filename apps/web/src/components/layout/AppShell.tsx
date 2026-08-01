/**
 * AppShell — the main chrome that wraps authenticated portal pages.
 * Composes Sidebar + Topbar in the correct layout with responsive mobile drawer.
 *
 * Architecture:
 *   ┌─────────────────────────────────────────────────┐
 *   │ [Sidebar] │ [Topbar                           ] │
 *   │           │─────────────────────────────────────│
 *   │           │ <main>{children}</main>              │
 *   └─────────────────────────────────────────────────┘
 *
 * On mobile (<lg): sidebar collapses to an off-canvas drawer.
 * The drawer can be toggled via the hamburger button in the Topbar.
 *
 * This component is used by the portal layout but can also be used
 * standalone in Storybook / demo environments.
 */
"use client";

import { useState, useEffect } from "react";
import { usePathname } from "next/navigation";
import { cn } from "@/lib/utils";
import { Sidebar } from "./Sidebar";
import { Topbar } from "./Topbar";
import { ErrorBoundary } from "@/components/ui/ErrorBoundary";

interface AppShellProps {
  children: React.ReactNode;
  /** Unread notification count from API */
  unreadCount?: number;
  className?: string;
}

export function AppShell({ children, unreadCount = 0, className }: AppShellProps) {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const pathname = usePathname();

  // Close sidebar on navigation (mobile UX)
  useEffect(() => {
    setSidebarOpen(false);
  }, [pathname]);

  // Close sidebar on Escape key
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape" && sidebarOpen) {
        setSidebarOpen(false);
      }
    };
    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  }, [sidebarOpen]);

  return (
    <div className={cn("flex h-screen overflow-hidden bg-neutral-50", className)}>

      {/* ── Desktop sidebar (always visible) ── */}
      <div className="hidden lg:flex lg:w-56 lg:flex-shrink-0">
        <Sidebar />
      </div>

      {/* ── Mobile sidebar overlay + drawer ── */}
      {sidebarOpen && (
        <>
          {/* Overlay */}
          <div
            className="fixed inset-0 z-30 bg-black/40 lg:hidden"
            aria-hidden="true"
            onClick={() => setSidebarOpen(false)}
          />
          {/* Drawer */}
          <div
            className="fixed inset-y-0 left-0 z-40 flex w-56 flex-shrink-0 lg:hidden"
            role="dialog"
            aria-modal="true"
            aria-label="Navigation"
          >
            <Sidebar />
          </div>
        </>
      )}

      {/* ── Main content area ── */}
      <div className="flex min-w-0 flex-1 flex-col overflow-hidden">
        <Topbar
          onMenuToggle={() => setSidebarOpen((o) => !o)}
          unreadCount={unreadCount}
        />

        {/* Skip to main content (keyboard accessibility) */}
        <a
          href="#main-content"
          className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-50 focus:rounded focus:bg-brand-600 focus:px-3 focus:py-2 focus:text-sm focus:text-white"
        >
          Aller au contenu principal
        </a>

        <main
          id="main-content"
          className="flex-1 overflow-y-auto focus:outline-none"
          tabIndex={-1}
        >
          <ErrorBoundary>
            <div className="page-container">
              {children}
            </div>
          </ErrorBoundary>
        </main>
      </div>
    </div>
  );
}
