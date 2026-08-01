/**
 * Spinner / loading components — IDS SupplyOS design system.
 * Uses inline SVG for no external dependency.
 */
import { cn } from "@/lib/utils";

interface SpinnerProps {
  size?: "sm" | "default" | "lg";
  className?: string;
  label?: string;
}

const SIZE_MAP = {
  sm:      "h-4 w-4",
  default: "h-6 w-6",
  lg:      "h-10 w-10",
};

export function Spinner({ size = "default", className, label = "Chargement…" }: SpinnerProps) {
  return (
    <span
      role="status"
      aria-label={label}
      className={cn("inline-block text-brand-600", className)}
    >
      <svg
        className={cn("animate-spin", SIZE_MAP[size])}
        xmlns="http://www.w3.org/2000/svg"
        fill="none"
        viewBox="0 0 24 24"
        aria-hidden="true"
      >
        <circle
          className="opacity-25"
          cx="12"
          cy="12"
          r="10"
          stroke="currentColor"
          strokeWidth="4"
        />
        <path
          className="opacity-75"
          fill="currentColor"
          d="M4 12a8 8 0 018-8v4l3-3-3-3V4a10 10 0 100 20v-4l-3 3 3 3v-4a8 8 0 01-8-8z"
        />
      </svg>
    </span>
  );
}

// Full-page centered loading screen
export function PageLoader({ message = "Chargement…" }: { message?: string }) {
  return (
    <div className="flex min-h-[50vh] flex-col items-center justify-center gap-4">
      <Spinner size="lg" />
      <p className="text-sm text-neutral-500">{message}</p>
    </div>
  );
}

// Inline loading row (for table states)
export function InlineLoader({ message = "Chargement…" }: { message?: string }) {
  return (
    <div className="flex items-center gap-2 py-8 text-sm text-neutral-500">
      <Spinner size="sm" />
      <span>{message}</span>
    </div>
  );
}
