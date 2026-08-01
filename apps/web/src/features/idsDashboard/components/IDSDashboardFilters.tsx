"use client";
/**
 * IDSDashboardFilters — date range + reset controls for the IDS dashboard.
 * Outputs from_date / to_date via onChange callback.
 * No customer/industry/sales-owner filters yet — those require backend support.
 */
import { useState } from "react";
import { Calendar, X } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { FormField } from "@/components/ui/FormField";
import { Input } from "@/components/ui/Input";

interface FilterValues {
  from_date: string;
  to_date: string;
}

interface IDSDashboardFiltersProps {
  values: FilterValues;
  onChange: (values: FilterValues) => void;
  className?: string;
}

// Quick preset helpers
function getPreset(preset: "7d" | "30d" | "90d" | "ytd"): FilterValues {
  const today = new Date();
  const toISO = (d: Date) => d.toISOString().slice(0, 10);
  const subtractDays = (d: Date, n: number) => {
    const r = new Date(d);
    r.setDate(r.getDate() - n);
    return r;
  };

  const to_date = toISO(today);
  switch (preset) {
    case "7d":  return { from_date: toISO(subtractDays(today, 7)),  to_date };
    case "30d": return { from_date: toISO(subtractDays(today, 30)), to_date };
    case "90d": return { from_date: toISO(subtractDays(today, 90)), to_date };
    case "ytd": {
      const ytd = new Date(today.getFullYear(), 0, 1);
      return { from_date: toISO(ytd), to_date };
    }
  }
}

export function IDSDashboardFilters({
  values,
  onChange,
  className,
}: IDSDashboardFiltersProps) {
  const hasFilter = values.from_date || values.to_date;

  return (
    <div className={className}>
      <div className="flex flex-wrap items-end gap-3">
        {/* Date range */}
        <FormField label="Du" className="min-w-[140px]">
          <Input
            type="date"
            value={values.from_date}
            onChange={(e) => onChange({ ...values, from_date: e.target.value })}
            max={values.to_date || undefined}
          />
        </FormField>

        <FormField label="Au" className="min-w-[140px]">
          <Input
            type="date"
            value={values.to_date}
            onChange={(e) => onChange({ ...values, to_date: e.target.value })}
            min={values.from_date || undefined}
          />
        </FormField>

        {/* Presets */}
        <div className="flex gap-1 pb-0.5">
          {(["7d", "30d", "90d", "ytd"] as const).map((p) => (
            <Button
              key={p}
              variant="outline"
              size="sm"
              onClick={() => onChange(getPreset(p))}
              className="text-xs px-2 h-9"
            >
              {p === "ytd" ? "Année" : p}
            </Button>
          ))}
        </div>

        {/* Clear */}
        {hasFilter && (
          <Button
            variant="ghost"
            size="sm"
            onClick={() => onChange({ from_date: "", to_date: "" })}
            className="pb-0.5 h-9 text-neutral-500"
          >
            <X className="h-3.5 w-3.5 mr-1" aria-hidden />
            Réinitialiser
          </Button>
        )}
      </div>

      {/* Active filter indicator */}
      {hasFilter && (
        <p className="mt-1 text-xs text-neutral-500">
          <Calendar className="inline h-3 w-3 mr-1 align-middle" aria-hidden />
          Période:{" "}
          {values.from_date && <span>{values.from_date}</span>}
          {values.from_date && values.to_date && " → "}
          {values.to_date && <span>{values.to_date}</span>}
        </p>
      )}
    </div>
  );
}
