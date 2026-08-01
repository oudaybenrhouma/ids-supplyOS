"use client";
/**
 * Root client-side providers wrapper.
 * Composes TanStack Query + AuthProvider + Theme + Toaster.
 *
 * Order matters:
 *   1. QueryClientProvider (outermost — everything uses queries)
 *   2. ThemeProvider (no-op for now, always "light")
 *   3. AuthProvider (uses QueryClient internally)
 *   4. children
 *   5. Toaster (last — renders portals above everything)
 *   6. ReactQueryDevtools (dev only)
 */
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { ReactQueryDevtools } from "@tanstack/react-query-devtools";
import { useState } from "react";
import { ThemeProvider } from "next-themes";
import { AuthProvider } from "@/lib/auth/auth-context";
import { Toaster } from "@/components/ui/Toaster";
import { ErrorBoundary } from "@/components/ui/ErrorBoundary";

export function Providers({ children }: { children: React.ReactNode }) {
  // Each browser session gets a shared QueryClient.
  // A new instance is created per test / per SSR request.
  const [queryClient] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: {
            // Keep data fresh for 1 minute before refetching
            staleTime: 60 * 1000,
            // Only retry on network errors, not 4xx
            retry: (failureCount, error) => {
              if (
                typeof error === "object" &&
                error !== null &&
                "response" in error
              ) {
                const status = (error as { response?: { status?: number } })
                  .response?.status;
                if (status && status >= 400 && status < 500) return false;
              }
              return failureCount < 2;
            },
            // Keep previous data visible while refetching (no layout shift)
            placeholderData: (prev: unknown) => prev,
          },
          mutations: {
            retry: false,
          },
        },
      })
  );

  return (
    <QueryClientProvider client={queryClient}>
      <ThemeProvider attribute="class" defaultTheme="light" enableSystem={false}>
        <ErrorBoundary>
          <AuthProvider>
            {children}
            <Toaster />
          </AuthProvider>
        </ErrorBoundary>
      </ThemeProvider>
      {process.env.NODE_ENV === "development" && (
        <ReactQueryDevtools initialIsOpen={false} />
      )}
    </QueryClientProvider>
  );
}
