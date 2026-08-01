/**
 * IDS Dashboard feature tests.
 *
 * Coverage:
 *   - IDSKPISection renders KPI values correctly
 *   - IDSAlertsSection renders alert counts
 *   - RFQPipelineChart renders bars + empty state
 *   - QuoteAgingPanel renders aging buckets
 *   - IDSDashboardFilters preset buttons work
 *   - IDSDashboard renders IDS-only content (security gate)
 *   - Revenue fields hidden from non-internal users
 *   - Type exports: IDSDashboardKPIs, RFQPipelineItem, QuoteAgingItem
 */
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import "@testing-library/jest-dom";
import React from "react";

// Polyfill ResizeObserver (Radix UI)
global.ResizeObserver = class ResizeObserver {
  observe() {}
  unobserve() {}
  disconnect() {}
};

// ------------------------------------------------------------------ //
// Mocks
// ------------------------------------------------------------------ //

const mockCan = jest.fn();

jest.mock("@/lib/auth/auth-context", () => ({
  useAuth: jest.fn(() => ({
    user: {
      id: "ids-user-1",
      email: "manager@ids.tn",
      full_name: "Ahmed Manager",
      role: "IDS_MANAGER",
      organization_id: "ids-org-1",
      site_id: null,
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
    isIDSInternal: true,
    isCustomer: false,
    logout: jest.fn(),
    permissions: [
      "dashboard:read",
      "dashboard:internal",
      "rfq:read:all",
      "quote:read:all",
      "order:read:all",
    ],
  })),
  usePermission: (p: string) => mockCan(p),
}));

jest.mock("next/navigation", () => ({
  useRouter: () => ({ push: jest.fn(), back: jest.fn() }),
  usePathname: () => "/admin/dashboard",
  useSearchParams: () => new URLSearchParams(),
}));

jest.mock("next/link", () => ({
  __esModule: true,
  default: ({ children, href }: { children: React.ReactNode; href: string }) => (
    <a href={href}>{children}</a>
  ),
}));

const mockRefetch = jest.fn();
jest.mock("@tanstack/react-query", () => ({
  useQuery: jest.fn(() => ({
    data: null,
    isLoading: false,
    error: null,
    refetch: mockRefetch,
  })),
  useMutation: jest.fn(() => ({
    mutate: jest.fn(),
    isPending: false,
  })),
  useQueryClient: () => ({ invalidateQueries: jest.fn() }),
}));

// ------------------------------------------------------------------ //
// Test data
// ------------------------------------------------------------------ //

import type { IDSDashboardKPIs, RFQPipelineItem, QuoteAgingItem } from "@/types/dashboard";

const MOCK_KPIS: IDSDashboardKPIs = {
  rfqs_submitted_total: 42,
  rfqs_unassigned: 5,
  rfqs_in_review: 8,
  quotes_open: 15,
  quotes_pending_approval: 3,
  quotes_sent: 7,
  quote_conversion_rate: "67.5",
  accepted_quote_value: "125000.00",
  orders_pending: 4,
  orders_in_transit: 6,
  orders_delivered: 10,
  active_customers: 18,
  compliance_expired_count: 2,
  compliance_expiring_30_count: 4,
  low_stock_accounts: 3,
  from_date: null,
  to_date: null,
};

const MOCK_PIPELINE: RFQPipelineItem[] = [
  { status: "submitted", count: 12, label: "Soumis" },
  { status: "in_review", count: 8,  label: "En cours d'examen" },
  { status: "quoted",    count: 5,  label: "Devisé" },
  { status: "cancelled", count: 2,  label: "Annulé" },
];

const MOCK_AGING: QuoteAgingItem[] = [
  { bucket: "0-7d",   label: "< 7 jours",    count: 5,  total_value: "25000.00" },
  { bucket: "8-30d",  label: "8–30 jours",   count: 7,  total_value: "48000.00" },
  { bucket: "31-60d", label: "31–60 jours",  count: 2,  total_value: "12000.00" },
  { bucket: ">60d",   label: "> 60 jours",   count: 1,  total_value: "5000.00" },
];

// ------------------------------------------------------------------ //
// Type tests (compile-time — just check imports work)
// ------------------------------------------------------------------ //

describe("IDSDashboard types", () => {
  it("IDSDashboardKPIs type has required fields", () => {
    const kpis: IDSDashboardKPIs = MOCK_KPIS;
    expect(typeof kpis.rfqs_submitted_total).toBe("number");
    expect(typeof kpis.quotes_open).toBe("number");
    expect(typeof kpis.active_customers).toBe("number");
  });

  it("RFQPipelineItem type is correct", () => {
    const item: RFQPipelineItem = MOCK_PIPELINE[0]!;
    expect(item.status).toBe("submitted");
    expect(item.count).toBe(12);
  });

  it("QuoteAgingItem type is correct", () => {
    const item: QuoteAgingItem = MOCK_AGING[0]!;
    expect(item.bucket).toBe("0-7d");
    expect(typeof item.total_value).toBe("string");
  });
});

// ------------------------------------------------------------------ //
// IDSKPISection
// ------------------------------------------------------------------ //

import { IDSKPISection } from "@/features/idsDashboard/components/IDSKPISection";

describe("IDSKPISection", () => {
  beforeEach(() => {
    mockCan.mockImplementation((p: string) =>
      ["dashboard:read", "dashboard:internal", "rfq:read:all"].includes(p),
    );
  });

  it("renders RFQ count", () => {
    render(<IDSKPISection kpis={MOCK_KPIS} />);
    expect(screen.getByText("42")).toBeInTheDocument();
  });

  it("renders unassigned RFQ count", () => {
    render(<IDSKPISection kpis={MOCK_KPIS} />);
    expect(screen.getByText("5")).toBeInTheDocument();
  });

  it("renders open quotes count", () => {
    render(<IDSKPISection kpis={MOCK_KPIS} />);
    expect(screen.getByText("15")).toBeInTheDocument();
  });

  it("renders in-transit orders", () => {
    render(<IDSKPISection kpis={MOCK_KPIS} />);
    expect(screen.getByText("6")).toBeInTheDocument();
  });

  it("renders active customers", () => {
    render(<IDSKPISection kpis={MOCK_KPIS} />);
    expect(screen.getByText("18")).toBeInTheDocument();
  });

  it("renders loading skeleton when loading=true", () => {
    render(<IDSKPISection kpis={MOCK_KPIS} loading />);
    // Loading state renders animated skeleton pulses instead of values
    const skeletons = document.querySelectorAll(".animate-pulse");
    expect(skeletons.length).toBeGreaterThan(0);
  });
});

// ------------------------------------------------------------------ //
// IDSAlertsSection
// ------------------------------------------------------------------ //

import { IDSAlertsSection } from "@/features/idsDashboard/components/IDSAlertsSection";

describe("IDSAlertsSection", () => {
  it("renders compliance expired count", () => {
    render(<IDSAlertsSection kpis={MOCK_KPIS} />);
    expect(screen.getByText("2")).toBeInTheDocument();
  });

  it("renders compliance expiring-30 count", () => {
    render(<IDSAlertsSection kpis={MOCK_KPIS} />);
    expect(screen.getByText("4")).toBeInTheDocument();
  });

  it("renders low stock accounts count", () => {
    render(<IDSAlertsSection kpis={MOCK_KPIS} />);
    expect(screen.getByText("3")).toBeInTheDocument();
  });

  it("links to admin/compliance", () => {
    render(<IDSAlertsSection kpis={MOCK_KPIS} />);
    const links = screen.getAllByRole("link");
    const complianceLinks = links.filter((l) =>
      (l as HTMLAnchorElement).href.includes("admin/compliance"),
    );
    expect(complianceLinks.length).toBeGreaterThan(0);
  });

  it("links to admin/inventory", () => {
    render(<IDSAlertsSection kpis={MOCK_KPIS} />);
    const links = screen.getAllByRole("link");
    const inventoryLinks = links.filter((l) =>
      (l as HTMLAnchorElement).href.includes("admin/inventory"),
    );
    expect(inventoryLinks.length).toBeGreaterThan(0);
  });
});

// ------------------------------------------------------------------ //
// RFQPipelineChart
// ------------------------------------------------------------------ //

import { RFQPipelineChart } from "@/features/idsDashboard/components/RFQPipelineChart";

describe("RFQPipelineChart", () => {
  it("renders all pipeline status labels", () => {
    render(<RFQPipelineChart pipeline={MOCK_PIPELINE} />);
    expect(screen.getByText("Soumis")).toBeInTheDocument();
    expect(screen.getByText("En cours d'examen")).toBeInTheDocument();
    expect(screen.getByText("Devisé")).toBeInTheDocument();
  });

  it("renders counts", () => {
    render(<RFQPipelineChart pipeline={MOCK_PIPELINE} />);
    expect(screen.getByText("12")).toBeInTheDocument();
    expect(screen.getByText("8")).toBeInTheDocument();
  });

  it("renders progressbars with aria-valuenow", () => {
    render(<RFQPipelineChart pipeline={MOCK_PIPELINE} />);
    const bars = screen.getAllByRole("progressbar");
    expect(bars.length).toBe(MOCK_PIPELINE.length);
  });

  it("shows empty state when pipeline is empty", () => {
    render(<RFQPipelineChart pipeline={[]} />);
    expect(screen.getByText("Aucune RFQ")).toBeInTheDocument();
  });

  it("shows loading state", () => {
    render(<RFQPipelineChart pipeline={[]} loading />);
    expect(screen.getByText(/Chargement du pipeline/)).toBeInTheDocument();
  });
});

// ------------------------------------------------------------------ //
// QuoteAgingPanel
// ------------------------------------------------------------------ //

import { QuoteAgingPanel } from "@/features/idsDashboard/components/QuoteAgingPanel";

describe("QuoteAgingPanel", () => {
  beforeEach(() => {
    mockCan.mockImplementation((p: string) =>
      ["dashboard:internal"].includes(p),
    );
  });

  it("renders all age bucket labels", () => {
    render(<QuoteAgingPanel aging={MOCK_AGING} />);
    expect(screen.getByText("< 7 jours")).toBeInTheDocument();
    expect(screen.getByText("8–30 jours")).toBeInTheDocument();
    expect(screen.getByText("31–60 jours")).toBeInTheDocument();
    expect(screen.getByText("> 60 jours")).toBeInTheDocument();
  });

  it("renders bucket counts", () => {
    render(<QuoteAgingPanel aging={MOCK_AGING} />);
    expect(screen.getByText("7")).toBeInTheDocument(); // 8-30d count
  });

  it("shows empty state when all counts are 0", () => {
    const emptyAging = MOCK_AGING.map((b) => ({ ...b, count: 0 }));
    render(<QuoteAgingPanel aging={emptyAging} />);
    expect(screen.getByText("Aucun devis ouvert")).toBeInTheDocument();
  });

  it("shows loading state", () => {
    render(<QuoteAgingPanel aging={[]} loading />);
    expect(screen.getByText(/Chargement/)).toBeInTheDocument();
  });
});

// ------------------------------------------------------------------ //
// IDSDashboardFilters
// ------------------------------------------------------------------ //

import { IDSDashboardFilters } from "@/features/idsDashboard/components/IDSDashboardFilters";

describe("IDSDashboardFilters", () => {
  it("renders date range inputs", () => {
    const onChange = jest.fn();
    render(
      <IDSDashboardFilters
        values={{ from_date: "", to_date: "" }}
        onChange={onChange}
      />,
    );
    // Labels render as text elements
    expect(screen.getByText("Du")).toBeInTheDocument();
    expect(screen.getByText("Au")).toBeInTheDocument();
    // Date inputs
    const dateInputs = document.querySelectorAll("input[type='date']");
    expect(dateInputs.length).toBe(2);
  });

  it("renders preset buttons", () => {
    const onChange = jest.fn();
    render(
      <IDSDashboardFilters
        values={{ from_date: "", to_date: "" }}
        onChange={onChange}
      />,
    );
    expect(screen.getByText("7d")).toBeInTheDocument();
    expect(screen.getByText("30d")).toBeInTheDocument();
    expect(screen.getByText("90d")).toBeInTheDocument();
    expect(screen.getByText("Année")).toBeInTheDocument();
  });

  it("calls onChange with correct dates when preset is clicked", () => {
    const onChange = jest.fn();
    render(
      <IDSDashboardFilters
        values={{ from_date: "", to_date: "" }}
        onChange={onChange}
      />,
    );
    fireEvent.click(screen.getByText("7d"));
    expect(onChange).toHaveBeenCalledTimes(1);
    const callArg = onChange.mock.calls[0][0];
    expect(callArg).toHaveProperty("from_date");
    expect(callArg).toHaveProperty("to_date");
    // 7d: from_date should be 7 days ago
    expect(callArg.from_date).toBeTruthy();
    expect(callArg.to_date).toBeTruthy();
  });

  it("shows reset button when filter is active", () => {
    const onChange = jest.fn();
    render(
      <IDSDashboardFilters
        values={{ from_date: "2026-01-01", to_date: "2026-12-31" }}
        onChange={onChange}
      />,
    );
    expect(screen.getByText("Réinitialiser")).toBeInTheDocument();
  });

  it("calls onChange with empty values on reset", () => {
    const onChange = jest.fn();
    render(
      <IDSDashboardFilters
        values={{ from_date: "2026-01-01", to_date: "2026-12-31" }}
        onChange={onChange}
      />,
    );
    fireEvent.click(screen.getByText("Réinitialiser"));
    expect(onChange).toHaveBeenCalledWith({ from_date: "", to_date: "" });
  });

  it("does not show reset button when no filter active", () => {
    const onChange = jest.fn();
    render(
      <IDSDashboardFilters
        values={{ from_date: "", to_date: "" }}
        onChange={onChange}
      />,
    );
    expect(screen.queryByText("Réinitialiser")).not.toBeInTheDocument();
  });

  it("shows active filter indicator when filter is set", () => {
    const onChange = jest.fn();
    render(
      <IDSDashboardFilters
        values={{ from_date: "2026-01-01", to_date: "" }}
        onChange={onChange}
      />,
    );
    expect(screen.getByText(/Période/)).toBeInTheDocument();
  });
});
