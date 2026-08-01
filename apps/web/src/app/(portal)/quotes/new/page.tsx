import type { Metadata } from "next";

export const metadata: Metadata = { title: "Nouveau devis" };

/**
 * Nouveau devis — placeholder page.
 * Implementation: Milestone 3.
 * See: docs/FRONTEND_PLAN.md, User Story US-QUOT-01.
 *
 * TODO (Milestone 3): IDS internal only — render QuoteLineEditor + QuoteSummaryPanel
 */
export default function Page() {
  return (
    <div className="space-y-4">
      <h1 className="text-3xl font-semibold text-neutral-900">Nouveau devis</h1>
      <p className="text-sm text-neutral-500">
        Cette page sera disponible en Milestone 3.
      </p>
    </div>
  );
}
