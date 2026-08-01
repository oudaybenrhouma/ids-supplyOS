"use client";
/**
 * CompliancePageClient — customer compliance library.
 * Tabs: Dashboard (expiry summary) | Tous les éléments | Pack d'audit
 *
 * HSE role: compliance is their primary section.
 * Other customer roles: can read compliance but it's secondary.
 */
import { useState, useCallback } from "react";
import { useSearchParams, useRouter, usePathname } from "next/navigation";
import { Plus, Download, ShieldCheck, FileText } from "lucide-react";
import { useAuth } from "@/lib/auth/auth-context";
import { PageHeader, SectionTitle } from "@/components/ui/PageHeader";
import { Button } from "@/components/ui/Button";
import { Tabs, type TabItem } from "@/components/ui/Tabs";
import { DataTable, type Column } from "@/components/ui/DataTable";
import { Pagination } from "@/components/ui/Pagination";
import { FilterBar } from "@/components/ui/FilterBar";
import { PermissionGate } from "@/components/ui/PermissionGate";
import { EmptyListState } from "@/components/ui/StateViews";
import { formatDateOnly } from "@/lib/utils";
import { DEFAULT_PAGE_SIZE } from "@/lib/constants";
import { ExpiryDashboard } from "@/features/compliance/components/ExpiryDashboard";
import { ComplianceStatusBadge, ExpiryBadge } from "@/features/compliance/components/ComplianceStatusBadge";
import {
  useComplianceItems,
  useAuditPack,
} from "@/features/compliance/hooks/useComplianceData";
import { COMPLIANCE_STATUS_LABELS } from "@/types/compliance";
import type { ComplianceItem } from "@/types/compliance";

type ItemRow = ComplianceItem & Record<string, unknown>;

const STATUS_OPTIONS = Object.entries(COMPLIANCE_STATUS_LABELS).map(([v, l]) => ({
  value: v,
  label: l,
}));

function ComplianceItemsTab({ orgId }: { orgId: string }) {
  const router = useRouter();
  const searchParams = useSearchParams();
  const pathname = usePathname();

  const page             = Math.max(1, Number(searchParams.get("page") ?? 1));
  const status           = searchParams.get("status") ?? undefined;
  const requirement_type = searchParams.get("type") ?? undefined;

  const { data, isLoading, error } = useComplianceItems({
    organization_id: orgId,
    page,
    page_size: DEFAULT_PAGE_SIZE,
    status,
    requirement_type,
  });

  const items = (data?.items ?? []) as ItemRow[];
  const total = data?.total ?? 0;

  const updateParam = (key: string, value: string | undefined) => {
    const params = new URLSearchParams(searchParams.toString());
    if (value) params.set(key, value); else params.delete(key);
    params.delete("page");
    router.push(`${pathname}?${params.toString()}`);
  };

  const COLUMNS: Column<ItemRow>[] = [
    {
      key: "title",
      header: "Élément",
      cell: (row) => (
        <div>
          <p className="font-medium text-neutral-900 truncate max-w-[220px]">{row.title}</p>
          <p className="text-xs text-neutral-500">{row.requirement_type}</p>
        </div>
      ),
    },
    {
      key: "status",
      header: "Statut",
      cell: (row) => <ComplianceStatusBadge status={row.status} size="sm" />,
      width: "w-32",
    },
    {
      key: "expiry_date",
      header: "Expiration",
      cell: (row) => (
        <div className="flex items-center gap-2">
          <span className="text-xs text-neutral-500">
            {row.expiry_date ? formatDateOnly(row.expiry_date) : "—"}
          </span>
          {row.days_until_expiry !== null && (
            <ExpiryBadge daysUntilExpiry={row.days_until_expiry} expiryDate={row.expiry_date} />
          )}
        </div>
      ),
      hideOn: "sm",
      width: "w-40",
    },
    {
      key: "has_document",
      header: "Document",
      cell: (row) => (
        <span className={row.has_document ? "text-xs text-success" : "text-xs text-neutral-400"}>
          {row.has_document ? "✓ Oui" : "Non"}
        </span>
      ),
      hideOn: "md",
      width: "w-24",
    },
  ];

  return (
    <div className="space-y-4">
      <FilterBar
        filters={[
          {
            key: "status",
            label: "Statut",
            value: status,
            options: STATUS_OPTIONS,
            onChange: (v) => updateParam("status", v),
            placeholder: "Tous les statuts",
          },
        ]}
        onClearAll={() => router.push(pathname)}
      />

      {!isLoading && !error && items.length === 0 ? (
        <EmptyListState
          icon={ShieldCheck}
          title="Aucun élément de conformité"
          description="Créez votre premier élément pour commencer le suivi."
        />
      ) : (
        <>
          <DataTable
            columns={COLUMNS}
            data={items}
            loading={isLoading}
            error={error ? "Impossible de charger les éléments." : undefined}
            onRowClick={(row) => router.push(`/compliance/${row.id}?org=${orgId}`)}
            caption="Éléments de conformité"
          />
          {!isLoading && total > DEFAULT_PAGE_SIZE && (
            <Pagination
              page={page}
              pageSize={DEFAULT_PAGE_SIZE}
              total={total}
              onPageChange={(p) => updateParam("page", String(p))}
            />
          )}
        </>
      )}
    </div>
  );
}

