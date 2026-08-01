/**
 * PermissionGate — conditionally render children based on user role/permission.
 * Renders nothing (or a fallback) if the user lacks the required permission.
 * Never throws — silently hides content.
 *
 * Usage:
 *   // Hide a button if the user can't create quotes
 *   <PermissionGate permission="quote:create">
 *     <Button>Créer un devis</Button>
 *   </PermissionGate>
 *
 *   // Show fallback content
 *   <PermissionGate permission="crm:read" fallback={<p>Accès refusé</p>}>
 *     <CRMDashboard />
 *   </PermissionGate>
 *
 *   // Role-based gate
 *   <RoleGate roles={["IDS_ADMIN", "IDS_MANAGER"]}>
 *     <AdminPanel />
 *   </RoleGate>
 */
"use client";

import { useAuth } from "@/lib/auth/auth-context";
import type { Permission, UserRole } from "@/lib/auth/types";

interface PermissionGateProps {
  /** Permission string required (e.g. "rfq:create") */
  permission: Permission;
  /** Optional fallback rendered when permission is missing */
  fallback?: React.ReactNode;
  children: React.ReactNode;
}

export function PermissionGate({
  permission,
  fallback = null,
  children,
}: PermissionGateProps) {
  const { can } = useAuth();
  return can(permission) ? <>{children}</> : <>{fallback}</>;
}

// ------------------------------------------------------------------ //
// RoleGate — render based on exact role membership
// ------------------------------------------------------------------ //

interface RoleGateProps {
  /** Array of roles that can see this content */
  roles: UserRole[];
  fallback?: React.ReactNode;
  children: React.ReactNode;
}

export function RoleGate({ roles, fallback = null, children }: RoleGateProps) {
  const { user } = useAuth();
  if (!user) return <>{fallback}</>;
  return roles.includes(user.role) ? <>{children}</> : <>{fallback}</>;
}

// ------------------------------------------------------------------ //
// IDSGate — render only for IDS internal users
// ------------------------------------------------------------------ //

export function IDSGate({
  fallback = null,
  children,
}: {
  fallback?: React.ReactNode;
  children: React.ReactNode;
}) {
  const { isIDSInternal } = useAuth();
  return isIDSInternal ? <>{children}</> : <>{fallback}</>;
}

// ------------------------------------------------------------------ //
// CustomerGate — render only for customer users
// ------------------------------------------------------------------ //

export function CustomerGate({
  fallback = null,
  children,
}: {
  fallback?: React.ReactNode;
  children: React.ReactNode;
}) {
  const { isCustomer } = useAuth();
  return isCustomer ? <>{children}</> : <>{fallback}</>;
}
