import type { Metadata } from "next";

export const metadata: Metadata = { title: "Importer des produits (CSV)" };

/**
 * Importer des produits (CSV) — placeholder page.
 * Implementation: Milestone 2.
 * See: docs/FRONTEND_PLAN.md, User Story US-CAT-04.
 *
 * TODO (Milestone 2): Render FileUpload + ImportProgressCard, call POST /api/v1/products/import
 */
export default function Page() {
  return (
    <div className="space-y-4">
      <h1 className="text-3xl font-semibold text-neutral-900">Importer des produits (CSV)</h1>
      <p className="text-sm text-neutral-500">
        Cette page sera disponible en Milestone 2.
      </p>
    </div>
  );
}
