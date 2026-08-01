"use client";
/**
 * OrderDetailClient — customer order detail with timeline.
 * Shows: items, status timeline (customer-visible events), documents.
 * Customer-safe: never renders internal_notes or ERP fields.
 */
import { useRouter } from "next/navigation";
import { Truck, Download, Package } from "lucide-react";
import { PageHeader } from "@/components/ui/PageHeader";
import { StatusBadge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Tabs, type TabItem } from "@/components/ui/Tabs";
import { PageLoader } from "@/components/ui/Spinner";
import { NotFoundState, ErrorState } from "@/components/ui/StateViews";
import { Alert } from "@/components/ui/Alert";
import { OrderStatusTimeline } from "@/features/quotes/components/OrderStatusTimeline";
import { useOrder } from "@/features/quotes/hooks/useQuoteData";
import { useDownload } from "@/hooks/useDownload";
import { formatCurrency, formatDate, formatQuantity } from "@/lib/utils";
import type { OrderDetail } from "@/lib/api/endpoints/orders";

interface OrderDetailClientProps { orderId: string }

export function OrderDetailClient({ orderId }: OrderDetailClientProps) {
  const router = useRouter();
  const { data: order, isLoading, error } = useOrder(orderId);
  const { download, downloading } = useDownload();

  if (isLoading) return <PageLoader message="Chargement de la commande…" />;
  if (error)     return <ErrorState message="Impossible de charger cette commande." />;
  if (!order)    return <NotFoundState label="Commande introuvable" backHref="/orders" backLabel="Mes commandes" />;

  const full = order as unknown as OrderDetail;
  const isShipped   = ["shipped", "partially_shipped"].includes(order.status);
  const isDelivered = order.status === "delivered";

  const tabs: TabItem[] = [
    {
      value: "items",
      label: `Articles (${order.items.length})`,
      content: (
        <div className="overflow-x-auto">
          <table className="w-full min-w-full border-collapse text-sm">
            <thead>
              <tr className="border-b border-neutral-200 bg-neutral-50">
                <th className="px-3 py-2 text-left text-xs font-semibold uppercase tracking-wide text-neutral-500">#</th>
                <th className="px-3 py-2 text-left text-xs font-semibold uppercase tracking-wide text-neutral-500">Article</th>
                <th className="px-3 py-2 text-right text-xs font-semibold uppercase tracking-wide text-neutral-500">Qté</th>
                <th className="px-3 py-2 text-right text-xs font-semibold uppercase tracking-wide text-neutral-500 hidden sm:table-cell">Prix unit.</th>
                <th className="px-3 py-2 text-right text-xs font-semibold uppercase tracking-wide text-neutral-500">Total</th>
              </tr>
            </thead>
            <tbody>
              {order.items.map((item, i) => (
                <tr key={item.id} className={i % 2 === 0 ? "bg-white" : "bg-neutral-50"}>
                  <td className="px-3 py-2.5 text-xs text-neutral-400">{i + 1}</td>
                  <td className="px-3 py-2.5">
                    <p className="font-medium text-neutral-900">{item.product_description}</p>
                    {parseFloat(item.quantity_shipped) > 0 && (
                      <p className="text-xs text-success mt-0.5">
                        Expédié: {formatQuantity(item.quantity_shipped, item.unit_of_measure)}
                      </p>
                    )}
                  </td>
                  <td className="px-3 py-2.5 text-right font-mono text-xs">
                    {formatQuantity(item.quantity, item.unit_of_measure)}
                  </td>
                  <td className="px-3 py-2.5 text-right font-mono text-xs hidden sm:table-cell">
                    {formatCurrency(item.unit_price, order.currency)}
                  </td>
                  <td className="px-3 py-2.5 text-right font-mono text-sm font-semibold">
                    {formatCurrency(item.line_total, order.currency)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ),
    },
    {
      value: "timeline",
      label: "Historique",
      content: (
        <OrderStatusTimeline
          events={order.events}
          currentStatus={order.status}
          customerOnly
        />
      ),
    },
    ...(full.documents && full.documents.filter((d) => d.is_customer_visible).length > 0
      ? [
          {
            value: "docs",
            label: "Documents",
            content: (
              <div className="space-y-2">
                {full.documents
                  .filter((d) => d.is_customer_visible)
                  .map((doc) => (
                    <div
                      key={doc.id}
                      className="flex items-center gap-3 rounded border border-neutral-200 px-3 py-2.5"
                    >
                      <div className="min-w-0 flex-1">
                        <p className="text-sm font-medium text-neutral-900 truncate">{doc.title}</p>
                        <p className="text-xs text-neutral-500">{doc.file_name}</p>
                      </div>
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => download(`/api/v1/documents/${doc.id}/download-url`, doc.file_name)}
                        loading={downloading}
                      >
                        <Download className="h-3.5 w-3.5" aria-hidden />
                      </Button>
                    </div>
                  ))}
              </div>
            ),
          },
        ]
      : []),
  ];

  return (
    <div className="max-w-3xl">
      <PageHeader
        title={`Commande ${order.reference_number}`}
        subtitle={order.customer_po_number ? `PO: ${order.customer_po_number}` : ""}
        backHref="/orders"
        backLabel="Mes commandes"
        actions={<StatusBadge status={order.status} type="order" />}
      />

      {/* Shipping info */}
      {isShipped && order.tracking_number && (
        <Alert variant="info" className="mb-4">
          <div className="flex items-center gap-2">
            <Truck className="h-4 w-4" aria-hidden />
            Expédié via <strong>{order.carrier ?? "—"}</strong> · N° de suivi:{" "}
            <strong>{order.tracking_number}</strong>
          </div>
        </Alert>
      )}

      {isDelivered && (
        <Alert variant="success" className="mb-4">
          Commande livrée le {formatDate(order.delivered_at!)}.
        </Alert>
      )}

      {/* Meta */}
      <div className="card mb-5 p-5 grid gap-3 sm:grid-cols-3 text-sm">
        <div>
          <p className="text-xs text-neutral-500">Montant total TTC</p>
          <p className="text-lg font-bold text-neutral-900 tabular-nums">
            {formatCurrency(order.total, order.currency)}
          </p>
        </div>
        {full.confirmed_delivery_date && (
          <div>
            <p className="text-xs text-neutral-500">Livraison prévue</p>
            <p className="font-medium text-neutral-900">
              {formatDate(full.confirmed_delivery_date)}
            </p>
          </div>
        )}
        {full.delivery_address && (
          <div>
            <p className="text-xs text-neutral-500">Adresse de livraison</p>
            <p className="text-neutral-700 text-xs leading-snug">{full.delivery_address}</p>
          </div>
        )}
      </div>

      {/* Tabs */}
      <div className="card p-4">
        <Tabs tabs={tabs} defaultValue="items" />
      </div>
    </div>
  );
}
