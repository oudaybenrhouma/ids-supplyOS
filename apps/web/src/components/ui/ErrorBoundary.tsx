/**
 * Error Boundary — catches unhandled render errors.
 * Class component required by React's error boundary API.
 * Provides a friendly recovery UI without exposing stack traces to users.
 */
"use client";

import { Component, type ErrorInfo, type ReactNode } from "react";
import { Button } from "./Button";
import { AlertCircle } from "lucide-react";

interface Props {
  children: ReactNode;
  fallback?: ReactNode;
}

interface State {
  hasError: boolean;
  errorMessage: string;
}

export class ErrorBoundary extends Component<Props, State> {
  constructor(props: Props) {
    super(props);
    this.state = { hasError: false, errorMessage: "" };
  }

  static getDerivedStateFromError(error: Error): State {
    return {
      hasError: true,
      errorMessage: error.message,
    };
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    // In production: send to Sentry / error tracking
    console.error("[ErrorBoundary]", error, info);
  }

  reset = (): void => {
    this.setState({ hasError: false, errorMessage: "" });
  };

  render(): ReactNode {
    if (this.state.hasError) {
      if (this.props.fallback) {
        return this.props.fallback;
      }

      return (
        <div className="flex min-h-[300px] flex-col items-center justify-center gap-4 p-8 text-center">
          <div className="flex h-14 w-14 items-center justify-center rounded-full bg-error-light">
            <AlertCircle className="h-7 w-7 text-error" aria-hidden />
          </div>
          <div>
            <h3 className="mb-1 text-base font-semibold text-neutral-900">
              Une erreur inattendue est survenue
            </h3>
            <p className="text-sm text-neutral-500">
              Veuillez recharger la page ou contacter le support si le problème persiste.
            </p>
          </div>
          <div className="flex gap-3">
            <Button
              variant="outline"
              onClick={() => window.location.reload()}
            >
              Recharger la page
            </Button>
            <Button variant="ghost" onClick={this.reset}>
              Réessayer
            </Button>
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}

// ------------------------------------------------------------------ //
// Route-level error.tsx helper (Next.js App Router)
// ------------------------------------------------------------------ //

interface RouteErrorProps {
  error: Error & { digest?: string };
  reset: () => void;
}

/**
 * Use this in error.tsx route files.
 */
export function RouteError({ error, reset }: RouteErrorProps) {
  return (
    <div className="flex min-h-[60vh] flex-col items-center justify-center gap-6 p-8 text-center">
      <div className="flex h-16 w-16 items-center justify-center rounded-full bg-error-light">
        <AlertCircle className="h-8 w-8 text-error" aria-hidden />
      </div>
      <div>
        <h2 className="mb-2 text-xl font-bold text-neutral-900">
          Une erreur est survenue
        </h2>
        <p className="max-w-sm text-sm text-neutral-500">
          {error.message || "Veuillez réessayer ou contacter le support."}
        </p>
        {error.digest && (
          <p className="mt-2 font-mono text-xs text-neutral-400">
            Réf: {error.digest}
          </p>
        )}
      </div>
      <Button onClick={reset}>Réessayer</Button>
    </div>
  );
}
