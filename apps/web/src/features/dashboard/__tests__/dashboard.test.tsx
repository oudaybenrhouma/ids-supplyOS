/**
 * Customer dashboard tests.
 * Tests: role-aware rendering, KPI counts, loading/error/empty states.
 * All API calls are mocked — no real HTTP.
 */
import { render, screen, waitFor } from "@testing-library/react";
import "@testing-library/jest-dom";
import React from "react";

// ------------------------------------------------------------------ //
// Mocks
// ------------------------------------------------------------------ //

const mockCan = jest.fn().mockReturnValue(true);
let mockUserRole = "CUSTOMER_ADMIN";

jest.mock("@/lib/auth/auth-context", () => ({
  useAuth: jest.fn(() => ({
    user: {
      id: "user-1",
      email: "admin@chemiq.tn",
      full_name: "Karim Ben Salah",
      role: mockUserRole,
      organization_id: "org-1",
      is_active: true,
      is_email_verified: true,
      preferred_language: "fr",
      avatar_url: null,
      last_login_at: null,
      created_at: "2026-01-01T00:00:00Z",
    },
    isLoading: false,
    isAuthenticated: true,
    can: mockCan,
    isIDSInternal: false,
    isCustomer: true,
    logout: jest.fn(),
  })),
  usePermission: (p: string) => mockCan(p),
}));

jest.mock("next/navigation", () => ({
  useRouter: () => ({ push: jest.fn(), replace: jest.fn() }),
  usePathname: () => "/dashboard",
  useSearchParams: () => new URLSearchParams(),
}));

jest.mock("next/link", () => ({
  __esModule: true,
  default: ({ children, href }: { children: React.ReactNode; href: string }) => (
    <a href={href}>{children}</a>
  ),
}));

// Mock TanStack Query
const mockUseQuery = jest.fn();
jest.mock("@tanstack/react-query", () => ({
  useQuery: (...args: unknown[]) => mockUseQuery(...args),
  useQueryClient: () => ({ invalidateQueries: jest.fn() }),
}));

// ------------------------------------------------------------------ //
// Test data factories
// ------------------------------------------------------------------ //

function makeRFQResponse(items: unknown[] = [], total = 0) {
  return {
    data: { items, total, page: 1, page_size: 5 },
    isLoading: false,
    error: null,
    refetch: jest.fn(),
  };
}

function makeQuoteResponse(items: unknown[] = [], total = 0) {
  return {
    data: { items, total, page: 1, page_size: 5 },
    isLoading: false,
    error: null,
    refetch: jest.fn(),
  };
}

function makeOrderResponse(items: unknown[] = [], total = 0) {
  return {
    data: { items, total, page: 1, page_size: 5 },
    isLoading: false,
    error: null,
    refetch: jest.fn(),
  };
}

function makeComplianceResponse(data: unknown = null) {
  return {
    data,
    isLoading: false,
    error: null,
    refetch: jest.fn(),
  };
}

function makeInventoryResponse(data: unknown[] | null = []) {
  return {
    data,
    isLoading: false,
    error: null,
    refetch: jest.fn(),
  };
}

const EMPTY_COMPLIANCE = {
  organization_id: "org-1",
  as_of_date: "2026-07-31",
  expired_count: 0,
  expiring_30_count: 0,
  expiring_60_count: 0,
  expiring_90_count: 0,
  total_at_risk: 0,
  expired: [],
  expiring_30: [],
  expiring_60: [],
  expiring_90: [],
};

const COMPLIANCE_WITH_ALERTS = {
  ...EMPTY_COMPLIANCE,
  expired_count: 2,
  expiring_30_count: 3,
  total_at_risk: 5,
  expired: [
    {
      id: "ci-1",
      title: "Inspection chaudière B-101",
      requirement_type: "safety_inspection",
      status: "active",
      expiry_date: "2026-06-01",
      days_until_expiry: -30,
      has_document: true,
      document_file_name: "cert.pdf",
      organization_id: "org-1",
      asset_id: null,
      site_id: null,
      standard: "ISO 9001",
      renewal_reminder_days: 30,
      created_at: "2026-01-01T00:00:00Z",
      updated_at: "2026-01-01T00:00:00Z",
    },
  ],
  expiring_30: [
    {
      id: "ci-2",
      title: "Cert ATEX P-045",
      requirement_type: "atex_certification",
      status: "active",
      expiry_date: "2026-08-15",
      days_until_expiry: 15,
      has_document: false,
      document_file_name: null,
      organization_id: "org-1",
      asset_id: null,
      site_id: null,
      standard: "ATEX",
      renewal_reminder_days: 30,
      created_at: "2026-01-01T00:00:00Z",
      updated_at: "2026-01-01T00:00:00Z",
    },
  ],
};

