"use client";
/**
 * AdminQuoteDetailClient — IDS internal quote builder + approval workflow.
 * Shows internal fields (gross_margin, total_cost, internal_notes).
 * Actions available per status: edit lines, submit-approval, approve, send, cancel.
 */
import { useState, useCallback } from "react";
import { useRouter } from "next/navigation";
import {
  Save, Send, CheckCircle2, XCircle, ChevronRight, ArrowUpCircle,
} from "lucide-react";
import { cn, formatCurrency, formatDate } from "@/lib/utils";
import { PageHeader, SectionTitle } from "@/components/ui/PageHeader";
import { Button } from "@/components/ui/Button";
import { StatusBadge, Badge } from "@/components/ui/Badge";
import { Tabs, type TabItem } from "@/components/ui/Tabs";
import { ConfirmDialog } from "@/components/ui/Dialog";
import { PageLoader } from "@/components/ui/Spinner";
import { NotFoundState, ErrorState } from "@/components/ui/StateViews";
import { IDSGate } from "@/components/ui/PermissionGate";
import { QuoteItemsTable } from "@/features/quotes/components/QuoteItemsTable";
import { QuoteTotalsCard } from "@/features/quotes/components/QuoteTotalsCard";
import { QuoteLineEditor, makeEmptyLine, type QuoteLine } from "@/features/quotes/components/QuoteLineEditor";
import {
  useQuote,
  useSetQuoteLines,
  useSubmitQuoteApproval,
  useApproveQuote,
  useSendQuote,
  useCancelQuote,
} from "@/features/quotes/hooks/useQuoteData";
import { useToast } from "@/hooks/useToast";
import { getErrorMessage } from "@/lib/api/client";
import type { QuoteInternal, QuoteItemInternal } from "@/types/quote";

interface AdminQuoteDetailClientProps { quoteId: string }

function itemsToLines(items: QuoteItemInternal[]): QuoteLine[] {
  return [...items]
    .sort((a, b) => a.sort_order - b.sort_order)
    .map((item) => ({
      _key: item.id,
      product_description: item.product_description,
      quantity: item.quantity,
      unit_price: item.unit_price,
      unit_of_measure: item.unit_of_measure,
      discount_pct: item.discount_pct,
      notes: item.notes,
      product_id: item.product_id,
      rfq_item_id: item.rfq_item_id,
      unit_cost: item.unit_cost,
      line_margin: item.line_margin,
      sort_order: item.sort_order,
    }));
}

