/**
 * Order API endpoints.
 * Backend returns OrderPublicSchema (customers) or OrderInternalSchema (IDS).
 */
import { apiGet, apiPost } from "@/lib/api/client";
import type { PaginatedResponse, Order } from "@/types";

export interface ListOrdersParams {
  page?: number;
  page_size?: number;
  status?: string;
  organization_id?: string;
  erp_sync_status?: string;
}

export interface OrderDocument {
  id: string;
  order_id: string;
  document_type: string;
  title: string;
  file_name: string;
  file_size_bytes: number | null;
  mime_type: string | null;
  is_customer_visible: boolean;
  uploaded_by: string | null;
  created_at: string;
}

/** Full order detail — includes events + documents */
export interface OrderDetail extends Order {
  delivery_address: string | null;
  requested_delivery_date: string | null;
  confirmed_delivery_date: string | null;
  actual_delivery_date: string | null;
  documents: OrderDocument[];
  // IDS internal (may be absent for customers)
  internal_notes?: string | null;
  erp_order_id?: string | null;
  erp_sync_status?: string | null;
}

export const ordersApi = {
  /** GET /orders — list (customer: own org) */
  list: (params?: ListOrdersParams): Promise<PaginatedResponse<Order>> =>
    apiGet<PaginatedResponse<Order>>("/orders", { params }),

  /** GET /orders/{id} — full detail with events + documents */
  get: (id: string): Promise<OrderDetail> =>
    apiGet<OrderDetail>(`/orders/${id}`),

  /** POST /orders/from-quote — create order from accepted quote (IDS) */
  createFromQuote: (data: {
    quote_id: string;
    customer_po_number?: string;
    delivery_address?: string;
  }): Promise<OrderDetail> =>
    apiPost<OrderDetail>("/orders/from-quote", data),

  /** POST /orders/{id}/status — update status (IDS only) */
  updateStatus: (
    id: string,
    status: string,
    opts?: {
      tracking_number?: string;
      carrier?: string;
      event_description?: string;
    },
  ): Promise<OrderDetail> =>
    apiPost<OrderDetail>(`/orders/${id}/status`, { status, ...opts }),
};
