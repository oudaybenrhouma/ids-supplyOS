/**
 * Dialog / Modal — wraps @radix-ui/react-dialog.
 * Provides:
 *   <Dialog>           — root controlled/uncontrolled state
 *   <ConfirmDialog>    — "are you sure?" with cancel + confirm buttons
 *   <AlertDialog>      — read-only informational modal (one close button)
 *
 * Accessibility: focus-trapped, Escape-closes, aria-labelledby + aria-describedby.
 * Per docs/UI_UX.md §8.6: title top-left, X top-right, actions bottom-right.
 */
"use client";

import * as RadixDialog from "@radix-ui/react-dialog";
import { X, AlertTriangle } from "lucide-react";
import { cn } from "@/lib/utils";
import { Button, type ButtonProps } from "./Button";

// ------------------------------------------------------------------ //
// Primitives (re-exported for composition)
// ------------------------------------------------------------------ //

export const DialogRoot     = RadixDialog.Root;
export const DialogTrigger  = RadixDialog.Trigger;
export const DialogPortal   = RadixDialog.Portal;
export const DialogClose    = RadixDialog.Close;

// ------------------------------------------------------------------ //
// Overlay
// ------------------------------------------------------------------ //

function DialogOverlay({ className, ...props }: React.ComponentPropsWithoutRef<typeof RadixDialog.Overlay>) {
  return (
    <RadixDialog.Overlay
      className={cn(
        "fixed inset-0 z-40 bg-black/50 backdrop-blur-sm",
        "data-[state=open]:animate-fade-in data-[state=closed]:opacity-0",
        className,
      )}
      {...props}
    />
  );
}

// ------------------------------------------------------------------ //
// Content
// ------------------------------------------------------------------ //

interface DialogContentProps extends React.ComponentPropsWithoutRef<typeof RadixDialog.Content> {
  size?: "sm" | "default" | "lg" | "xl" | "full";
  hideClose?: boolean;
}

const SIZE_MAP: Record<string, string> = {
  sm:      "max-w-sm",
  default: "max-w-lg",
  lg:      "max-w-2xl",
  xl:      "max-w-4xl",
  full:    "max-w-[90vw]",
};

function DialogContent({
  className,
  children,
  size = "default",
  hideClose = false,
  ...props
}: DialogContentProps) {
  return (
    <DialogPortal>
      <DialogOverlay />
      <RadixDialog.Content
        className={cn(
          "fixed left-1/2 top-1/2 z-50 -translate-x-1/2 -translate-y-1/2",
          "w-full rounded-lg border border-neutral-200 bg-white shadow-modal",
          "data-[state=open]:animate-slide-in-up",
          "focus:outline-none",
          SIZE_MAP[size] ?? SIZE_MAP.default,
          className,
        )}
        {...props}
      >
        {children}
        {!hideClose && (
          <RadixDialog.Close
            className={cn(
              "absolute right-4 top-4 rounded p-1",
              "text-neutral-400 hover:text-neutral-600",
              "transition-colors duration-150",
              "focus:outline-none focus:ring-2 focus:ring-brand-600",
            )}
            aria-label="Fermer"
          >
            <X className="h-4 w-4" aria-hidden />
          </RadixDialog.Close>
        )}
      </RadixDialog.Content>
    </DialogPortal>
  );
}

// ------------------------------------------------------------------ //
// Layout slots
// ------------------------------------------------------------------ //

function DialogHeader({ className, ...props }: React.HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={cn("flex flex-col gap-1 border-b border-neutral-200 px-6 py-4", className)}
      {...props}
    />
  );
}

function DialogTitle({ className, ...props }: React.ComponentPropsWithoutRef<typeof RadixDialog.Title>) {
  return (
    <RadixDialog.Title
      className={cn("text-base font-semibold text-neutral-900", className)}
      {...props}
    />
  );
}

function DialogDescription({ className, ...props }: React.ComponentPropsWithoutRef<typeof RadixDialog.Description>) {
  return (
    <RadixDialog.Description
      className={cn("text-sm text-neutral-500", className)}
      {...props}
    />
  );
}

function DialogBody({ className, ...props }: React.HTMLAttributes<HTMLDivElement>) {
  return <div className={cn("px-6 py-4", className)} {...props} />;
}

function DialogFooter({ className, ...props }: React.HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={cn(
        "flex items-center justify-end gap-3 border-t border-neutral-200 px-6 py-4",
        className,
      )}
      {...props}
    />
  );
}

// ------------------------------------------------------------------ //
// High-level Dialog component
// ------------------------------------------------------------------ //

interface DialogProps {
  open?: boolean;
  onOpenChange?: (open: boolean) => void;
  trigger?: React.ReactNode;
  title: string;
  description?: string;
  size?: DialogContentProps["size"];
  children: React.ReactNode;
  footer?: React.ReactNode;
  className?: string;
}

export function Dialog({
  open,
  onOpenChange,
  trigger,
  title,
  description,
  size,
  children,
  footer,
  className,
}: DialogProps) {
  return (
    <DialogRoot open={open} onOpenChange={onOpenChange}>
      {trigger && <DialogTrigger asChild>{trigger}</DialogTrigger>}
      <DialogContent size={size} className={className}>
        <DialogHeader>
          <DialogTitle>{title}</DialogTitle>
          {description && <DialogDescription>{description}</DialogDescription>}
        </DialogHeader>
        <DialogBody>{children}</DialogBody>
        {footer && <DialogFooter>{footer}</DialogFooter>}
      </DialogContent>
    </DialogRoot>
  );
}

// ------------------------------------------------------------------ //
// ConfirmDialog — "are you sure?" pattern
// ------------------------------------------------------------------ //

interface ConfirmDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  title?: string;
  description: string;
  confirmLabel?: string;
  cancelLabel?: string;
  confirmVariant?: ButtonProps["variant"];
  onConfirm: () => void | Promise<void>;
  loading?: boolean;
  /** Show a warning icon for destructive actions */
  destructive?: boolean;
}

export function ConfirmDialog({
  open,
  onOpenChange,
  title = "Confirmer l'action",
  description,
  confirmLabel = "Confirmer",
  cancelLabel = "Annuler",
  confirmVariant = "primary",
  onConfirm,
  loading = false,
  destructive = false,
}: ConfirmDialogProps) {
  const handleConfirm = async () => {
    await onConfirm();
    onOpenChange(false);
  };

  return (
    <DialogRoot open={open} onOpenChange={onOpenChange}>
      <DialogContent size="sm">
        <DialogHeader>
          <div className="flex items-center gap-3">
            {destructive && (
              <div className="flex h-9 w-9 flex-shrink-0 items-center justify-center rounded-full bg-error-light">
                <AlertTriangle className="h-5 w-5 text-error" aria-hidden />
              </div>
            )}
            <DialogTitle>{title}</DialogTitle>
          </div>
          <DialogDescription>{description}</DialogDescription>
        </DialogHeader>
        <DialogFooter>
          <Button
            variant="outline"
            onClick={() => onOpenChange(false)}
            disabled={loading}
          >
            {cancelLabel}
          </Button>
          <Button
            variant={destructive ? "destructive" : confirmVariant}
            onClick={handleConfirm}
            loading={loading}
          >
            {confirmLabel}
          </Button>
        </DialogFooter>
      </DialogContent>
    </DialogRoot>
  );
}

// ------------------------------------------------------------------ //
// Re-export layout slots for advanced composition
// ------------------------------------------------------------------ //

export {
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
  DialogBody,
  DialogFooter,
};
