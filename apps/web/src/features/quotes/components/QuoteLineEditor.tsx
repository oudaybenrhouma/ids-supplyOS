"use client";
/**
 * QuoteLineEditor — IDS internal line item editor for quote builder.
 * Supports: unit_price, discount, unit_cost (🔴 internal), notes, product search.
 * All 🔴 internal fields are in a visually-distinct section.
 *
 * Customer users never see this component — it's only rendered in admin pages.
 */
import { useState, useCallback } from "react";
import { Plus, Trash2, GripVertical } from "lucide-react";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { FormField } from "@/components/ui/FormField";
import { Select } from "@/components/ui/Select";
import type { QuoteLineInput } from "@/types/quote";

const UNITS = [
  { value: "pcs", label: "Pièce(s)" },
  { value: "kg",  label: "Kilogramme" },
  { value: "l",   label: "Litre(s)" },
  { value: "m",   label: "Mètre(s)" },
  { value: "m2",  label: "Mètre carré" },
  { value: "m3",  label: "Mètre cube" },
  { value: "box", label: "Boîte" },
  { value: "set", label: "Ensemble" },
];

export interface QuoteLine extends QuoteLineInput {
  _key: string;
}

function makeEmptyLine(): QuoteLine {
  return {
    _key: `ql-${Date.now()}-${Math.random()}`,
    product_description: "",
    quantity: "1",
    unit_price: "0",
    unit_of_measure: "pcs",
    discount_pct: "0",
    notes: null,
    unit_cost: null,
    line_margin: null,
    sort_order: 0,
  };
}

// ------------------------------------------------------------------ //
// Single line row
// ------------------------------------------------------------------ //

interface LineRowProps {
  line: QuoteLine;
  index: number;
  showErrors: boolean;
  onChange: (updated: QuoteLine) => void;
  onRemove: () => void;
  canRemove: boolean;
}

function LineRow({ line, index, showErrors, onChange, onRemove, canRemove }: LineRowProps) {
  const update = (patch: Partial<QuoteLine>) => onChange({ ...line, ...patch });
  const descError = showErrors && !line.product_description.trim();
  const priceError = showErrors && parseFloat(line.unit_price) < 0;

  return (
    <div
      className={cn(
        "rounded-lg border p-4 space-y-3",
        descError ? "border-error bg-error-light/20" : "border-neutral-200 bg-white",
      )}
    >
      <div className="flex items-center gap-2">
        <GripVertical className="h-4 w-4 text-neutral-300 flex-shrink-0" aria-hidden />
        <span className="text-xs font-semibold text-neutral-500">Ligne {index + 1}</span>
        <div className="flex-1" />
        {canRemove && (
          <Button
            type="button"
            variant="ghost"
            size="icon-sm"
            onClick={onRemove}
            aria-label={`Supprimer la ligne ${index + 1}`}
          >
            <Trash2 className="h-3.5 w-3.5 text-neutral-400 hover:text-error" aria-hidden />
          </Button>
        )}
      </div>

      <FormField
        label="Désignation"
        error={descError ? "La désignation est requise" : undefined}
        required
      >
        <Input
          value={line.product_description}
          onChange={(e) => update({ product_description: e.target.value })}
          placeholder="Description du produit ou service"
          error={descError}
        />
      </FormField>

      <div className="grid gap-3 sm:grid-cols-4">
        <FormField label="Quantité" required>
          <Input
            type="number"
            min="0.0001"
            step="any"
            value={line.quantity}
            onChange={(e) => update({ quantity: e.target.value })}
            inputMode="decimal"
          />
        </FormField>
        <FormField label="Unité">
          <Select
            value={line.unit_of_measure ?? "pcs"}
            onValueChange={(v) => update({ unit_of_measure: v })}
            options={UNITS}
          />
        </FormField>
        <FormField
          label="Prix unitaire HT"
          error={priceError ? "Prix invalide" : undefined}
          required
        >
          <Input
            type="number"
            min="0"
            step="any"
            value={line.unit_price}
            onChange={(e) => update({ unit_price: e.target.value })}
            inputMode="decimal"
          />
        </FormField>
        <FormField label="Remise (%)" hint="0–100">
          <Input
            type="number"
            min="0"
            max="100"
            step="0.1"
            value={parseFloat(line.discount_pct ?? "0") * 100}
            onChange={(e) =>
              update({ discount_pct: String(parseFloat(e.target.value) / 100) })
            }
            inputMode="decimal"
          />
        </FormField>
      </div>

      {/* 🔴 IDS internal fields */}
      <div className="rounded border border-orange-200 bg-orange-50 p-3">
        <p className="mb-2 text-[10px] font-semibold uppercase tracking-wider text-orange-700">
          🔴 Interne IDS — non visible du client
        </p>
        <div className="grid gap-3 sm:grid-cols-2">
          <FormField label="Coût unitaire" hint="Prix de revient (interne)">
            <Input
              type="number"
              min="0"
              step="any"
              value={line.unit_cost ?? ""}
              onChange={(e) => update({ unit_cost: e.target.value || null })}
              inputMode="decimal"
              placeholder="0.00"
            />
          </FormField>
          <FormField label="Marge ligne">
            <Input
              value={computeMargin(line)}
              readOnly
              className="bg-orange-50 text-orange-800 font-mono"
              placeholder="—"
            />
          </FormField>
        </div>
      </div>

      <FormField label="Notes (visibles du client)">
        <Input
          value={line.notes ?? ""}
          onChange={(e) => update({ notes: e.target.value || null })}
          placeholder="Spécifications, conditionnement…"
        />
      </FormField>
    </div>
  );
}

function computeMargin(line: QuoteLine): string {
  if (!line.unit_cost || !line.unit_price) return "—";
  const cost  = parseFloat(line.unit_cost);
  const price = parseFloat(line.unit_price);
  if (price === 0) return "—";
  const margin = ((price - cost) / price) * 100;
  return `${margin.toFixed(1)} %`;
}

// ------------------------------------------------------------------ //
// Editor
// ------------------------------------------------------------------ //

interface QuoteLineEditorProps {
  lines: QuoteLine[];
  onChange: (lines: QuoteLine[]) => void;
  showErrors?: boolean;
}

export function QuoteLineEditor({ lines, onChange, showErrors = false }: QuoteLineEditorProps) {
  const addLine = useCallback(
    () => onChange([...lines, makeEmptyLine()]),
    [lines, onChange],
  );
  const removeLine = useCallback(
    (key: string) => onChange(lines.filter((l) => l._key !== key)),
    [lines, onChange],
  );
  const updateLine = useCallback(
    (key: string, updated: QuoteLine) =>
      onChange(lines.map((l) => (l._key === key ? updated : l))),
    [lines, onChange],
  );

  return (
    <div className="space-y-3">
      {lines.map((line, i) => (
        <LineRow
          key={line._key}
          line={line}
          index={i}
          showErrors={showErrors}
          onChange={(u) => updateLine(line._key, u)}
          onRemove={() => removeLine(line._key)}
          canRemove={lines.length > 1}
        />
      ))}
      <Button
        type="button"
        variant="outline"
        size="sm"
        onClick={addLine}
        className="w-full border-dashed"
      >
        <Plus className="h-4 w-4" aria-hidden />
        Ajouter une ligne
      </Button>
      <p className="text-xs text-neutral-500">{lines.length} ligne(s)</p>
    </div>
  );
}

export { makeEmptyLine };
