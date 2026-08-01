"use client";
/**
 * AddItemForm — add a product to an inventory location.
 * Requires INVENTORY_MANAGE permission.
 * Validates min ≤ max, quantity ≥ 0.
 */
import { useState } from "react";
import { Button } from "@/components/ui/Button";
import { FormField, Textarea } from "@/components/ui/FormField";
import { Input } from "@/components/ui/Input";
import { Alert } from "@/components/ui/Alert";
import { getErrorMessage } from "@/lib/api/client";
import { useAddItem } from "../hooks/useInventoryData";
import type { AddItemPayload, InventoryItem } from "@/types/inventory";

interface AddItemFormProps {
  locationId: string;
  orgId: string;
  onSuccess?: (item: InventoryItem) => void;
  onCancel?: () => void;
}

export function AddItemForm({
  locationId,
  orgId,
  onSuccess,
  onCancel,
}: AddItemFormProps) {
  const [productId, setProductId] = useState("");
  const [minQty, setMinQty] = useState("");
  const [maxQty, setMaxQty] = useState("");
  const [currentQty, setCurrentQty] = useState("0");
  const [reorderPoint, setReorderPoint] = useState("");
  const [reorderQty, setReorderQty] = useState("");
  const [uom, setUom] = useState("pcs");
  const [notes, setNotes] = useState("");
  const [error, setError] = useState<string | null>(null);

  const mutation = useAddItem();

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);

    const min = parseFloat(minQty);
    const max = parseFloat(maxQty);
    const curr = parseFloat(currentQty);

    if (!productId.trim()) {
      setError("L'ID produit est requis.");
      return;
    }
    if (isNaN(min) || min < 0) {
      setError("La quantité minimale doit être ≥ 0.");
      return;
    }
    if (isNaN(max) || max < 0) {
      setError("La quantité maximale doit être ≥ 0.");
      return;
    }
    if (max < min) {
      setError("La quantité maximale doit être ≥ à la quantité minimale.");
      return;
    }
    if (isNaN(curr) || curr < 0) {
      setError("La quantité actuelle doit être ≥ 0.");
      return;
    }

    const data: AddItemPayload = {
      location_id: locationId,
      organization_id: orgId,
      product_id: productId.trim(),
      min_quantity: min.toString(),
      max_quantity: max.toString(),
      current_quantity: curr.toString(),
      unit_of_measure: uom.trim() || "pcs",
      reorder_point: reorderPoint ? parseFloat(reorderPoint).toString() : null,
      reorder_quantity: reorderQty ? parseFloat(reorderQty).toString() : null,
      notes: notes.trim() || null,
    };

    mutation.mutate(data, {
      onSuccess: (item) => onSuccess?.(item),
      onError: (err) => setError(getErrorMessage(err)),
    });
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      {/* Product ID — in V2: replace with product search picker */}
      <FormField
        label="ID Produit"
        required
        hint="Saisissez l'UUID du produit du catalogue."
      >
        <Input
          value={productId}
          onChange={(e) => setProductId(e.target.value)}
          placeholder="xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
          maxLength={36}
          required
        />
      </FormField>

      {/* Min / Max / Current */}
      <div className="grid grid-cols-3 gap-3">
        <FormField label="Qté min" required>
          <Input
            type="number"
            inputMode="decimal"
            min="0"
            step="any"
            value={minQty}
            onChange={(e) => setMinQty(e.target.value)}
            placeholder="0"
          />
        </FormField>
        <FormField label="Qté max" required>
          <Input
            type="number"
            inputMode="decimal"
            min="0"
            step="any"
            value={maxQty}
            onChange={(e) => setMaxQty(e.target.value)}
            placeholder="100"
          />
        </FormField>
        <FormField label="Qté actuelle">
          <Input
            type="number"
            inputMode="decimal"
            min="0"
            step="any"
            value={currentQty}
            onChange={(e) => setCurrentQty(e.target.value)}
            placeholder="0"
          />
        </FormField>
      </div>

      {/* Reorder point / qty */}
      <div className="grid grid-cols-2 gap-3">
        <FormField
          label="Seuil de réappro."
          hint="Déclenche alerte stock faible"
        >
          <Input
            type="number"
            inputMode="decimal"
            min="0"
            step="any"
            value={reorderPoint}
            onChange={(e) => setReorderPoint(e.target.value)}
            placeholder="Optionnel"
          />
        </FormField>
        <FormField label="Qté à réapprovisionner">
          <Input
            type="number"
            inputMode="decimal"
            min="0"
            step="any"
            value={reorderQty}
            onChange={(e) => setReorderQty(e.target.value)}
            placeholder="Optionnel"
          />
        </FormField>
      </div>

      {/* Unit of measure */}
      <FormField label="Unité de mesure">
        <Input
          value={uom}
          onChange={(e) => setUom(e.target.value)}
          placeholder="pcs, kg, L, m…"
          maxLength={30}
        />
      </FormField>

      {/* Notes */}
      <FormField label="Notes">
        <Textarea
          rows={2}
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
          maxLength={2000}
          placeholder="Notes supplémentaires…"
        />
      </FormField>

      {error && <Alert variant="error">{error}</Alert>}

      <div className="flex justify-end gap-3 pt-2">
        {onCancel && (
          <Button type="button" variant="outline" onClick={onCancel}>
            Annuler
          </Button>
        )}
        <Button type="submit" loading={mutation.isPending} disabled={mutation.isPending}>
          {"Ajouter l'article"}
        </Button>
      </div>
    </form>
  );
}
