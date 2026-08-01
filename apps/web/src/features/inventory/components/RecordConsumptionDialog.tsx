"use client";
/**
 * RecordConsumptionDialog — modal for recording a consumption, adjustment, or return.
 * Validates quantity > 0, does not allow negative stock (server enforces 422).
 *
 * Props:
 *   item      — the inventory item being updated
 *   open      — controlled open state
 *   onClose   — called when dialog should close
 *   onSuccess — called after successful mutation
 */
import { useState } from "react";
import { AlertTriangle } from "lucide-react";
import { cn } from "@/lib/utils";
import { formatQuantity } from "@/lib/utils";
import {
  DialogRoot,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogBody,
  DialogFooter,
  DialogClose,
} from "@/components/ui/Dialog";
import { Button } from "@/components/ui/Button";
import { FormField, Textarea } from "@/components/ui/FormField";
import { Select } from "@/components/ui/Select";
import { Alert } from "@/components/ui/Alert";
import { useRecordConsumption } from "../hooks/useInventoryData";
import { getErrorMessage } from "@/lib/api/client";
import type { InventoryItem, ConsumptionEventType } from "@/types/inventory";
import { CONSUMPTION_EVENT_TYPE_LABELS } from "@/types/inventory";

interface RecordConsumptionDialogProps {
  item: InventoryItem;
  orgId: string;
  open: boolean;
  onClose: () => void;
  onSuccess?: (lowStockAlert: boolean) => void;
}

const EVENT_TYPE_OPTIONS = (
  Object.entries(CONSUMPTION_EVENT_TYPE_LABELS) as [ConsumptionEventType, string][]
).map(([value, label]) => ({ value, label }));

export function RecordConsumptionDialog({
  item,
  orgId,
  open,
  onClose,
  onSuccess,
}: RecordConsumptionDialogProps) {
  const [quantity, setQuantity] = useState("");
  const [eventType, setEventType] = useState<ConsumptionEventType>("consumption");
  const [notes, setNotes] = useState("");
  const [validationError, setValidationError] = useState<string | null>(null);

  const mutation = useRecordConsumption(item.id, orgId);

  const currentQty = parseFloat(item.current_quantity);
  const inputQty = parseFloat(quantity);

  // Warn (don't block) if consumption would exceed current stock
  const wouldGoNegative =
    eventType === "consumption" &&
    !isNaN(inputQty) &&
    inputQty > currentQty;

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setValidationError(null);

    const qty = parseFloat(quantity);
    if (isNaN(qty) || qty <= 0) {
      setValidationError("La quantité doit être un nombre positif.");
      return;
    }

    mutation.mutate(
      { quantity: qty.toString(), event_type: eventType, notes: notes || null },
      {
        onSuccess: (res) => {
          onSuccess?.(res.low_stock_alert);
          onClose();
          setQuantity("");
          setNotes("");
          setEventType("consumption");
        },
        onError: (err) => {
          setValidationError(getErrorMessage(err));
        },
      },
    );
  }

  return (
    <DialogRoot open={open} onOpenChange={(o) => !o && onClose()}>
      <DialogContent size="default">
        <DialogHeader>
          <DialogTitle>Enregistrer un événement de stock</DialogTitle>
        </DialogHeader>

        <DialogBody>
          <form id="consume-form" onSubmit={handleSubmit} className="space-y-4">
            {/* Current stock info */}
            <div className="rounded-md bg-neutral-50 px-4 py-3 text-sm text-neutral-700">
              Stock actuel:{" "}
              <strong>
                {formatQuantity(item.current_quantity, item.unit_of_measure)}
              </strong>
            </div>

            {/* Event type */}
            <FormField label="Type d'événement" required>
              <Select
                options={EVENT_TYPE_OPTIONS}
                value={eventType}
                onValueChange={(v) => setEventType(v as ConsumptionEventType)}
              />
            </FormField>

            {/* Quantity */}
            <FormField
              label="Quantité"
              required
              hint={`Toujours positif. Pour un retour, choisissez "Retour".`}
            >
              <input
                type="number"
                inputMode="decimal"
                min="0.001"
                step="any"
                className={cn(
                  "w-full rounded-md border px-3 py-2 text-sm",
                  "border-neutral-300 focus:outline-none focus:ring-2 focus:ring-brand-500",
                  wouldGoNegative && "border-warning focus:ring-warning",
                )}
                value={quantity}
                onChange={(e) => setQuantity(e.target.value)}
                placeholder={`ex: 5 ${item.unit_of_measure}`}
                aria-describedby="qty-hint"
              />
              {wouldGoNegative && (
                <p className="mt-1 flex items-center gap-1 text-xs text-warning-dark" id="qty-hint">
                  <AlertTriangle className="h-3 w-3" aria-hidden />
                  {"Cette quantité dépasse le stock actuel — le serveur refusera l'opération."}
                </p>
              )}
            </FormField>

            {/* Notes */}
            <FormField label="Remarques (optionnel)">
              <Textarea
                rows={2}
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                placeholder="Référence de travail, numéro d'équipement…"
                maxLength={1000}
              />
            </FormField>

            {/* Error */}
            {validationError && (
              <Alert variant="error">{validationError}</Alert>
            )}
          </form>
        </DialogBody>

        <DialogFooter>
          <DialogClose asChild>
            <Button variant="outline" type="button">
              Annuler
            </Button>
          </DialogClose>
          <Button
            type="submit"
            form="consume-form"
            loading={mutation.isPending}
            disabled={!quantity || mutation.isPending}
          >
            Enregistrer
          </Button>
        </DialogFooter>
      </DialogContent>
    </DialogRoot>
  );
}
