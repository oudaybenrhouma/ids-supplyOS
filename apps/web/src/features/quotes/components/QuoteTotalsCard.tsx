/**
 * QuoteTotalsCard — displays quote financial totals.
 * Customer-safe: never renders gross_margin, total_cost (internal fields).
 * Shows: subtotal, tax, total, currency, payment/delivery terms.
 */
import { cn, formatCurrency } from "@/lib/utils";
import type { QuotePublic } from "@/types/quote";

interface QuoteTotalsCardProps {
  quote: Pick<
    QuotePublic,
    | "subtotal"
    | "tax_rate"
    | "tax_amount"
    | "total"
    | "currency"
    | "payment_terms"
    | "delivery_terms"
    | "delivery_days"
    | "validity_days"
    | "notes_to_customer"
  >;
  className?: string;
}

function TotalRow({
  label,
  value,
  bold = false,
  large = false,
}: {
  label: string;
  value: string;
  bold?: boolean;
  large?: boolean;
}) {
  return (
    <div
      className={cn(
        "flex items-center justify-between py-1.5",
        bold && "border-t border-neutral-200 pt-2 mt-1",
      )}
    >
      <span className={cn("text-sm text-neutral-600", bold && "font-semibold text-neutral-900")}>
        {label}
      </span>
      <span
        className={cn(
          "tabular-nums",
          large ? "text-lg font-bold text-neutral-900" : "text-sm font-medium text-neutral-900",
        )}
      >
        {value}
      </span>
    </div>
  );
}

export function QuoteTotalsCard({ quote, className }: QuoteTotalsCardProps) {
  const taxPct = Math.round(parseFloat(quote.tax_rate) * 100);

  return (
    <div className={cn("card p-5", className)}>
      <h3 className="mb-3 text-sm font-semibold text-neutral-900">Récapitulatif</h3>

      <div className="space-y-0.5">
        <TotalRow
          label="Sous-total HT"
          value={formatCurrency(quote.subtotal, quote.currency)}
        />
        <TotalRow
          label={`TVA (${taxPct}%)`}
          value={formatCurrency(quote.tax_amount, quote.currency)}
        />
        <TotalRow
          label="TOTAL TTC"
          value={formatCurrency(quote.total, quote.currency)}
          bold
          large
        />
      </div>

      {/* Terms */}
      {(quote.payment_terms || quote.delivery_terms || quote.delivery_days) && (
        <div className="mt-4 space-y-1 border-t border-neutral-100 pt-3">
          {quote.payment_terms && (
            <p className="text-xs text-neutral-500">
              <span className="font-medium text-neutral-700">Paiement:</span>{" "}
              {quote.payment_terms}
            </p>
          )}
          {quote.delivery_terms && (
            <p className="text-xs text-neutral-500">
              <span className="font-medium text-neutral-700">Livraison:</span>{" "}
              {quote.delivery_terms}
            </p>
          )}
          {quote.delivery_days && (
            <p className="text-xs text-neutral-500">
              <span className="font-medium text-neutral-700">Délai:</span>{" "}
              {quote.delivery_days} jours ouvrés
            </p>
          )}
        </div>
      )}

      {/* Notes to customer */}
      {quote.notes_to_customer && (
        <div className="mt-3 rounded-md bg-brand-50 px-3 py-2 text-xs text-brand-800">
          {quote.notes_to_customer}
        </div>
      )}
    </div>
  );
}
