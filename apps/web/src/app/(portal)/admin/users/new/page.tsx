import type { Metadata } from "next";

export const metadata: Metadata = { title: "Nouvel utilisateur" };

/**
 * Nouvel utilisateur — placeholder page.
 * Implementation: Milestone 5.
 * See: docs/FRONTEND_PLAN.md, User Story US-AUTH-05.
 *
 * TODO (Milestone 5): Render UserForm, call POST /api/v1/users
 */
export default function Page() {
  return (
    <div className="space-y-4">
      <h1 className="text-3xl font-semibold text-neutral-900">Nouvel utilisateur</h1>
      <p className="text-sm text-neutral-500">
        Cette page sera disponible en Milestone 5.
      </p>
    </div>
  );
}
