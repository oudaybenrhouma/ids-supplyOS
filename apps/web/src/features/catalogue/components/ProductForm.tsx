"use client";
/**
 * ProductForm — create / edit product form (IDS admin/internal only).
 * Zod validation mirrors backend constraints.
 * Internal fields (cost_price, supplier_id, etc.) rendered only for IDS users.
 *
 * Security: form never rendered for customer users (gated at page level).
 * 🔴 Internal fields are visually separated in a "Section Interne" card.
 */
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Save, Archive, X } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { FormField, Textarea, Switch } from "@/components/ui/FormField";
import { Select } from "@/components/ui/Select";
import { SectionTitle, Divider } from "@/components/ui/PageHeader";
import { ErrorAlert, WarningAlert } from "@/components/ui/Alert";
import { getErrorMessage } from "@/lib/api/client";
import type { Category, Brand, ProductPublic, ProductInternal, CreateProductPayload } from "@/types/catalogue";
import { PRODUCT_STATUS_LABELS, PRODUCT_VISIBILITY_LABELS } from "@/types/catalogue";
import { useState } from "react";

// ------------------------------------------------------------------ //
// Zod schema
// ------------------------------------------------------------------ //

const productSchema = z.object({
  sku: z.string().min(1, "Le SKU est requis").max(100),
  name: z.string().min(1, "Le nom est requis").max(500),
  short_description: z.string().max(1000).optional().or(z.literal("")),
  description: z.string().optional(),
  category_id: z.string().optional(),
  brand_id: z.string().optional(),
  manufacturer_part_number: z.string().max(200).optional().or(z.literal("")),
  status: z.enum(["draft", "active", "archived"]).default("draft"),
  visibility: z
    .enum(["internal_only", "customer_visible", "public"])
    .default("internal_only"),
  list_price: z.string().regex(/^\d*\.?\d*$/, "Prix invalide").optional().or(z.literal("")),
  currency: z.string().length(3).default("TND"),
  is_quote_based: z.boolean().default(true),
  unit_of_measure: z.string().max(30).default("pcs"),
  min_order_quantity: z.string().optional().or(z.literal("")),
  weight_kg: z.string().optional().or(z.literal("")),
  tags: z.string().optional(), // comma-separated → parsed to array
  primary_image_url: z.string().url("URL invalide").optional().or(z.literal("")),
  // 🔴 Internal
  cost_price: z.string().optional().or(z.literal("")),
  supplier_id: z.string().max(100).optional().or(z.literal("")),
  supplier_sku: z.string().max(200).optional().or(z.literal("")),
  lead_time_days: z.coerce.number().int().min(0).optional(),
});

type ProductFormValues = z.infer<typeof productSchema>;

// ------------------------------------------------------------------ //
// Helpers
// ------------------------------------------------------------------ //

function toFormValues(product: ProductInternal | ProductPublic): ProductFormValues {
  const p = product as ProductInternal;
  return {
    sku: p.sku,
    name: p.name,
    short_description: p.short_description ?? "",
    description: p.description ?? "",
    category_id: p.category_id ?? "",
    brand_id: p.brand_id ?? "",
    manufacturer_part_number: p.manufacturer_part_number ?? "",
    status: (p.status as "draft" | "active" | "archived") ?? "draft",
    visibility: (p.visibility as "internal_only" | "customer_visible" | "public") ?? "internal_only",
    list_price: p.list_price ?? "",
    currency: p.currency ?? "TND",
    is_quote_based: p.is_quote_based,
    unit_of_measure: p.unit_of_measure ?? "pcs",
    min_order_quantity: p.min_order_quantity ?? "",
    weight_kg: p.weight_kg ?? "",
    tags: p.tags?.join(", ") ?? "",
    primary_image_url: p.primary_image_url ?? "",
    cost_price: p.cost_price ?? "",
    supplier_id: p.supplier_id ?? "",
    supplier_sku: p.supplier_sku ?? "",
    lead_time_days: p.lead_time_days ?? undefined,
  };
}

function toPayload(values: ProductFormValues): CreateProductPayload {
  return {
    sku: values.sku,
    name: values.name,
    short_description: values.short_description || null,
    description: values.description || null,
    category_id: values.category_id || null,
    brand_id: values.brand_id || null,
    manufacturer_part_number: values.manufacturer_part_number || null,
    status: values.status,
    visibility: values.visibility,
    list_price: values.list_price || null,
    currency: values.currency,
    is_quote_based: values.is_quote_based,
    unit_of_measure: values.unit_of_measure,
    min_order_quantity: values.min_order_quantity || null,
    weight_kg: values.weight_kg || null,
    tags: values.tags
      ? values.tags
          .split(",")
          .map((t) => t.trim())
          .filter(Boolean)
      : null,
    primary_image_url: values.primary_image_url || null,
    cost_price: values.cost_price || null,
    supplier_id: values.supplier_id || null,
    supplier_sku: values.supplier_sku || null,
    lead_time_days: values.lead_time_days ?? null,
  };
}

