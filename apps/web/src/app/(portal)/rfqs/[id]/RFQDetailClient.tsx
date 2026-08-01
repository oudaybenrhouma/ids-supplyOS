"use client";
/**
 * RFQDetailClient — view + action page for a single RFQ.
 *
 * Customer view:
 *   - Submit (DRAFT only)
 *   - Cancel (DRAFT only)
 *   - View status, items, documents
 *
 * IDS internal view (additional):
 *   - Assign to sales rep
 *   - Update status (in_review → quoted → etc.)
 *   - Internal notes (visible to IDS only)
 */
import { useState } from "react";
import { useRouter } from "next/navigation";
import {
  Send,
  XCircle,
  UserCheck,
  ArrowLeft,
  FileText,
  Clock,
  CheckCircle2,
  AlertTriangle,
} from "lucide-react";
import { cn, formatDate, formatQuantity } from "@/lib/utils";
import { PageHeader, SectionTitle } from "@/components/ui/PageHeader";
import { Button } from "@/components/ui/Button";
import { StatusBadge, Badge } from "@/components/ui/Badge";
import { Alert } from "@/components/ui/Alert";
import { Tabs, type TabItem } from "@/components/ui/Tabs";
import { ConfirmDialog } from "@/components/ui/Dialog";
import { PageLoader } from "@/components/ui/Spinner";
import { NotFoundState, ErrorState } from "@/components/ui/StateViews";
import { IDSGate } from "@/components/ui/PermissionGate";
import { useRFQ, useSubmitRFQ, useCancelRFQ, useUpdateRFQStatus } from "@/features/rfq/hooks/useRFQData";
import { useToast } from "@/hooks/useToast";
import { getErrorMessage } from "@/lib/api/client";
import { RFQ_STATUS_LABELS } from "@/lib/constants";
import type { RFQ, RFQItem } from "@/types";

// ------------------------------------------------------------------ //
// Timeline event icon helper
// ------------------------------------------------------------------ //

function StatusTimelineItem({
  label,
  date,
  active,
  done,
}: {
  label: string;
  date: string | null | undefined;
  active?: boolean;
  done?: boolean;
}) {
  return (
    <div className="flex items-start gap-3">
      <div
        className={cn(
          "flex h-6 w-6 flex-shrink-0 items-center justify-center rounded-full border-2 mt-0.5",
          done
            ? "border-success bg-success-light text-success"
            : active
            ? "border-brand-600 bg-brand-100 text-brand-600"
            : "border-neutral-200 bg-white text-neutral-300",
        )}
      >
        {done ? (
          <CheckCircle2 className="h-3.5 w-3.5" aria-hidden />
        ) : (
          <Clock className="h-3 w-3" aria-hidden />
        )}
      </div>
      <div>
        <p
          className={cn(
            "text-sm font-medium",
            done || active ? "text-neutral-900" : "text-neutral-400",
          )}
        >
          {label}
        </p>
        {date && (
          <p className="text-xs text-neutral-500">{formatDate(date, "dd/MM/yyyy à HH:mm")}</p>
        )}
      </div>
    </div>
  );
}

// ------------------------------------------------------------------ //
// Items table
// ------------------------------------------------------------------ //

