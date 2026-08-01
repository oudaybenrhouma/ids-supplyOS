/**
 * Component demo / kitchen-sink page.
 * URL: /components
 * Purpose: visual verification of all shared components. IDS internal only.
 * Will be gated or removed before production.
 */
import type { Metadata } from "next";
import { Suspense } from "react";
import { ComponentsDemo } from "./ComponentsDemo";
import { PageLoader } from "@/components/ui/Spinner";

export const metadata: Metadata = { title: "Composants UI" };

export default function ComponentsPage() {
  return (
    <Suspense fallback={<PageLoader />}>
      <ComponentsDemo />
    </Suspense>
  );
}
