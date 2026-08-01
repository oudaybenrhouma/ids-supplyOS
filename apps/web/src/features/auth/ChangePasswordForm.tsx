"use client";
/**
 * ChangePasswordForm — for the /profile page.
 * Allows authenticated users to change their own password.
 * Calls POST /auth/change-password via AuthContext.changePassword().
 * On success: backend revokes all sessions → redirects to login.
 */
import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Lock, Eye, EyeOff } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { FormField } from "@/components/ui/FormField";
import { WarningAlert, ErrorAlert } from "@/components/ui/Alert";
import { useAuth } from "@/lib/auth/auth-context";
import { getErrorMessage } from "@/lib/api/client";

const schema = z
  .object({
    current_password: z.string().min(1, "Le mot de passe actuel est requis"),
    new_password: z
      .string()
      .min(8, "Minimum 8 caractères")
      .regex(/[A-Z]/, "Au moins une majuscule requise")
      .regex(/[0-9]/, "Au moins un chiffre requis"),
    confirm_password: z.string().min(1, "La confirmation est requise"),
  })
  .refine((d) => d.new_password === d.confirm_password, {
    message: "Les mots de passe ne correspondent pas",
    path: ["confirm_password"],
  })
  .refine((d) => d.current_password !== d.new_password, {
    message: "Le nouveau mot de passe doit être différent de l'actuel",
    path: ["new_password"],
  });

type FormValues = z.infer<typeof schema>;

interface ShowState {
  current: boolean;
  new_: boolean;
  confirm: boolean;
}

export function ChangePasswordForm() {
  const { changePassword } = useAuth();
  const [serverError, setServerError] = useState<string | null>(null);
  const [show, setShow] = useState<ShowState>({
    current: false,
    new_: false,
    confirm: false,
  });

  const toggle = (field: keyof ShowState) =>
    setShow((s) => ({ ...s, [field]: !s[field] }));

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting, isDirty },
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: {
      current_password: "",
      new_password: "",
      confirm_password: "",
    },
  });

  const onSubmit = async (values: FormValues) => {
    setServerError(null);
    try {
      await changePassword({
        current_password: values.current_password,
        new_password: values.new_password,
      });
      // changePassword() redirects to login on success — form reset is defensive
      reset();
    } catch (err) {
      setServerError(getErrorMessage(err));
    }
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)} noValidate className="space-y-4">
      {serverError && <ErrorAlert>{serverError}</ErrorAlert>}

      <WarningAlert>
        La modification de votre mot de passe déconnectera toutes vos sessions actives.
      </WarningAlert>

      <FormField
        label="Mot de passe actuel"
        error={errors.current_password?.message}
        required
      >
        <Input
          id="current-password"
          type={show.current ? "text" : "password"}
          autoComplete="current-password"
          prefixIcon={<Lock className="h-4 w-4" />}
          suffix={
            <button
              type="button"
              onClick={() => toggle("current")}
              className="text-neutral-400 hover:text-neutral-600"
              aria-label={show.current ? "Masquer" : "Afficher"}
            >
              {show.current ? (
                <EyeOff className="h-4 w-4" aria-hidden />
              ) : (
                <Eye className="h-4 w-4" aria-hidden />
              )}
            </button>
          }
          error={!!errors.current_password}
          {...register("current_password")}
        />
      </FormField>

      <FormField
        label="Nouveau mot de passe"
        error={errors.new_password?.message}
        hint="Minimum 8 caractères, une majuscule, un chiffre"
        required
      >
        <Input
          id="new-password"
          type={show.new_ ? "text" : "password"}
          autoComplete="new-password"
          prefixIcon={<Lock className="h-4 w-4" />}
          suffix={
            <button
              type="button"
              onClick={() => toggle("new_")}
              className="text-neutral-400 hover:text-neutral-600"
              aria-label={show.new_ ? "Masquer" : "Afficher"}
            >
              {show.new_ ? (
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
        label="Confirmer le nouveau mot de passe"
        error={errors.confirm_password?.message}
        required
      >
        <Input
          id="confirm-password"
          type={show.confirm ? "text" : "password"}
          autoComplete="new-password"
          prefixIcon={<Lock className="h-4 w-4" />}
          suffix={
            <button
              type="button"
              onClick={() => toggle("confirm")}
              className="text-neutral-400 hover:text-neutral-600"
              aria-label={show.confirm ? "Masquer" : "Afficher"}
            >
              {show.confirm ? (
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

      <div className="flex items-center gap-3 pt-2">
        <Button
          type="submit"
          variant="primary"
          loading={isSubmitting}
          loadingText="Mise à jour…"
          disabled={!isDirty}
        >
          Changer le mot de passe
        </Button>
        <Button
          type="button"
          variant="ghost"
          onClick={() => reset()}
          disabled={!isDirty || isSubmitting}
        >
          Annuler
        </Button>
      </div>
    </form>
  );
}
