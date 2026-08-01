/**
 * Auth-related TypeScript types.
 * Mirrors backend schemas — generated client will eventually replace these.
 * Update here when backend schema changes.
 */

// ------------------------------------------------------------------ //
// Roles
// ------------------------------------------------------------------ //

export type UserRole =
  | "IDS_ADMIN"
  | "IDS_MANAGER"
  | "IDS_SALES"
  | "IDS_ENGINEER"
  | "IDS_WAREHOUSE"
  | "IDS_SUPPORT"
  | "CUSTOMER_ADMIN"
  | "CUSTOMER_BUYER"
  | "CUSTOMER_APPROVER"
  | "CUSTOMER_HSE"
  | "CUSTOMER_MAINTENANCE"
  | "SUPPLIER_USER"
  | "PARTNER_USER";

// ------------------------------------------------------------------ //
// Permissions (must match backend Permission enum exactly)
// ------------------------------------------------------------------ //

export type Permission =
  // Catalogue
  | "catalogue:read"
  | "catalogue:write"
  | "catalogue:manage"
  // RFQ
  | "rfq:create"
  | "rfq:read:own"
  | "rfq:read:all"
  | "rfq:review"
  | "rfq:manage"
  // Quote
  | "quote:create"
  | "quote:read:own"
  | "quote:read:all"
  | "quote:approve"
  | "quote:send"
  | "quote:accept"
  | "quote:read:internal"
  // Order
  | "order:read:own"
  | "order:read:all"
  | "order:manage"
  // Compliance
  | "compliance:read"
  | "compliance:write"
  | "compliance:manage"
  // CRM
  | "crm:read"
  | "crm:write"
  // Inventory
  | "inventory:read"
  | "inventory:manage"
  // Users / Admin
  | "user:read"
  | "user:manage"
  | "org:read"
  | "org:manage"
  // AI
  | "ai:use"
  | "ai:manage"
  // Audit
  | "audit:read"
  // Dashboard
  | "dashboard:read"
  | "dashboard:internal"
  // Documents
  | "documents:read"
  | "documents:write"
  | "documents:manage";

// ------------------------------------------------------------------ //
// User entity
// ------------------------------------------------------------------ //

export interface User {
  id: string;
  email: string;
  first_name: string;
  last_name: string;
  full_name: string;
  role: UserRole;
  organization_id: string;
  site_id: string | null;
  job_title: string | null;
  phone: string | null;
  is_active: boolean;
  is_email_verified: boolean;
  preferred_language: string;
  avatar_url: string | null;
  last_login_at: string | null;
  created_at: string;
}

// ------------------------------------------------------------------ //
// API response shapes
// ------------------------------------------------------------------ //

export interface MeResponse {
  user: User;
  permissions: Permission[];
}

export interface TokenResponse {
  token_type: string;
  access_token: string;
  expires_in: number;
}

// ------------------------------------------------------------------ //
// Request shapes
// ------------------------------------------------------------------ //

export interface LoginCredentials {
  email: string;
  password: string;
}

export interface ChangePasswordRequest {
  current_password: string;
  new_password: string;
}

export interface RegisterRequest {
  email: string;
  password: string;
  first_name: string;
  last_name: string;
  organization_id: string;
  role?: UserRole;
}

// ------------------------------------------------------------------ //
// Helper functions (pure — no React)
// ------------------------------------------------------------------ //

export const IDS_INTERNAL_ROLES: ReadonlySet<UserRole> = new Set([
  "IDS_ADMIN",
  "IDS_MANAGER",
  "IDS_SALES",
  "IDS_ENGINEER",
  "IDS_WAREHOUSE",
  "IDS_SUPPORT",
] as const);

export const CUSTOMER_ROLES: ReadonlySet<UserRole> = new Set([
  "CUSTOMER_ADMIN",
  "CUSTOMER_BUYER",
  "CUSTOMER_APPROVER",
  "CUSTOMER_HSE",
  "CUSTOMER_MAINTENANCE",
] as const);

export function isIDSInternal(role: UserRole): boolean {
  return IDS_INTERNAL_ROLES.has(role);
}

export function isCustomerRole(role: UserRole): boolean {
  return CUSTOMER_ROLES.has(role);
}

/** Roles that can approve quotes (IDS_MANAGER, IDS_ADMIN) */
export const QUOTE_APPROVER_ROLES: ReadonlySet<UserRole> = new Set([
  "IDS_ADMIN",
  "IDS_MANAGER",
] as const);

/** Roles that can accept quotes on behalf of a customer */
export const QUOTE_ACCEPTOR_ROLES: ReadonlySet<UserRole> = new Set([
  "CUSTOMER_ADMIN",
  "CUSTOMER_APPROVER",
] as const);
