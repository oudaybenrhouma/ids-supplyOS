/**
 * useConfirm — lightweight confirmation before destructive actions.
 * Uses native window.confirm for MVP; replace with a modal component later.
 *
 * Usage:
 *   const confirm = useConfirm();
 *   const ok = await confirm("Êtes-vous sûr de vouloir annuler cette demande ?");
 *   if (ok) { ... }
 */
"use client";

import { useCallback } from "react";

export function useConfirm() {
  return useCallback((message: string): Promise<boolean> => {
    return new Promise((resolve) => {
      // In production: replace with a custom modal for better UX
      // eslint-disable-next-line no-alert
      const result = window.confirm(message);
      resolve(result);
    });
  }, []);
}
