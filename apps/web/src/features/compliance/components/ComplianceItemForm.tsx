"use client";
/**
 * ComplianceItemForm — create/edit a compliance item.
 * Zod validation mirrors backend constraints.
 */
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Save, X } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { FormField, Textarea } from "@/components/ui/FormField";
import { Select } from "@/components/ui/Select";
import { SectionTitle } from "@/components/ui/PageHeader";
import { ErrorAlert } from "@/components/ui/Alert";
import { getErrorMessage } from "@/lib/api/client";
import type {
  ComplianceItem,
  CreateComplianceItemPayload,
  UpdateComplianceItemPayload,
} from "@/types/compliance";
import { COMPLIANCE_STATUS_LABELS } from "@/types/compliance";
import { useState } from "react";

// ------------------------------------------------------------------ //
// Zod schema
// ------------------------------------------------------------------ //

const schema = z.object({
  title: z.string().min(2, "Le titre doit contenir au moins 2 caractères").max(500),
  requirement_type: z.string().min(1, "Le type est requis").max(100),
  category: z.string().max(100).optional().or(z.literal("")),
  reference_number: z.string().max(200).optional().or(z.literal("")),
  issuing_body: z.string().max(300).optional().or(z.literal("")),
  standard: z.string().max(200).optional().or(z.literal("")),
  description: z.string().max(5000).optional(),
  issued_date: z.string().optional().or(z.literal("")),
  expiry_date: z.string().optional().or(z.literal("")),
  renewal_frequency_days: z.coerce.number().int().min(1).optional(),
  renewal_reminder_days: z.coerce.number().int().min(1).max(365).default(30),
  status: z.string().optional(),
  notes: z.string().max(5000).optional(),
});

type FormValues = z.infer<typeof schema>;

// ------------------------------------------------------------------ //
// Requirement type options
// ------------------------------------------------------------------ //

const REQUIREMENT_TYPES = [
  { value: "safety_inspection",    label: "Inspection sécurité" },
  { value: "calibration",          label: "Calibration" },
  { value: "fire_extinguisher",    label: "Extincteur incendie" },
  { value: "atex_certification",   label: "Certification ATEX" },
  { value: "pressure_vessel_test", label: "Test vase sous pression" },
  { value: "iso_certification",    label: "Certification ISO" },
  { value: "ce_marking",           label: "Marquage CE" },
  { value: "electrical_check",     label: "Contrôle électrique" },
  { value: "environmental",        label: "Environnemental" },
  { value: "other",                label: "Autre" },
];

// ------------------------------------------------------------------ //
// Helpers
// ------------------------------------------------------------------ //

function toFormValues(item: ComplianceItem): FormValues {
  return {
    title:                  item.title,
    requirement_type:       item.requirement_type,
    category:               item.category ?? "",
    reference_number:       item.reference_number ?? "",
    issuing_body:           item.issuing_body ?? "",
    standard:               item.standard ?? "",
    description:            item.description ?? "",
    issued_date:            item.issued_date ?? "",
    expiry_date:            item.expiry_date ?? "",
    renewal_frequency_days: item.renewal_frequency_days ?? undefined,
    renewal_reminder_days:  item.renewal_reminder_days ?? 30,
    status:                 item.status,
    notes:                  item.notes ?? "",
  };
}

function toCreatePayload(values: FormValues, orgId: string): CreateComplianceItemPayload {
  return {
    organization_id:       orgId,
    title:                 values.title,
    requirement_type:      values.requirement_type,
    category:              values.category || null,
    reference_number:      values.reference_number || null,
    issuing_body:          values.issuing_body || null,
    standard:              values.standard || null,
    description:           values.description || null,
    issued_date:           values.issued_date || null,
    expiry_date:           values.expiry_date || null,
    renewal_frequency_days: values.renewal_frequency_days ?? null,
    renewal_reminder_days:  values.renewal_reminder_days,
    notes:                 values.notes || null,
  };
}

function toUpdatePayload(values: FormValues): UpdateComplianceItemPayload {
  return {
    title:                 values.title,
    requirement_type:      values.requirement_type,
    category:              values.category || null,
    reference_number:      values.reference_number || null,
    issuing_body:          values.issuing_body || null,
    standard:              values.standard || null,
    description:           values.description || null,
    issued_date:           values.issued_date || null,
    expiry_date:           values.expiry_date || null,
    renewal_frequency_days: values.renewal_frequency_days ?? null,
    renewal_reminder_days:  values.renewal_reminder_days,
    status:                values.status,
    notes:                 values.notes || null,
  };
}

// ------------------------------------------------------------------ //
// Component
// ------------------------------------------------------------------ //

