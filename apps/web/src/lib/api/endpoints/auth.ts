/**
 * Auth API endpoints.
 * All calls go through the shared apiClient (which handles CSRF + cookies).
 *
 * These are thin wrappers — business logic lives in AuthContext.
 */
import { apiGet, apiPost } from "@/lib/api/client";
import type { LoginCredentials, MeResponse, TokenResponse } from "@/lib/auth/types";

export const authApi = {
  /** GET /auth/me — returns user + permissions */
  me: (): Promise<MeResponse> => apiGet<MeResponse>("/auth/me"),

  /** POST /auth/login — sets httpOnly cookies, returns token meta */
  login: (credentials: LoginCredentials): Promise<TokenResponse> =>
    apiPost<TokenResponse>("/auth/login", credentials),

  /** POST /auth/logout — clears session cookies */
  logout: (): Promise<void> => apiPost("/auth/logout"),

  /** POST /auth/refresh — refreshes access token from refresh cookie */
  refresh: (): Promise<TokenResponse> => apiPost<TokenResponse>("/auth/refresh"),

  /** POST /auth/change-password */
  changePassword: (data: {
    current_password: string;
    new_password: string;
  }): Promise<void> => apiPost("/auth/change-password", data),

  /** POST /auth/logout-all — revoke all sessions */
  logoutAll: (): Promise<void> => apiPost("/auth/logout-all"),
};
