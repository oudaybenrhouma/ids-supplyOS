import { redirect } from "next/navigation";

/**
 * Root page — redirect to dashboard (auth middleware handles login redirect).
 */
export default function RootPage() {
  redirect("/dashboard");
}
