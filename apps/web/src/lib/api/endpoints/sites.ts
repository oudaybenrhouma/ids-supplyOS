/**
 * Organization sites API endpoints.
 * Used in RFQ form to populate delivery site dropdown.
 */
import { apiGet } from "@/lib/api/client";
import type { PaginatedResponse } from "@/types";

export interface Site {
  id: string;
  organization_id: string;
  name: string;
  site_code: string | null;
  address: string | null;
  city: string | null;
  postal_code: string | null;
  contact_name: string | null;
  contact_email: string | null;
  contact_phone: string | null;
  is_active: boolean;
}

export const sitesApi = {
  /** GET /organizations/{orgId}/sites — list active sites for an org */
  list: (orgId: string): Promise<PaginatedResponse<Site>> =>
    apiGet<PaginatedResponse<Site>>(`/organizations/${orgId}/sites`, {
      params: { page_size: 100 },
    }),
};
