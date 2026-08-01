/**
 * Tabs — wraps @radix-ui/react-tabs.
 * Two styles: "line" (underline — default for page-level tabs) and
 * "pills" (filled — for filter tabs, compact selectors).
 */
"use client";

import * as RadixTabs from "@radix-ui/react-tabs";
import { cn } from "@/lib/utils";

export interface TabItem {
  value: string;
  label: string;
  badge?: number;
  disabled?: boolean;
  content?: React.ReactNode;
}

interface TabsProps {
  tabs: TabItem[];
  defaultValue?: string;
  value?: string;
  onValueChange?: (value: string) => void;
  style?: "line" | "pills";
  /** Render tab content inline (controlled via content prop on each tab) */
  renderContent?: boolean;
  className?: string;
  listClassName?: string;
}

export function Tabs({
  tabs,
  defaultValue,
  value,
  onValueChange,
  style = "line",
  renderContent = true,
  className,
  listClassName,
}: TabsProps) {
  const isLine = style === "line";

  return (
    <RadixTabs.Root
      defaultValue={defaultValue ?? tabs[0]?.value}
      value={value}
      onValueChange={onValueChange}
      className={cn("w-full", className)}
    >
      <RadixTabs.List
        className={cn(
          "flex",
          isLine
            ? "border-b border-neutral-200 gap-0"
            : "gap-1 rounded-lg bg-neutral-100 p-1",
          listClassName,
        )}
        aria-label="Navigation par onglets"
      >
        {tabs.map((tab) => (
          <RadixTabs.Trigger
            key={tab.value}
            value={tab.value}
            disabled={tab.disabled}
            className={cn(
              "inline-flex items-center gap-1.5 px-4 py-2 text-sm font-medium",
              "transition-colors duration-150 focus-visible:outline-none",
              "focus-visible:ring-2 focus-visible:ring-brand-600 focus-visible:ring-offset-1",
              "disabled:pointer-events-none disabled:opacity-50",
              isLine
                ? [
                    "border-b-2 border-transparent -mb-px text-neutral-600",
                    "hover:text-neutral-900",
                    "data-[state=active]:border-brand-600 data-[state=active]:text-brand-700 data-[state=active]:font-semibold",
                  ]
                : [
                    "rounded-md text-neutral-600",
                    "hover:bg-neutral-200 hover:text-neutral-900",
                    "data-[state=active]:bg-white data-[state=active]:text-neutral-900 data-[state=active]:shadow-sm",
                  ],
            )}
          >
            {tab.label}
            {tab.badge !== undefined && tab.badge > 0 && (
              <span className="flex h-4 min-w-[1rem] items-center justify-center rounded-full bg-accent-500 px-1 text-[10px] font-bold text-white">
                {tab.badge > 99 ? "99+" : tab.badge}
              </span>
            )}
          </RadixTabs.Trigger>
        ))}
      </RadixTabs.List>

      {renderContent &&
        tabs.map((tab) => (
          <RadixTabs.Content
            key={tab.value}
            value={tab.value}
            className="mt-4 focus-visible:outline-none"
          >
            {tab.content}
          </RadixTabs.Content>
        ))}
    </RadixTabs.Root>
  );
}
