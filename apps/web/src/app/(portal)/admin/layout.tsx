"use client";
/**
 * Admin route group layout — IDS internal users only.
 * All routes under /admin/* require IDS internal role.
 * Customer users are redirected to /dashboard.
 *
 * This is a UX guard — real authorization is enforced by the backend.
 */
import { IDSGuard } from "@/components/layout/AuthGuard";

export default function AdminLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return <IDSGuard>{children}</IDSGuard>;
}
