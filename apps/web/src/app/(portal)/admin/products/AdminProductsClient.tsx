"use client";
/**
 * AdminProductsClient — IDS internal product management table.
 * Shows ALL products (all visibility states, all statuses).
 * Includes search, status/visibility/category filters, pagination.
 */
import { useSearchParams, useRouter, usePathname } from "next/navigation";
import { useCallback } from "react";
import { Plus, Edit2, Archive } from "lucide-react";
import { PageHeader } from "@/components/ui/PageHeader";
import { DataTable, type Column } from "@/components/ui/DataTable";
import { Pagination } from "@/components/ui/Pagination";
import { FilterBar } from "@/components/ui/FilterBar";
import { Button } from "@/components/ui/Button";
import { Badge, StatusBadge } from "@/components/ui/Badge";
import { Tooltip } from "@/components/ui/Tooltip";
import { ConfirmDialog } from "@/components/ui/Dialog";
import { useToast } from "@/hooks/useToast";
import { useProducts, useCategories, useArchiveProduct } from "@/features/catalogue/hooks/useCatalogueData";
import { DEFAULT_PAGE_SIZE } from "@/lib/constants";
import { formatCurrency } from "@/lib/utils";
import type { ProductPublic } from "@/types/catalogue";
import { PRODUCT_STATUS_LABELS, PRODUCT_VISIBILITY_LABELS } from "@/types/catalogue";
import { useState } from "react";

// ------------------------------------------------------------------ //
// Column definitions (IDS internal — can show status + visibility)
// ------------------------------------------------------------------ //

type ProductRow = ProductPublic & Record<string, unknown>;

function buildColumns(
  onEdit: (id: string) => void,
  onArchive: (id: string, name: string) => void,
): Column<ProductRow>[] {
  return [
    {
      key: "sku",
      header: "SKU",
      cell: (row) => (
        <code className="font-mono text-xs text-neutral-600">{row.sku}</code>
      ),
      width: "w-32",
    },
    {
      key: "name",
      header: "Produit",
      cell: (row) => (
        <div className="min-w-0">
          <p className="font-medium text-neutral-900 truncate max-w-[280px]">
            {row.name}
          </p>
          {row.brand_name && (
            <p className="text-xs text-neutral-500">{row.brand_name}</p>
          )}
        </div>
      ),
    },
    {
      key: "status",
      header: "Statut",
      cell: (row) => (
        <Badge
          variant={
            row.status === "active"
              ? "success"
              : row.status === "draft"
              ? "warning"
              : "default"
          }
          className="text-[10px]"
        >
          {PRODUCT_STATUS_LABELS[row.status as keyof typeof PRODUCT_STATUS_LABELS] ?? row.status}
        </Badge>
      ),
      width: "w-28",
    },
    {
      key: "visibility",
      header: "Visibilité",
      cell: (row) => (
        <Badge variant="outline" className="text-[10px]">
          {PRODUCT_VISIBILITY_LABELS[row.visibility as keyof typeof PRODUCT_VISIBILITY_LABELS] ?? row.visibility}
        </Badge>
      ),
      hideOn: "sm",
      width: "w-36",
    },
    {
      key: "list_price",
      header: "Prix",
      align: "right",
      hideOn: "md",
      cell: (row) =>
        row.is_quote_based ? (
          <span className="text-xs text-neutral-500 italic">Sur devis</span>
        ) : row.list_price ? (
          <span className="font-mono text-xs tabular-nums">
            {formatCurrency(row.list_price, row.currency)}
          </span>
        ) : (
          <span className="text-xs text-neutral-400">—</span>
        ),
      width: "w-28",
    },
    {
      key: "actions",
      header: "",
      cell: (row) => (
        <div className="flex items-center gap-1 justify-end" onClick={(e) => e.stopPropagation()}>
          <Tooltip content="Modifier">
            <Button
              variant="ghost"
              size="icon-sm"
              onClick={() => onEdit(row.id)}
              aria-label={`Modifier ${row.name}`}
            >
              <Edit2 className="h-3.5 w-3.5" aria-hidden />
            </Button>
          </Tooltip>
          {row.status !== "archived" && (
            <Tooltip content="Archiver">
              <Button
                variant="ghost"
                size="icon-sm"
                onClick={() => onArchive(row.id, row.name)}
                aria-label={`Archiver ${row.name}`}
              >
                <Archive className="h-3.5 w-3.5 text-neutral-400" aria-hidden />
              </Button>
            </Tooltip>
          )}
        </div>
      ),
      width: "w-20",
    },
  ];
}

// ------------------------------------------------------------------ //
// Page component
// ------------------------------------------------------------------ //

