/**
 * Axios HTTP client — configured for IDS SupplyOS API.
 *
 * Features:
 *   - CSRF token injection on mutating requests
 *   - Unique X-Request-ID per request (matches backend request tracing)
 *   - 401 → one-shot token refresh → retry → login redirect
 *   - 403 → does NOT redirect (caller shows permission error)
 *   - 429 → does NOT auto-retry (caller shows rate-limit error)
 *   - Error normalization: AxiosError → typed APIError
 *
 * Security:
 *   - Credentials (httpOnly cookies) sent on every request via withCredentials
 *   - CSRF token read from ids_csrf cookie (readable by JS per backend design)
 *   - Never reads or writes access tokens from localStorage
 *
 * Note: The /auth/ endpoints skip the 401 interceptor retry to avoid loops.
 */
import axios, {
  AxiosError,
  AxiosInstance,
  AxiosRequestConfig,
  InternalAxiosRequestConfig,
} from "axios";
import { API_V1, CSRF_COOKIE_NAME } from "@/lib/constants";

// ------------------------------------------------------------------ //
// Error types
// ------------------------------------------------------------------ //

export interface APIError {
  error: {
    code: string;
    message: string;
    details: Record<string, unknown>;
    request_id: string;
  };
}

export function isAPIError(err: unknown): err is AxiosError<APIError> {
  return (
    axios.isAxiosError(err) &&
    typeof (err.response?.data as APIError)?.error === "object"
  );
}

export function getAPIErrorCode(err: unknown): string | null {
  if (isAPIError(err)) return err.response?.data?.error?.code ?? null;
  return null;
}

export function getErrorMessage(err: unknown): string {
  if (isAPIError(err)) {
    return err.response?.data?.error?.message ?? "Une erreur est survenue";
  }
  if (err instanceof Error) return err.message;
  return "Une erreur inattendue est survenue";
}

export function getHTTPStatus(err: unknown): number | null {
  if (axios.isAxiosError(err)) return err.response?.status ?? null;
  return null;
}

// ------------------------------------------------------------------ //
// Cookie helper (browser-side only)
// ------------------------------------------------------------------ //

function getCookie(name: string): string | undefined {
  if (typeof document === "undefined") return undefined;
  const value = `; ${document.cookie}`;
  const parts = value.split(`; ${name}=`);
  if (parts.length === 2) return parts.pop()?.split(";").shift();
  return undefined;
}

// ------------------------------------------------------------------ //
// Singleton Axios instance
// ------------------------------------------------------------------ //

let _isRefreshing = false;
let _failedQueue: Array<{
  resolve: (value: unknown) => void;
  reject: (reason?: unknown) => void;
}> = [];

function processQueue(error: unknown) {
  _failedQueue.forEach(({ resolve, reject }) => {
    if (error) reject(error);
    else resolve(undefined);
  });
  _failedQueue = [];
}

function createAPIClient(): AxiosInstance {
  const client = axios.create({
    baseURL: API_V1,
    withCredentials: true,
    timeout: 30_000,
    headers: {
      "Content-Type": "application/json",
      Accept: "application/json",
    },
  });

  // ---- Request interceptor: CSRF + Request-ID ---- //
  client.interceptors.request.use((config: InternalAxiosRequestConfig) => {
    const csrf = getCookie(CSRF_COOKIE_NAME);
    if (
      csrf &&
      config.method &&
      !["get", "head", "options"].includes(config.method.toLowerCase())
    ) {
      config.headers["X-CSRF-Token"] = csrf;
    }
    config.headers["X-Request-ID"] =
      typeof crypto !== "undefined" && crypto.randomUUID
        ? crypto.randomUUID()
        : Math.random().toString(36).slice(2);
    return config;
  });

  // ---- Response interceptor: 401 refresh + redirect ---- //
  client.interceptors.response.use(
    (response) => response,
    async (error: AxiosError) => {
      const originalRequest = error.config as InternalAxiosRequestConfig & {
        _retry?: boolean;
      };

      // Only intercept 401 on non-auth endpoints that haven't been retried
      if (
        error.response?.status === 401 &&
        !originalRequest._retry &&
        originalRequest.url &&
        !originalRequest.url.includes("/auth/")
      ) {
        if (_isRefreshing) {
          // Queue while refresh is in-flight
          return new Promise((resolve, reject) => {
            _failedQueue.push({ resolve, reject });
          }).then(() => client(originalRequest));
        }

        originalRequest._retry = true;
        _isRefreshing = true;

        try {
          await client.post("/auth/refresh");
          processQueue(null);
          return client(originalRequest);
        } catch (refreshError) {
          processQueue(refreshError);
          // Refresh failed → hard redirect to login
          if (typeof window !== "undefined") {
            window.location.href = "/auth/login?message=session_expired";
          }
          return Promise.reject(refreshError);
        } finally {
          _isRefreshing = false;
        }
      }

      return Promise.reject(error);
    },
  );

  return client;
}

export const apiClient = createAPIClient();

// ------------------------------------------------------------------ //
// Typed request helpers
// ------------------------------------------------------------------ //

export async function apiGet<T>(
  url: string,
  config?: AxiosRequestConfig,
): Promise<T> {
  const res = await apiClient.get<T>(url, config);
  return res.data;
}

export async function apiPost<T>(
  url: string,
  data?: unknown,
  config?: AxiosRequestConfig,
): Promise<T> {
  const res = await apiClient.post<T>(url, data, config);
  return res.data;
}

export async function apiPut<T>(
  url: string,
  data?: unknown,
  config?: AxiosRequestConfig,
): Promise<T> {
  const res = await apiClient.put<T>(url, data, config);
  return res.data;
}

export async function apiPatch<T>(
  url: string,
  data?: unknown,
  config?: AxiosRequestConfig,
): Promise<T> {
  const res = await apiClient.patch<T>(url, data, config);
  return res.data;
}

export async function apiDelete<T = void>(
  url: string,
  config?: AxiosRequestConfig,
): Promise<T> {
  const res = await apiClient.delete<T>(url, config);
  return res.data;
}
