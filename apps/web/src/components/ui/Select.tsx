/**
 * Select — wraps @radix-ui/react-select.
 * Keyboard-navigable, accessible, consistent with Input styling.
 * For known option sets (status, category, role, etc.).
 *
 * Usage:
 *   <Select
 *     value={status}
 *     onValueChange={setStatus}
 *     placeholder="Tous les statuts"
 *     options={[{ value: "draft", label: "Brouillon" }]}
 *   />
 */
"use client";

import * as RadixSelect from "@radix-ui/react-select";
import { Check, ChevronDown, ChevronUp } from "lucide-react";
import { cn } from "@/lib/utils";

export interface SelectOption {
  value: string;
  label: string;
  disabled?: boolean;
}

export interface SelectGroup {
  label: string;
  options: SelectOption[];
}

interface SelectProps {
  value?: string;
  defaultValue?: string;
  onValueChange?: (value: string) => void;
  placeholder?: string;
  options?: SelectOption[];
  groups?: SelectGroup[];
  disabled?: boolean;
  error?: boolean;
  className?: string;
  triggerClassName?: string;
  /** Used for React Hook Form via forwardRef not needed — use Controller */
  id?: string;
  name?: string;
  "aria-label"?: string;
  "aria-describedby"?: string;
}

export function Select({
  value,
  defaultValue,
  onValueChange,
  placeholder = "Sélectionner…",
  options,
  groups,
  disabled,
  error,
  triggerClassName,
  id,
  "aria-label": ariaLabel,
  "aria-describedby": ariaDescribedBy,
}: SelectProps) {
  const renderOptions = (opts: SelectOption[]) =>
    opts.map((opt) => (
      <RadixSelect.Item
        key={opt.value}
        value={opt.value}
        disabled={opt.disabled}
        className={cn(
          "relative flex cursor-pointer select-none items-center rounded px-3 py-1.5",
          "text-sm text-neutral-800 outline-none",
          "data-[highlighted]:bg-brand-50 data-[highlighted]:text-brand-700",
          "data-[disabled]:cursor-not-allowed data-[disabled]:opacity-50",
        )}
      >
        <RadixSelect.ItemText>{opt.label}</RadixSelect.ItemText>
        <RadixSelect.ItemIndicator className="absolute right-3">
          <Check className="h-3.5 w-3.5 text-brand-600" aria-hidden />
        </RadixSelect.ItemIndicator>
      </RadixSelect.Item>
    ));

  return (
    <RadixSelect.Root
      value={value}
      defaultValue={defaultValue}
      onValueChange={onValueChange}
      disabled={disabled}
    >
      <RadixSelect.Trigger
        id={id}
        aria-label={ariaLabel}
        aria-describedby={ariaDescribedBy}
        aria-invalid={error}
        className={cn(
          "flex w-full items-center justify-between rounded border border-neutral-200",
          "bg-white px-3 py-2 text-sm text-neutral-900",
          "transition-colors duration-150",
          "focus:border-transparent focus:outline-none focus:ring-2 focus:ring-brand-600",
          "disabled:cursor-not-allowed disabled:bg-neutral-50 disabled:text-neutral-400",
          "data-[placeholder]:text-neutral-400",
          error && "border-error focus:ring-error",
          triggerClassName,
        )}
      >
        <RadixSelect.Value placeholder={placeholder} />
        <RadixSelect.Icon>
          <ChevronDown className="h-4 w-4 text-neutral-400" aria-hidden />
        </RadixSelect.Icon>
      </RadixSelect.Trigger>

      <RadixSelect.Portal>
        <RadixSelect.Content
          className={cn(
            "z-50 max-h-60 min-w-[var(--radix-select-trigger-width)] overflow-hidden",
            "rounded-lg border border-neutral-200 bg-white shadow-modal",
            "data-[state=open]:animate-slide-in-up",
          )}
          position="popper"
          sideOffset={4}
        >
          <RadixSelect.ScrollUpButton className="flex items-center justify-center py-1 text-neutral-400">
            <ChevronUp className="h-4 w-4" aria-hidden />
          </RadixSelect.ScrollUpButton>

          <RadixSelect.Viewport className="p-1">
            {groups
              ? groups.map((g) => (
                  <RadixSelect.Group key={g.label}>
                    <RadixSelect.Label className="px-3 py-1 text-xs font-semibold uppercase tracking-wider text-neutral-400">
                      {g.label}
                    </RadixSelect.Label>
                    {renderOptions(g.options)}
                  </RadixSelect.Group>
                ))
              : options
              ? renderOptions(options)
              : null}
          </RadixSelect.Viewport>

          <RadixSelect.ScrollDownButton className="flex items-center justify-center py-1 text-neutral-400">
            <ChevronDown className="h-4 w-4" aria-hidden />
          </RadixSelect.ScrollDownButton>
        </RadixSelect.Content>
      </RadixSelect.Portal>
    </RadixSelect.Root>
  );
}
