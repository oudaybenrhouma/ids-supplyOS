"use client";
/**
 * Root error boundary for Next.js App Router.
 * Catches unhandled errors from the root layout and all nested segments.
 */
import { RouteError } from "@/components/ui/ErrorBoundary";

export default function GlobalError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return <RouteError error={error} reset={reset} />;
}
