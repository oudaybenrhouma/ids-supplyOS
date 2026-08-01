/**
 * Toast / notification system using Radix UI Toast primitives.
 * Provides useToast() hook for triggering toasts from any component.
 *
 * Usage:
 *   const { toast } = useToast();
 *   toast({ title: "Demande soumise", variant: "success" });
 */
"use client";

import * as ToastPrimitive from "@radix-ui/react-toast";
import { CheckCircle2, AlertCircle, Info, X, XCircle } from "lucide-react";
import { cn } from "@/lib/utils";
import { useToast } from "@/hooks/useToast";

type ToastVariant = "default" | "success" | "error" | "warning" | "info";

const VARIANT_STYLES: Record<ToastVariant, string> = {
  default: "border border-neutral-200 bg-white text-neutral-900",
  success: "border border-success bg-success-light text-success-dark",
  error:   "border border-error bg-error-light text-error-dark",
  warning: "border border-warning bg-warning-light text-warning-dark",
  info:    "border border-brand-300 bg-brand-50 text-brand-800",
};

const VARIANT_ICONS: Record<ToastVariant, React.ElementType | null> = {
  default: null,
  success: CheckCircle2,
  error:   XCircle,
  warning: AlertCircle,
  info:    Info,
};

export function Toaster() {
  const { toasts } = useToast();

  return (
    <ToastPrimitive.Provider swipeDirection="right" duration={5000}>
      {toasts.map((toast) => {
        const variant = (toast.variant ?? "default") as ToastVariant;
        const Icon = VARIANT_ICONS[variant];

        return (
          <ToastPrimitive.Root
            key={toast.id}
            className={cn(
              "pointer-events-auto relative flex w-full items-start gap-3 overflow-hidden",
              "rounded-lg p-4 shadow-modal transition-all",
              "data-[state=open]:animate-slide-in-up",
              "data-[state=closed]:opacity-0",
              "data-[swipe=move]:translate-x-[var(--radix-toast-swipe-move-x)]",
              "data-[swipe=end]:translate-x-[var(--radix-toast-swipe-end-x)]",
              VARIANT_STYLES[variant]
            )}
            open={toast.open}
            onOpenChange={(open) => {
              if (!open) toast.dismiss?.();
            }}
          >
            {Icon && (
              <Icon
                className="mt-0.5 h-4 w-4 flex-shrink-0"
                aria-hidden
              />
            )}
            <div className="flex-1">
              {toast.title && (
                <ToastPrimitive.Title className="text-sm font-semibold">
                  {toast.title}
                </ToastPrimitive.Title>
              )}
              {toast.description && (
                <ToastPrimitive.Description className="mt-0.5 text-xs opacity-90">
                  {toast.description}
                </ToastPrimitive.Description>
              )}
            </div>
            <ToastPrimitive.Close
              className="flex-shrink-0 rounded opacity-70 transition-opacity hover:opacity-100 focus:outline-none focus:ring-2 focus:ring-brand-600"
              aria-label="Fermer"
            >
              <X className="h-4 w-4" aria-hidden />
            </ToastPrimitive.Close>
          </ToastPrimitive.Root>
        );
      })}

      <ToastPrimitive.Viewport
        className={cn(
          "fixed bottom-4 right-4 z-[9999] flex flex-col gap-2",
          "w-[min(calc(100vw_-_2rem),_400px)]",
          "focus:outline-none"
        )}
      />
    </ToastPrimitive.Provider>
  );
}
