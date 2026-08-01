/**
 * Utility helpers used across the entire app.
 * cn() is the standard class-name combiner for shadcn/ui compatibility.
 */
import { type ClassValue, clsx } from "clsx";
import { twMerge } from "tailwind-merge";
import { format, formatDistanceToNow, isValid, parseISO } from "date-fns";
import { fr } from "date-fns/locale";

// ------------------------------------------------------------------ //
// Class name combiner
// ------------------------------------------------------------------ //

export function cn(...inputs: ClassValue[]): string {
  return twMerge(clsx(inputs));
}

// ------------------------------------------------------------------ //
// Number formatting
// ------------------------------------------------------------------ //

/**
 * Format a decimal amount as currency string.
 * @example formatCurrency("1190.0000", "TND") → "1 190,00 TND"
 */
export function formatCurrency(
  amount: string | number | null | undefined,
  currency = "TND",
): string {
  if (amount === null || amount === undefined || amount === "") return "—";
  const num = typeof amount === "string" ? parseFloat(amount) : amount;
  if (isNaN(num)) return "—";
  return new Intl.NumberFormat("fr-TN", {
    style: "decimal",
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(num) + ` ${currency}`;
}

/**
 * Format a quantity with unit.
 * @example formatQuantity("10.0000", "pcs") → "10 pcs"
 */
export function formatQuantity(
  qty: string | number | null | undefined,
  uom = "",
): string {
  if (qty === null || qty === undefined || qty === "") return "—";
  const num = typeof qty === "string" ? parseFloat(qty) : qty;
  if (isNaN(num)) return "—";
  const formatted = new Intl.NumberFormat("fr-TN", {
    maximumFractionDigits: 4,
    // Remove trailing zeros
    minimumFractionDigits: 0,
  }).format(num);
  return uom ? `${formatted} ${uom}` : formatted;
}

// ------------------------------------------------------------------ //
// Date formatting
// ------------------------------------------------------------------ //

/**
 * Format an ISO date string as a localised French date.
 * @example formatDate("2026-07-31T10:00:00Z") → "31/07/2026"
 */
export function formatDate(
  dateStr: string | null | undefined,
  fmt = "dd/MM/yyyy",
): string {
  if (!dateStr) return "—";
  const date = parseISO(dateStr);
  if (!isValid(date)) return "—";
  return format(date, fmt, { locale: fr });
}

/**
 * Format an ISO date as relative time.
 * @example formatRelativeTime("2026-07-30T10:00:00Z") → "il y a 1 jour"
 */
export function formatRelativeTime(dateStr: string | null | undefined): string {
  if (!dateStr) return "—";
  const date = parseISO(dateStr);
  if (!isValid(date)) return "—";
  return formatDistanceToNow(date, { addSuffix: true, locale: fr });
}

/**
 * Format a date-only string (YYYY-MM-DD) for display.
 */
export function formatDateOnly(dateStr: string | null | undefined): string {
  if (!dateStr) return "—";
  // Simple split for YYYY-MM-DD strings
  const parts = dateStr.split("-");
  if (parts.length === 3) {
    return `${parts[2]}/${parts[1]}/${parts[0]}`;
  }
  return dateStr;
}

/**
 * Compute days until a date (negative = past).
 */
export function daysUntil(dateStr: string | null | undefined): number | null {
  if (!dateStr) return null;
  const date = parseISO(dateStr + (dateStr.includes("T") ? "" : "T00:00:00Z"));
  if (!isValid(date)) return null;
  const now = new Date();
  const diff = date.getTime() - now.getTime();
  return Math.round(diff / (1000 * 60 * 60 * 24));
}

// ------------------------------------------------------------------ //
// String utilities
// ------------------------------------------------------------------ //

/**
 * Truncate a string to a max length with ellipsis.
 */
export function truncate(str: string | null | undefined, maxLen = 60): string {
  if (!str) return "";
  return str.length > maxLen ? str.slice(0, maxLen - 1) + "…" : str;
}

/**
 * Get initials from a full name (up to 2 chars).
 * @example getInitials("Mohamed Ayari") → "MA"
 */
export function getInitials(name: string | null | undefined): string {
  if (!name) return "?";
  return name
    .split(" ")
    .filter(Boolean)
    .slice(0, 2)
    .map((w) => w[0]?.toUpperCase() ?? "")
    .join("");
}

// ------------------------------------------------------------------ //
// URL helpers
// ------------------------------------------------------------------ //

/**
 * Build a URL with query params, skipping null/undefined values.
 */
export function buildUrl(
  base: string,
  params: Record<string, string | number | boolean | null | undefined>,
): string {
  const url = new URL(base, "http://x"); // dummy base for relative URLs
  Object.entries(params).forEach(([key, val]) => {
    if (val !== null && val !== undefined && val !== "") {
      url.searchParams.set(key, String(val));
    }
  });
  return url.pathname + (url.search ? url.search : "");
}

// ------------------------------------------------------------------ //
// File size formatting
// ------------------------------------------------------------------ //

export function formatFileSize(bytes: number | null | undefined): string {
  if (bytes === null || bytes === undefined) return "—";
  if (bytes === 0) return "0 B";
  const units = ["B", "KB", "MB", "GB"];
  const i = Math.floor(Math.log(bytes) / Math.log(1024));
  const size = bytes / Math.pow(1024, i);
  return `${size.toFixed(i > 0 ? 1 : 0)} ${units[i] ?? "B"}`;
}
