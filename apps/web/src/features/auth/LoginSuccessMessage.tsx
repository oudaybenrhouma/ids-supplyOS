"use client";
/**
 * LoginSuccessMessage — reads ?message= from search params
 * and shows a contextual success/info alert above the login form.
 * Used after password reset, session expiry, etc.
 */
import { useSearchParams } from "next/navigation";
import { SuccessAlert, InfoAlert, WarningAlert } from "@/components/ui/Alert";

const MESSAGES: Record<
  string,
  { component: typeof SuccessAlert | typeof InfoAlert | typeof WarningAlert; text: string }
> = {
  password_changed: {
    component: SuccessAlert,
    text: "Mot de passe modifié. Vos sessions ont été révoquées. Reconnectez-vous.",
  },
  password_reset: {
    component: SuccessAlert,
    text: "Mot de passe réinitialisé avec succès. Connectez-vous avec votre nouveau mot de passe.",
  },
  session_expired: {
    component: WarningAlert,
    text: "Votre session a expiré. Veuillez vous reconnecter.",
  },
  logged_out: {
    component: InfoAlert,
    text: "Vous avez été déconnecté.",
  },
};

export function LoginSuccessMessage() {
  const searchParams = useSearchParams();
  const message = searchParams.get("message");
  if (!message || !(message in MESSAGES)) return null;

  const { component: Component, text } = MESSAGES[message]!;
  return <Component className="mb-4">{text}</Component>;
}