const SAMPLE_RFQ = {
  id: "rfq-1",
  organization_id: "org-1",
  reference_number: "RFQ-CHEMIQ-202607-0001",
  subject: "Vannes DN50",
  status: "submitted",
  created_at: "2026-07-30T10:00:00Z",
  updated_at: "2026-07-30T10:00:00Z",
  submitted_at: "2026-07-30T10:00:00Z",
  items: [],
  documents: [],
  site_id: null,
  created_by: "user-1",
  assigned_to: null,
  customer_reference: null,
  description: null,
  required_delivery_date: null,
  delivery_address: null,
  special_requirements: null,
  reviewed_at: null,
  quoted_at: null,
  closed_at: null,
  ai_extracted: false,
};

const SAMPLE_QUOTE = {
  id: "quote-1",
  organization_id: "org-1",
  reference_number: "QT-202607-00001",
  status: "sent",
  total: "1190.0000",
  currency: "TND",
  created_at: "2026-07-30T10:00:00Z",
  updated_at: "2026-07-30T10:00:00Z",
  expires_at: "2026-08-28T10:00:00Z",
  items: [],
  documents: [],
  rfq_id: null,
  created_by: "user-ids",
  approved_by: null,
  customer_reference: null,
  subtotal: "1000.0000",
  tax_rate: "0.19",
  tax_amount: "190.0000",
  payment_terms: null,
  delivery_terms: null,
  delivery_days: null,
  validity_days: 30,
  notes_to_customer: null,
  approved_at: null,
  sent_at: "2026-07-30T10:00:00Z",
  accepted_at: null,
  rejected_at: null,
  rejection_reason: null,
  ai_draft: false,
};

const SAMPLE_ORDER = {
  id: "order-1",
  organization_id: "org-1",
  reference_number: "ORD-202607-00001",
  status: "confirmed",
  total: "1190.0000",
  currency: "TND",
  created_at: "2026-07-30T10:00:00Z",
  updated_at: "2026-07-30T10:00:00Z",
  quote_id: "quote-1",
  created_by: "user-1",
  customer_po_number: null,
  subtotal: "1000.0000",
  tax_amount: "190.0000",
  delivery_address: null,
  requested_delivery_date: null,
  confirmed_delivery_date: null,
  actual_delivery_date: null,
  tracking_number: null,
  carrier: null,
  notes: null,
  confirmed_at: "2026-07-30T11:00:00Z",
  shipped_at: null,
  delivered_at: null,
  cancelled_at: null,
  items: [],
  events: [],
  documents: [],
};

// ------------------------------------------------------------------ //
// Setup default query returns
// ------------------------------------------------------------------ //

function setupQueryMocks({
  rfqItems = [] as unknown[],
  rfqTotal = 0,
  quoteItems = [] as unknown[],
  quoteTotal = 0,
  orderItems = [] as unknown[],
  orderTotal = 0,
  complianceData = EMPTY_COMPLIANCE as unknown,
  inventoryData = [] as unknown[],
  rfqLoading = false,
  quoteLoading = false,
  orderLoading = false,
} = {}) {
  // useQuery is called multiple times for different keys
  // We match based on call order: rfqs, quotes, orders, compliance, inventory
  let callCount = 0;
  mockUseQuery.mockImplementation(() => {
    const idx = callCount++;
    if (idx === 0) return makeRFQResponse(rfqItems, rfqTotal);
    if (idx === 1) return makeQuoteResponse(quoteItems, quoteTotal);
    if (idx === 2) return makeOrderResponse(orderItems, orderTotal);
    if (idx === 3) return makeComplianceResponse(complianceData);
    if (idx === 4) return makeInventoryResponse(inventoryData);
    return { data: null, isLoading: false, error: null };
  });
}

// ------------------------------------------------------------------ //
// Tests
// ------------------------------------------------------------------ //

import { WelcomeBanner } from "../components/WelcomeBanner";
import { DashboardKPIs } from "../components/DashboardKPIs";
import { ComplianceAlerts } from "../components/ComplianceAlerts";
import { LowStockAlerts } from "../components/LowStockAlerts";
import { QuickActions } from "../components/QuickActions";
import { RecentRFQs } from "../components/RecentRFQs";
import { CustomerDashboard } from "../CustomerDashboard";

