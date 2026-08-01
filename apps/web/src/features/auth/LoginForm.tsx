"use client";
/**
 * LoginForm — email/password login form.
 *
 * Uses:
 *   - React Hook Form + Zod for client-side validation
 *   - AuthContext.login() → POST /auth/login → sets httpOnly cookies
 *   - On success: redirects to ?next= or /dashboard
 *   - On 401: shows "Email ou mot de passe incorrect"
 *   - On 429: shows "Trop de tentatives — réessayez dans X minutes"
 *   - On other errors: shows getErrorMessage() result
 *
 * Security:
 *   - Never stores password in state beyond the form field
 *   - autoComplete="current-password" for password managers
 *   - No demo credentials — removed to prevent accidental exposure
 */
import { useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import Link from "next/link";
import { Eye, EyeOff, Lock, Mail } from "lucide-react";
import { useAuth } from "@/lib/auth/auth-context";
import { getErrorMessage, isAPIError } from "@/lib/api/client";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { FormField } from "@/components/ui/FormField";
import { ErrorAlert } from "@/components/ui/Alert";

// ------------------------------------------------------------------ //
// Schema
// ------------------------------------------------------------------ //

const loginSchema = z.object({
  email: z
    .string()
    .min(1, "L'email est requis")
    .email("Adresse email invalide"),
  password: z
    .string()
    .min(1, "Le mot de passe est requis")
    .min(8, "Le mot de passe doit contenir au moins 8 caractères"),
});

type LoginFormValues = z.infer<typeof loginSchema>;

// ------------------------------------------------------------------ //
// Error message resolver
// ------------------------------------------------------------------ //

function resolveLoginError(err: unknown): string {
  if (isAPIError(err)) {
    const status = err.response?.status;
    const code = err.response?.data?.error?.code;
    if (status === 401) {
      return "Email ou mot de passe incorrect. Vérifiez vos identifiants.";
    }
    if (status === 429) {
      return "Trop de tentatives de connexion. Veuillez patienter quelques minutes.";
    }
    if (code === "ACCOUNT_INACTIVE") {
      return "Votre compte est désactivé. Contactez votre administrateur.";
    }
    return err.response?.data?.error?.message ?? "Erreur de connexion.";
  }
  return getErrorMessage(err);
}

// ------------------------------------------------------------------ //
// Component
// ------------------------------------------------------------------ //

export function LoginForm() {
  const { login } = useAuth();
  const router = useRouter();
  const searchParams = useSearchParams();
  const [showPassword, setShowPassword] = useState(false);
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: { email: "", password: "" },
  });

  const onSubmit = async (values: LoginFormValues) => {
    setServerError(null);
    try {
      await login({ email: values.email, password: values.password });
      // Redirect to ?next= (previously protected page) or dashboard
      const next = searchParams.get("next");
      // Validate next param to prevent open redirect
      const safeNext =
        next && next.startsWith("/") && !next.startsWith("//")
          ? next
          : "/dashboard";
      router.push(safeNext);
    } catch (err) {
      setServerError(resolveLoginError(err));
    }
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)} noValidate className="space-y-4">
      {serverError && (
        <ErrorAlert>{serverError}</ErrorAlert>
      )}

      {/* Email */}
      <FormField
        label="Adresse email"
        error={errors.email?.message}
        required
        labelFor="email"
      >
        <Input
          id="email"
          type="email"
          autoComplete="email"
          autoFocus
          placeholder="vous@entreprise.tn"
          prefixIcon={<Mail className="h-4 w-4" />}
          error={!!errors.email}
          {...register("email")}
        />
      </FormField>

      {/* Password */}
      <FormField
        label="Mot de passe"
        error={errors.password?.message}
        required
        labelFor="password"
      >
        <div className="flex items-center justify-end mb-1">
          <Link
            href="/auth/forgot-password"
            className="text-xs text-brand-600 hover:text-brand-500 transition-colors"
          >
            Mot de passe oublié ?
          </Link>
        </div>
        <Input
          id="password"
          type={showPassword ? "text" : "password"}
          autoComplete="current-password"
          placeholder="••••••••"
          prefixIcon={<Lock className="h-4 w-4" />}
          suffix={
            <button
              type="button"
              onClick={() => setShowPassword((s) => !s)}
              className="text-neutral-400 hover:text-neutral-600 transition-colors"
              aria-label={
                showPassword
                  ? "Masquer le mot de passe"
                  : "Afficher le mot de passe"
              }
            >
              {showPassword ? (
                <EyeOff className="h-4 w-4" aria-hidden />
              ) : (
                <Eye className="h-4 w-4" aria-hidden />
              )}
            </button>
          }
          error={!!errors.password}
          {...register("password")}
        />
      </FormField>

      <Button
        type="submit"
        variant="primary"
        size="lg"
        className="w-full"
        loading={isSubmitting}
        loadingText="Connexion en cours…"
      >
        Se connecter
      </Button>
    </form>
  );
}
