/**
 * OrderStatusTimeline — visual timeline of order status events.
 * Filters: only shows is_customer_visible=true events for customers.
 * IDS internal can see all events.
 */
import { CheckCircle2, Clock, Truck, Package, XCircle, AlertCircle } from "lucide-react";
import { cn, formatDate } from "@/lib/utils";
import type { OrderEvent } from "@/types";
import { ORDER_STATUS_LABELS } from "@/lib/constants";

interface OrderStatusTimelineProps {
  events: OrderEvent[];
  currentStatus: string;
  customerOnly?: boolean;
}

function eventIcon(eventType: string) {
  if (eventType.includes("delivered")) return CheckCircle2;
  if (eventType.includes("shipped") || eventType.includes("tracking")) return Truck;
  if (eventType.includes("confirmed") || eventType.includes("processing")) return Package;
  if (eventType.includes("cancelled")) return XCircle;
  if (eventType.includes("created")) return Package;
  return Clock;
}

function eventColor(eventType: string): string {
  if (eventType.includes("delivered")) return "text-success border-success bg-success-light";
  if (eventType.includes("cancelled")) return "text-error border-error bg-error-light";
  if (eventType.includes("shipped")) return "text-brand-600 border-brand-400 bg-brand-50";
  return "text-neutral-500 border-neutral-300 bg-neutral-100";
}

export function OrderStatusTimeline({
  events,
  currentStatus,
  customerOnly = true,
}: OrderStatusTimelineProps) {
  const visible = customerOnly
    ? events.filter((e) => e.is_customer_visible)
    : events;

  if (visible.length === 0) {
    return (
      <p className="text-sm text-neutral-400 italic">Aucun événement enregistré.</p>
    );
  }

  return (
    <ol className="relative space-y-4" aria-label="Historique de la commande">
      {visible.map((event, i) => {
        const Icon = eventIcon(event.event_type);
        const colors = eventColor(event.event_type);
        const isLast = i === visible.length - 1;

        return (
          <li key={event.id} className="flex items-start gap-3">
            {/* Icon + connector line */}
            <div className="flex flex-col items-center">
              <div
                className={cn(
                  "flex h-7 w-7 flex-shrink-0 items-center justify-center rounded-full border-2",
                  colors,
                )}
                aria-hidden
              >
                <Icon className="h-3.5 w-3.5" />
              </div>
              {!isLast && (
                <div className="mt-1 h-full w-0.5 min-h-[16px] bg-neutral-200" aria-hidden />
              )}
            </div>

            {/* Content */}
            <div className="pb-3 min-w-0 flex-1">
              <p className="text-sm font-medium text-neutral-900 leading-snug">
                {event.description ?? (ORDER_STATUS_LABELS[event.event_type] ?? event.event_type)}
              </p>
              <p className="text-xs text-neutral-500 mt-0.5">
                {formatDate(event.created_at, "dd/MM/yyyy à HH:mm")}
              </p>
              {!customerOnly && !event.is_customer_visible && (
                <span className="mt-1 inline-block rounded bg-orange-100 px-1.5 py-0.5 text-[10px] text-orange-700">
                  Interne IDS
                </span>
              )}
            </div>
          </li>
        );
      })}
    </ol>
  );
}