describe("WelcomeBanner", () => {
  it("renders greeting with user name", () => {
    render(<WelcomeBanner />);
    expect(screen.getByText(/karim/i)).toBeInTheDocument();
  });

  it("renders role label", () => {
    render(<WelcomeBanner />);
    // Role label rendered below greeting
    expect(
      screen.getByText(/administrateur client/i),
    ).toBeInTheDocument();
  });

  it("renders role-specific subtitle for CUSTOMER_ADMIN", () => {
    render(<WelcomeBanner />);
    expect(
      screen.getByText(/gérez vos demandes/i),
    ).toBeInTheDocument();
  });
});

describe("QuickActions", () => {
  beforeEach(() => {
    mockCan.mockReturnValue(true);
  });

  it("renders 'Nouvelle demande' when rfq:create is granted", () => {
    render(<QuickActions />);
    expect(screen.getByText("Nouvelle demande")).toBeInTheDocument();
  });

  it("hides 'Nouvelle demande' when rfq:create is denied", () => {
    mockCan.mockImplementation((p: string) => p !== "rfq:create");
    render(<QuickActions />);
    expect(screen.queryByText("Nouvelle demande")).not.toBeInTheDocument();
  });

  it("always shows 'Contacter IDS'", () => {
    render(<QuickActions />);
    expect(screen.getByText("Contacter IDS")).toBeInTheDocument();
  });
});

describe("DashboardKPIs", () => {
  beforeEach(() => {
    mockCan.mockReturnValue(true);
    setupQueryMocks({
      rfqItems: [SAMPLE_RFQ],
      rfqTotal: 1,
      quoteItems: [SAMPLE_QUOTE],
      quoteTotal: 1,
      orderItems: [SAMPLE_ORDER],
      orderTotal: 1,
      complianceData: COMPLIANCE_WITH_ALERTS,
    });
  });

  it("renders KPI cards for customer admin", () => {
    render(<DashboardKPIs />);
    expect(screen.getByText("Demandes en cours")).toBeInTheDocument();
    expect(screen.getByText("Devis à valider")).toBeInTheDocument();
    expect(screen.getByText("Commandes actives")).toBeInTheDocument();
    expect(screen.getByText("Alertes conformité")).toBeInTheDocument();
  });

  it("hides RFQ KPI when rfq:read:own is denied", () => {
    mockCan.mockImplementation((p: string) => p !== "rfq:read:own");
    render(<DashboardKPIs />);
    expect(screen.queryByText("Demandes en cours")).not.toBeInTheDocument();
  });

  it("shows loading skeleton while data loads", () => {
    mockUseQuery.mockReturnValue({ data: undefined, isLoading: true, error: null });
    const { container } = render(<DashboardKPIs />);
    expect(container.querySelector(".animate-pulse")).toBeInTheDocument();
  });
});

describe("ComplianceAlerts", () => {
  beforeEach(() => {
    mockCan.mockReturnValue(true);
  });

  it("shows 'Conformité à jour' when no items at risk", () => {
    setupQueryMocks({ complianceData: EMPTY_COMPLIANCE });
    render(<ComplianceAlerts />);
    expect(screen.getByText("Conformité à jour")).toBeInTheDocument();
  });

  it("shows alert counts when items are at risk", () => {
    setupQueryMocks({ complianceData: COMPLIANCE_WITH_ALERTS });
    render(<ComplianceAlerts />);
    expect(screen.getByText(/2 expiré/i)).toBeInTheDocument();
    expect(screen.getByText(/3 expire dans 30j/i)).toBeInTheDocument();
  });

  it("shows compliance item title", () => {
    setupQueryMocks({ complianceData: COMPLIANCE_WITH_ALERTS });
    render(<ComplianceAlerts />);
    expect(screen.getByText("Inspection chaudière B-101")).toBeInTheDocument();
  });

  it("shows loading state", () => {
    mockUseQuery.mockImplementation((_, idx) => ({
      data: null,
      isLoading: true,
      error: null,
      refetch: jest.fn(),
    }));
    render(<ComplianceAlerts />);
    expect(screen.getByText(/chargement des alertes/i)).toBeInTheDocument();
  });

  it("shows error state when query fails", () => {
    setupQueryMocks({});
    // Override just the compliance query
    let callCount = 0;
    mockUseQuery.mockImplementation(() => {
      const idx = callCount++;
      if (idx === 3) {
        return {
          data: null,
          isLoading: false,
          error: new Error("Network error"),
          refetch: jest.fn(),
        };
      }
      return { data: null, isLoading: false, error: null, refetch: jest.fn() };
    });
    render(<ComplianceAlerts />);
    expect(
      screen.getByText(/impossible de charger les alertes conformité/i),
    ).toBeInTheDocument();
  });
});