function AuditPackTab({ orgId }: { orgId: string }) {
  const { data, isLoading } = useAuditPack(orgId);

  if (isLoading) return <p className="text-sm text-neutral-500">Génération du pack…</p>;
  if (!data) return null;

  const expired  = data.entries.filter((e) => e.days_until_expiry !== null && e.days_until_expiry < 0);
  const atRisk   = data.entries.filter((e) => e.days_until_expiry !== null && e.days_until_expiry >= 0 && e.days_until_expiry <= 90);
  const noDoc    = data.entries.filter((e) => !e.has_document && e.status === "active");

  return (
    <div className="space-y-5">
      <div className="rounded-lg bg-brand-50 border border-brand-200 px-4 py-3">
        <p className="text-sm font-semibold text-brand-800">
          Pack d&apos;audit généré le {new Date(data.generated_at).toLocaleDateString("fr-FR")}
        </p>
        <p className="text-xs text-brand-600 mt-0.5">
          {data.entry_count} élément{data.entry_count > 1 ? "s" : ""} · {expired.length} expiré(s) · {noDoc.length} sans document
        </p>
      </div>

      {expired.length > 0 && (
        <div>
          <SectionTitle>🔴 Expirés ({expired.length})</SectionTitle>
          <div className="space-y-1">
            {expired.map((e) => (
              <div key={e.compliance_item_id} className="flex items-center justify-between rounded bg-error-light px-3 py-2 text-sm">
                <span className="font-medium text-error-dark truncate">{e.title}</span>
                <span className="text-xs text-error-dark ml-2 flex-shrink-0">
                  {e.expiry_date}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {noDoc.length > 0 && (
        <div>
          <SectionTitle>📎 Sans document ({noDoc.length})</SectionTitle>
          <div className="space-y-1">
            {noDoc.map((e) => (
              <div key={e.compliance_item_id} className="flex items-center justify-between rounded bg-warning-light px-3 py-2 text-sm">
                <span className="font-medium text-warning-dark truncate">{e.title}</span>
                <span className="text-xs text-neutral-500 ml-2 flex-shrink-0">{e.requirement_type}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {data.entry_count === 0 && (
        <p className="text-center text-sm text-neutral-400 py-8">
          Aucun élément actif. Créez des éléments de conformité pour générer un pack.
        </p>
      )}
    </div>
  );
}

export function CompliancePageClient() {
  const { user } = useAuth();
  const router = useRouter();
  const orgId = user?.organization_id ?? "";

  const tabs: TabItem[] = [
    {
      value: "dashboard",
      label: "Tableau de bord",
      content: <ExpiryDashboard orgId={orgId} />,
    },
    {
      value: "items",
      label: "Tous les éléments",
      content: <ComplianceItemsTab orgId={orgId} />,
    },
    {
      value: "audit",
      label: "Pack d'audit",
      content: <AuditPackTab orgId={orgId} />,
    },
  ];

  const isHSE = user?.role === "CUSTOMER_HSE";

  return (
    <div>
      <PageHeader
        title="Bibliothèque de conformité"
        subtitle={
          isHSE
            ? "Suivez vos certificats, inspections et échéances réglementaires"
            : "Documents et exigences de conformité de votre organisation"
        }
        actions={
          <PermissionGate permission="compliance:write">
            <Button onClick={() => router.push(`/compliance/new`)}>
              <Plus className="h-4 w-4" aria-hidden />
              Nouvel élément
            </Button>
          </PermissionGate>
        }
      />

      <Tabs
        tabs={tabs}
        defaultValue={isHSE ? "dashboard" : "items"}
      />
    </div>
  );
}
