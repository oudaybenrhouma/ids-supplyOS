/**
 * RFQ API endpoints.
 * Customer users only see their own org's RFQs — enforced by backend.
 * Internal notes / AI data never returned to customers (backend enforces).
 */
import { apiGet, apiPost, apiPatch, apiPut } from "@/lib/api/client";
import type { PaginatedResponse, RFQ, RFQItem } from "@/types";

export interface ListRFQsParams {
  page?: number;
  page_size?: number;
  status?: string;
  organization_id?: string;
  assigned_to?: string;
}

export interface RFQItemInput {
  product_description: string;
  quantity: string;
  unit_of_measure?: string;
  product_id?: string;
  manufacturer_part_number?: string;
  target_price?: string;
  notes?: string;
  sort_order?: number;
}

export interface CreateRFQPayload {
  subject: string;
  organization_id: string;
  site_id?: string;
  customer_reference?: string;
  description?: string;
  required_delivery_date?: string;
  delivery_address?: string;
  special_requirements?: string;
  items?: RFQItemInput[];
}

export interface UpdateRFQPayload {
  subject?: string;
  site_id?: string;
  customer_reference?: string;
  description?: string;
  required_delivery_date?: string;
  delivery_address?: string;
  special_requirements?: string;
}

export interface RFQDocument {
  id: string;
  rfq_id: string;
  document_type: string;
  title: string;
  file_key: string;
  file_name: string;
  file_size_bytes: number | null;
  mime_type: string | null;
  uploaded_by: string | null;
  created_at: string;
}

export const rfqApi = {
  // ---------------------------------------------------------------- //
  // Customer + IDS
  // ---------------------------------------------------------------- //

  /** GET /rfqs — list RFQs (customer: own org; IDS: all) */
  list: (params?: ListRFQsParams): Promise<PaginatedResponse<RFQ>> =>
    apiGet<PaginatedResponse<RFQ>>("/rfqs", { params }),

  /** GET /rfqs/{id} — full detail with items + documents */
  get: (id: string): Promise<RFQ> => apiGet<RFQ>(`/rfqs/${id}`),

  /** POST /rfqs — create draft */
  create: (data: CreateRFQPayload): Promise<RFQ> =>
    apiPost<RFQ>("/rfqs", data),

  /** PATCH /rfqs/{id} — update draft metadata */
  update: (id: string, data: UpdateRFQPayload): Promise<RFQ> =>
    apiPatch<RFQ>(`/rfqs/${id}`, data),

  /** PUT /rfqs/{id}/items — replace all line items (DRAFT only) */
  setItems: (id: string, items: RFQItemInput[]): Promise<RFQ> =>
    apiPut<RFQ>(`/rfqs/${id}/items`, { items }),

  /** POST /rfqs/{id}/submit — submit DRAFT (validates ≥1 item) */
  submit: (id: string): Promise<RFQ> => apiPost<RFQ>(`/rfqs/${id}/submit`),

  /** POST /rfqs/{id}/cancel — cancel (customer: DRAFT only; IDS: any) */
  cancel: (id: string, reason?: string): Promise<RFQ> =>
    apiPost<RFQ>(`/rfqs/${id}/cancel`, { reason }),

  /** POST /rfqs/{id}/documents — attach document metadata */
  attachDocument: (
    id: string,
    data: {
      document_type: string;
      title: string;
      file_key: string;
      file_name: string;
      file_size_bytes?: number;
      mime_type?: string;
    },
  ): Promise<RFQDocument> =>
    apiPost<RFQDocument>(`/rfqs/${id}/documents`, data),

  // ---------------------------------------------------------------- //
  // IDS internal
  // ---------------------------------------------------------------- //

  /** POST /rfqs/{id}/assign — assign to IDS sales rep */
  assign: (id: string, assignee_id: string | null): Promise<RFQ> =>
    apiPost<RFQ>(`/rfqs/${id}/assign`, { assignee_id }),

  /** POST /rfqs/{id}/status — IDS: transition status */
  updateStatus: (
    id: string,
    status: string,
    internal_notes?: string,
  ): Promise<RFQ> =>
    apiPost<RFQ>(`/rfqs/${id}/status`, { status, internal_notes }),
};