describe("LowStockAlerts", () => {
  beforeEach(() => {
    mockCan.mockReturnValue(true);
  });

  const SAMPLE_LOW_STOCK = [
    {
      id: "item-1",
      location_id: "loc-1",
      organization_id: "org-1",
      product_id: "prod-abc12345",
      current_quantity: "2",
      min_quantity: "10",
      max_quantity: "50",
      unit_of_measure: "pcs",
      reorder_point: "10",
      reorder_quantity: "20",
      is_active: true,
      is_low_stock: true,
      quantity_to_reorder: "20",
      last_count_at: null,
      created_at: "2026-01-01T00:00:00Z",
      updated_at: "2026-01-01T00:00:00Z",
    },
  ];

  it("shows 'Tous les stocks suffisants' when no low-stock items", () => {
    setupQueryMocks({ inventoryData: [] });
    render(<LowStockAlerts />);
    expect(
      screen.getByText("Tous les stocks sont suffisants"),
    ).toBeInTheDocument();
  });

  it("shows low-stock item row", () => {
    setupQueryMocks({ inventoryData: SAMPLE_LOW_STOCK });
    render(<LowStockAlerts />);
    // Shows product id truncated
    expect(screen.getByText(/produit prod-ab/i)).toBeInTheDocument();
  });

  it("shows Faible badge for low stock items", () => {
    setupQueryMocks({ inventoryData: SAMPLE_LOW_STOCK });
    render(<LowStockAlerts />);
    expect(screen.getByText("Faible")).toBeInTheDocument();
  });
});

describe("RecentRFQs", () => {
  beforeEach(() => {
    mockCan.mockReturnValue(true);
  });

  it("renders RFQ reference number", () => {
    setupQueryMocks({ rfqItems: [SAMPLE_RFQ], rfqTotal: 1 });
    render(<RecentRFQs />);
    expect(
      screen.getByText("RFQ-CHEMIQ-202607-0001"),
    ).toBeInTheDocument();
  });

  it("renders status badge", () => {
    setupQueryMocks({ rfqItems: [SAMPLE_RFQ], rfqTotal: 1 });
    render(<RecentRFQs />);
    expect(screen.getByText("Soumis")).toBeInTheDocument();
  });

  it("shows empty state when no RFQs", () => {
    setupQueryMocks({ rfqItems: [], rfqTotal: 0 });
    render(<RecentRFQs />);
    expect(screen.getByText("Aucune demande")).toBeInTheDocument();
  });

  it("shows loading skeleton", () => {
    let callCount = 0;
    mockUseQuery.mockImplementation(() => {
      callCount++;
      return { data: undefined, isLoading: true, error: null };
    });
    const { container } = render(<RecentRFQs />);
    expect(container.querySelector(".animate-pulse")).toBeInTheDocument();
  });
});

describe("CustomerDashboard role layout", () => {
  beforeEach(() => {
    mockCan.mockReturnValue(true);
    setupQueryMocks({
      rfqItems: [SAMPLE_RFQ],
      rfqTotal: 1,
      quoteItems: [SAMPLE_QUOTE],
      quoteTotal: 1,
      orderItems: [SAMPLE_ORDER],
      orderTotal: 1,
      complianceData: EMPTY_COMPLIANCE,
    });
  });

  it("renders WelcomeBanner for all customer roles", () => {
    render(<CustomerDashboard />);
    expect(screen.getByText(/karim/i)).toBeInTheDocument();
  });

  it("renders QuickActions", () => {
    render(<CustomerDashboard />);
    // "Nouvelle demande" appears in QuickActions and possibly EmptyState
    const els = screen.getAllByText(/nouvelle demande/i);
    expect(els.length).toBeGreaterThan(0);
  });

  it("shows recent RFQs for CUSTOMER_ADMIN", () => {
    render(<CustomerDashboard />);
    expect(screen.getAllByText(/dernières demandes/i).length).toBeGreaterThan(0);
  });

  it("HSE role shows compliance section prominently", () => {
    mockUserRole = "CUSTOMER_HSE";
    setupQueryMocks({ complianceData: COMPLIANCE_WITH_ALERTS });
    render(<CustomerDashboard />);
    // ComplianceAlerts section title visible
    expect(screen.getAllByText(/alertes conformité/i).length).toBeGreaterThan(0);
    mockUserRole = "CUSTOMER_ADMIN";
  });
});
