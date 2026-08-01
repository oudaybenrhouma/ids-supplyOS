/**
 * Quote API endpoints — full CRUD for IDS, read + accept/reject for customers.
 * Backend selects QuotePublicSchema vs QuoteInternalSchema based on caller role.
 */
import { apiGet, apiPost, apiPatch, apiPut } from "@/lib/api/client";
import type { PaginatedResponse } from "@/types";
import type {
  QuotePublic,
  QuoteInternal,
  ListQuotesParams,
  CreateQuotePayload,
  UpdateQuotePayload,
  QuoteLineInput,
} from "@/types/quote";

export const quotesApi = {
  // ---------------------------------------------------------------- //
  // Customer + IDS
  // ---------------------------------------------------------------- //

  /** GET /quotes — list (customer: own org; IDS: all) */
  list: (params?: ListQuotesParams): Promise<PaginatedResponse<QuotePublic>> =>
    apiGet<PaginatedResponse<QuotePublic>>("/quotes", { params }),

  /** GET /quotes/{id} */
  get: (id: string): Promise<QuotePublic> =>
    apiGet<QuotePublic>(`/quotes/${id}`),

  /** POST /quotes/{id}/accept — customer accepts a SENT quote */
  accept: (id: string): Promise<{
    quote: QuotePublic;
    order: { id: string; reference_number: string; status: string; total: string };
    message: string;
  }> => apiPost(`/quotes/${id}/accept`),

  /** POST /quotes/{id}/reject — customer rejects a SENT quote */
  reject: (id: string, reason?: string): Promise<QuotePublic> =>
    apiPost<QuotePublic>(`/quotes/${id}/reject`, { reason }),

  // ---------------------------------------------------------------- //
  // IDS internal
  // ---------------------------------------------------------------- //

  /** POST /quotes — create draft (IDS only) */
  create: (data: CreateQuotePayload): Promise<QuoteInternal> =>
    apiPost<QuoteInternal>("/quotes", data),

  /** PATCH /quotes/{id} — update draft (IDS only) */
  update: (id: string, data: UpdateQuotePayload): Promise<QuoteInternal> =>
    apiPatch<QuoteInternal>(`/quotes/${id}`, data),

  /** PUT /quotes/{id}/lines — replace all lines (IDS only) */
  setLines: (id: string, lines: QuoteLineInput[]): Promise<QuoteInternal> =>
    apiPut<QuoteInternal>(`/quotes/${id}/lines`, { lines }),

  /** POST /quotes/{id}/submit-approval — submit for internal approval */
  submitApproval: (id: string): Promise<QuoteInternal> =>
    apiPost<QuoteInternal>(`/quotes/${id}/submit-approval`),

  /** POST /quotes/{id}/approve — approve (IDS_MANAGER+) */
  approve: (id: string): Promise<QuoteInternal> =>
    apiPost<QuoteInternal>(`/quotes/${id}/approve`),

  /** POST /quotes/{id}/send — send to customer + generate PDF */
  send: (id: string): Promise<QuoteInternal> =>
    apiPost<QuoteInternal>(`/quotes/${id}/send`),

  /** POST /quotes/{id}/expire — mark as expired (IDS only) */
  expire: (id: string): Promise<QuoteInternal> =>
    apiPost<QuoteInternal>(`/quotes/${id}/expire`),

  /** POST /quotes/{id}/cancel — cancel non-terminal quote (IDS only) */
  cancel: (id: string, reason?: string): Promise<QuoteInternal> =>
    apiPost<QuoteInternal>(`/quotes/${id}/cancel`, { reason }),

  /** GET /quotes/{id}/download-url — presigned PDF URL */
  getDownloadUrl: async (id: string): Promise<string> => {
    const resp = await apiGet<{ download_url: string; filename: string }>(
      `/documents/${id}/download-url`,
    );
    return resp.download_url;
  },
};
