import type { Metadata } from "next";
import { Suspense } from "react";
import { LoginForm } from "@/features/auth/LoginForm";
import { LoginSuccessMessage } from "@/features/auth/LoginSuccessMessage";
import { Spinner } from "@/components/ui/Spinner";

export const metadata: Metadata = { title: "Connexion" };

/**
 * Login page — renders the LoginForm.
 * LoginForm and LoginSuccessMessage use useSearchParams → wrapped in Suspense.
 *
 * Success messages shown when redirected here after:
 *   - password_changed: ChangePasswordForm redirected here
 *   - password_reset: ResetPasswordForm redirected here
 *   - session_expired: API interceptor redirected on 401 refresh failure
 */
export default function LoginPage() {
  return (
    <div className="card p-8">
      <h1 className="mb-1 text-xl font-semibold text-neutral-900">Connexion</h1>
      <p className="mb-4 text-sm text-neutral-500">
        Accédez à votre portail IDS SupplyOS.
      </p>
      <Suspense fallback={<div className="flex justify-center py-8"><Spinner /></div>}>
        <LoginSuccessMessage />
        <LoginForm />
      </Suspense>
    </div>
  );
}