export function AdminProductsClient() {
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const { success, error: toastError } = useToast();
  const archiveMutation = useArchiveProduct();

  const [archiveTarget, setArchiveTarget] = useState<{ id: string; name: string } | null>(null);

  const page       = Math.max(1, Number(searchParams.get("page") ?? 1));
  const pageSize   = Math.max(1, Number(searchParams.get("page_size") ?? DEFAULT_PAGE_SIZE));
  const q          = searchParams.get("q") ?? undefined;
  const status     = searchParams.get("status") ?? undefined;
  const visibility = searchParams.get("visibility") ?? undefined;
  const categoryId = searchParams.get("category_id") ?? undefined;

  const { data, isLoading, error } = useProducts({
    page,
    page_size: pageSize,
    q,
    status,
    visibility,
    category_id: categoryId,
  });

  const { data: categories = [] } = useCategories();

  const products = (data?.items ?? []) as ProductRow[];
  const total    = data?.total ?? 0;

  const updateParam = useCallback(
    (updates: Record<string, string | undefined>) => {
      const params = new URLSearchParams(searchParams.toString());
      Object.entries(updates).forEach(([k, v]) => {
        if (v) params.set(k, v);
        else params.delete(k);
      });
      params.delete("page");
      router.push(`${pathname}?${params.toString()}`);
    },
    [router, pathname, searchParams],
  );

  const handleArchiveConfirm = async () => {
    if (!archiveTarget) return;
    try {
      await archiveMutation.mutateAsync(archiveTarget.id);
      success("Produit archivé", archiveTarget.name);
    } catch {
      toastError("Erreur", "Impossible d'archiver ce produit.");
    } finally {
      setArchiveTarget(null);
    }
  };

  const columns = buildColumns(
    (id) => router.push(`/admin/products/${id}`),
    (id, name) => setArchiveTarget({ id, name }),
  );

  const categoryOptions = categories
    .filter((c) => c.is_active)
    .map((c) => ({ value: c.id, label: c.name }));

  return (
    <div>
      <PageHeader
        title="Gestion catalogue"
        subtitle="Tous les produits IDS (brouillons, actifs, archivés)"
        actions={
          <Button onClick={() => router.push("/admin/products/new")}>
            <Plus className="h-4 w-4" aria-hidden />
            Nouveau produit
          </Button>
        }
      />

      {/* Filters */}
      <div className="mb-5">
        <FilterBar
          search={q ?? ""}
          onSearchChange={(v) => updateParam({ q: v || undefined })}
          searchPlaceholder="Rechercher par nom, SKU…"
          filters={[
            {
              key: "status",
              label: "Statut",
              value: status,
              options: Object.entries(PRODUCT_STATUS_LABELS).map(([v, l]) => ({
                value: v,
                label: l,
              })),
              onChange: (v) => updateParam({ status: v }),
            },
            {
              key: "visibility",
              label: "Visibilité",
              value: visibility,
              options: Object.entries(PRODUCT_VISIBILITY_LABELS).map(([v, l]) => ({
                value: v,
                label: l,
              })),
              onChange: (v) => updateParam({ visibility: v }),
            },
            {
              key: "category",
              label: "Catégorie",
              value: categoryId,
              options: categoryOptions,
              onChange: (v) => updateParam({ category_id: v }),
            },
          ]}
          onClearAll={() => router.push(pathname)}
        />
      </div>

      {/* Result count */}
      {!isLoading && (
        <p className="mb-3 text-xs text-neutral-500">
          {total} produit{total > 1 ? "s" : ""} au total
        </p>
      )}

      {/* Table */}
      <DataTable
        columns={columns}
        data={products}
        loading={isLoading}
        error={error ? "Impossible de charger les produits." : undefined}
        onRowClick={(row) => router.push(`/admin/products/${row.id}`)}
        caption="Gestion catalogue produits"
        emptyState={{
          title: "Aucun produit",
          description: "Créez votre premier produit pour commencer.",
        }}
      />

      {/* Pagination */}
      {!isLoading && total > pageSize && (
        <div className="mt-4">
          <Pagination
            page={page}
            pageSize={pageSize}
            total={total}
            onPageChange={(p) => updateParam({ page: String(p) })}
            onPageSizeChange={(s) => updateParam({ page_size: String(s), page: "1" })}
          />
        </div>
      )}

      {/* Archive confirm dialog */}
      <ConfirmDialog
        open={!!archiveTarget}
        onOpenChange={(open) => !open && setArchiveTarget(null)}
        title="Archiver ce produit ?"
        description={`"${archiveTarget?.name}" sera archivé et retiré du catalogue client. Cette action est réversible.`}
        confirmLabel="Archiver"
        cancelLabel="Annuler"
        destructive
        onConfirm={handleArchiveConfirm}
        loading={archiveMutation.isPending}
      />
    </div>
  );
}
