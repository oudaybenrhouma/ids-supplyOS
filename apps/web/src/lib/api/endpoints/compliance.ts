/**
 * Compliance API endpoints — assets, items, events, expiry, audit-pack.
 * All data is tenant-scoped (organization_id required).
 * document_file_key is NEVER returned to the client — only has_document + file_name.
 */
import { apiGet, apiPost, apiPatch } from "@/lib/api/client";
import type { PaginatedResponse } from "@/types";
import type {
  CustomerAsset,
  ComplianceItem,
  ComplianceEvent,
  ExpirySummary,
  AuditPackResponse,
  CreateComplianceItemPayload,
  UpdateComplianceItemPayload,
  LinkDocumentPayload,
} from "@/types/compliance";

export type { ComplianceItem, ExpirySummary } from "@/types/compliance";

export interface ListComplianceParams {
  organization_id: string;
  page?: number;
  page_size?: number;
  status?: string;
  asset_id?: string;
  site_id?: string;
  requirement_type?: string;
}

export interface ListAssetsParams {
  organization_id: string;
  site_id?: string;
  asset_type?: string;
  active_only?: boolean;
  page?: number;
  page_size?: number;
}

export const complianceApi = {
  // ---------------------------------------------------------------- //
  // Assets
  // ---------------------------------------------------------------- //

  listAssets: (params: ListAssetsParams): Promise<PaginatedResponse<CustomerAsset>> =>
    apiGet<PaginatedResponse<CustomerAsset>>("/compliance/assets", { params }),

  getAsset: (assetId: string, organization_id: string): Promise<CustomerAsset> =>
    apiGet<CustomerAsset>(`/compliance/assets/${assetId}`, {
      params: { organization_id },
    }),

  // ---------------------------------------------------------------- //
  // Compliance items
  // ---------------------------------------------------------------- //

  listItems: (params: ListComplianceParams): Promise<PaginatedResponse<ComplianceItem>> =>
    apiGet<PaginatedResponse<ComplianceItem>>("/compliance/items", { params }),

  getItem: (itemId: string, organization_id: string): Promise<ComplianceItem> =>
    apiGet<ComplianceItem>(`/compliance/items/${itemId}`, {
      params: { organization_id },
    }),

  createItem: (
    data: CreateComplianceItemPayload,
  ): Promise<ComplianceItem> =>
    apiPost<ComplianceItem>("/compliance/items", data),

  updateItem: (
    itemId: string,
    organization_id: string,
    data: UpdateComplianceItemPayload,
  ): Promise<ComplianceItem> =>
    apiPatch<ComplianceItem>(`/compliance/items/${itemId}`, data, {
      params: { organization_id },
    }),

  archiveItem: (
    itemId: string,
    organization_id: string,
  ): Promise<ComplianceItem> =>
    apiPost<ComplianceItem>(`/compliance/items/${itemId}/archive`, null, {
      params: { organization_id },
    }),

  /** Link a previously uploaded document to a compliance item */
  linkDocument: (
    itemId: string,
    organization_id: string,
    data: LinkDocumentPayload,
  ): Promise<ComplianceItem> =>
    apiPost<ComplianceItem>(`/compliance/items/${itemId}/link-doc`, data, {
      params: { organization_id },
    }),

  // ---------------------------------------------------------------- //
  // Events
  // ---------------------------------------------------------------- //

  listEvents: (
    itemId: string,
    organization_id: string,
  ): Promise<ComplianceEvent[]> =>
    apiGet<ComplianceEvent[]>(`/compliance/items/${itemId}/events`, {
      params: { organization_id },
    }),

  createEvent: (
    itemId: string,
    organization_id: string,
    data: {
      event_type: string;
      description?: string;
      due_date?: string;
    },
  ): Promise<ComplianceEvent> =>
    apiPost<ComplianceEvent>(`/compliance/items/${itemId}/events`, data, {
      params: { organization_id },
    }),

  completeEvent: (
    eventId: string,
    organization_id: string,
  ): Promise<ComplianceEvent> =>
    apiPost<ComplianceEvent>(`/compliance/events/${eventId}/complete`, null, {
      params: { organization_id },
    }),

  // ---------------------------------------------------------------- //
  // Expiry / dashboard
  // ---------------------------------------------------------------- //

  expirySummary: (organization_id: string): Promise<ExpirySummary> =>
    apiGet<ExpirySummary>("/compliance/expiry", { params: { organization_id } }),

  expiring: (params: {
    organization_id: string;
    within_days?: number;
    include_expired?: boolean;
  }): Promise<ComplianceItem[]> =>
    apiGet<ComplianceItem[]>("/compliance/expiring", { params }),

  // ---------------------------------------------------------------- //
  // Audit pack
  // ---------------------------------------------------------------- //

  auditPack: (params: {
    organization_id: string;
    site_id?: string;
    asset_id?: string;
  }): Promise<AuditPackResponse> =>
    apiGet<AuditPackResponse>("/compliance/audit-pack", { params }),
};
