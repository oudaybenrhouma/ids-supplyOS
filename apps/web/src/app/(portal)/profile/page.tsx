import type { Metadata } from "next";
import { ProfilePageClient } from "./ProfilePageClient";

export const metadata: Metadata = { title: "Mon profil" };

/**
 * Profile page — displays user information and change password form.
 * Uses a client component for auth access.
 */
export default function ProfilePage() {
  return <ProfilePageClient />;
}
