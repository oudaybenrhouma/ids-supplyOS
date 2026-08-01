import type { Metadata } from "next";
import { Suspense } from "react";
import { ResetPasswordForm } from "@/features/auth/ResetPasswordForm";
import { Spinner } from "@/components/ui/Spinner";

export const metadata: Metadata = { title: "Réinitialiser le mot de passe" };

/**
 * Reset-password page — uses the token from the email link.
 * ResetPasswordForm reads ?token= from search params.
 */
export default function ResetPasswordPage() {
  return (
    <div className="card p-8">
      <h1 className="mb-1 text-xl font-semibold text-neutral-900">
        Nouveau mot de passe
      </h1>
      <p className="mb-6 text-sm text-neutral-500">
        Choisissez un mot de passe sécurisé pour votre compte IDS SupplyOS.
      </p>
      <Suspense fallback={<div className="flex justify-center py-8"><Spinner /></div>}>
        <ResetPasswordForm />
      </Suspense>
    </div>
  );
}
