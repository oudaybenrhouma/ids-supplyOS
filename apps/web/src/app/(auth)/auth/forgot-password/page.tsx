import type { Metadata } from "next";
import { Suspense } from "react";
import { ForgotPasswordForm } from "@/features/auth/ForgotPasswordForm";
import { Spinner } from "@/components/ui/Spinner";

export const metadata: Metadata = { title: "Mot de passe oublié" };

/**
 * Forgot-password page — submits email for reset link.
 * ForgotPasswordForm handles the API call and success state.
 */
export default function ForgotPasswordPage() {
  return (
    <div className="card p-8">
      <h1 className="mb-1 text-xl font-semibold text-neutral-900">
        Mot de passe oublié ?
      </h1>
      <p className="mb-6 text-sm text-neutral-500">
        Saisissez votre email pour recevoir un lien de réinitialisation.
      </p>
      <Suspense fallback={<div className="flex justify-center py-8"><Spinner /></div>}>
        <ForgotPasswordForm />
      </Suspense>
    </div>
  );
}
