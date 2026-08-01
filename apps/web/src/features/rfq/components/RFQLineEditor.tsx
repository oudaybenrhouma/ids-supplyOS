"use client";
/**
 * RFQLineEditor — reusable line item editor for the RFQ creation form.
 *
 * Features:
 *   - Add/remove/reorder line items
 *   - Product search (links to catalogue)
 *   - Free-text fallback for unmatched products
 *   - Quantity + unit + MPN + target price + notes per line
 *   - Client-side validation (qty > 0, description required)
 *
 * Per docs/UI_UX.md: single-page form, not a wizard.
 * This is a controlled component — parent owns the items array.
 */
import { useState, useCallback, useId } from "react";
import { Plus, Trash2, Search, GripVertical, X, Package } from "lucide-react";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { FormField, Textarea } from "@/components/ui/FormField";
import { Select } from "@/components/ui/Select";
import { useProducts } from "@/features/catalogue/hooks/useCatalogueData";
import { useDebounce } from "@/hooks/useDebounce";
import type { ProductPublic } from "@/types/catalogue";

// ------------------------------------------------------------------ //
// Types
// ------------------------------------------------------------------ //

export interface RFQLine {
  /** Client-side key — not sent to API */
  _key: string;
  product_id: string | null;
  product_description: string;
  manufacturer_part_number: string;
  quantity: string;
  unit_of_measure: string;
  target_price: string;
  notes: string;
}

const UNITS = [
  { value: "pcs",  label: "Pièce(s)" },
  { value: "kg",   label: "Kilogramme" },
  { value: "l",    label: "Litre(s)" },
  { value: "m",    label: "Mètre(s)" },
  { value: "m2",   label: "Mètre carré" },
  { value: "m3",   label: "Mètre cube" },
  { value: "box",  label: "Boîte" },
  { value: "roll", label: "Rouleau" },
  { value: "set",  label: "Ensemble" },
  { value: "pair", label: "Paire" },
];

function makeEmptyLine(): RFQLine {
  return {
    _key: `line-${Date.now()}-${Math.random()}`,
    product_id: null,
    product_description: "",
    manufacturer_part_number: "",
    quantity: "1",
    unit_of_measure: "pcs",
    target_price: "",
    notes: "",
  };
}

// ------------------------------------------------------------------ //
// Product search popover
// ------------------------------------------------------------------ //

interface ProductSearchProps {
  value: string;
  onChange: (desc: string, productId: string | null) => void;
  onClose: () => void;
}

function ProductSearch({ value, onChange, onClose }: ProductSearchProps) {
  const [q, setQ] = useState(value);
  const debouncedQ = useDebounce(q, 350);
  const { data } = useProducts({ q: debouncedQ, page_size: 8 });
  const products = data?.items ?? [];

  const handleSelect = (p: ProductPublic) => {
    onChange(p.name, p.id);
    onClose();
  };

  const handleFreeText = () => {
    onChange(q, null);
    onClose();
  };

  return (
    <div className="absolute left-0 top-full z-50 mt-1 w-full min-w-[320px] rounded-lg border border-neutral-200 bg-white shadow-modal">
      <div className="p-2 border-b border-neutral-100">
        <Input
          autoFocus
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="Rechercher dans le catalogue…"
          prefixIcon={<Search className="h-4 w-4" />}
        />
      </div>
      <div className="max-h-60 overflow-y-auto py-1">
        {products.length === 0 && debouncedQ.length > 1 && (
          <div className="px-3 py-2 text-sm text-neutral-500">
            Aucun résultat dans le catalogue.
          </div>
        )}
        {products.map((p) => (
          <button
            key={p.id}
            type="button"
            onClick={() => handleSelect(p)}
            className="flex w-full items-start gap-2 px-3 py-2 text-left hover:bg-brand-50 transition-colors"
          >
            <Package className="h-4 w-4 mt-0.5 text-neutral-400 flex-shrink-0" aria-hidden />
            <div className="min-w-0">
              <p className="text-sm font-medium text-neutral-900 truncate">{p.name}</p>
              <p className="text-xs text-neutral-500">{p.sku}</p>
            </div>
          </button>
        ))}
      </div>
      {q.length > 0 && (
        <div className="border-t border-neutral-100 p-2">
          <button
            type="button"
            onClick={handleFreeText}
            className="w-full rounded px-3 py-1.5 text-left text-sm text-brand-600 hover:bg-brand-50 transition-colors"
          >
            + Utiliser &quot;{q}&quot; comme description libre
          </button>
        </div>
      )}
    </div>
  );
}

// ------------------------------------------------------------------ //
// Single line row
// ------------------------------------------------------------------ //

interface LineRowProps {
  line: RFQLine;
  index: number;
  showErrors: boolean;
  onChange: (updated: RFQLine) => void;
  onRemove: () => void;
  canRemove: boolean;
}

