"use client";
/**
 * NewRFQClient — customer RFQ creation form.
 * Per docs/UI_UX.md §10.3: single-page form (not wizard).
 * Flow: create DRAFT → add items → optionally attach files → submit.
 *
 * Steps handled here:
 *   1. Fill header (subject, site, dates, etc.)
 *   2. Add line items via RFQLineEditor
 *   3. Upload attachments (optional)
 *   4. Submit → backend validates ≥1 item
 */
import { useState, useCallback } from "react";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Send, Save, X, Upload, AlertCircle, Plus } from "lucide-react";
import { useAuth } from "@/lib/auth/auth-context";
import { PageHeader } from "@/components/ui/PageHeader";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { FormField, Textarea } from "@/components/ui/FormField";
import { Select } from "@/components/ui/Select";
import { SectionTitle } from "@/components/ui/PageHeader";
import { Alert, WarningAlert, ErrorAlert } from "@/components/ui/Alert";
import { FileUpload } from "@/components/ui/FileUpload";
import { RFQLineEditor, type RFQLine, makeEmptyLine } from "@/features/rfq/components/RFQLineEditor";
import { useCreateRFQ, useSubmitRFQ, useSites, useAttachRFQDocument } from "@/features/rfq/hooks/useRFQData";
import { useFileUpload } from "@/hooks/useFileUpload";
import { useToast } from "@/hooks/useToast";
import { getErrorMessage } from "@/lib/api/client";

// ------------------------------------------------------------------ //
// Zod schema for header fields
// ------------------------------------------------------------------ //

const rfqHeaderSchema = z.object({
  subject: z.string().min(3, "L'objet doit contenir au moins 3 caractères").max(500),
  site_id: z.string().optional(),
  customer_reference: z.string().max(200).optional().or(z.literal("")),
  description: z.string().max(5000).optional(),
  required_delivery_date: z.string().optional().or(z.literal("")),
  delivery_address: z.string().max(1000).optional(),
  special_requirements: z.string().max(2000).optional(),
});

type RFQHeaderValues = z.infer<typeof rfqHeaderSchema>;

// ------------------------------------------------------------------ //
// Component
// ------------------------------------------------------------------ //

