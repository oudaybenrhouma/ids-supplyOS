import type { Metadata } from "next";

export const metadata: Metadata = {
  title: {
    default: "Connexion",
    template: "%s | IDS SupplyOS",
  },
};

/**
 * Unauthenticated layout — minimal shell: logo centred, no sidebar/topbar.
 * Used by /auth/login, /auth/forgot-password, /auth/reset-password.
 */
export default function AuthLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div className="min-h-screen bg-neutral-50 flex flex-col items-center justify-center px-4">
      {/* Logo */}
      <div className="mb-8 text-center">
        <span className="text-2xl font-bold text-brand-600 tracking-tight">
          IDS SupplyOS
        </span>
        <p className="text-sm text-neutral-500 mt-1">
          Portail d&apos;approvisionnement industriel
        </p>
      </div>

      {/* Auth card container */}
      <div className="w-full max-w-md">{children}</div>

      {/* Footer */}
      <p className="mt-8 text-xs text-neutral-400">
        &copy; {new Date().getFullYear()} IDS Tunisia. Tous droits réservés.
      </p>
    </div>
  );
}