function RFQItemsTable({ items }: { items: RFQItem[] }) {
  if (items.length === 0) {
    return <p className="text-sm text-neutral-400 italic">Aucun article.</p>;
  }
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-full border-collapse text-sm">
        <thead>
          <tr className="border-b border-neutral-200 bg-neutral-50">
            <th className="px-3 py-2 text-left text-xs font-semibold uppercase tracking-wide text-neutral-500">
              #
            </th>
            <th className="px-3 py-2 text-left text-xs font-semibold uppercase tracking-wide text-neutral-500">
              Description
            </th>
            <th className="px-3 py-2 text-right text-xs font-semibold uppercase tracking-wide text-neutral-500">
              Quantité
            </th>
            <th className="px-3 py-2 text-right text-xs font-semibold uppercase tracking-wide text-neutral-500 hidden sm:table-cell">
              Prix cible
            </th>
          </tr>
        </thead>
        <tbody>
          {items.map((item, i) => (
            <tr
              key={item.id}
              className={cn(
                "border-b border-neutral-100",
                i % 2 === 0 ? "bg-white" : "bg-neutral-50",
              )}
            >
              <td className="px-3 py-2.5 text-xs text-neutral-400">{i + 1}</td>
              <td className="px-3 py-2.5">
                <p className="font-medium text-neutral-900">{item.product_description}</p>
                {item.manufacturer_part_number && (
                  <p className="text-xs text-neutral-500 mt-0.5">
                    Réf: {item.manufacturer_part_number}
                  </p>
                )}
                {item.notes && (
                  <p className="text-xs text-neutral-400 mt-0.5 italic">{item.notes}</p>
                )}
              </td>
              <td className="px-3 py-2.5 text-right font-mono text-sm">
                {formatQuantity(item.quantity, item.unit_of_measure)}
              </td>
              <td className="px-3 py-2.5 text-right text-xs text-neutral-500 hidden sm:table-cell">
                {item.target_price ? `${item.target_price} TND` : "—"}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

// ------------------------------------------------------------------ //
// IDS: Status controls
// ------------------------------------------------------------------ //

function IDSStatusControls({ rfq }: { rfq: RFQ }) {
  const { success, error: toastError } = useToast();
  const statusMutation = useUpdateRFQStatus();
  const [notes, setNotes] = useState("");

  const ALLOWED: Record<string, string[]> = {
    submitted: ["in_review"],
    in_review: ["quoted"],
    quoted:    ["converted"],
  };

  const nextStatuses = ALLOWED[rfq.status] ?? [];

  if (nextStatuses.length === 0) return null;

  const handleTransition = async (newStatus: string) => {
    try {
      await statusMutation.mutateAsync({ id: rfq.id, status: newStatus, internal_notes: notes || undefined });
      success("Statut mis à jour", RFQ_STATUS_LABELS[newStatus] ?? newStatus);
      setNotes("");
    } catch (err) {
      toastError("Erreur", getErrorMessage(err));
    }
  };

  return (
    <div className="rounded-md border border-orange-200 bg-orange-50 p-4 space-y-3">
      <p className="text-xs font-semibold text-orange-800">
        🔴 Actions IDS internes
      </p>
      <textarea
        className="w-full rounded border border-orange-200 bg-white px-3 py-2 text-sm text-neutral-700 placeholder:text-neutral-400 focus:outline-none focus:ring-2 focus:ring-orange-400"
        rows={2}
        placeholder="Notes internes (non visibles du client)…"
        value={notes}
        onChange={(e) => setNotes(e.target.value)}
      />
      <div className="flex flex-wrap gap-2">
        {nextStatuses.map((s) => (
          <Button
            key={s}
            variant="outline"
            size="sm"
            loading={statusMutation.isPending}
            onClick={() => handleTransition(s)}
            className="border-orange-300 text-orange-800 hover:bg-orange-100"
          >
            → {RFQ_STATUS_LABELS[s] ?? s}
          </Button>
        ))}
      </div>
    </div>
  );
}

// ------------------------------------------------------------------ //
// Main
// ------------------------------------------------------------------ //

export function RFQDetailClient({ rfqId }: { rfqId: string }) {
  const router = useRouter();
  const { data: rfq, isLoading, error } = useRFQ(rfqId);
  const submitMutation = useSubmitRFQ();
  const cancelMutation = useCancelRFQ();
  const { success, error: toastError } = useToast();
  const [cancelOpen, setCancelOpen] = useState(false);

  if (isLoading) return <PageLoader message="Chargement de la demande…" />;
  if (error) return <ErrorState message="Impossible de charger cette demande." />;
  if (!rfq) return <NotFoundState label="Demande introuvable" backHref="/rfqs" backLabel="Mes demandes" />;

  const isDraft       = rfq.status === "draft";
  const isSubmitted   = rfq.status === "submitted";
  const isActive      = !["cancelled", "converted"].includes(rfq.status);

  const handleSubmit = async () => {
    try {
      await submitMutation.mutateAsync(rfq.id);
      success("Demande soumise", rfq.reference_number);
    } catch (err) {
      toastError("Erreur", getErrorMessage(err));
    }
  };

  const handleCancel = async () => {
    try {
      await cancelMutation.mutateAsync({ id: rfq.id });
      success("Demande annulée", rfq.reference_number);
    } catch (err) {
      toastError("Erreur", getErrorMessage(err));
    }
  };

  // Tabs
  const tabs: TabItem[] = [
    {
      value: "items",
      label: `Articles (${rfq.items.length})`,
      content: <RFQItemsTable items={rfq.items} />,
    },
    {
      value: "timeline",
      label: "Historique",
      content: (
        <div className="space-y-3">
          <StatusTimelineItem label="Brouillon créé" date={rfq.created_at} done />
          <StatusTimelineItem
            label="Soumis"
            date={rfq.submitted_at}
            done={!!rfq.submitted_at}
            active={isDraft}
          />
          <StatusTimelineItem
            label="En cours d'examen"
            date={rfq.reviewed_at}
            done={!!rfq.reviewed_at}
            active={isSubmitted}
          />
          <StatusTimelineItem
            label="Devisé"
            date={rfq.quoted_at}
            done={!!rfq.quoted_at}
          />
          <StatusTimelineItem
            label="Converti / Clôturé"
            date={rfq.closed_at}
            done={!!rfq.closed_at}
          />
        </div>
      ),
    },
    ...(rfq.documents?.length > 0
      ? [
          {
            value: "documents",
            label: `Documents (${rfq.documents.length})`,
            content: (
              <div className="space-y-2">
                {rfq.documents.map((doc) => (
                  <div
                    key={doc.id}
                    className="flex items-center gap-2 rounded border border-neutral-200 px-3 py-2.5"
                  >
                    <FileText className="h-4 w-4 text-neutral-400" aria-hidden />
                    <div className="min-w-0 flex-1">
                      <p className="text-sm font-medium text-neutral-900 truncate">
                        {doc.title}
                      </p>
                      <p className="text-xs text-neutral-500">{doc.file_name}</p>
                    </div>
                  </div>
                ))}
              </div>
            ),
          },
        ]
      : []),
  ];

  return (
    <div className="max-w-3xl">
      {/* Header */}
      <PageHeader
        title={rfq.subject}
        subtitle={rfq.reference_number}
        backHref="/rfqs"
        backLabel="Mes demandes"
        actions={
          <div className="flex items-center gap-2">
            <StatusBadge status={rfq.status} type="rfq" />
          </div>
        }
      />

      {/* Customer actions */}
      {isDraft && (
        <div className="mb-4 flex flex-wrap gap-2">
          {rfq.items.length === 0 && (
            <Alert variant="warning">
              Ajoutez au moins un article avant de soumettre.
            </Alert>
          )}
          <Button
            variant="primary"
            onClick={handleSubmit}
            loading={submitMutation.isPending}
            disabled={rfq.items.length === 0}
          >
            <Send className="h-4 w-4" aria-hidden />
            Soumettre la demande
          </Button>
          <Button
            variant="outline"
            onClick={() => router.push(`/rfqs/${rfq.id}/edit`)}
          >
            Modifier le brouillon
          </Button>
          <Button
            variant="ghost"
            onClick={() => setCancelOpen(true)}
            className="text-error hover:bg-error-light"
          >
            <XCircle className="h-4 w-4" aria-hidden />
            Annuler
          </Button>
        </div>
      )}

      {rfq.status === "quoted" && (
        <Alert variant="info" className="mb-4">
          Un devis a été préparé pour cette demande.{" "}
          <a href="/quotes" className="font-medium underline">
            Voir mes devis →
          </a>
        </Alert>
      )}

      {/* IDS internal controls */}
      <IDSGate>
        <div className="mb-4">
          <IDSStatusControls rfq={rfq} />
        </div>
      </IDSGate>

      {/* Meta info grid */}
      <div className="card mb-4 p-5 grid gap-3 sm:grid-cols-2 text-sm">
        {rfq.customer_reference && (
          <div>
            <p className="text-xs text-neutral-500">Réf. client</p>
            <p className="font-medium text-neutral-900">{rfq.customer_reference}</p>
          </div>
        )}
        {rfq.required_delivery_date && (
          <div>
            <p className="text-xs text-neutral-500">Livraison souhaitée</p>
            <p className="font-medium text-neutral-900">{formatDate(rfq.required_delivery_date)}</p>
          </div>
        )}
        {rfq.delivery_address && (
          <div className="sm:col-span-2">
            <p className="text-xs text-neutral-500">Adresse de livraison</p>
            <p className="font-medium text-neutral-900">{rfq.delivery_address}</p>
          </div>
        )}
        {rfq.description && (
          <div className="sm:col-span-2">
            <p className="text-xs text-neutral-500">Description</p>
            <p className="text-neutral-700 whitespace-pre-wrap">{rfq.description}</p>
          </div>
        )}
        {rfq.special_requirements && (
          <div className="sm:col-span-2">
            <p className="text-xs text-neutral-500">Exigences particulières</p>
            <p className="text-neutral-700">{rfq.special_requirements}</p>
          </div>
        )}
      </div>

      {/* Tabs: items, timeline, docs */}
      <div className="card p-4">
        <Tabs tabs={tabs} defaultValue="items" />
      </div>

      {/* Cancel confirm */}
      <ConfirmDialog
        open={cancelOpen}
        onOpenChange={setCancelOpen}
        title="Annuler cette demande ?"
        description="Cette demande sera annulée et ne pourra plus être soumise. Cette action est irréversible."
        confirmLabel="Oui, annuler"
        cancelLabel="Garder la demande"
        confirmVariant="destructive"
        destructive
        onConfirm={handleCancel}
        loading={cancelMutation.isPending}
      />
    </div>
  );
}
