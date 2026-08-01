"use client";
/**
 * Profile page client — shows current user info + change-password form.
 * Logout all sessions button for security-conscious users.
 */
import { useState } from "react";
import {
  User,
  Mail,
  Building2,
  Shield,
  LogOut,
  KeyRound,
} from "lucide-react";
import { useAuth } from "@/lib/auth/auth-context";
import { PageHeader } from "@/components/ui/PageHeader";
import { ChangePasswordForm } from "@/features/auth/ChangePasswordForm";
import { ConfirmDialog } from "@/components/ui/Dialog";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { Avatar } from "@/components/ui/Avatar";
import { ROLE_LABELS } from "@/lib/constants";
import { formatDate } from "@/lib/utils";

function InfoRow({
  icon: Icon,
  label,
  value,
}: {
  icon: React.ElementType;
  label: string;
  value: string | null | undefined;
}) {
  return (
    <div className="flex items-start gap-3 py-3 border-b border-neutral-100 last:border-0">
      <div className="flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-md bg-neutral-100">
        <Icon className="h-4 w-4 text-neutral-500" aria-hidden />
      </div>
      <div>
        <p className="text-xs text-neutral-500">{label}</p>
        <p className="text-sm font-medium text-neutral-900">{value ?? "—"}</p>
      </div>
    </div>
  );
}

export function ProfilePageClient() {
  const { user, logoutAll } = useAuth();
  const [logoutAllOpen, setLogoutAllOpen] = useState(false);
  const [showChangePassword, setShowChangePassword] = useState(false);

  if (!user) return null;

  return (
    <div className="max-w-2xl">
      <PageHeader title="Mon profil" subtitle="Informations de votre compte et sécurité" />

      {/* User info card */}
      <div className="card mb-6 p-6">
        <div className="flex items-start gap-4 mb-6">
          <Avatar name={user.full_name} size="xl" src={user.avatar_url} />
          <div className="flex-1 min-w-0">
            <h2 className="text-lg font-semibold text-neutral-900 truncate">
              {user.full_name}
            </h2>
            {user.job_title && (
              <p className="text-sm text-neutral-500">{user.job_title}</p>
            )}
            <div className="mt-2 flex flex-wrap items-center gap-2">
              <Badge variant="primary">
                {ROLE_LABELS[user.role] ?? user.role}
              </Badge>
              {user.is_email_verified ? (
                <Badge variant="success">Email vérifié</Badge>
              ) : (
                <Badge variant="warning">Email non vérifié</Badge>
              )}
            </div>
          </div>
        </div>

        <div className="divide-y divide-neutral-100">
          <InfoRow icon={Mail} label="Email" value={user.email} />
          <InfoRow
            icon={User}
            label="Prénom et nom"
            value={user.full_name}
          />
          <InfoRow icon={Shield} label="Rôle" value={ROLE_LABELS[user.role]} />
          {user.phone && (
            <InfoRow icon={User} label="Téléphone" value={user.phone} />
          )}
          <InfoRow
            icon={Building2}
            label="Identifiant organisation"
            value={user.organization_id}
          />
          {user.last_login_at && (
            <InfoRow
              icon={Shield}
              label="Dernière connexion"
              value={formatDate(user.last_login_at, "dd/MM/yyyy à HH:mm")}
            />
          )}
        </div>
      </div>

      {/* Change password section */}
      <div className="card mb-6 p-6">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-2">
            <KeyRound className="h-5 w-5 text-neutral-500" aria-hidden />
            <h3 className="text-base font-semibold text-neutral-900">
              Changer le mot de passe
            </h3>
          </div>
          {!showChangePassword && (
            <Button
              variant="outline"
              size="sm"
              onClick={() => setShowChangePassword(true)}
            >
              Modifier
            </Button>
          )}
        </div>

        {showChangePassword ? (
          <ChangePasswordForm />
        ) : (
          <p className="text-sm text-neutral-500">
            Votre mot de passe est sécurisé. Changez-le régulièrement pour
            protéger votre compte.
          </p>
        )}
      </div>

      {/* Session management */}
      <div className="card p-6">
        <div className="flex items-center gap-2 mb-4">
          <LogOut className="h-5 w-5 text-neutral-500" aria-hidden />
          <h3 className="text-base font-semibold text-neutral-900">
            Gestion des sessions
          </h3>
        </div>
        <p className="mb-4 text-sm text-neutral-500">
          Déconnectez-vous de tous les appareils simultanément. Utile si vous
          pensez que votre compte a été compromis.
        </p>
        <Button
          variant="destructive"
          size="sm"
          onClick={() => setLogoutAllOpen(true)}
        >
          <LogOut className="h-3.5 w-3.5" aria-hidden />
          Déconnecter toutes les sessions
        </Button>

        <ConfirmDialog
          open={logoutAllOpen}
          onOpenChange={setLogoutAllOpen}
          title="Déconnecter toutes les sessions ?"
          description="Toutes vos sessions actives (téléphone, tablette, autres navigateurs) seront déconnectées. Vous devrez vous reconnecter sur chaque appareil."
          confirmLabel="Oui, déconnecter tout"
          cancelLabel="Annuler"
          confirmVariant="destructive"
          destructive
          onConfirm={logoutAll}
        />
      </div>
    </div>
  );
}
