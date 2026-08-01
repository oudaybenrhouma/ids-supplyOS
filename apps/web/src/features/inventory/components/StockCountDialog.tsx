"use client";
/**
 * StockCountDialog — physical stock count update dialog.
 * Sets the exact current quantity to the physically counted value.
 * Mobile-friendly: large numeric input, no negative values allowed.
 *
 * Permissions: requires INVENTORY_MANAGE.
 */
import { useState } from "react";
import { ClipboardCheck } from "lucide-react";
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
import { Alert } from "@/components/ui/Alert";
import { useRecordStockCount } from "../hooks/useInventoryData";
import { getErrorMessage } from "@/lib/api/client";
import type { InventoryItem } from "@/types/inventory";

interface StockCountDialogProps {
  item: InventoryItem;
  orgId: string;
  open: boolean;
  onClose: () => void;
  onSuccess?: () => void;
}

export function StockCountDialog({
  item,
  orgId,
  open,
  onClose,
  onSuccess,
}: StockCountDialogProps) {
  const [newQty, setNewQty] = useState("");
  const [notes, setNotes] = useState("");
  const [error, setError] = useState<string | null>(null);

  const mutation = useRecordStockCount(item.id, orgId);
  const inputQty = parseFloat(newQty);
  const delta =
    !isNaN(inputQty) ? inputQty - parseFloat(item.current_quantity) : null;

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);

    if (isNaN(inputQty) || inputQty < 0) {
      setError("La quantité doit être ≥ 0.");
      return;
    }

    mutation.mutate(
      { new_quantity: inputQty.toString(), notes: notes || null },
      {
        onSuccess: () => {
          onSuccess?.();
          onClose();
          setNewQty("");
          setNotes("");
        },
        onError: (err) => setError(getErrorMessage(err)),
      },
    );
  }

  return (
    <DialogRoot open={open} onOpenChange={(o) => !o && onClose()}>
      <DialogContent size="default">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <ClipboardCheck className="h-5 w-5 text-brand-600" aria-hidden />
            Comptage physique
          </DialogTitle>
        </DialogHeader>

        <DialogBody>
          <form id="count-form" onSubmit={handleSubmit} className="space-y-4">
            {/* Current qty info */}
            <div className="rounded-md bg-neutral-50 px-4 py-3 text-sm">
              <div className="flex justify-between">
                <span className="text-neutral-500">Stock système actuel</span>
                <span className="font-semibold text-neutral-900">
                  {formatQuantity(item.current_quantity, item.unit_of_measure)}
                </span>
              </div>
            </div>

            {/* New qty */}
            <FormField
              label="Quantité comptée"
              required
              hint="Saisissez la quantité réellement présente sur site."
            >
              {/* Large touch-friendly input for mobile use */}
              <input
                type="number"
                inputMode="decimal"
                min="0"
                step="any"
                className="w-full rounded-md border border-neutral-300 px-4 py-3 text-2xl font-bold text-center focus:outline-none focus:ring-2 focus:ring-brand-500"
                value={newQty}
                onChange={(e) => setNewQty(e.target.value)}
                placeholder="0"
                autoFocus
              />
              {delta !== null && (
                <p className="mt-1 text-center text-xs text-neutral-500">
                  Delta:{" "}
                  <span
                    className={
                      delta > 0
                        ? "text-success-dark font-medium"
                        : delta < 0
                        ? "text-error font-medium"
                        : "text-neutral-500"
                    }
                  >
                    {delta > 0 ? "+" : ""}
                    {delta.toFixed(2)} {item.unit_of_measure}
                  </span>
                </p>
              )}
            </FormField>

            {/* Notes */}
            <FormField label="Remarques (optionnel)">
              <Textarea
                rows={2}
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                placeholder="Conditions du comptage, anomalies observées…"
                maxLength={1000}
              />
            </FormField>

            {error && <Alert variant="error">{error}</Alert>}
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
            form="count-form"
            loading={mutation.isPending}
            disabled={newQty === "" || mutation.isPending}
          >
            Valider le comptage
          </Button>
        </DialogFooter>
      </DialogContent>
    </DialogRoot>
  );
}
