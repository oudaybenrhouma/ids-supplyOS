"use client";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth/auth-context";
import { PageHeader } from "@/components/ui/PageHeader";
import { ComplianceItemForm } from "@/features/compliance/components/ComplianceItemForm";
import { useCreateComplianceItem } from "@/features/compliance/hooks/useComplianceData";
import { useToast } from "@/hooks/useToast";
import type {
  CreateComplianceItemPayload,
  UpdateComplianceItemPayload,
} from "@/types/compliance";

export function NewComplianceClient() {
  const router = useRouter();
  const { user } = useAuth();
  const { success } = useToast();
  const createMutation = useCreateComplianceItem();
  const orgId = user?.organization_id ?? "";

  const handleSubmit = async (payload: CreateComplianceItemPayload | UpdateComplianceItemPayload) => {
    const item = await createMutation.mutateAsync(payload as CreateComplianceItemPayload);
    success("Élément créé", item.title);
    router.push(`/compliance/${item.id}?org=${orgId}`);
  };

  return (
    <div className="max-w-2xl">
      <PageHeader
        title="Nouvel élément de conformité"
        subtitle="Ajoutez un certificat, une inspection ou une exigence réglementaire"
        backHref="/compliance"
        backLabel="Retour à la conformité"
      />
      <ComplianceItemForm
        orgId={orgId}
        onSubmit={handleSubmit}
        onCancel={() => router.push("/compliance")}
      />
    </div>
  );
}
