"use client";
/**
 * ResetPasswordForm — sets a new password using the token from the email link.
 * URL: /auth/reset-password?token=<reset_token>
 * Calls POST /auth/reset-password.
 *
 * UX: Shows success state → redirects to login with success message.
 */
import { useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import Link from "next/link";
import { Lock, Eye, EyeOff, CheckCircle2, AlertTriangle } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { FormField } from "@/components/ui/FormField";
import { ErrorAlert, SuccessAlert } from "@/components/ui/Alert";
import { apiPost, getErrorMessage } from "@/lib/api/client";

const schema = z
  .object({
    new_password: z
      .string()
      .min(8, "Le mot de passe doit contenir au moins 8 caractères")
      .regex(/[A-Z]/, "Le mot de passe doit contenir au moins une majuscule")
      .regex(/[0-9]/, "Le mot de passe doit contenir au moins un chiffre"),
    confirm_password: z.string().min(1, "La confirmation est requise"),
  })
  .refine((d) => d.new_password === d.confirm_password, {
    message: "Les mots de passe ne correspondent pas",
    path: ["confirm_password"],
  });

type FormValues = z.infer<typeof schema>;

export function ResetPasswordForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const token = searchParams.get("token");
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirm, setShowConfirm] = useState(false);
  const [done, setDone] = useState(false);
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: { new_password: "", confirm_password: "" },
  });

  // No token in URL — show error
  if (!token) {
    return (
      <div className="flex flex-col items-center gap-4 text-center">
        <div className="flex h-14 w-14 items-center justify-center rounded-full bg-error-light">
          <AlertTriangle className="h-7 w-7 text-error" aria-hidden />
        </div>
        <div>
          <h2 className="text-base font-semibold text-neutral-900">
            Lien invalide ou expiré
          </h2>
          <p className="mt-1 text-sm text-neutral-500">
            Ce lien de réinitialisation est invalide ou a expiré.
            Veuillez en demander un nouveau.
          </p>
        </div>
        <Link
          href="/auth/forgot-password"
          className="text-sm text-brand-600 hover:text-brand-500"
        >
          Demander un nouveau lien
        </Link>
      </div>
    );
  }

  if (done) {
    return (
      <div className="flex flex-col items-center gap-4 text-center">
        <div className="flex h-14 w-14 items-center justify-center rounded-full bg-success-light">
          <CheckCircle2 className="h-7 w-7 text-success" aria-hidden />
        </div>
        <div>
          <h2 className="text-base font-semibold text-neutral-900">
            Mot de passe réinitialisé
          </h2>
          <p className="mt-1 text-sm text-neutral-500">
            Votre mot de passe a été mis à jour avec succès.
          </p>
        </div>
        <Button
          onClick={() => router.push("/auth/login?message=password_reset")}
          className="w-full"
        >
          Se connecter
        </Button>
      </div>
    );
  }

  const onSubmit = async (values: FormValues) => {
    setServerError(null);
    try {
      await apiPost("/auth/reset-password", {
        token,
        new_password: values.new_password,
      });
      setDone(true);
    } catch (err) {
      setServerError(
        getErrorMessage(err) ||
          "Impossible de réinitialiser le mot de passe. Le lien a peut-être expiré.",
      );
    }
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)} noValidate className="space-y-4">
      {serverError && <ErrorAlert>{serverError}</ErrorAlert>}

      <p className="text-sm text-neutral-600">
        Choisissez un nouveau mot de passe sécurisé.
      </p>

      <FormField
        label="Nouveau mot de passe"
        error={errors.new_password?.message}
        hint="Minimum 8 caractères, une majuscule, un chiffre"
        required
      >
        <Input
          id="new-password"
          type={showPassword ? "text" : "password"}
          autoComplete="new-password"
          autoFocus
          placeholder="••••••••"
          prefixIcon={<Lock className="h-4 w-4" />}
          suffix={
            <button
              type="button"
              onClick={() => setShowPassword((s) => !s)}
              className="text-neutral-400 hover:text-neutral-600"
              aria-label={showPassword ? "Masquer" : "Afficher"}
            >
              {showPassword ? (
                <EyeOff className="h-4 w-4" aria-hidden />
              ) : (
                <Eye className="h-4 w-4" aria-hidden />
              )}
            </button>
          }
          error={!!errors.new_password}
          {...register("new_password")}
        />
      </FormField>

      <FormField
        label="Confirmer le mot de passe"
        error={errors.confirm_password?.message}
        required
      >
        <Input
          id="confirm-password"
          type={showConfirm ? "text" : "password"}
          autoComplete="new-password"
          placeholder="••••••••"
          prefixIcon={<Lock className="h-4 w-4" />}
          suffix={
            <button
              type="button"
              onClick={() => setShowConfirm((s) => !s)}
              className="text-neutral-400 hover:text-neutral-600"
              aria-label={showConfirm ? "Masquer" : "Afficher"}
            >
              {showConfirm ? (
                <EyeOff className="h-4 w-4" aria-hidden />
              ) : (
                <Eye className="h-4 w-4" aria-hidden />
              )}
            </button>
          }
          error={!!errors.confirm_password}
          {...register("confirm_password")}
        />
      </FormField>

      <Button
        type="submit"
        variant="primary"
        size="lg"
        className="w-full"
        loading={isSubmitting}
        loadingText="Réinitialisation…"
      >
        Réinitialiser le mot de passe
      </Button>
    </form>
  );
}
