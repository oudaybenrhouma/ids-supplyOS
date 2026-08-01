/**
 * Tooltip — wraps @radix-ui/react-tooltip.
 * Usage:
 *   <Tooltip content="Télécharger le devis">
 *     <Button size="icon"><Download /></Button>
 *   </Tooltip>
 */
"use client";

import * as RadixTooltip from "@radix-ui/react-tooltip";
import { cn } from "@/lib/utils";

interface TooltipProps {
  content: React.ReactNode;
  children: React.ReactElement;
  side?: "top" | "right" | "bottom" | "left";
  sideOffset?: number;
  delayDuration?: number;
  className?: string;
}

export function Tooltip({
  content,
  children,
  side = "top",
  sideOffset = 4,
  delayDuration = 400,
  className,
}: TooltipProps) {
  return (
    <RadixTooltip.Provider delayDuration={delayDuration}>
      <RadixTooltip.Root>
        <RadixTooltip.Trigger asChild>{children}</RadixTooltip.Trigger>
        <RadixTooltip.Portal>
          <RadixTooltip.Content
            side={side}
            sideOffset={sideOffset}
            className={cn(
              "z-50 rounded-md bg-neutral-900 px-2.5 py-1.5",
              "text-xs font-medium text-white shadow-md",
              "data-[state=delayed-open]:animate-fade-in",
              "max-w-xs text-center",
              className,
            )}
          >
            {content}
            <RadixTooltip.Arrow className="fill-neutral-900" />
          </RadixTooltip.Content>
        </RadixTooltip.Portal>
      </RadixTooltip.Root>
    </RadixTooltip.Provider>
  );
}
