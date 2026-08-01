"use client";
/**
 * LocationForm — create/edit an inventory location.
 * Used by admin (/admin/inventory) and CUSTOMER_ADMIN in managed-inventory.
 * Requires INVENTORY_MANAGE permission.
 */
import { useState } from "react";
import { Button } from "@/components/ui/Button";
import { FormField, Textarea } from "@/components/ui/FormField";
import { Input } from "@/components/ui/Input";
import { Select } from "@/components/ui/Select";
import { Alert } from "@/components/ui/Alert";
import { getErrorMessage } from "@/lib/api/client";
import { useCreateLocation, useUpdateLocation } from "../hooks/useInventoryData";
import type { InventoryLocation, CreateLocationPayload, UpdateLocationPayload } from "@/types/inventory";
import { INVENTORY_LOCATION_STATUS_LABELS } from "@/types/inventory";

interface LocationFormProps {
  /** When provided: edit mode; when null: create mode */
  existing?: InventoryLocation | null;
  orgId: string;
  /** Required only in create mode */
  siteId?: string;
  onSuccess?: (location: InventoryLocation) => void;
  onCancel?: () => void;
}

const STATUS_OPTIONS = (
  Object.entries(INVENTORY_LOCATION_STATUS_LABELS) as [string, string][]
).map(([value, label]) => ({ value, label }));

export function LocationForm({
  existing,
  orgId,
  siteId,
  onSuccess,
  onCancel,
}: LocationFormProps) {
  const isEdit = !!existing;

  const [name, setName] = useState(existing?.name ?? "");
  const [locationCode, setLocationCode] = useState(existing?.location_code ?? "");
  const [description, setDescription] = useState(existing?.description ?? "");
  const [locationType, setLocationType] = useState(existing?.location_type ?? "");
  const [status, setStatus] = useState<string>(existing?.status ?? "active");
  const [notes, setNotes] = useState(existing?.notes ?? "");
  const [error, setError] = useState<string | null>(null);

  const createMutation = useCreateLocation();
  const updateMutation = useUpdateLocation(existing?.id ?? "", orgId);

  const isPending = createMutation.isPending || updateMutation.isPending;

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);

    if (!name.trim()) {
      setError("Le nom est obligatoire.");
      return;
    }

    if (isEdit) {
      const data: UpdateLocationPayload = {
        name: name.trim(),
        location_code: locationCode.trim() || null,
        description: description.trim() || null,
        location_type: locationType.trim() || null,
        status: status as InventoryLocation["status"],
        notes: notes.trim() || null,
      };
      updateMutation.mutate(data, {
        onSuccess: (loc) => onSuccess?.(loc),
        onError: (err) => setError(getErrorMessage(err)),
      });
    } else {
      if (!siteId) {
        setError("Un site est requis pour créer un emplacement.");
        return;
      }
      const data: CreateLocationPayload = {
        organization_id: orgId,
        site_id: siteId,
        name: name.trim(),
        location_code: locationCode.trim() || null,
        description: description.trim() || null,
        location_type: locationType.trim() || null,
        notes: notes.trim() || null,
      };
      createMutation.mutate(data, {
        onSuccess: (loc) => onSuccess?.(loc),
        onError: (err) => setError(getErrorMessage(err)),
      });
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      {/* Name */}
      <FormField label="Nom de l'emplacement" required>
        <Input
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="ex: Magasin principal unité 3"
          maxLength={300}
          required
        />
      </FormField>

      {/* Code */}
      <FormField label="Code emplacement" hint="Code court unique (optionnel)">
        <Input
          value={locationCode}
          onChange={(e) => setLocationCode(e.target.value)}
          placeholder="ex: WH-U3-01"
          maxLength={50}
        />
      </FormField>

      {/* Type */}
      <FormField label="Type d'emplacement">
        <Input
          value={locationType}
          onChange={(e) => setLocationType(e.target.value)}
          placeholder="ex: Magasin, Armoire, Zone de production"
          maxLength={100}
        />
      </FormField>

      {/* Status (edit only) */}
      {isEdit && (
        <FormField label="Statut">
          <Select
            options={STATUS_OPTIONS}
            value={status}
            onValueChange={setStatus}
          />
        </FormField>
      )}

      {/* Description */}
      <FormField label="Description">
        <Textarea
          rows={2}
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          placeholder="Description ou instructions d'accès…"
          maxLength={2000}
        />
      </FormField>

      {/* Notes */}
      <FormField label="Notes internes">
        <Textarea
          rows={2}
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
          placeholder="Notes supplémentaires…"
          maxLength={2000}
        />
      </FormField>

      {error && <Alert variant="error">{error}</Alert>}

      {/* Actions */}
      <div className="flex justify-end gap-3 pt-2">
        {onCancel && (
          <Button type="button" variant="outline" onClick={onCancel}>
            Annuler
          </Button>
        )}
        <Button type="submit" loading={isPending} disabled={isPending}>
          {isEdit ? "Mettre à jour" : "Créer l'emplacement"}
        </Button>
      </div>
    </form>
  );
}
