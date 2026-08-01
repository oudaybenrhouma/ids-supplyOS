"use client";
/**
 * ForgotPasswordForm — submits email to request a password reset link.
 * Calls POST /auth/forgot-password (backend V1 endpoint).
 *
 * UX: Shows success state once email is sent so the user knows to check
 * their inbox. Does NOT expose whether the email exists (security best practice).
 */
import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import Link from "next/link";
import { Mail, ArrowLeft, CheckCircle2 } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { FormField } from "@/components/ui/FormField";
import { ErrorAlert, SuccessAlert } from "@/components/ui/Alert";
import { apiPost, getErrorMessage } from "@/lib/api/client";

const schema = z.object({
  email: z
    .string()
    .email("Adresse email invalide")
    .min(1, "L'email est requis"),
});

type FormValues = z.infer<typeof schema>;

export function ForgotPasswordForm() {
  const [sent, setSent] = useState(false);
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    getValues,
    formState: { errors, isSubmitting },
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: { email: "" },
  });

  const onSubmit = async (values: FormValues) => {
    setServerError(null);
    try {
      await apiPost("/auth/forgot-password", { email: values.email });
      setSent(true);
    } catch (err) {
      // Show generic error — don't reveal if email exists
      setServerError(
        "Impossible de traiter votre demande. Veuillez réessayer plus tard.",
      );
      console.error("[ForgotPassword]", err);
    }
  };

  if (sent) {
    return (
      <div className="flex flex-col items-center gap-4 text-center">
        <div className="flex h-14 w-14 items-center justify-center rounded-full bg-success-light">
          <CheckCircle2 className="h-7 w-7 text-success" aria-hidden />
        </div>
        <div>
          <h2 className="text-base font-semibold text-neutral-900">
            Vérifiez votre boîte email
          </h2>
          <p className="mt-1 text-sm text-neutral-500">
            Si un compte est associé à{" "}
            <strong className="text-neutral-700">{getValues("email")}</strong>,
            vous recevrez un lien de réinitialisation sous quelques minutes.
          </p>
        </div>
        <p className="text-xs text-neutral-400">
          Vérifiez vos spams si vous ne voyez rien.
        </p>
        <Link
          href="/auth/login"
          className="mt-2 flex items-center gap-1 text-sm text-brand-600 hover:text-brand-500"
        >
          <ArrowLeft className="h-3.5 w-3.5" aria-hidden />
          Retour à la connexion
        </Link>
      </div>
    );
  }

  return (
    <form onSubmit={handleSubmit(onSubmit)} noValidate className="space-y-4">
      {serverError && <ErrorAlert>{serverError}</ErrorAlert>}

      <p className="text-sm text-neutral-600">
        Saisissez votre adresse email. Nous vous enverrons un lien pour
        réinitialiser votre mot de passe.
      </p>

      <FormField label="Adresse email" error={errors.email?.message} required>
        <Input
          id="forgot-email"
          type="email"
          autoComplete="email"
          autoFocus
          placeholder="vous@entreprise.tn"
          prefixIcon={<Mail className="h-4 w-4" />}
          error={!!errors.email}
          {...register("email")}
        />
      </FormField>

      <Button
        type="submit"
        variant="primary"
        size="lg"
        className="w-full"
        loading={isSubmitting}
        loadingText="Envoi en cours…"
      >
        Envoyer le lien de réinitialisation
      </Button>

      <div className="text-center">
        <Link
          href="/auth/login"
          className="flex items-center justify-center gap-1 text-sm text-neutral-500 hover:text-neutral-700"
        >
          <ArrowLeft className="h-3.5 w-3.5" aria-hidden />
          Retour à la connexion
        </Link>
      </div>
    </form>
  );
}
