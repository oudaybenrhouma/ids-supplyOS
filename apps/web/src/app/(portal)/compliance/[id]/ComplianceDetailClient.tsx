"use client";
/**
 * ComplianceDetailClient — compliance item detail page.
 * Shows: meta, expiry status, document link, events timeline, edit form.
 */
import { useState } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import { Edit2, Calendar, FileText, FileX, Clock, CheckCircle2, Plus } from "lucide-react";
import { useAuth } from "@/lib/auth/auth-context";
import { PageHeader } from "@/components/ui/PageHeader";
import { Button } from "@/components/ui/Button";
import { Tabs, type TabItem } from "@/components/ui/Tabs";
import { Alert } from "@/components/ui/Alert";
import { PermissionGate } from "@/components/ui/PermissionGate";
import { PageLoader } from "@/components/ui/Spinner";
import { NotFoundState, ErrorState } from "@/components/ui/StateViews";
import { ConfirmDialog } from "@/components/ui/Dialog";
import { formatDateOnly } from "@/lib/utils";
import { ComplianceStatusBadge, ExpiryBadge } from "@/features/compliance/components/ComplianceStatusBadge";
import { ComplianceItemForm } from "@/features/compliance/components/ComplianceItemForm";
import {
  useComplianceItem,
  useComplianceEvents,
  useUpdateComplianceItem,
  useArchiveComplianceItem,
  useCreateComplianceEvent,
  useCompleteEvent,
} from "@/features/compliance/hooks/useComplianceData";
import { useToast } from "@/hooks/useToast";
import { getErrorMessage } from "@/lib/api/client";
import type { UpdateComplianceItemPayload } from "@/types/compliance";

interface ComplianceDetailClientProps { itemId: string }

