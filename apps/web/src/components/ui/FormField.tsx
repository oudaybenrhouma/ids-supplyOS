/**
 * FormField — wrapper for React Hook Form fields.
 * Renders: label, optional hint, the field control, and error message.
 * Handles aria-describedby chaining automatically.
 *
 * Usage with RHF Controller:
 *   <FormField label="Statut" error={errors.status?.message} required>
 *     <Controller
 *       name="status"
 *       control={control}
 *       render={({ field }) => (
 *         <Select {...field} options={STATUS_OPTIONS} />
 *       )}
 *     />
 *   </FormField>
 *
 * Usage with register():
 *   <FormField label="Sujet" error={errors.subject?.message} required>
 *     <Input id="subject" {...register("subject")} error={!!errors.subject} />
 *   </FormField>
 */
import { useId } from "react";
import { cn } from "@/lib/utils";

interface FormFieldProps {
  /** Displayed label text */
  label: string;
  /** Marks field as required (shows red asterisk) */
  required?: boolean;
  /** Validation / server error message */
  error?: string;
  /** Optional helper text shown below the input */
  hint?: string;
  /** The form control (Input, Select, Textarea, etc.) */
  children: React.ReactNode;
  className?: string;
  /** Override the auto-generated label id */
  labelFor?: string;
}

export function FormField({
  label,
  required,
  error,
  hint,
  children,
  className,
  labelFor,
}: FormFieldProps) {
  const uid = useId();
  const id = labelFor ?? uid;
  const errorId = error ? `${id}-error` : undefined;
  const hintId  = hint  ? `${id}-hint`  : undefined;

  return (
    <div className={cn("field-group", className)}>
      <label
        htmlFor={id}
        className="text-sm font-medium text-neutral-700"
      >
        {label}
        {required && (
          <span className="ml-1 text-error" aria-hidden>
            *
          </span>
        )}
      </label>

      {hint && (
        <p id={hintId} className="text-xs text-neutral-500">
          {hint}
        </p>
      )}

      {/* Inject aria-describedby into direct child if possible */}
      <div
        aria-describedby={
          [errorId, hintId].filter(Boolean).join(" ") || undefined
        }
      >
        {children}
      </div>

      {error && (
        <p id={errorId} className="text-xs text-error" role="alert">
          {error}
        </p>
      )}
    </div>
  );
}

// ------------------------------------------------------------------ //
// Textarea — consistent with Input, standalone component
// ------------------------------------------------------------------ //

import { forwardRef } from "react";

export interface TextareaProps
  extends React.TextareaHTMLAttributes<HTMLTextAreaElement> {
  error?: boolean;
  minRows?: number;
}

export const Textarea = forwardRef<HTMLTextAreaElement, TextareaProps>(
  ({ className, error, minRows = 3, ...props }, ref) => (
    <textarea
      ref={ref}
      rows={minRows}
      className={cn(
        `w-full rounded border border-neutral-200 bg-white px-3 py-2 text-sm
         text-neutral-900 placeholder:text-neutral-400
         transition-colors duration-150
         focus:border-transparent focus:outline-none focus:ring-2 focus:ring-brand-600
         disabled:cursor-not-allowed disabled:bg-neutral-50 disabled:text-neutral-400
         resize-y`,
        error && "border-error focus:ring-error",
        className,
      )}
      aria-invalid={error}
      {...props}
    />
  ),
);
Textarea.displayName = "Textarea";

// ------------------------------------------------------------------ //
// Checkbox
// ------------------------------------------------------------------ //

import * as RadixCheckbox from "@radix-ui/react-checkbox";
import { Check } from "lucide-react";

interface CheckboxProps {
  id?: string;
  checked?: boolean;
  defaultChecked?: boolean;
  onCheckedChange?: (checked: boolean) => void;
  disabled?: boolean;
  label?: string;
  className?: string;
}

export function Checkbox({
  id,
  checked,
  defaultChecked,
  onCheckedChange,
  disabled,
  label,
  className,
}: CheckboxProps) {
  const uid = useId();
  const checkId = id ?? uid;

  return (
    <div className={cn("flex items-center gap-2", className)}>
      <RadixCheckbox.Root
        id={checkId}
        checked={checked}
        defaultChecked={defaultChecked}
        onCheckedChange={(c) => onCheckedChange?.(c === true)}
        disabled={disabled}
        className={cn(
          "h-4 w-4 flex-shrink-0 rounded border border-neutral-300 bg-white",
          "transition-colors duration-150",
          "focus:outline-none focus:ring-2 focus:ring-brand-600 focus:ring-offset-2",
          "data-[state=checked]:border-brand-600 data-[state=checked]:bg-brand-600",
          "disabled:cursor-not-allowed disabled:opacity-50",
        )}
      >
        <RadixCheckbox.Indicator className="flex items-center justify-center text-white">
          <Check className="h-3 w-3" aria-hidden />
        </RadixCheckbox.Indicator>
      </RadixCheckbox.Root>
      {label && (
        <label
          htmlFor={checkId}
          className="cursor-pointer text-sm text-neutral-700"
        >
          {label}
        </label>
      )}
    </div>
  );
}

// ------------------------------------------------------------------ //
// Switch
// ------------------------------------------------------------------ //

import * as RadixSwitch from "@radix-ui/react-switch";

interface SwitchProps {
  id?: string;
  checked?: boolean;
  defaultChecked?: boolean;
  onCheckedChange?: (checked: boolean) => void;
  disabled?: boolean;
  label?: string;
  className?: string;
}

export function Switch({
  id,
  checked,
  defaultChecked,
  onCheckedChange,
  disabled,
  label,
  className,
}: SwitchProps) {
  const uid = useId();
  const switchId = id ?? uid;

  return (
    <div className={cn("flex items-center gap-3", className)}>
      <RadixSwitch.Root
        id={switchId}
        checked={checked}
        defaultChecked={defaultChecked}
        onCheckedChange={onCheckedChange}
        disabled={disabled}
        className={cn(
          "relative inline-flex h-5 w-9 cursor-pointer items-center rounded-full",
          "border-2 border-transparent bg-neutral-200",
          "transition-colors duration-200",
          "focus:outline-none focus:ring-2 focus:ring-brand-600 focus:ring-offset-2",
          "data-[state=checked]:bg-brand-600",
          "disabled:cursor-not-allowed disabled:opacity-50",
        )}
      >
        <RadixSwitch.Thumb
          className={cn(
            "block h-4 w-4 rounded-full bg-white shadow",
            "transition-transform duration-200",
            "translate-x-0 data-[state=checked]:translate-x-4",
          )}
        />
      </RadixSwitch.Root>
      {label && (
        <label htmlFor={switchId} className="cursor-pointer text-sm text-neutral-700">
          {label}
        </label>
      )}
    </div>
  );
}
