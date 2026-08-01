import type { Metadata } from "next";

export const metadata: Metadata = { title: "CRM — Activités commerciales" };

/**
 * CRM — Activités commerciales — placeholder page.
 * Implementation: Milestone 4.
 * See: docs/FRONTEND_PLAN.md, User Story US-CRM-01.
 *
 * TODO (Milestone 4): IDS internal only — render activity feed + overdue follow-ups
 */
export default function Page() {
  return (
    <div className="space-y-4">
      <h1 className="text-3xl font-semibold text-neutral-900">CRM — Activités commerciales</h1>
      <p className="text-sm text-neutral-500">
        Cette page sera disponible en Milestone 4.
      </p>
    </div>
  );
}
