/**
 * IDS Dashboard feature — public exports.
 * Only import from this file in IDS-gated pages.
 */
export { IDSDashboard } from "./IDSDashboard";
export { IDSKPISection } from "./components/IDSKPISection";
export { IDSAlertsSection } from "./components/IDSAlertsSection";
export { RFQPipelineChart } from "./components/RFQPipelineChart";
export { QuoteAgingPanel } from "./components/QuoteAgingPanel";
export { IDSDashboardFilters } from "./components/IDSDashboardFilters";
export { IDSRecentRFQsPanel } from "./components/IDSRecentRFQsPanel";
export { IDSRecentQuotesPanel } from "./components/IDSRecentQuotesPanel";
export { IDSRecentOrdersPanel } from "./components/IDSRecentOrdersPanel";
export {
  useIDSDashboardKPIs,
  useIDSRecentRFQs,
  useIDSRecentQuotes,
  useIDSRecentOrders,
} from "./hooks/useIDSDashboard";
