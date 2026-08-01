"use client";
/**
 * QuoteDetailClient — customer quote detail with accept/reject actions.
 * Customer-safe: never renders total_cost, gross_margin, internal_notes.
 * Shows: line items, totals, documents, PDF download, accept/reject.
 */
import { useState } from "react";
import { useRouter } from "next/navigation";
import {
  CheckCircle2,
  XCircle,
  Download,
  AlertTriangle,
  Clock,
} from "lucide-react";
import { cn, formatDate } from "@/lib/utils";
import { PageHeader } from "@/components/ui/PageHeader";
import { Button } from "@/components/ui/Button";
import { StatusBadge, Badge } from "@/components/ui/Badge";
import { Alert } from "@/components/ui/Alert";
import { Tabs, type TabItem } from "@/components/ui/Tabs";
import { ConfirmDialog, Dialog } from "@/components/ui/Dialog";
import { FormField } from "@/components/ui/FormField";
import { Textarea } from "@/components/ui/FormField";
import { PageLoader } from "@/components/ui/Spinner";
import { NotFoundState, ErrorState } from "@/components/ui/StateViews";
import { QuoteItemsTable } from "@/features/quotes/components/QuoteItemsTable";
import { QuoteTotalsCard } from "@/features/quotes/components/QuoteTotalsCard";
import { useQuote, useAcceptQuote, useRejectQuote } from "@/features/quotes/hooks/useQuoteData";
import { useDownload } from "@/hooks/useDownload";
import { useToast } from "@/hooks/useToast";
import { getErrorMessage } from "@/lib/api/client";

interface QuoteDetailClientProps { quoteId: string }