function LineRow({ line, index, showErrors, onChange, onRemove, canRemove }: LineRowProps) {
  const [showSearch, setShowSearch] = useState(false);
  const descError = showErrors && !line.product_description.trim();
  const qtyError  = showErrors && (parseFloat(line.quantity) <= 0 || line.quantity === "");

  const update = (patch: Partial<RFQLine>) => onChange({ ...line, ...patch });

  return (
    <div className={cn(
      "rounded-lg border p-4 transition-colors",
      descError || qtyError ? "border-error bg-error-light/30" : "border-neutral-200 bg-white",
    )}>
      {/* Line header */}
      <div className="flex items-center gap-2 mb-3">
        <GripVertical className="h-4 w-4 text-neutral-300 flex-shrink-0" aria-hidden />
        <span className="text-xs font-semibold text-neutral-500 flex-shrink-0 w-16">
          Article {index + 1}
        </span>
        {line.product_id && (
          <span className="inline-flex items-center gap-1 rounded-full bg-brand-100 px-2 py-0.5 text-[10px] text-brand-700">
            <Package className="h-3 w-3" aria-hidden />
            Catalogue
          </span>
        )}
        <div className="flex-1" />
        {canRemove && (
          <Button
            type="button"
            variant="ghost"
            size="icon-sm"
            onClick={onRemove}
            aria-label={`Supprimer l'article ${index + 1}`}
          >
            <Trash2 className="h-3.5 w-3.5 text-neutral-400 hover:text-error" aria-hidden />
          </Button>
        )}
      </div>

      {/* Description + product search */}
      <div className="relative mb-3">
        <FormField
          label="Description du produit"
          error={descError ? "La description est requise" : undefined}
          required
        >
          <div className="flex gap-2">
            <Input
              value={line.product_description}
              onChange={(e) => update({ product_description: e.target.value, product_id: null })}
              placeholder="Ex: Casque de sécurité EN 397 classe A, blanc"
              error={descError}
              className="flex-1"
            />
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() => setShowSearch((s) => !s)}
              aria-label="Rechercher dans le catalogue"
            >
              <Search className="h-4 w-4" aria-hidden />
              <span className="hidden sm:inline ml-1">Catalogue</span>
            </Button>
          </div>
        </FormField>
        {showSearch && (
          <ProductSearch
            value={line.product_description}
            onChange={(desc, pid) => update({ product_description: desc, product_id: pid })}
            onClose={() => setShowSearch(false)}
          />
        )}
      </div>

      {/* Quantity + unit + MPN */}
      <div className="grid gap-3 sm:grid-cols-3">
        <FormField
          label="Quantité"
          error={qtyError ? "Quantité > 0 requise" : undefined}
          required
        >
          <Input
            type="number"
            min="0.0001"
            step="any"
            value={line.quantity}
            onChange={(e) => update({ quantity: e.target.value })}
            placeholder="1"
            error={qtyError}
            inputMode="decimal"
          />
        </FormField>
        <FormField label="Unité">
          <Select
            value={line.unit_of_measure}
            onValueChange={(v) => update({ unit_of_measure: v })}
            options={UNITS}
          />
        </FormField>
        <FormField label="Référence fabricant">
          <Input
            value={line.manufacturer_part_number}
            onChange={(e) => update({ manufacturer_part_number: e.target.value })}
            placeholder="MPN optionnel"
          />
        </FormField>
      </div>

      {/* Target price + notes */}
      <div className="grid gap-3 sm:grid-cols-2 mt-3">
        <FormField label="Prix cible (optionnel)" hint="Budget par unité">
          <Input
            type="number"
            min="0"
            step="any"
            value={line.target_price}
            onChange={(e) => update({ target_price: e.target.value })}
            placeholder="0.00"
            inputMode="decimal"
          />
        </FormField>
        <FormField label="Notes">
          <Input
            value={line.notes}
            onChange={(e) => update({ notes: e.target.value })}
            placeholder="Spécifications supplémentaires, urgence…"
          />
        </FormField>
      </div>
    </div>
  );
}

// ------------------------------------------------------------------ //
// Main editor
// ------------------------------------------------------------------ //

interface RFQLineEditorProps {
  lines: RFQLine[];
  onChange: (lines: RFQLine[]) => void;
  showErrors?: boolean;
  maxLines?: number;
}

export function RFQLineEditor({
  lines,
  onChange,
  showErrors = false,
  maxLines = 30,
}: RFQLineEditorProps) {
  const addLine = useCallback(() => {
    onChange([...lines, makeEmptyLine()]);
  }, [lines, onChange]);

  const removeLine = useCallback(
    (key: string) => onChange(lines.filter((l) => l._key !== key)),
    [lines, onChange],
  );

  const updateLine = useCallback(
    (key: string, updated: RFQLine) =>
      onChange(lines.map((l) => (l._key === key ? updated : l))),
    [lines, onChange],
  );

  return (
    <div className="space-y-3">
      {/* Line rows */}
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

      {/* Add line button */}
      {lines.length < maxLines && (
        <Button
          type="button"
          variant="outline"
          size="sm"
          onClick={addLine}
          className="w-full border-dashed"
        >
          <Plus className="h-4 w-4" aria-hidden />
          Ajouter un article
        </Button>
      )}

      {/* Error: at least 1 line required */}
      {showErrors && lines.length === 0 && (
        <p className="text-xs text-error" role="alert">
          Au moins un article est requis pour soumettre la demande.
        </p>
      )}

      <p className="text-xs text-neutral-500">
        {lines.length}/{maxLines} articles · Tous les articles peuvent être modifiés avant soumission.
      </p>
    </div>
  );
}

export { makeEmptyLine };
