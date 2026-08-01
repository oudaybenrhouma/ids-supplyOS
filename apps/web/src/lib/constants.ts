/**
 * Application-wide constants.
 * Centralised here to avoid magic strings.
 */

export const APP_NAME = "IDS SupplyOS";
export const APP_VERSION = "0.1.0";

// API
export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";
export const API_V1 = `${API_BASE_URL}/api/v1`;

// Pagination
export const DEFAULT_PAGE_SIZE = 25;
export const MAX_PAGE_SIZE = 200;

// Auth cookie names (must match backend)
export const ACCESS_COOKIE_NAME = "ids_access";
export const REFRESH_COOKIE_NAME = "ids_refresh";
export const CSRF_COOKIE_NAME = "ids_csrf";

// Query keys — centralised to avoid typos
export const QUERY_KEYS = {
  me: ["auth", "me"] as const,
  notifications: ["notifications"] as const,
  // Organizations
  organizations: ["organizations"] as const,
  organization: (id: string) => ["organizations", id] as const,
  // Products
  products: ["products"] as const,
  product: (id: string) => ["products", id] as const,
  categories: ["product-categories"] as const,
  // RFQs
  rfqs: ["rfqs"] as const,
  rfq: (id: string) => ["rfqs", id] as const,
  // Quotes
  quotes: ["quotes"] as const,
  quote: (id: string) => ["quotes", id] as const,
  // Orders
  orders: ["orders"] as const,
  order: (id: string) => ["orders", id] as const,
  // Compliance
  compliance: ["compliance"] as const,
  complianceDoc: (id: string) => ["compliance", id] as const,
  complianceExpiry: (orgId: string) => ["compliance", "expiry", orgId] as const,
  // CRM
  crmActivities: ["crm-activities"] as const,
  // Inventory
  inventory: ["inventory"] as const,
  inventoryLocations: (orgId: string) => ["inventory", "locations", orgId] as const,
  inventoryLocation: (id: string, orgId: string) => ["inventory", "location", id, orgId] as const,
  inventoryItems: (orgId: string, locationId?: string) =>
    ["inventory", "items", orgId, locationId ?? "all"] as const,
  inventoryItem: (id: string, orgId: string) => ["inventory", "item", id, orgId] as const,
  inventoryEvents: (itemId: string, orgId: string) =>
    ["inventory", "events", itemId, orgId] as const,
  inventoryLowStock: (orgId: string) => ["inventory", "low-stock", orgId] as const,
  replenishmentOrders: (orgId: string) => ["inventory", "replenishment", orgId] as const,
  replenishmentOrder: (id: string, orgId: string) =>
    ["inventory", "replenishment", id, orgId] as const,
  // Dashboard
  dashboard: ["dashboard"] as const,
  dashboardKPIs: (orgId: string) => ["dashboard", "kpis", orgId] as const,
} as const;

// Role display labels (French primary)
export const ROLE_LABELS: Record<string, string> = {
  IDS_ADMIN: "Administrateur IDS",
  IDS_MANAGER: "Manager IDS",
  IDS_SALES: "Commercial IDS",
  IDS_ENGINEER: "Ingénieur IDS",
  IDS_WAREHOUSE: "Magasinier IDS",
  IDS_SUPPORT: "Support IDS",
  CUSTOMER_ADMIN: "Administrateur Client",
  CUSTOMER_BUYER: "Acheteur",
  CUSTOMER_APPROVER: "Approbateur",
  CUSTOMER_HSE: "HSE",
  CUSTOMER_MAINTENANCE: "Maintenance",
  SUPPLIER_USER: "Fournisseur",
  PARTNER_USER: "Partenaire",
};

// Status display labels (French)
export const RFQ_STATUS_LABELS: Record<string, string> = {
  draft: "Brouillon",
  submitted: "Soumis",
  in_review: "En cours d'examen",
  quoted: "Devisé",
  converted: "Converti",
  cancelled: "Annulé",
};

export const QUOTE_STATUS_LABELS: Record<string, string> = {
  draft: "Brouillon",
  pending_internal_approval: "En attente d'approbation",
  approved: "Approuvé",
  sent: "Envoyé",
  accepted: "Accepté",
  rejected: "Refusé",
  expired: "Expiré",
  cancelled: "Annulé",
};

export const ORDER_STATUS_LABELS: Record<string, string> = {
  pending: "En attente",
  confirmed: "Confirmé",
  processing: "En traitement",
  partially_shipped: "Partiellement expédié",
  shipped: "Expédié",
  delivered: "Livré",
  cancelled: "Annulé",
};

// Currency
export const CURRENCY_SYMBOL: Record<string, string> = {
  TND: "TND",
  EUR: "€",
  USD: "$",
};

// File upload limits
export const MAX_FILE_SIZE_MB = 25;
export const MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024;
export const ALLOWED_DOCUMENT_TYPES = [
  "application/pdf",
  "image/jpeg",
  "image/png",
  "image/webp",
  "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
  "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
  "application/msword",
  "application/vnd.ms-excel",
];
