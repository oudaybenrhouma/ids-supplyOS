import type { Metadata } from "next";

export const metadata: Metadata = { title: "Nouvel account client" };

/**
 * Nouvel account client — placeholder page.
 * Implementation: Milestone 2.
 * See: docs/FRONTEND_PLAN.md, User Story US-ORG-01.
 *
 * TODO (Milestone 2): Render OrganizationForm, call POST /api/v1/organizations
 */
export default function Page() {
  return (
    <div className="space-y-4">
      <h1 className="text-3xl font-semibold text-neutral-900">Nouvel account client</h1>
      <p className="text-sm text-neutral-500">
        Cette page sera disponible en Milestone 2.
      </p>
    </div>
  );
}