export function QuoteDetailClient({ quoteId }: QuoteDetailClientProps) {
  const router = useRouter();
  const { data: quote, isLoading, error } = useQuote(quoteId);
  const acceptMutation = useAcceptQuote();
  const rejectMutation = useRejectQuote();
  const { download, downloading } = useDownload();
  const { success, error: toastError } = useToast();

  const [acceptOpen, setAcceptOpen]   = useState(false);
  const [rejectOpen, setRejectOpen]   = useState(false);
  const [rejectReason, setRejectReason] = useState("");

  if (isLoading) return <PageLoader message="Chargement du devis…" />;
  if (error) return <ErrorState message="Impossible de charger ce devis." />;
  if (!quote) return <NotFoundState label="Devis introuvable" backHref="/quotes" backLabel="Mes devis" />;

  const isSent     = quote.status === "sent";
  const isAccepted = quote.status === "accepted";
  const isRejected = quote.status === "rejected";
  const isExpired  = quote.status === "expired";

  const daysLeft = quote.expires_at
    ? Math.round(
        (new Date(quote.expires_at).getTime() - Date.now()) / (1000 * 60 * 60 * 24),
      )
    : null;

  const handleAccept = async () => {
    try {
      const result = await acceptMutation.mutateAsync(quote.id);
      success("Devis accepté !", `Commande ${result.order.reference_number} créée`);
      router.push(`/orders/${result.order.id}`);
    } catch (err) {
      toastError("Erreur", getErrorMessage(err));
    }
  };

  const handleReject = async () => {
    try {
      await rejectMutation.mutateAsync({ id: quote.id, reason: rejectReason || undefined });
      success("Devis refusé", quote.reference_number);
      setRejectOpen(false);
    } catch (err) {
      toastError("Erreur", getErrorMessage(err));
    }
  };

  // PDF document (first customer-visible doc with PDF mime)
  const pdfDoc = quote.documents.find(
    (d) => d.is_customer_visible && d.mime_type === "application/pdf",
  );

  const tabs: TabItem[] = [
    {
      value: "items",
      label: `Lignes (${quote.items.length})`,
      content: (
        <QuoteItemsTable
          items={quote.items}
          currency={quote.currency}
          showInternal={false}
        />
      ),
    },
    {
      value: "terms",
      label: "Conditions",
      content: (
        <QuoteTotalsCard quote={quote} />
      ),
    },
    ...(quote.documents.filter((d) => d.is_customer_visible).length > 0
      ? [
          {
            value: "docs",
            label: "Documents",
            content: (
              <div className="space-y-2">
                {quote.documents
                  .filter((d) => d.is_customer_visible)
                  .map((doc) => (
                    <div
                      key={doc.id}
                      className="flex items-center gap-3 rounded border border-neutral-200 px-3 py-2.5"
                    >
                      <div className="min-w-0 flex-1">
                        <p className="text-sm font-medium text-neutral-900 truncate">
                          {doc.title}
                        </p>
                        <p className="text-xs text-neutral-500">{doc.file_name}</p>
                      </div>
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => download(`/api/v1/documents/${doc.id}/download-url`, doc.file_name)}
                        loading={downloading}
                      >
                        <Download className="h-3.5 w-3.5" aria-hidden />
                        Télécharger
                      </Button>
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
      <PageHeader
        title={`Devis ${quote.reference_number}`}
        subtitle={quote.customer_reference ?? quote.reference_number}
        backHref="/quotes"
        backLabel="Mes devis"
        actions={
          <div className="flex items-center gap-2">
            <StatusBadge status={quote.status} type="quote" />
            {pdfDoc && (
              <Button
                variant="outline"
                size="sm"
                onClick={() => download(`/api/v1/documents/${pdfDoc.id}/download-url`, pdfDoc.file_name)}
                loading={downloading}
              >
                <Download className="h-3.5 w-3.5" aria-hidden />
                PDF
              </Button>
            )}
          </div>
        }
      />

      {/* Expiry warning */}
      {isSent && daysLeft !== null && daysLeft <= 7 && daysLeft >= 0 && (
        <Alert variant="warning" className="mb-4">
          <div className="flex items-center gap-2">
            <Clock className="h-4 w-4" aria-hidden />
            Ce devis expire dans <strong>{daysLeft} jour{daysLeft > 1 ? "s" : ""}</strong> le{" "}
            {formatDate(quote.expires_at!)}.
          </div>
        </Alert>
      )}

      {isExpired && (
        <Alert variant="error" className="mb-4">
          Ce devis a expiré le {formatDate(quote.expires_at!)}. Contactez IDS pour le renouveler.
        </Alert>
      )}

      {isAccepted && (
        <Alert variant="success" className="mb-4">
          Devis accepté le {formatDate(quote.accepted_at!)}. Une commande a été créée.
        </Alert>
      )}

      {isRejected && (
        <Alert variant="error" className="mb-4">
          Devis refusé{quote.rejection_reason ? ` : ${quote.rejection_reason}` : ""}.
        </Alert>
      )}

      {/* Customer accept/reject actions */}
      {isSent && (
        <div className="mb-5 flex flex-wrap gap-3">
          <Button
            variant="primary"
            size="lg"
            onClick={() => setAcceptOpen(true)}
            loading={acceptMutation.isPending}
          >
            <CheckCircle2 className="h-4 w-4" aria-hidden />
            Accepter ce devis
          </Button>
          <Button
            variant="outline"
            onClick={() => setRejectOpen(true)}
            className="text-error hover:bg-error-light"
          >
            <XCircle className="h-4 w-4" aria-hidden />
            Refuser
          </Button>
        </div>
      )}

      {/* Tabs */}
      <div className="card p-4 mb-6">
        <Tabs tabs={tabs} defaultValue="items" />
      </div>

      {/* Totals card for quick reference */}
      <QuoteTotalsCard quote={quote} />

      {/* Accept confirmation */}
      <ConfirmDialog
        open={acceptOpen}
        onOpenChange={setAcceptOpen}
        title="Accepter ce devis ?"
        description={`En acceptant, vous confirmez la commande pour un montant de ${quote.total} ${quote.currency} TTC. Une commande sera créée automatiquement.`}
        confirmLabel="Oui, accepter le devis"
        cancelLabel="Annuler"
        onConfirm={handleAccept}
        loading={acceptMutation.isPending}
      />

      {/* Reject dialog with reason */}
      <Dialog
        open={rejectOpen}
        onOpenChange={setRejectOpen}
        title="Refuser ce devis"
        description="Expliquez pourquoi vous refusez ce devis (facultatif)."
        footer={
          <div className="flex gap-3">
            <Button variant="outline" onClick={() => setRejectOpen(false)}>
              Annuler
            </Button>
            <Button
              variant="destructive"
              onClick={handleReject}
              loading={rejectMutation.isPending}
            >
              Confirmer le refus
            </Button>
          </div>
        }
      >
        <FormField label="Motif du refus (facultatif)">
          <Textarea
            value={rejectReason}
            onChange={(e) => setRejectReason(e.target.value)}
            placeholder="Prix trop élevé, délai non satisfaisant, changement de besoin…"
            minRows={3}
          />
        </FormField>
      </Dialog>
    </div>
  );
}
