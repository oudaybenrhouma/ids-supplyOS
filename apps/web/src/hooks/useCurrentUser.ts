"use client";
/**
 * useCurrentUser — convenience hook returning the authenticated user.
 * Delegates to AuthContext. Must be used inside <AuthProvider>.
 *
 * Returns null during loading and when not authenticated.
 * Feature pages can use this instead of importing useAuth directly.
 */
import { useAuth } from "@/lib/auth/auth-context";
import type { User, UserRole, Permission } from "@/lib/auth/types";

export interface CurrentUser extends User {
  isIDSInternal: boolean;
  isCustomer: boolean;
  can: (permission: Permission) => boolean;
}

/**
 * Returns the authenticated user with convenience flags.
 * Returns null if not authenticated or still loading.
 */
export function useCurrentUser(): CurrentUser | null {
  const { user, isIDSInternal, isCustomer, can } = useAuth();
  if (!user) return null;
  return { ...user, isIDSInternal, isCustomer, can };
}

/**
 * Returns just the role string, or null if not authenticated.
 */
export function useUserRole(): UserRole | null {
  const { user } = useAuth();
  return user?.role ?? null;
}

/**
 * Returns true if the current user has a specific permission.
 * Safe to call when unauthenticated (returns false).
 */
export function usePermission(permission: Permission): boolean {
  const { can } = useAuth();
  return can(permission);
}

/**
 * Returns true if the current user is an IDS internal user.
 * Safe when unauthenticated (returns false).
 */
export function useIsIDSInternal(): boolean {
  const { isIDSInternal } = useAuth();
  return isIDSInternal;
}

/**
 * Returns true if the current user is a customer user.
 * Safe when unauthenticated (returns false).
 */
export function useIsCustomer(): boolean {
  const { isCustomer } = useAuth();
  return isCustomer;
}
