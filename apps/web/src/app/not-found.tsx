import Link from "next/link";
import type { Metadata } from "next";

export const metadata: Metadata = { title: "Page introuvable" };

/**
 * 404 page — shown when no route matches.
 */
export default function NotFound() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-6 bg-neutral-50 p-8 text-center">
      <div className="flex h-20 w-20 items-center justify-center rounded-full bg-neutral-100">
        <span className="text-4xl font-bold text-neutral-300">404</span>
      </div>
      <div>
        <h1 className="mb-2 text-2xl font-bold text-neutral-900">
          Page introuvable
        </h1>
        <p className="text-sm text-neutral-500">
          La page que vous cherchez n&apos;existe pas ou a été déplacée.
        </p>
      </div>
      <Link
        href="/dashboard"
        className="rounded bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-500"
      >
        Retour au tableau de bord
      </Link>
    </div>
  );
}
