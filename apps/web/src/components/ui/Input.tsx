/**
 * Input component — IDS SupplyOS design system.
 * Supports error state, optional prefix/suffix icons.
 */
import { forwardRef } from "react";
import { cn } from "@/lib/utils";

export interface InputProps
  extends React.InputHTMLAttributes<HTMLInputElement> {
  error?: boolean;
  /** Leading icon element (e.g. <Search className="h-4 w-4" />) */
  prefixIcon?: React.ReactNode;
  /** Trailing element (e.g. a clear button) */
  suffix?: React.ReactNode;
}

export const Input = forwardRef<HTMLInputElement, InputProps>(
  ({ className, type = "text", error, prefixIcon, suffix, ...props }, ref) => {
    if (prefixIcon || suffix) {
      return (
        <div className="relative flex items-center">
          {prefixIcon && (
            <span className="pointer-events-none absolute left-3 flex items-center text-neutral-400">
              {prefixIcon}
            </span>
          )}
          <input
            ref={ref}
            type={type}
            className={cn(
              `w-full rounded border border-neutral-200 bg-white px-3 py-2 text-sm
               text-neutral-900 placeholder:text-neutral-400
               transition-colors duration-150
               focus:border-transparent focus:outline-none focus:ring-2 focus:ring-brand-600
               disabled:cursor-not-allowed disabled:bg-neutral-50 disabled:text-neutral-400`,
              error &&
                "border-error focus:ring-error",
              prefixIcon && "pl-9",
              suffix && "pr-9",
              className
            )}
            aria-invalid={error}
            {...props}
          />
          {suffix && (
            <span className="absolute right-3 flex items-center text-neutral-400">
              {suffix}
            </span>
          )}
        </div>
      );
    }

    return (
      <input
        ref={ref}
        type={type}
        className={cn(
          `w-full rounded border border-neutral-200 bg-white px-3 py-2 text-sm
           text-neutral-900 placeholder:text-neutral-400
           transition-colors duration-150
           focus:border-transparent focus:outline-none focus:ring-2 focus:ring-brand-600
           disabled:cursor-not-allowed disabled:bg-neutral-50 disabled:text-neutral-400`,
          error && "border-error focus:ring-error",
          className
        )}
        aria-invalid={error}
        {...props}
      />
    );
  }
);

Input.displayName = "Input";