interface ComplianceItemFormProps {
  item?: ComplianceItem | null;
  orgId: string;
  onSubmit: (
    payload: CreateComplianceItemPayload | UpdateComplianceItemPayload,
  ) => Promise<void>;
  onCancel?: () => void;
}

export function ComplianceItemForm({
  item,
  orgId,
  onSubmit,
  onCancel,
}: ComplianceItemFormProps) {
  const isEditMode = !!item;
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    watch,
    setValue,
    formState: { errors, isSubmitting, isDirty },
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: item
      ? toFormValues(item)
      : {
          title: "",
          requirement_type: "",
          renewal_reminder_days: 30,
          status: "active",
        },
  });

  const handleFormSubmit = async (values: FormValues) => {
    setServerError(null);
    try {
      if (isEditMode) {
        await onSubmit(toUpdatePayload(values));
      } else {
        await onSubmit(toCreatePayload(values, orgId));
      }
    } catch (err) {
      setServerError(getErrorMessage(err));
    }
  };

  const statusOptions = Object.entries(COMPLIANCE_STATUS_LABELS).map(([v, l]) => ({
    value: v,
    label: l,
  }));

  return (
    <form onSubmit={handleSubmit(handleFormSubmit)} noValidate className="space-y-5">
      {serverError && <ErrorAlert>{serverError}</ErrorAlert>}

      {/* ── Basic info ── */}
      <div className="card p-5 space-y-4">
        <SectionTitle>Informations</SectionTitle>

        <FormField label="Titre" error={errors.title?.message} required>
          <Input
            placeholder="Ex: Inspection chaudière annuelle B-101"
            {...register("title")}
            error={!!errors.title}
          />
        </FormField>

        <div className="grid gap-4 sm:grid-cols-2">
          <FormField label="Type d'exigence" error={errors.requirement_type?.message} required>
            <Select
              value={watch("requirement_type") ?? ""}
              onValueChange={(v) => setValue("requirement_type", v, { shouldDirty: true })}
              options={[{ value: "", label: "Sélectionner…" }, ...REQUIREMENT_TYPES]}
            />
          </FormField>
          <FormField label="Catégorie">
            <Input placeholder="HSE, Électrique, Environnemental…" {...register("category")} />
          </FormField>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <FormField label="Référence">
            <Input placeholder="REF-2026-001" {...register("reference_number")} />
          </FormField>
          <FormField label="Organisme émetteur">
            <Input placeholder="Bureau Veritas, TÜV…" {...register("issuing_body")} />
          </FormField>
        </div>

        <FormField label="Norme / Standard">
          <Input placeholder="ISO 9001:2015, ATEX, CE…" {...register("standard")} />
        </FormField>

        <FormField label="Description">
          <Textarea
            placeholder="Description détaillée de l'exigence de conformité…"
            minRows={3}
            {...register("description")}
          />
        </FormField>
      </div>

      {/* ── Dates ── */}
      <div className="card p-5 space-y-4">
        <SectionTitle>Dates & Renouvellement</SectionTitle>

        <div className="grid gap-4 sm:grid-cols-2">
          <FormField label="Date d'émission">
            <Input type="date" {...register("issued_date")} />
          </FormField>
          <FormField label="Date d'expiration">
            <Input type="date" {...register("expiry_date")} />
          </FormField>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <FormField label="Fréquence de renouvellement (jours)" hint="Ex: 365 = annuel">
            <Input
              type="number"
              min="1"
              placeholder="365"
              {...register("renewal_frequency_days")}
            />
          </FormField>
          <FormField label="Rappel avant expiration (jours)" required>
            <Input
              type="number"
              min="1"
              max="365"
              {...register("renewal_reminder_days")}
            />
          </FormField>
        </div>
      </div>

      {/* ── Status (edit only) ── */}
      {isEditMode && (
        <div className="card p-5 space-y-4">
          <SectionTitle>Statut</SectionTitle>
          <FormField label="Statut" required>
            <Select
              value={watch("status") ?? "active"}
              onValueChange={(v) => setValue("status", v, { shouldDirty: true })}
              options={statusOptions}
            />
          </FormField>
        </div>
      )}

      {/* ── Notes ── */}
      <div className="card p-5">
        <FormField label="Notes">
          <Textarea
            placeholder="Notes internes ou commentaires…"
            minRows={2}
            {...register("notes")}
          />
        </FormField>
      </div>

      {/* Actions */}
      <div className="flex flex-wrap gap-3">
        <Button
          type="submit"
          variant="primary"
          loading={isSubmitting}
          loadingText={isEditMode ? "Enregistrement…" : "Création…"}
          disabled={isEditMode && !isDirty}
        >
          <Save className="h-4 w-4" aria-hidden />
          {isEditMode ? "Enregistrer" : "Créer l'élément"}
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