// ------------------------------------------------------------------ //
// Component
// ------------------------------------------------------------------ //

interface ProductFormProps {
  product?: ProductInternal | null;
  categories: Category[];
  brands: Brand[];
  onSubmit: (payload: CreateProductPayload) => Promise<void>;
  onCancel?: () => void;
  isCreating?: boolean;
}

export function ProductForm({
  product,
  categories,
  brands,
  onSubmit,
  onCancel,
  isCreating = false,
}: ProductFormProps) {
  const [serverError, setServerError] = useState<string | null>(null);
  const isEditMode = !!product;

  const {
    register,
    handleSubmit,
    watch,
    setValue,
    formState: { errors, isSubmitting, isDirty },
  } = useForm<ProductFormValues>({
    resolver: zodResolver(productSchema),
    defaultValues: product ? toFormValues(product) : {
      sku: "",
      name: "",
      status: "draft",
      visibility: "internal_only",
      currency: "TND",
      is_quote_based: true,
      unit_of_measure: "pcs",
    },
  });

  const isQuoteBased = watch("is_quote_based");

  const handleFormSubmit = async (values: ProductFormValues) => {
    setServerError(null);
    try {
      await onSubmit(toPayload(values));
    } catch (err) {
      setServerError(getErrorMessage(err));
    }
  };

  const categoryOptions = [
    { value: "", label: "Aucune catégorie" },
    ...categories
      .filter((c) => c.is_active)
      .map((c) => ({ value: c.id, label: c.name })),
  ];

  const brandOptions = [
    { value: "", label: "Aucune marque" },
    ...brands
      .filter((b) => b.is_active)
      .map((b) => ({ value: b.id, label: b.name })),
  ];

  return (
    <form onSubmit={handleSubmit(handleFormSubmit)} noValidate className="space-y-6">
      {serverError && <ErrorAlert>{serverError}</ErrorAlert>}

      {/* ── Section: Informations de base ── */}
      <div className="card p-6 space-y-4">
        <SectionTitle>Informations de base</SectionTitle>

        <div className="grid gap-4 sm:grid-cols-2">
          <FormField label="SKU" error={errors.sku?.message} required>
            <Input
              id="sku"
              placeholder="EPI-CASQUE-001"
              {...register("sku")}
              error={!!errors.sku}
              disabled={isEditMode}
            />
          </FormField>
          <FormField label="Unité de mesure" error={errors.unit_of_measure?.message} required>
            <Input
              id="unit_of_measure"
              placeholder="pcs, kg, m, l…"
              {...register("unit_of_measure")}
              error={!!errors.unit_of_measure}
            />
          </FormField>
        </div>

        <FormField label="Nom du produit" error={errors.name?.message} required>
          <Input
            id="name"
            placeholder="Casque de sécurité EN 397 — classe A"
            {...register("name")}
            error={!!errors.name}
          />
        </FormField>

        <FormField label="Description courte" error={errors.short_description?.message}>
          <Input
            id="short_description"
            placeholder="Résumé en 1 phrase pour les listes et les cartes"
            {...register("short_description")}
          />
        </FormField>

        <FormField label="Description complète" error={errors.description?.message}>
          <Textarea
            id="description"
            placeholder="Description détaillée, applications, normes…"
            minRows={4}
            {...register("description")}
          />
        </FormField>

        <div className="grid gap-4 sm:grid-cols-2">
          <FormField label="Catégorie">
            <Select
              value={watch("category_id") ?? ""}
              onValueChange={(v) => setValue("category_id", v, { shouldDirty: true })}
              options={categoryOptions}
            />
          </FormField>
          <FormField label="Marque">
            <Select
              value={watch("brand_id") ?? ""}
              onValueChange={(v) => setValue("brand_id", v, { shouldDirty: true })}
              options={brandOptions}
            />
          </FormField>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <FormField label="Référence fabricant">
            <Input
              placeholder="MPN du fabricant"
              {...register("manufacturer_part_number")}
            />
          </FormField>
          <FormField label="Tags (séparés par virgule)">
            <Input
              placeholder="epi, sécurité, certifié-ce"
              {...register("tags")}
            />
          </FormField>
        </div>

        <FormField label="URL image principale" error={errors.primary_image_url?.message}>
          <Input
            type="url"
            placeholder="https://…"
            {...register("primary_image_url")}
            error={!!errors.primary_image_url}
          />
        </FormField>
      </div>

      {/* ── Section: Statut & Visibilité ── */}
      <div className="card p-6 space-y-4">
        <SectionTitle>Statut & Visibilité</SectionTitle>

        <div className="grid gap-4 sm:grid-cols-2">
          <FormField label="Statut" required>
            <Select
              value={watch("status")}
              onValueChange={(v) => setValue("status", v as "draft" | "active" | "archived", { shouldDirty: true })}
              options={Object.entries(PRODUCT_STATUS_LABELS).map(([v, l]) => ({ value: v, label: l }))}
            />
          </FormField>
          <FormField label="Visibilité" required>
            <Select
              value={watch("visibility")}
              onValueChange={(v) => setValue("visibility", v as "internal_only" | "customer_visible" | "public", { shouldDirty: true })}
              options={Object.entries(PRODUCT_VISIBILITY_LABELS).map(([v, l]) => ({ value: v, label: l }))}
            />
          </FormField>
        </div>

        {watch("visibility") === "internal_only" && (
          <WarningAlert>
            Visibilité &quot;Interne uniquement&quot; — les clients ne verront pas ce produit dans le catalogue.
          </WarningAlert>
        )}
      </div>

      {/* ── Section: Prix ── */}
      <div className="card p-6 space-y-4">
        <SectionTitle>Prix & Conditions</SectionTitle>

        <Switch
          checked={isQuoteBased}
          onCheckedChange={(v) => setValue("is_quote_based", v, { shouldDirty: true })}
          label="Prix sur devis (pas de prix catalogue affiché)"
        />

        {!isQuoteBased && (
          <div className="grid gap-4 sm:grid-cols-3">
            <FormField label="Prix catalogue HT" error={errors.list_price?.message}>
              <Input
                type="number"
                step="0.0001"
                min="0"
                placeholder="0.0000"
                {...register("list_price")}
                error={!!errors.list_price}
              />
            </FormField>
            <FormField label="Devise" required>
              <Select
                value={watch("currency")}
                onValueChange={(v) => setValue("currency", v, { shouldDirty: true })}
                options={[
                  { value: "TND", label: "TND — Dinar tunisien" },
                  { value: "EUR", label: "EUR — Euro" },
                  { value: "USD", label: "USD — Dollar" },
                ]}
              />
            </FormField>
            <FormField label="Quantité min. commande">
              <Input
                type="number"
                step="0.0001"
                min="0"
                placeholder="1"
                {...register("min_order_quantity")}
              />
            </FormField>
          </div>
        )}

        <FormField label="Poids (kg)">
          <Input
            type="number"
            step="0.0001"
            min="0"
            placeholder="0.000"
            className="max-w-[180px]"
            {...register("weight_kg")}
          />
        </FormField>
      </div>

      {/* ── Section Interne (IDS only) ── */}
      <div className="card border-orange-200 p-6 space-y-4 bg-orange-50">
        <div className="flex items-center gap-2">
          <SectionTitle className="mb-0 text-orange-800">
            🔴 Section Interne IDS — jamais visible aux clients
          </SectionTitle>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <FormField label="Prix de revient (coût)" hint="🔴 Interne uniquement">
            <Input
              type="number"
              step="0.0001"
              min="0"
              placeholder="0.0000"
              {...register("cost_price")}
            />
          </FormField>
          <FormField label="Délai appro. (jours)" hint="🔴 Interne uniquement">
            <Input
              type="number"
              min="0"
              placeholder="30"
              {...register("lead_time_days")}
            />
          </FormField>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <FormField label="ID Fournisseur" hint="🔴 Interne uniquement">
            <Input
              placeholder="SUPPLIER-001"
              {...register("supplier_id")}
            />
          </FormField>
          <FormField label="SKU Fournisseur" hint="🔴 Interne uniquement">
            <Input
              placeholder="SUP-SKU-XYZ"
              {...register("supplier_sku")}
            />
          </FormField>
        </div>
      </div>

      {/* ── Actions ── */}
      <div className="flex flex-wrap items-center gap-3 pt-2">
        <Button
          type="submit"
          variant="primary"
          loading={isSubmitting}
          loadingText={isEditMode ? "Enregistrement…" : "Création…"}
          disabled={!isDirty && isEditMode}
        >
          <Save className="h-4 w-4" aria-hidden />
          {isEditMode ? "Enregistrer" : "Créer le produit"}
        </Button>
        {onCancel && (
          <Button type="button" variant="outline" onClick={onCancel}>
            <X className="h-4 w-4" aria-hidden />
            Annuler
          </Button>
        )}
      </div>
    </form>
  );
}
