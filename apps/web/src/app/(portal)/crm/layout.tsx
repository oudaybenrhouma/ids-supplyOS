"use client";
/**
 * CRM layout — IDS internal only.
 * Per docs/FRONTEND_PLAN.md: CRM is an IDS-internal section.
 * Customer users redirected to /dashboard.
 */
import { IDSGuard } from "@/components/layout/AuthGuard";

export default function CRMLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return <IDSGuard>{children}</IDSGuard>;
}
