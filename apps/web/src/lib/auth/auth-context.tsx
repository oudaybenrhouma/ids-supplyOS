"use client";
/**
 * Authentication context — single source of truth for auth state.
 *
 * Architecture:
 *   - /auth/me is fetched once on app load via TanStack Query (staleTime 5 min)
 *   - The httpOnly cookie is managed by the browser and the backend
 *   - On 401 from any endpoint, the axios interceptor tries /auth/refresh once
 *   - If refresh fails, user is redirected to /auth/login
 *   - logout() calls /auth/logout and clears all query cache
 *   - changePassword() calls /auth/change-password and revokes all sessions
 *
 * Security notes:
 *   - Tokens are in httpOnly cookies — JS cannot read them
 *   - Frontend auth is UX only; backend enforces real permissions
 *   - CSRF token is read from the ids_csrf cookie (readable by JS) and sent
 *     as X-CSRF-Token header on every mutating request (see api/client.ts)
 */
import React, {
  createContext,
  useContext,
  useCallback,
  useMemo,
  ReactNode,
  useState,
} from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { apiPost, apiGet, getErrorMessage } from "@/lib/api/client";
import { QUERY_KEYS } from "@/lib/constants";
import type {
  LoginCredentials,
  MeResponse,
  Permission,
  User,
  UserRole,
  ChangePasswordRequest,
} from "./types";

// ------------------------------------------------------------------ //
// Context value
// ------------------------------------------------------------------ //

export interface AuthContextValue {
  user: User | null;
  permissions: Permission[];
  isLoading: boolean;
  isAuthenticated: boolean;
  /** Login with email/password. Throws on failure. */
  login: (credentials: LoginCredentials) => Promise<void>;
  /** Logout current session and redirect to login. */
  logout: () => Promise<void>;
  /** Logout all sessions (revokes all refresh tokens). */
  logoutAll: () => Promise<void>;
  /** Change password. Calls /auth/change-password. */
  changePassword: (data: ChangePasswordRequest) => Promise<void>;
  /** Check if user has a specific permission. */
  can: (permission: Permission) => boolean;
  isIDSInternal: boolean;
  isCustomer: boolean;
  /** Refetch /auth/me (e.g. after profile update). */
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

// ------------------------------------------------------------------ //
// IDS internal role set (matches backend exactly)
// ------------------------------------------------------------------ //

const IDS_ROLES: Set<string> = new Set([
  "IDS_ADMIN",
  "IDS_MANAGER",
  "IDS_SALES",
  "IDS_ENGINEER",
  "IDS_WAREHOUSE",
  "IDS_SUPPORT",
]);

const CUSTOMER_ROLES: Set<string> = new Set([
  "CUSTOMER_ADMIN",
  "CUSTOMER_BUYER",
  "CUSTOMER_APPROVER",
  "CUSTOMER_HSE",
  "CUSTOMER_MAINTENANCE",
]);

// ------------------------------------------------------------------ //
// Provider
// ------------------------------------------------------------------ //

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();

  const {
    data: meData,
    isLoading,
    refetch,
  } = useQuery<MeResponse>({
    queryKey: QUERY_KEYS.me,
    queryFn: () => apiGet<MeResponse>("/auth/me"),
    retry: false,
    staleTime: 5 * 60 * 1000, // 5 minutes
    // Don't retry on 401 — the axios interceptor handles token refresh
    retryOnMount: true,
    refetchOnWindowFocus: false,
  });

  const user = meData?.user ?? null;
  const permissions = useMemo(
    () => meData?.permissions ?? [],
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [meData],
  );
  const isAuthenticated = !!user;

  const isIDSInternal = user ? IDS_ROLES.has(user.role) : false;
  const isCustomer = user ? CUSTOMER_ROLES.has(user.role) : false;

  // ---------------------------------------------------------------- //
  // Actions
  // ---------------------------------------------------------------- //

  const login = useCallback(
    async (credentials: LoginCredentials) => {
      await apiPost("/auth/login", credentials);
      await queryClient.invalidateQueries({ queryKey: QUERY_KEYS.me });
    },
    [queryClient],
  );

  const logout = useCallback(async () => {
    try {
      await apiPost("/auth/logout");
    } catch {
      // Best-effort — always redirect regardless of API error
    } finally {
      queryClient.clear();
      // Hard redirect to login — clears any in-memory state
      window.location.href = "/auth/login";
    }
  }, [queryClient]);

  const logoutAll = useCallback(async () => {
    try {
      await apiPost("/auth/logout-all");
    } catch {
      // Best-effort
    } finally {
      queryClient.clear();
      window.location.href = "/auth/login";
    }
  }, [queryClient]);

  const changePassword = useCallback(
    async (data: ChangePasswordRequest) => {
      await apiPost("/auth/change-password", data);
      // change-password revokes all sessions — redirect to login
      queryClient.clear();
      window.location.href = "/auth/login?message=password_changed";
    },
    [queryClient],
  );

  const refreshUser = useCallback(async () => {
    await refetch();
  }, [refetch]);

  const can = useCallback(
    (permission: Permission): boolean => permissions.includes(permission),
    [permissions],
  );

  return (
    <AuthContext.Provider
      value={{
        user,
        permissions,
        isLoading,
        isAuthenticated,
        login,
        logout,
        logoutAll,
        changePassword,
        can,
        isIDSInternal,
        isCustomer,
        refreshUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

// ------------------------------------------------------------------ //
// Hooks
// ------------------------------------------------------------------ //

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error(
      "useAuth() must be used within <AuthProvider>. " +
        "Wrap your component tree with <Providers> (see src/components/layout/Providers.tsx).",
    );
  }
  return ctx;
}

/**
 * Convenience hook for a single permission check.
 * Safe when unauthenticated — returns false.
 */
export function usePermission(permission: Permission): boolean {
  const { can } = useAuth();
  return can(permission);
}