export function ComplianceDetailClient({ itemId }: ComplianceDetailClientProps) {
  const { user } = useAuth();
  const router = useRouter();
  const searchParams = useSearchParams();
  const orgId = searchParams.get("org") ?? user?.organization_id ?? "";

  const { data: item, isLoading, error } = useComplianceItem(itemId, orgId);
  const { data: events = [] } = useComplianceEvents(itemId, orgId);
  const updateMutation  = useUpdateComplianceItem(itemId, orgId);
  const archiveMutation = useArchiveComplianceItem();
  const eventMutation   = useCreateComplianceEvent(itemId, orgId);
  const completeMutation = useCompleteEvent(orgId);
  const { success, error: toastError } = useToast();

  const [editMode, setEditMode]     = useState(false);
  const [archiveOpen, setArchiveOpen] = useState(false);
  const [newEventType, setNewEventType] = useState("reviewed");
  const [newEventDesc, setNewEventDesc] = useState("");

  if (isLoading) return <PageLoader message="Chargement…" />;
  if (error)     return <ErrorState message="Impossible de charger cet élément." />;
  if (!item)     return <NotFoundState label="Élément introuvable" backHref="/compliance" backLabel="Conformité" />;

  const isExpired  = item.status === "active" && item.days_until_expiry !== null && item.days_until_expiry < 0;
  const isCritical = !isExpired && item.days_until_expiry !== null && item.days_until_expiry <= 30;

  const handleUpdate = async (payload: UpdateComplianceItemPayload) => {
    try {
      await updateMutation.mutateAsync(payload);
      success("Élément mis à jour", item.title);
      setEditMode(false);
    } catch (err) {
      toastError("Erreur", getErrorMessage(err));
    }
  };

  const handleArchive = async () => {
    try {
      await archiveMutation.mutateAsync({ id: itemId, orgId });
      success("Élément archivé");
      router.push("/compliance");
    } catch (err) {
      toastError("Erreur", getErrorMessage(err));
    }
  };

  const handleAddEvent = async () => {
    if (!newEventType) return;
    try {
      await eventMutation.mutateAsync({
        event_type: newEventType,
        description: newEventDesc || undefined,
      });
      success("Événement ajouté");
      setNewEventDesc("");
    } catch (err) {
      toastError("Erreur", getErrorMessage(err));
    }
  };

  const tabs: TabItem[] = [
    {
      value: "details",
      label: "Détails",
      content: editMode ? (
        <ComplianceItemForm
          item={item}
          orgId={orgId}
          onSubmit={handleUpdate}
          onCancel={() => setEditMode(false)}
        />
      ) : (
        <div className="space-y-3 text-sm">
          {[
            { label: "Type d'exigence",  value: item.requirement_type },
            { label: "Catégorie",        value: item.category },
            { label: "Référence",        value: item.reference_number },
            { label: "Organisme",        value: item.issuing_body },
            { label: "Norme",            value: item.standard },
            { label: "Date d'émission",  value: item.issued_date ? formatDateOnly(item.issued_date) : null },
            { label: "Fréquence",        value: item.renewal_frequency_days ? `${item.renewal_frequency_days} jours` : null },
            { label: "Rappel avant",     value: `${item.renewal_reminder_days} jours` },
          ].map(({ label, value }) =>
            value ? (
              <div key={label} className="flex gap-3">
                <span className="w-40 flex-shrink-0 text-neutral-500">{label}</span>
                <span className="text-neutral-900 font-medium">{value}</span>
              </div>
            ) : null,
          )}
          {item.description && (
            <div className="pt-2 border-t border-neutral-100">
              <p className="text-neutral-500 mb-1">Description</p>
              <p className="text-neutral-700 whitespace-pre-wrap">{item.description}</p>
            </div>
          )}
          {item.notes && (
            <div className="pt-2 border-t border-neutral-100">
              <p className="text-neutral-500 mb-1">Notes</p>
              <p className="text-neutral-700">{item.notes}</p>
            </div>
          )}
        </div>
      ),
    },
    {
      value: "document",
      label: "Document",
      content: item.has_document ? (
        <div className="flex items-center gap-3 rounded border border-neutral-200 px-4 py-3">
          <FileText className="h-5 w-5 text-success flex-shrink-0" aria-hidden />
          <div className="min-w-0 flex-1">
            <p className="text-sm font-medium text-neutral-900 truncate">
              {item.document_file_name}
            </p>
            <p className="text-xs text-neutral-500">
              {item.document_mime_type}
            </p>
          </div>
        </div>
      ) : (
        <div className="flex flex-col items-center gap-3 py-8 text-center">
          <FileX className="h-10 w-10 text-neutral-300" aria-hidden />
          <p className="text-sm text-neutral-500">Aucun document lié à cet élément.</p>
          <PermissionGate permission="compliance:write">
            <Button
              variant="outline"
              size="sm"
              onClick={() => router.push(`/compliance/${itemId}/link-doc?org=${orgId}`)}
            >
              Lier un document
            </Button>
          </PermissionGate>
        </div>
      ),
    },
    {
      value: "events",
      label: `Événements (${events.length})`,
      content: (
        <div className="space-y-3">
          {events.map((event) => (
            <div
              key={event.id}
              className="flex items-start gap-3 rounded border border-neutral-200 px-3 py-2.5"
            >
              {event.is_completed ? (
                <CheckCircle2 className="h-4 w-4 text-success mt-0.5 flex-shrink-0" aria-hidden />
              ) : (
                <Clock className="h-4 w-4 text-neutral-400 mt-0.5 flex-shrink-0" aria-hidden />
              )}
              <div className="min-w-0 flex-1">
                <p className="text-sm font-medium text-neutral-900">{event.event_type}</p>
                {event.description && (
                  <p className="text-xs text-neutral-500 mt-0.5">{event.description}</p>
                )}
                <p className="text-xs text-neutral-400 mt-0.5">
                  {new Date(event.created_at).toLocaleDateString("fr-FR")}
                </p>
              </div>
              {!event.is_completed && (
                <PermissionGate permission="compliance:write">
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => completeMutation.mutate(event.id)}
                    loading={completeMutation.isPending}
                  >
                    Marquer fait
                  </Button>
                </PermissionGate>
              )}
            </div>
          ))}

          <PermissionGate permission="compliance:write">
            <div className="border-t border-neutral-100 pt-3 space-y-2">
              <p className="text-xs font-semibold text-neutral-500">Ajouter un événement</p>
              <div className="flex gap-2">
                <select
                  value={newEventType}
                  onChange={(e) => setNewEventType(e.target.value)}
                  className="rounded border border-neutral-200 px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-brand-600"
                >
                  {["reviewed", "renewal_submitted", "reminder_sent", "completed", "overridden"].map((t) => (
                    <option key={t} value={t}>{t}</option>
                  ))}
                </select>
                <input
                  type="text"
                  value={newEventDesc}
                  onChange={(e) => setNewEventDesc(e.target.value)}
                  placeholder="Description (facultatif)"
                  className="flex-1 rounded border border-neutral-200 px-2 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-brand-600"
                />
                <Button size="sm" onClick={handleAddEvent} loading={eventMutation.isPending}>
                  <Plus className="h-3.5 w-3.5" aria-hidden />
                </Button>
              </div>
            </div>
          </PermissionGate>
        </div>
      ),
    },
  ];

  return (
    <div className="max-w-2xl">
      <PageHeader
        title={item.title}
        backHref="/compliance"
        backLabel="Conformité"
        actions={
          <div className="flex items-center gap-2">
            <ComplianceStatusBadge status={item.status} />
            {item.days_until_expiry !== null && (
              <ExpiryBadge
                daysUntilExpiry={item.days_until_expiry}
                expiryDate={item.expiry_date}
              />
            )}
          </div>
        }
      />

      {/* Alerts */}
      {isExpired && (
        <Alert variant="error" className="mb-4">
          ⚠ Ce document est <strong>expiré</strong> depuis le {formatDateOnly(item.expiry_date!)}. Renouvelez-le dès que possible.
        </Alert>
      )}
      {isCritical && !isExpired && (
        <Alert variant="warning" className="mb-4">
          Ce document expire dans <strong>{item.days_until_expiry} jour{item.days_until_expiry! > 1 ? "s" : ""}</strong> le {formatDateOnly(item.expiry_date!)}.
        </Alert>
      )}

      {/* Actions */}
      <div className="mb-4 flex flex-wrap gap-2">
        <PermissionGate permission="compliance:write">
          <Button
            variant="outline"
            size="sm"
            onClick={() => setEditMode(!editMode)}
          >
            <Edit2 className="h-3.5 w-3.5" aria-hidden />
            {editMode ? "Annuler" : "Modifier"}
          </Button>
        </PermissionGate>
        <PermissionGate permission="compliance:manage">
          <Button
            variant="ghost"
            size="sm"
            className="text-neutral-500"
            onClick={() => setArchiveOpen(true)}
          >
            Archiver
          </Button>
        </PermissionGate>
      </div>

      <div className="card p-4">
        <Tabs tabs={tabs} defaultValue="details" />
      </div>

      <ConfirmDialog
        open={archiveOpen}
        onOpenChange={setArchiveOpen}
        title="Archiver cet élément ?"
        description="L'élément sera archivé et retiré de la vue active. Cette action est réversible."
        confirmLabel="Archiver"
        destructive
        onConfirm={handleArchive}
        loading={archiveMutation.isPending}
      />
    </div>
  );
}
