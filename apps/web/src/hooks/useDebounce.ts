/**
 * useDebounce — debounces a value (for search inputs).
 * Usage:
 *   const debouncedSearch = useDebounce(searchInput, 350);
 */
"use client";

import { useEffect, useState } from "react";

export function useDebounce<T>(value: T, delayMs = 350): T {
  const [debounced, setDebounced] = useState<T>(value);

  useEffect(() => {
    const timer = setTimeout(() => setDebounced(value), delayMs);
    return () => clearTimeout(timer);
  }, [value, delayMs]);

  return debounced;
}
