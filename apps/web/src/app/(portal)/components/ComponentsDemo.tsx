/**
 * ComponentsDemo — interactive showcase of all shared UI components.
 * Client component so interactive examples work.
 */
"use client";

import { useState } from "react";
import {
  FileText, Package, ShieldCheck, TrendingUp, AlertCircle,
} from "lucide-react";

// UI imports from barrel
import {
  Button, Input, Badge, StatusBadge,
  Spinner, PageLoader, InlineLoader,
  Alert, InfoAlert, SuccessAlert, WarningAlert, ErrorAlert,
  FormField, Textarea, Checkbox, Switch, Select,
  PageHeader, Divider, SectionTitle,
  KPICard, KPIGrid,
  DataTable, type Column,
  Pagination,
  FilterBar,
  Tabs, type TabItem,
  EmptyState, NoRFQsEmpty, NoResultsEmpty,
  LoadingState, ErrorState, EmptyListState,
  Dialog, ConfirmDialog,
  Tooltip,
  FileUpload,
  PermissionGate,
  Avatar,
} from "@/components/ui";

// ------------------------------------------------------------------ //
// Demo section wrapper
// ------------------------------------------------------------------ //

function DemoSection({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="mb-10">
      <h2 className="mb-4 border-b border-neutral-200 pb-2 text-sm font-semibold uppercase tracking-wide text-neutral-400">
        {title}
      </h2>
      <div className="flex flex-wrap gap-3 items-start">{children}</div>
    </section>
  );
}

// Sample data for DataTable
interface SampleRow extends Record<string, unknown> {
  id: string;
  reference: string;
  status: string;
  total: string;
}

const SAMPLE_ROWS: SampleRow[] = [
  { id: "1", reference: "RFQ-CHEMIQ-202607-0001", status: "submitted",  total: "1 190,00 TND" },
  { id: "2", reference: "RFQ-CHEMIQ-202607-0002", status: "in_review",  total: "4 500,00 TND" },
  { id: "3", reference: "RFQ-CHEMIQ-202607-0003", status: "quoted",     total: "850,00 TND"   },
  { id: "4", reference: "RFQ-CHEMIQ-202607-0004", status: "converted",  total: "12 000,00 TND" },
  { id: "5", reference: "RFQ-CHEMIQ-202607-0005", status: "cancelled",  total: "—"             },
];

const COLUMNS: Column<SampleRow>[] = [
  { key: "reference", header: "Référence", cell: (row) => <code className="text-xs">{row.reference}</code> },
  { key: "status",    header: "Statut",    cell: (row) => <StatusBadge status={row.status} type="rfq" />, sortable: true },
  { key: "total",     header: "Montant",   align: "right", cell: (row) => row.total },
];

const TABS: TabItem[] = [
  { value: "all",        label: "Toutes",        badge: 5, content: <p className="text-sm text-neutral-600">Toutes les demandes</p> },
  { value: "submitted",  label: "Soumises",       badge: 2, content: <p className="text-sm text-neutral-600">Demandes soumises</p>  },
  { value: "in_review",  label: "En cours",       badge: 1, content: <p className="text-sm text-neutral-600">Demandes en cours</p>  },
];

// ------------------------------------------------------------------ //
// Main demo component
// ------------------------------------------------------------------ //