export function NewRFQClient() {
  const router = useRouter();
  const { user } = useAuth();
  const { success, error: toastError } = useToast();
  const orgId = user?.organization_id ?? "";

  const [lines, setLines]                 = useState<RFQLine[]>([makeEmptyLine()]);
  const [showErrors, setShowErrors]       = useState(false);
  const [uploadedFiles, setUploadedFiles] = useState<File[]>([]);
  const [currentFile, setCurrentFile]     = useState<File | null>(null);
  const [submitting, setSubmitting]       = useState(false);
  const [serverError, setServerError]     = useState<string | null>(null);
  const [savedRfqId, setSavedRfqId]       = useState<string | null>(null);

  const createMutation  = useCreateRFQ();
  const submitMutation  = useSubmitRFQ();
  const attachMutation  = useAttachRFQDocument(savedRfqId ?? "");
  const { upload, uploading } = useFileUpload();

  const { data: sitesData } = useSites(orgId);
  const sites = sitesData?.items ?? [];
  const siteOptions = [
    { value: "", label: "Aucun site spécifié" },
    ...sites
      .filter((s) => s.is_active)
      .map((s) => ({ value: s.id, label: s.name })),
  ];

  const {
    register,
    handleSubmit,
    watch,
    setValue,
    formState: { errors, isDirty },
  } = useForm<RFQHeaderValues>({
    resolver: zodResolver(rfqHeaderSchema),
    defaultValues: { subject: "", customer_reference: "", description: "" },
  });

  // Validate lines
  const linesValid = useCallback(() => {
    return (
      lines.length > 0 &&
      lines.every(
        (l) => l.product_description.trim().length > 0 && parseFloat(l.quantity) > 0,
      )
    );
  }, [lines]);

  const handleAddFile = useCallback((file: File) => {
    setCurrentFile(file);
  }, []);

  const handleClearFile = useCallback(() => {
    setCurrentFile(null);
  }, []);

  const handleAddUploadedFile = useCallback(() => {
    if (currentFile) {
      setUploadedFiles((prev) => [...prev, currentFile]);
      setCurrentFile(null);
    }
  }, [currentFile]);

  const handleRemoveFile = (idx: number) => {
    setUploadedFiles((prev) => prev.filter((_, i) => i !== idx));
  };

  // Save as draft (without submitting)
  const handleSaveDraft = handleSubmit(async (values) => {
    setServerError(null);
    try {
      const rfq = await createMutation.mutateAsync({
        ...values,
        organization_id: orgId,
        site_id: values.site_id || undefined,
        customer_reference: values.customer_reference || undefined,
        items: lines
          .filter((l) => l.product_description.trim())
          .map((l, i) => ({
            product_description: l.product_description,
            quantity: l.quantity,
            unit_of_measure: l.unit_of_measure,
            product_id: l.product_id ?? undefined,
            manufacturer_part_number: l.manufacturer_part_number || undefined,
            target_price: l.target_price || undefined,
            notes: l.notes || undefined,
            sort_order: i,
          })),
      });
      setSavedRfqId(rfq.id);
      success("Brouillon sauvegardé", rfq.reference_number);
      router.push(`/rfqs/${rfq.id}`);
    } catch (err) {
      setServerError(getErrorMessage(err));
    }
  });

  // Submit = create draft + upload files + submit
  const handleSubmitRFQ = handleSubmit(async (values) => {
    setShowErrors(true);
    if (!linesValid()) return;
    setServerError(null);
    setSubmitting(true);

    try {
      // Step 1: Create draft RFQ
      const rfq = await createMutation.mutateAsync({
        ...values,
        organization_id: orgId,
        site_id: values.site_id || undefined,
        customer_reference: values.customer_reference || undefined,
        items: lines.map((l, i) => ({
          product_description: l.product_description,
          quantity: l.quantity,
          unit_of_measure: l.unit_of_measure,
          product_id: l.product_id ?? undefined,
          manufacturer_part_number: l.manufacturer_part_number || undefined,
          target_price: l.target_price || undefined,
          notes: l.notes || undefined,
          sort_order: i,
        })),
      });

      // Step 2: Upload attachments (best-effort; RFQ is created even if upload fails)
      const allFiles = [...uploadedFiles, ...(currentFile ? [currentFile] : [])];
      for (const file of allFiles) {
        try {
          const uploaded = await upload(file, {
            documentType: "rfq_document",
            title: file.name,
            rfqId: rfq.id,
          });
          if (uploaded) {
            await rfqApi_attachDoc(rfq.id, uploaded.documentId, file.name, file.size, file.type);
          }
        } catch {
          // Non-fatal — note in UI but continue
          toastError("Pièce jointe", `Impossible d'attacher ${file.name}`);
        }
      }

      // Step 3: Submit
      await submitMutation.mutateAsync(rfq.id);
      success("Demande soumise !", rfq.reference_number);
      router.push(`/rfqs/${rfq.id}`);
    } catch (err) {
      setServerError(getErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  });

  return (
    <div className="max-w-3xl">
      <PageHeader
        title="Nouvelle demande de devis"
        subtitle="Décrivez vos besoins et ajoutez les articles souhaités"
        backHref="/rfqs"
        backLabel="Retour à mes demandes"
      />

      {serverError && <ErrorAlert className="mb-4">{serverError}</ErrorAlert>}

      <form noValidate className="space-y-6">
        {/* ── Section 1: Informations générales ── */}
        <div className="card p-6 space-y-4">
          <SectionTitle>Informations générales</SectionTitle>

          <FormField label="Objet de la demande" error={errors.subject?.message} required>
            <Input
              placeholder="Ex: Équipements de protection individuelle Q3 2026"
              {...register("subject")}
              error={!!errors.subject}
            />
          </FormField>

          <div className="grid gap-4 sm:grid-cols-2">
            <FormField label="Site de livraison">
              <Select
                value={watch("site_id") ?? ""}
                onValueChange={(v) => setValue("site_id", v)}
                options={siteOptions}
              />
            </FormField>
            <FormField label="Référence client (facultatif)">
              <Input
                placeholder="Votre bon de commande interne"
                {...register("customer_reference")}
              />
            </FormField>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <FormField label="Date de livraison souhaitée">
              <Input
                type="date"
                {...register("required_delivery_date")}
                min={new Date().toISOString().split("T")[0]}
              />
            </FormField>
            <FormField label="Adresse de livraison">
              <Input
                placeholder="Si différente de l'adresse du site"
                {...register("delivery_address")}
              />
            </FormField>
          </div>

          <FormField label="Description / contexte">
            <Textarea
              placeholder="Décrivez le contexte de votre demande, les contraintes particulières, les normes requises…"
              minRows={3}
              {...register("description")}
            />
          </FormField>

          <FormField label="Exigences particulières">
            <Textarea
              placeholder="Certifications, normes, délais impératifs…"
              minRows={2}
              {...register("special_requirements")}
            />
          </FormField>
        </div>

        {/* ── Section 2: Articles demandés ── */}
        <div className="card p-6 space-y-4">
          <div className="flex items-center justify-between">
            <SectionTitle className="mb-0">
              Articles demandés
              <span className="ml-2 text-xs font-normal text-neutral-400">
                ({lines.length} article{lines.length > 1 ? "s" : ""})
              </span>
            </SectionTitle>
          </div>

          {showErrors && !linesValid() && (
            <Alert variant="error">
              Vérifiez que tous les articles ont une description et une quantité valide.
            </Alert>
          )}

          <RFQLineEditor
            lines={lines}
            onChange={setLines}
            showErrors={showErrors}
          />
        </div>

        {/* ── Section 3: Pièces jointes ── */}
        <div className="card p-6 space-y-4">
          <SectionTitle>Pièces jointes (facultatif)</SectionTitle>
          <p className="text-xs text-neutral-500">
            Plans, photos, spécifications techniques, SDS — max 25 MB par fichier.
          </p>

          {/* Uploaded files list */}
          {uploadedFiles.length > 0 && (
            <div className="space-y-2">
              {uploadedFiles.map((f, i) => (
                <div
                  key={i}
                  className="flex items-center gap-2 rounded border border-neutral-200 bg-neutral-50 px-3 py-2"
                >
                  <Upload className="h-4 w-4 text-neutral-400 flex-shrink-0" aria-hidden />
                  <span className="flex-1 text-sm text-neutral-700 truncate">{f.name}</span>
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon-sm"
                    onClick={() => handleRemoveFile(i)}
                    aria-label={`Supprimer ${f.name}`}
                  >
                    <X className="h-3.5 w-3.5" aria-hidden />
                  </Button>
                </div>
              ))}
            </div>
          )}

          {/* File upload + add button */}
          <FileUpload
            onFile={handleAddFile}
            currentFile={currentFile}
            onClear={handleClearFile}
            hint="PDF, JPEG, PNG, DOCX jusqu'à 25 MB"
          />
          {currentFile && (
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={handleAddUploadedFile}
            >
              <Plus className="h-4 w-4" aria-hidden />
              Ajouter ce fichier à la liste
            </Button>
          )}
        </div>

        {/* ── Actions ── */}
        <div className="flex flex-wrap items-center gap-3 pb-8">
          <Button
            type="button"
            variant="primary"
            size="lg"
            loading={submitting}
            loadingText="Soumission en cours…"
            onClick={handleSubmitRFQ}
          >
            <Send className="h-4 w-4" aria-hidden />
            Soumettre la demande
          </Button>
          <Button
            type="button"
            variant="outline"
            loading={createMutation.isPending && !submitting}
            onClick={handleSaveDraft}
          >
            <Save className="h-4 w-4" aria-hidden />
            Sauvegarder brouillon
          </Button>
          <Button
            type="button"
            variant="ghost"
            onClick={() => router.push("/rfqs")}
          >
            Annuler
          </Button>
        </div>
      </form>
    </div>
  );
}

// Helper to call attach after upload
async function rfqApi_attachDoc(
  rfqId: string,
  documentId: string,
  fileName: string,
  fileSize: number,
  mimeType: string,
) {
  const { rfqApi } = await import("@/lib/api/endpoints/rfq");
  await rfqApi.attachDocument(rfqId, {
    document_type: "rfq_document",
    title: fileName,
    file_key: documentId, // storage key from document service
    file_name: fileName,
    file_size_bytes: fileSize,
    mime_type: mimeType,
  });
}


