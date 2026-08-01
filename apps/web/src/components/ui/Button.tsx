/**
 * Button component — IDS SupplyOS design system.
 * Variants: primary (brand-600), secondary, outline, ghost, destructive.
 * Sizes: sm, default, lg, icon.
 * Always shows a spinner + disabled state while loading.
 */
import { cva, type VariantProps } from "class-variance-authority";
import { Loader2 } from "lucide-react";
import { forwardRef } from "react";
import { cn } from "@/lib/utils";

const buttonVariants = cva(
  // Base
  `inline-flex items-center justify-center gap-2 rounded font-medium
   transition-colors duration-150 focus-visible:outline-none
   focus-visible:ring-2 focus-visible:ring-brand-600 focus-visible:ring-offset-2
   disabled:pointer-events-none disabled:opacity-50 select-none`,
  {
    variants: {
      variant: {
        primary:
          "bg-brand-600 text-white hover:bg-brand-500 active:bg-brand-700",
        secondary:
          "bg-neutral-100 text-neutral-900 hover:bg-neutral-200 active:bg-neutral-300",
        outline:
          "border border-neutral-200 bg-white text-neutral-900 hover:bg-neutral-50 active:bg-neutral-100",
        ghost:
          "text-neutral-700 hover:bg-neutral-100 active:bg-neutral-200",
        destructive:
          "bg-error text-white hover:bg-red-700 active:bg-red-800",
        accent:
          "bg-accent-500 text-white hover:bg-accent-600 active:bg-accent-700",
        link:
          "text-brand-600 underline-offset-4 hover:underline p-0 h-auto",
      },
      size: {
        sm: "h-8 px-3 text-xs",
        default: "h-9 px-4 text-sm",
        lg: "h-11 px-6 text-base",
        icon: "h-9 w-9 p-0",
        "icon-sm": "h-7 w-7 p-0",
      },
    },
    defaultVariants: {
      variant: "primary",
      size: "default",
    },
  }
);

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {
  loading?: boolean;
  loadingText?: string;
}

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  (
    {
      className,
      variant,
      size,
      loading = false,
      loadingText,
      disabled,
      children,
      ...props
    },
    ref
  ) => {
    const isDisabled = disabled || loading;

    return (
      <button
        ref={ref}
        className={cn(buttonVariants({ variant, size }), className)}
        disabled={isDisabled}
        aria-disabled={isDisabled}
        aria-busy={loading}
        {...props}
      >
        {loading && (
          <Loader2
            className="h-3.5 w-3.5 animate-spin"
            aria-hidden="true"
          />
        )}
        {loading && loadingText ? loadingText : children}
      </button>
    );
  }
);

Button.displayName = "Button";

export { buttonVariants };