export function ComponentsDemo() {
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState<string | undefined>();
  const [page, setPage] = useState(1);
  const [checkboxChecked, setCheckboxChecked] = useState(false);
  const [switchOn, setSwitchOn] = useState(true);
  const [uploadedFile, setUploadedFile] = useState<File | null>(null);

  return (
    <div className="max-w-5xl">
      <PageHeader
        title="Bibliothèque de composants"
        subtitle="Tous les composants partagés de IDS SupplyOS — usage interne uniquement"
      />

      {/* ── Buttons ── */}
      <DemoSection title="Boutons">
        <Button variant="primary">Primaire</Button>
        <Button variant="secondary">Secondaire</Button>
        <Button variant="outline">Contour</Button>
        <Button variant="ghost">Fantôme</Button>
        <Button variant="destructive">Destructif</Button>
        <Button variant="accent">Accent</Button>
        <Button loading>Chargement</Button>
        <Button disabled>Désactivé</Button>
        <Button size="sm">Petit</Button>
        <Button size="lg">Grand</Button>
      </DemoSection>

      {/* ── Badges ── */}
      <DemoSection title="Badges & Statuts">
        <Badge>Défaut</Badge>
        <Badge variant="primary">Primaire</Badge>
        <Badge variant="success">Succès</Badge>
        <Badge variant="warning">Avertissement</Badge>
        <Badge variant="error">Erreur</Badge>
        <Badge variant="accent">Accent</Badge>
        <Badge variant="outline">Contour</Badge>
        <div className="flex flex-wrap gap-2 w-full mt-2">
          {["draft", "submitted", "in_review", "quoted", "converted", "cancelled"].map((s) => (
            <StatusBadge key={s} status={s} type="rfq" />
          ))}
        </div>
        <div className="flex flex-wrap gap-2 w-full">
          {["draft", "pending_internal_approval", "approved", "sent", "accepted", "rejected", "expired"].map((s) => (
            <StatusBadge key={s} status={s} type="quote" />
          ))}
        </div>
        <div className="flex flex-wrap gap-2 w-full">
          {["pending", "confirmed", "processing", "shipped", "delivered", "cancelled"].map((s) => (
            <StatusBadge key={s} status={s} type="order" />
          ))}
        </div>
      </DemoSection>

      {/* ── Alerts ── */}
      <DemoSection title="Alertes">
        <div className="flex flex-col gap-3 w-full">
          <InfoAlert title="Information">Ceci est un message d&apos;information.</InfoAlert>
          <SuccessAlert title="Succès">La demande a été soumise avec succès.</SuccessAlert>
          <WarningAlert title="Attention">Ce devis expire dans 3 jours.</WarningAlert>
          <ErrorAlert title="Erreur">Impossible de charger les données. Veuillez réessayer.</ErrorAlert>
        </div>
      </DemoSection>

      {/* ── Form Controls ── */}
      <DemoSection title="Champs de formulaire">
        <div className="flex flex-col gap-4 w-full max-w-md">
          <FormField label="Email" required error="L'email est requis">
            <Input type="email" placeholder="vous@entreprise.tn" error />
          </FormField>
          <FormField label="Description" hint="Décrivez votre besoin en détail">
            <Textarea placeholder="Décrivez votre demande…" minRows={3} />
          </FormField>
          <FormField label="Statut">
            <Select
              value={status}
              onValueChange={setStatus}
              placeholder="Tous les statuts"
              options={[
                { value: "draft",     label: "Brouillon" },
                { value: "submitted", label: "Soumis" },
                { value: "in_review", label: "En cours d'examen" },
              ]}
            />
          </FormField>
          <Checkbox
            checked={checkboxChecked}
            onCheckedChange={setCheckboxChecked}
            label="J'accepte les conditions générales"
          />
          <Switch
            checked={switchOn}
            onCheckedChange={setSwitchOn}
            label={switchOn ? "Actif" : "Inactif"}
          />
        </div>
      </DemoSection>

      {/* ── KPI Cards ── */}
      <DemoSection title="Cartes KPI">
        <KPIGrid className="w-full" cols={4}>
          <KPICard label="Demandes actives" value={12} icon={FileText} trend={{ value: 3, label: "cette semaine" }} href="/rfqs" />
          <KPICard label="Devis en attente" value={4}  icon={Package} iconColor="bg-warning-light text-warning" />
          <KPICard label="Conformité" value="2" unit="expirent" icon={ShieldCheck} iconColor="bg-error-light text-error" trend={{ value: -2 }} />
          <KPICard label="Total commandes" value="24 750" unit="TND" loading />
        </KPIGrid>
      </DemoSection>

      {/* ── Tabs ── */}
      <DemoSection title="Onglets">
        <div className="w-full">
          <Tabs tabs={TABS} />
        </div>
        <div className="w-full mt-4">
          <Tabs tabs={TABS} style="pills" />
        </div>
      </DemoSection>

      {/* ── FilterBar ── */}
      <DemoSection title="Barre de filtres">
        <FilterBar
          className="w-full"
          search={search}
          onSearchChange={setSearch}
          filters={[
            {
              key: "status",
              label: "Statut",
              value: status,
              options: [
                { value: "submitted", label: "Soumis" },
                { value: "in_review", label: "En cours" },
              ],
              onChange: setStatus,
            },
          ]}
          onClearAll={() => { setSearch(""); setStatus(undefined); }}
          actions={<Button size="sm">+ Nouvelle demande</Button>}
        />
      </DemoSection>

      {/* ── DataTable ── */}
      <DemoSection title="Tableau de données">
        <div className="w-full">
          <DataTable
            columns={COLUMNS}
            data={SAMPLE_ROWS}
            caption="Liste des demandes de devis"
            onRowClick={(row) => alert(`Clic sur: ${row.reference}`)}
          />
          <Pagination
            className="mt-2"
            page={page}
            pageSize={10}
            total={45}
            onPageChange={setPage}
          />
        </div>
      </DemoSection>

      {/* ── States ── */}
      <DemoSection title="États (chargement / vide / erreur)">
        <div className="grid grid-cols-1 gap-4 w-full sm:grid-cols-3">
          <div className="card overflow-hidden">
            <LoadingState message="Chargement…" />
          </div>
          <div className="card overflow-hidden">
            <EmptyListState
              title="Aucun résultat"
              description="Aucune demande ne correspond à vos filtres."
              action={{ label: "Effacer les filtres", onClick: () => {} }}
            />
          </div>
          <div className="card overflow-hidden">
            <ErrorState
              message="Impossible de charger les demandes."
              onRetry={() => alert("Réessai…")}
            />
          </div>
        </div>
      </DemoSection>

      {/* ── Dialogs ── */}
      <DemoSection title="Dialogues">
        <Button onClick={() => setDialogOpen(true)}>Ouvrir un dialogue</Button>
        <Button variant="destructive" onClick={() => setConfirmOpen(true)}>
          Annuler la demande
        </Button>

        <Dialog
          open={dialogOpen}
          onOpenChange={setDialogOpen}
          title="Détails de la demande"
          description="RFQ-CHEMIQ-202607-0001 — soumis le 31/07/2026"
          footer={
            <>
              <Button variant="outline" onClick={() => setDialogOpen(false)}>Fermer</Button>
              <Button onClick={() => setDialogOpen(false)}>Confirmer</Button>
            </>
          }
        >
          <p className="text-sm text-neutral-600">
            Contenu du dialogue. Formulaire, informations de détail, ou aperçu de document.
          </p>
        </Dialog>

        <ConfirmDialog
          open={confirmOpen}
          onOpenChange={setConfirmOpen}
          title="Annuler la demande ?"
          description="Cette action est irréversible. La demande sera annulée et le client sera notifié."
          confirmLabel="Oui, annuler"
          cancelLabel="Non, garder"
          confirmVariant="destructive"
          destructive
          onConfirm={() => { alert("Annulé !"); }}
        />
      </DemoSection>

      {/* ── Avatars + Tooltips ── */}
      <DemoSection title="Avatars & Tooltips">
        <Avatar name="Mohamed Ayari" size="sm" />
        <Avatar name="Karim Ben Salah" size="default" />
        <Avatar name="Fatma Mansour" size="lg" />
        <Tooltip content="Télécharger le document">
          <Button size="sm" variant="outline">Survoler pour le tooltip</Button>
        </Tooltip>
      </DemoSection>

      {/* ── File Upload ── */}
      <DemoSection title="Upload de fichier">
        <div className="w-full max-w-md">
          <FileUpload
            onFile={(f) => setUploadedFile(f)}
            currentFile={uploadedFile}
            onClear={() => setUploadedFile(null)}
            hint="PDF, JPEG, PNG jusqu'à 25 MB"
          />
        </div>
      </DemoSection>

      {/* ── Permission Gate ── */}
      <DemoSection title="Contrôle d'accès (PermissionGate)">
        <PermissionGate permission="quote:create" fallback={<Badge variant="error">Accès refusé (quote:create)</Badge>}>
          <Badge variant="success">quote:create accordé ✓</Badge>
        </PermissionGate>
        <PermissionGate permission="ai:manage" fallback={<Badge variant="warning">Accès refusé (ai:manage)</Badge>}>
          <Badge variant="success">ai:manage accordé ✓</Badge>
        </PermissionGate>
      </DemoSection>

      <div className="mt-8 rounded-lg border border-dashed border-neutral-300 bg-white p-6 text-center text-sm text-neutral-400">
        ✅ Bibliothèque de composants complète — Milestone 15
      </div>
    </div>
  );
}