export function AdminQuoteDetailClient({ quoteId }: AdminQuoteDetailClientProps) {
  const router = useRouter();
  const { data: quote, isLoading, error } = useQuote(quoteId);
  const setLinesMutation    = useSetQuoteLines(quoteId);
  const submitApproval      = useSubmitQuoteApproval();
  const approveMutation     = useApproveQuote();
  const sendMutation        = useSendQuote();
  const cancelMutation      = useCancelQuote();
  const { success, error: toastError } = useToast();

  const [editMode, setEditMode]   = useState(false);
  const [lines, setLines]         = useState<QuoteLine[]>([]);
  const [showErrors, setShowErrors] = useState(false);
  const [confirmAction, setConfirmAction] = useState<
    "approve" | "send" | "cancel" | null
  >(null);

  const internal = quote as QuoteInternal | undefined;

  const handleStartEdit = useCallback(() => {
    if (!internal) return;
    setLines(itemsToLines(internal.items as QuoteItemInternal[]));
    setEditMode(true);
  }, [internal]);

  const handleSaveLines = async () => {
    setShowErrors(true);
    const valid = lines.every(
      (l) => l.product_description.trim() && parseFloat(l.unit_price) >= 0,
    );
    if (!valid) return;
    try {
      await setLinesMutation.mutateAsync(
        lines.map((l, i) => ({
          product_description: l.product_description,
          quantity: l.quantity,
          unit_price: l.unit_price,
          unit_of_measure: l.unit_of_measure,
          discount_pct: l.discount_pct,
          notes: l.notes,
          product_id: l.product_id,
          rfq_item_id: l.rfq_item_id,
          unit_cost: l.unit_cost,
          line_margin: l.line_margin,
          sort_order: i,
        })),
      );
      success("Lignes sauvegardées");
      setEditMode(false);
      setShowErrors(false);
    } catch (err) {
      toastError("Erreur", getErrorMessage(err));
    }
  };

  const handleAction = async () => {
    if (!confirmAction) return;
    try {
      if (confirmAction === "approve") {
        await approveMutation.mutateAsync(quoteId);
        success("Devis approuvé");
      } else if (confirmAction === "send") {
        await sendMutation.mutateAsync(quoteId);
        success("Devis envoyé au client");
      } else if (confirmAction === "cancel") {
        await cancelMutation.mutateAsync({ id: quoteId });
        success("Devis annulé");
      }
    } catch (err) {
      toastError("Erreur", getErrorMessage(err));
    } finally {
      setConfirmAction(null);
    }
  };

  if (isLoading) return <PageLoader message="Chargement du devis…" />;
  if (error)     return <ErrorState message="Impossible de charger ce devis." />;
  if (!quote)    return <NotFoundState label="Devis introuvable" backHref="/admin/quotes" />;

  const isDraft    = quote.status === "draft";
  const isPending  = quote.status === "pending_internal_approval";
  const isApproved = quote.status === "approved";

  const CONFIRM_LABELS: Record<string, { title: string; description: string; label: string }> = {
    approve: {
      title: "Approuver ce devis ?",
      description: "Le statut passera à Approuvé. Le devis pourra être envoyé au client.",
      label: "Approuver",
    },
    send: {
      title: "Envoyer ce devis au client ?",
      description: "Un PDF sera généré et le devis sera visible par le client.",
      label: "Envoyer",
    },
    cancel: {
      title: "Annuler ce devis ?",
      description: "Cette action est irréversible pour ce devis.",
      label: "Annuler le devis",
    },
  };

  const tabs: TabItem[] = [
    {
      value: "items",
      label: `Lignes (${quote.items.length})`,
      content: editMode ? (
        <div>
          <QuoteLineEditor lines={lines} onChange={setLines} showErrors={showErrors} />
          <div className="mt-3 flex gap-2">
            <Button onClick={handleSaveLines} loading={setLinesMutation.isPending}>
              <Save className="h-4 w-4" aria-hidden /> Sauvegarder
            </Button>
            <Button variant="outline" onClick={() => setEditMode(false)}>
              Annuler
            </Button>
          </div>
        </div>
      ) : (
        <div>
          <QuoteItemsTable
            items={quote.items as QuoteItemInternal[]}
            currency={quote.currency}
            showInternal
          />
          {isDraft && (
            <Button variant="outline" size="sm" className="mt-3" onClick={handleStartEdit}>
              Modifier les lignes
            </Button>
          )}
        </div>
      ),
    },
    {
      value: "totals",
      label: "Récapitulatif",
      content: (
        <div className="space-y-3">
          <QuoteTotalsCard quote={quote} />
          {/* 🔴 Internal margin info */}
          {internal?.gross_margin && (
            <div className="rounded border border-orange-200 bg-orange-50 px-3 py-2 text-xs text-orange-800">
              <p className="font-semibold mb-1">🔴 Informations internes</p>
              <p>Marge brute: <strong>{(parseFloat(internal.gross_margin) * 100).toFixed(1)} %</strong></p>
              {internal.total_cost && (
                <p>Coût total: <strong>{formatCurrency(internal.total_cost, quote.currency)}</strong></p>
              )}
              {internal.internal_notes && (
                <p className="mt-1 border-t border-orange-200 pt-1">
                  Notes: {internal.internal_notes}
                </p>
              )}
            </div>
          )}
        </div>
      ),
    },
  ];

  return (
    <div className="max-w-3xl">
      <PageHeader
        title={`Devis ${quote.reference_number}`}
        backHref="/admin/quotes"
        backLabel="Gestion des devis"
        actions={
          <div className="flex items-center gap-2">
            <StatusBadge status={quote.status} type="quote" />
          </div>
        }
      />

      {/* IDS Action bar */}
      <div className="mb-5 flex flex-wrap gap-2">
        {isDraft && (
          <Button
            variant="outline"
            onClick={() => submitApproval.mutate(quoteId)}
            loading={submitApproval.isPending}
          >
            <ArrowUpCircle className="h-4 w-4" aria-hidden />
            Soumettre pour approbation
          </Button>
        )}
        {isPending && (
          <Button
            variant="primary"
            onClick={() => setConfirmAction("approve")}
          >
            <CheckCircle2 className="h-4 w-4" aria-hidden />
            Approuver
          </Button>
        )}
        {isApproved && (
          <Button
            variant="primary"
            onClick={() => setConfirmAction("send")}
          >
            <Send className="h-4 w-4" aria-hidden />
            Envoyer au client
          </Button>
        )}
        {!["accepted", "rejected", "cancelled"].includes(quote.status) && (
          <Button
            variant="ghost"
            className="text-error"
            onClick={() => setConfirmAction("cancel")}
          >
            <XCircle className="h-4 w-4" aria-hidden />
            Annuler le devis
          </Button>
        )}
      </div>

      {/* Tabs */}
      <div className="card p-4">
        <Tabs tabs={tabs} defaultValue="items" />
      </div>

      {/* Confirm dialog */}
      {confirmAction && (
        <ConfirmDialog
          open
          onOpenChange={(open) => !open && setConfirmAction(null)}
          title={CONFIRM_LABELS[confirmAction]?.title ?? ""}
          description={CONFIRM_LABELS[confirmAction]?.description ?? ""}
          confirmLabel={CONFIRM_LABELS[confirmAction]?.label ?? "Confirmer"}
          cancelLabel="Annuler"
          destructive={confirmAction === "cancel"}
          onConfirm={handleAction}
          loading={
            approveMutation.isPending ||
            sendMutation.isPending ||
            cancelMutation.isPending
          }
        />
      )}
    </div>
  );
}
