/**
 * approve — placeholder page stub.
 * This will be implemented in the appropriate Milestone.
 * See docs/FRONTEND_PLAN.md for full specification.
 */
export default function Page({ params }: { params: { [key: string]: string } }) {
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold text-neutral-900">
        Détail — {Object.values(params)[0]}
      </h1>
      <p className="text-sm text-neutral-500">
        Implémentation prévue dans le prochain milestone.
      </p>
    </div>
  );
}
