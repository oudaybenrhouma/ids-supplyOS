/**
 * Avatar — user avatar with fallback initials.
 * Wraps @radix-ui/react-avatar for graceful image fallback.
 */
"use client";

import * as RadixAvatar from "@radix-ui/react-avatar";
import { cn } from "@/lib/utils";
import { getInitials } from "@/lib/utils";

interface AvatarProps {
  src?: string | null;
  name?: string;
  size?: "sm" | "default" | "lg" | "xl";
  className?: string;
}

const SIZE_MAP: Record<string, string> = {
  sm:      "h-6 w-6 text-[9px]",
  default: "h-8 w-8 text-xs",
  lg:      "h-10 w-10 text-sm",
  xl:      "h-14 w-14 text-base",
};

export function Avatar({ src, name, size = "default", className }: AvatarProps) {
  return (
    <RadixAvatar.Root
      className={cn(
        "flex flex-shrink-0 items-center justify-center overflow-hidden rounded-full",
        SIZE_MAP[size],
        className,
      )}
    >
      {src && (
        <RadixAvatar.Image
          src={src}
          alt={name ?? "Avatar"}
          className="h-full w-full object-cover"
        />
      )}
      <RadixAvatar.Fallback
        className="flex h-full w-full items-center justify-center bg-brand-100 font-semibold text-brand-700"
        delayMs={src ? 600 : 0}
      >
        {getInitials(name)}
      </RadixAvatar.Fallback>
    </RadixAvatar.Root>
  );
}
