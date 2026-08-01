"use client";
/**
 * AuthGuard — protects routes that require authentication.
 *
 * Behaviours:
 *   1. While loading /auth/me: show spinner
 *   2. Not authenticated: redirect to /auth/login?next=<current-path>
 *   3. Authenticated but lacks requiredPermission: redirect to /dashboard
 *   4. Authenticated: render children
 *
 * Security model:
 *   - Frontend guard is UX only — it prevents accidental navigation
 *   - Real authorization is enforced by the backend on every API call
 *   - A determined user who bypasses the guard will receive 403 from the API
 *
 * Variants exported:
 *   AuthGuard         — requires any authenticated user
 *   IDSGuard          — requires IDS internal role
 *   PermissionGuard   — requires a specific permission
 */
import { useEffect } from "react";
import { useRouter, usePathname } from "next/navigation";
import { useAuth } from "@/lib/auth/auth-context";
import { PageLoader } from "@/components/ui/Spinner";

// ------------------------------------------------------------------ //
// Base AuthGuard
// ------------------------------------------------------------------ //

interface AuthGuardProps {
  children: React.ReactNode;
  /** Optional: redirect to /dashboard if user lacks this permission */
  requiredPermission?: string;
}

export function AuthGuard({ children, requiredPermission }: AuthGuardProps) {
  const { user, isLoading, isAuthenticated, can } = useAuth();
  const router = useRouter();
  const pathname = usePathname();

  useEffect(() => {
    if (isLoading) return;

    if (!isAuthenticated) {
      const encoded = encodeURIComponent(pathname);
      router.replace(`/auth/login?next=${encoded}`);
      return;
    }

    if (requiredPermission && !can(requiredPermission as never)) {
      router.replace("/dashboard");
    }
  }, [isLoading, isAuthenticated, pathname, router, requiredPermission, can]);

  if (isLoading) {
    return <PageLoader message="Vérification de l'authentification…" />;
  }

  if (!isAuthenticated) {
    return <PageLoader message="Redirection vers la connexion…" />;
  }

  if (requiredPermission && !can(requiredPermission as never)) {
    return <PageLoader message="Redirection…" />;
  }

  return <>{children}</>;
}

// ------------------------------------------------------------------ //
// IDSGuard — IDS internal users only
// ------------------------------------------------------------------ //

interface IDSGuardProps {
  children: React.ReactNode;
}

export function IDSGuard({ children }: IDSGuardProps) {
  const { isLoading, isAuthenticated, isIDSInternal } = useAuth();
  const router = useRouter();
  const pathname = usePathname();

  useEffect(() => {
    if (isLoading) return;
    if (!isAuthenticated) {
      router.replace(`/auth/login?next=${encodeURIComponent(pathname)}`);
      return;
    }
    if (!isIDSInternal) {
      router.replace("/dashboard");
    }
  }, [isLoading, isAuthenticated, isIDSInternal, pathname, router]);

  if (isLoading) return <PageLoader message="Vérification des droits…" />;
  if (!isAuthenticated || !isIDSInternal) return <PageLoader message="Redirection…" />;
  return <>{children}</>;
}

// ------------------------------------------------------------------ //
// PermissionGuard — requires a specific permission
// ------------------------------------------------------------------ //

interface PermissionGuardProps {
  children: React.ReactNode;
  permission: string;
  redirectTo?: string;
}

export function PermissionGuard({
  children,
  permission,
  redirectTo = "/dashboard",
}: PermissionGuardProps) {
  const { isLoading, isAuthenticated, can } = useAuth();
  const router = useRouter();
  const pathname = usePathname();
  const hasPermission = can(permission as never);

  useEffect(() => {
    if (isLoading) return;
    if (!isAuthenticated) {
      router.replace(`/auth/login?next=${encodeURIComponent(pathname)}`);
      return;
    }
    if (!hasPermission) {
      router.replace(redirectTo);
    }
  }, [isLoading, isAuthenticated, hasPermission, pathname, router, redirectTo]);

  if (isLoading) return <PageLoader message="Vérification des droits…" />;
  if (!isAuthenticated || !hasPermission) return <PageLoader message="Redirection…" />;
  return <>{children}</>;
}
