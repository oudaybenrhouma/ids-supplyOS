/**
 * useToast hook — create, dismiss, and subscribe to toast notifications.
 * Zustand-free implementation: uses a simple reducer with React state.
 * Compatible with Radix UI Toast primitives.
 *
 * Usage:
 *   const { toast } = useToast();
 *   toast({ title: "Devis envoyé", variant: "success" });
 *   toast({ title: "Erreur", description: "Veuillez réessayer.", variant: "error" });
 */
"use client";

import { useCallback, useEffect, useReducer, useRef } from "react";

export interface ToastOptions {
  id?: string;
  title?: string;
  description?: string;
  variant?: "default" | "success" | "error" | "warning" | "info";
  duration?: number;
  open?: boolean;
  dismiss?: () => void;
}

type ToastAction =
  | { type: "ADD"; toast: ToastOptions & { id: string; open: boolean } }
  | { type: "DISMISS"; id: string }
  | { type: "REMOVE"; id: string };

interface ToastState {
  toasts: Array<ToastOptions & { id: string; open: boolean; dismiss?: () => void }>;
}

const TOAST_LIMIT = 3;

function reducer(state: ToastState, action: ToastAction): ToastState {
  switch (action.type) {
    case "ADD":
      return {
        toasts: [action.toast, ...state.toasts].slice(0, TOAST_LIMIT),
      };
    case "DISMISS":
      return {
        toasts: state.toasts.map((t) =>
          t.id === action.id ? { ...t, open: false } : t
        ),
      };
    case "REMOVE":
      return {
        toasts: state.toasts.filter((t) => t.id !== action.id),
      };
  }
}

// Global counter for unique IDs
let toastCounter = 0;

export function useToast() {
  const [state, dispatch] = useReducer(reducer, { toasts: [] });
  const timersRef = useRef<Map<string, ReturnType<typeof setTimeout>>>(new Map());

  const toast = useCallback((options: ToastOptions) => {
    const id = options.id ?? `toast-${++toastCounter}`;
    const duration = options.duration ?? 5000;

    const dismiss = () => {
      dispatch({ type: "DISMISS", id });
      const t = timersRef.current.get(id);
      if (t) clearTimeout(t);
    };

    dispatch({
      type: "ADD",
      toast: { ...options, id, open: true, dismiss },
    });

    if (duration !== Infinity) {
      const timer = setTimeout(() => {
        dismiss();
        setTimeout(() => dispatch({ type: "REMOVE", id }), 300);
      }, duration);
      timersRef.current.set(id, timer);
    }

    return { id, dismiss };
  }, []);

  // Convenience helpers
  const success = useCallback(
    (title: string, description?: string) =>
      toast({ title, description, variant: "success" }),
    [toast]
  );

  const error = useCallback(
    (title: string, description?: string) =>
      toast({ title, description, variant: "error" }),
    [toast]
  );

  const warning = useCallback(
    (title: string, description?: string) =>
      toast({ title, description, variant: "warning" }),
    [toast]
  );

  const info = useCallback(
    (title: string, description?: string) =>
      toast({ title, description, variant: "info" }),
    [toast]
  );

  // Cleanup timers on unmount
  useEffect(() => {
    const timers = timersRef.current;
    return () => {
      timers.forEach((t) => clearTimeout(t));
    };
  }, []);

  return {
    toast,
    success,
    error,
    warning,
    info,
    toasts: state.toasts,
  };
}
