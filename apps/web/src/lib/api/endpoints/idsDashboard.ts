/**
 * IDS Internal Dashboard API endpoint.
 * Maps to /api/v1/dashboard/internal
 *
 * Security: requires dashboard:internal (IDS_ADMIN, IDS_MANAGER only).
 * Never call this from customer-facing pages.
 */
import { apiGet } from "@/lib/api/client";
import type { IDSDashboardResponse } from "@/types/dashboard";

export interface IDSDashboardParams {
  from_date?: string;  // ISO date YYYY-MM-DD
  to_date?: string;
}

export const idsDashboardApi = {
  /**
   * GET /dashboard/internal — aggregated IDS KPIs.
   * Requires dashboard:internal permission.
   * Returns 403 for customer roles.
   */
  getInternal: (params?: IDSDashboardParams): Promise<IDSDashboardResponse> =>
    apiGet<IDSDashboardResponse>("/dashboard/internal", { params }),
};
