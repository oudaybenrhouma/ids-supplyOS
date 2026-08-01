/**
 * Quote + Order feature tests.
 * Coverage: QuoteTotalsCard, QuoteItemsTable, QuoteLineEditor, OrderStatusTimeline.
 * Security: internal fields never rendered for customers.
 */
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import "@testing-library/jest-dom";
import React from "react";

// Polyfill
global.ResizeObserver = class ResizeObserver {
  observe() {}
  unobserve() {}
  disconnect() {}
};

// Mocks
const mockCan = jest.fn().mockReturnValue(true);

jest.mock("@/lib/auth/auth-context", () => ({
  useAuth: jest.fn(() => ({
    user: { id: "u1", email: "buyer@c.tn", full_name: "Ali", role: "CUSTOMER_BUYER", organization_id: "org-1", is_active: true, is_email_verified: true, preferred_language: "fr", avatar_url: null, last_login_at: null, created_at: "2026-01-01T00:00:00Z" },
    isLoading: false,
    isAuthenticated: true,
    can: mockCan,
    isIDSInternal: false,
    isCustomer: true,
    logout: jest.fn(),
    permissions: [],
  })),
  usePermission: (p: string) => mockCan(p),
}));

jest.mock("next/navigation", () => ({
  useRouter: () => ({ push: jest.fn(), back: jest.fn() }),
  usePathname: () => "/quotes",
  useSearchParams: () => new URLSearchParams(),
}));

jest.mock("next/link", () => ({
  __esModule: true,
  default: ({ children, href }: { children: React.ReactNode; href: string }) => <a href={href}>{children}</a>,
}));

jest.mock("@tanstack/react-query", () => ({
  useQuery: jest.fn(() => ({ data: null, isLoading: false, error: null })),
  useMutation: jest.fn(() => ({ mutateAsync: jest.fn(), isPending: false, mutate: jest.fn() })),
  useQueryClient: () => ({ invalidateQueries: jest.fn() }),
}));

jest.mock("@/hooks/useDebounce", () => ({
  useDebounce: (v: unknown) => v,
}));

// ------------------------------------------------------------------ //
// Test data
// ------------------------------------------------------------------ //

const SAMPLE_QUOTE_PUBLIC = {
  id: "q-001",
  organization_id: "org-1",
  rfq_id: null,
  created_by: "ids-user",
  approved_by: "manager",
  reference_number: "QT-202607-00001",
  customer_reference: null,
  status: "sent",
  currency: "TND",
  subtotal: "1000.0000",
  tax_rate: "0.19",
  tax_amount: "190.0000",
  total: "1190.0000",
  payment_terms: "30 jours net",
  delivery_terms: "DAP Tunis",
  delivery_days: 14,
  validity_days: 30,
  notes_to_customer: "Offre spéciale pour l'été 2026",
  approved_at: "2026-07-30T09:00:00Z",
  sent_at: "2026-07-30T10:00:00Z",
  expires_at: "2026-08-28T10:00:00Z",
  accepted_at: null,
  rejected_at: null,
  rejection_reason: null,
  items: [
    {
      id: "qi-1",
      quote_id: "q-001",
      rfq_item_id: null,
      product_id: null,
      product_description: "Vanne bille DN50 PN16",
      quantity: "10",
      unit_of_measure: "pcs",
      unit_price: "100.0000",
      discount_pct: "0",
      line_total: "1000.0000",
      sort_order: 0,
      notes: null,
      created_at: "2026-07-30T00:00:00Z",
    },
  ],
  documents: [
    {
      id: "doc-1",
      quote_id: "q-001",
      document_type: "quote_document",
      title: "Devis QT-202607-00001",
      file_name: "QT_202607_00001_quote.pdf",
      file_size_bytes: 50000,
      mime_type: "application/pdf",
      is_customer_visible: true,
      uploaded_by: null,
      created_at: "2026-07-30T10:00:00Z",
    },
  ],
  ai_draft: false,
  created_at: "2026-07-30T08:00:00Z",
  updated_at: "2026-07-30T10:00:00Z",
};

const SAMPLE_QUOTE_INTERNAL = {
  ...SAMPLE_QUOTE_PUBLIC,
  total_cost: "700.0000",       // 🔴 internal
  gross_margin: "0.30",         // 🔴 internal
  internal_notes: "Fournisseur X, livraison depuis Sfax", // 🔴 internal
  ai_draft_data: null,          // 🔴 internal
  accepted_by: null,            // 🔴 internal
  items: [
    {
      ...SAMPLE_QUOTE_PUBLIC.items[0]!,
      unit_cost: "70.0000",     // 🔴 internal
      line_margin: "0.30",      // 🔴 internal
    },
  ],
};

// ------------------------------------------------------------------ //
// QuoteTotalsCard tests
// ------------------------------------------------------------------ //

import { QuoteTotalsCard } from "../components/QuoteTotalsCard";

describe("QuoteTotalsCard", () => {
  it("renders subtotal, tax and total", () => {
    render(<QuoteTotalsCard quote={SAMPLE_QUOTE_PUBLIC} />);
    expect(screen.getByText("Sous-total HT")).toBeInTheDocument();
    expect(screen.getByText(/TVA/i)).toBeInTheDocument();
    expect(screen.getByText("TOTAL TTC")).toBeInTheDocument();
  });

  it("shows payment terms", () => {
    render(<QuoteTotalsCard quote={SAMPLE_QUOTE_PUBLIC} />);
    expect(screen.getByText(/30 jours net/i)).toBeInTheDocument();
  });

  it("shows delivery days", () => {
    render(<QuoteTotalsCard quote={SAMPLE_QUOTE_PUBLIC} />);
    expect(screen.getByText(/14 jours ouvrés/i)).toBeInTheDocument();
  });

  it("shows notes to customer", () => {
    render(<QuoteTotalsCard quote={SAMPLE_QUOTE_PUBLIC} />);
    expect(screen.getByText(/offre spéciale/i)).toBeInTheDocument();
  });

  it("does NOT render total_cost or gross_margin (internal fields)", () => {
    render(<QuoteTotalsCard quote={SAMPLE_QUOTE_PUBLIC} />);
    const text = document.body.textContent ?? "";
    expect(text).not.toContain("700.0000");
    expect(text).not.toContain("gross_margin");
    expect(text).not.toContain("30 %");
  });
});

// ------------------------------------------------------------------ //
// QuoteItemsTable tests
// ------------------------------------------------------------------ //

import { QuoteItemsTable } from "../components/QuoteItemsTable";

describe("QuoteItemsTable", () => {
  it("renders product description", () => {
    render(
      <QuoteItemsTable items={SAMPLE_QUOTE_PUBLIC.items} currency="TND" showInternal={false} />,
    );
    expect(screen.getByText("Vanne bille DN50 PN16")).toBeInTheDocument();
  });

  it("renders quantity with unit", () => {
    render(
      <QuoteItemsTable items={SAMPLE_QUOTE_PUBLIC.items} currency="TND" showInternal={false} />,
    );
    // quantity is "10 pcs" after formatting
    const cells = screen.getAllByRole("cell");
    const qtyCell = cells.find((c) => c.textContent?.includes("10") && c.textContent?.includes("pcs"));
    expect(qtyCell).toBeInTheDocument();
  });

  it("hides unit_cost column when showInternal=false", () => {
    render(
      <QuoteItemsTable items={SAMPLE_QUOTE_PUBLIC.items} currency="TND" showInternal={false} />,
    );
    expect(screen.queryByText(/🔴 Coût/i)).not.toBeInTheDocument();
    // unit_cost value must not appear
    expect(document.body.textContent).not.toContain("70.0000");
  });

  it("shows unit_cost column when showInternal=true", () => {
    render(
      <QuoteItemsTable
        items={SAMPLE_QUOTE_INTERNAL.items}
        currency="TND"
        showInternal
      />,
    );
    expect(screen.getByText(/🔴 Coût/i)).toBeInTheDocument();
  });

  it("shows empty message when no items", () => {
    render(<QuoteItemsTable items={[]} currency="TND" />);
    expect(screen.getByText(/aucun article/i)).toBeInTheDocument();
  });

  it("never renders internal_notes in customer view", () => {
    render(
      <QuoteItemsTable items={SAMPLE_QUOTE_PUBLIC.items} currency="TND" showInternal={false} />,
    );
    const text = document.body.textContent ?? "";
    expect(text).not.toContain("Fournisseur X");
    expect(text).not.toContain("700.0000");
  });
});

// ------------------------------------------------------------------ //
// QuoteLineEditor tests
// ------------------------------------------------------------------ //

import { QuoteLineEditor, makeEmptyLine, type QuoteLine } from "../components/QuoteLineEditor";

function QuoteLineEditorWrapper({ initialLines }: { initialLines?: QuoteLine[] }) {
  const [lines, setLines] = React.useState<QuoteLine[]>(
    initialLines ?? [makeEmptyLine()],
  );
  return <QuoteLineEditor lines={lines} onChange={setLines} />;
}

describe("QuoteLineEditor", () => {
  beforeEach(() => jest.clearAllMocks());

  it("renders one line by default", () => {
    render(<QuoteLineEditorWrapper />);
    expect(screen.getByText("Ligne 1")).toBeInTheDocument();
  });

  it("shows 'Ajouter une ligne' button", () => {
    render(<QuoteLineEditorWrapper />);
    expect(screen.getByRole("button", { name: /ajouter une ligne/i })).toBeInTheDocument();
  });

  it("adds a second line", async () => {
    render(<QuoteLineEditorWrapper />);
    fireEvent.click(screen.getByRole("button", { name: /ajouter une ligne/i }));
    await waitFor(() => expect(screen.getByText("Ligne 2")).toBeInTheDocument());
  });

  it("renders 🔴 section for internal fields", () => {
    render(<QuoteLineEditorWrapper />);
    expect(screen.getByText(/interne IDS/i)).toBeInTheDocument();
  });

  it("renders 'Coût unitaire' field", () => {
    render(<QuoteLineEditorWrapper />);
    expect(screen.getByText(/coût unitaire/i)).toBeInTheDocument();
  });

  it("shows validation errors when showErrors=true", () => {
    render(
      <QuoteLineEditor lines={[makeEmptyLine()]} onChange={() => {}} showErrors />,
    );
    expect(screen.getByText(/la désignation est requise/i)).toBeInTheDocument();
  });
});

// ------------------------------------------------------------------ //
// OrderStatusTimeline tests
// ------------------------------------------------------------------ //

import { OrderStatusTimeline } from "../components/OrderStatusTimeline";
import type { OrderEvent } from "@/types";

const EVENTS: OrderEvent[] = [
  {
    id: "ev-1",
    order_id: "ord-1",
    event_type: "order.created",
    description: "Commande créée",
    actor_user_id: null,
    is_customer_visible: true,
    created_at: "2026-07-30T10:00:00Z",
  },
  {
    id: "ev-2",
    order_id: "ord-1",
    event_type: "order.confirmed",
    description: "Commande confirmée par l'équipe IDS",
    actor_user_id: "ids-user",
    is_customer_visible: true,
    created_at: "2026-07-30T11:00:00Z",
  },
  {
    id: "ev-3",
    order_id: "ord-1",
    event_type: "order.erp_synced",
    description: "Synchronisé avec ERP interne",
    actor_user_id: "ids-user",
    is_customer_visible: false, // 🔴 internal
    created_at: "2026-07-30T11:30:00Z",
  },
];

describe("OrderStatusTimeline", () => {
  it("renders customer-visible events", () => {
    render(<OrderStatusTimeline events={EVENTS} currentStatus="confirmed" customerOnly />);
    expect(screen.getByText("Commande créée")).toBeInTheDocument();
    expect(screen.getByText("Commande confirmée par l'équipe IDS")).toBeInTheDocument();
  });

  it("hides internal events when customerOnly=true", () => {
    render(<OrderStatusTimeline events={EVENTS} currentStatus="confirmed" customerOnly />);
    expect(screen.queryByText("Synchronisé avec ERP interne")).not.toBeInTheDocument();
  });

  it("shows internal events when customerOnly=false", () => {
    render(<OrderStatusTimeline events={EVENTS} currentStatus="confirmed" customerOnly={false} />);
    expect(screen.getByText("Synchronisé avec ERP interne")).toBeInTheDocument();
  });

  it("shows 'Interne IDS' badge for internal events (IDS view)", () => {
    render(<OrderStatusTimeline events={EVENTS} currentStatus="confirmed" customerOnly={false} />);
    expect(screen.getByText("Interne IDS")).toBeInTheDocument();
  });

  it("shows empty message when no events", () => {
    render(<OrderStatusTimeline events={[]} currentStatus="pending" />);
    expect(screen.getByText(/aucun événement/i)).toBeInTheDocument();
  });
});

// ------------------------------------------------------------------ //
// Security: internal fields must not leak
// ------------------------------------------------------------------ //

describe("Security: internal quote fields", () => {
  it("QuoteItemsTable with showInternal=false does not render unit_cost value", () => {
    render(
      <QuoteItemsTable
        items={SAMPLE_QUOTE_INTERNAL.items}
        currency="TND"
        showInternal={false}
      />,
    );
    const text = document.body.textContent ?? "";
    expect(text).not.toContain("70.0000");
    expect(text).not.toContain("unit_cost");
  });

  it("QuoteTotalsCard never renders gross_margin", () => {
    render(<QuoteTotalsCard quote={SAMPLE_QUOTE_PUBLIC} />);
    const text = document.body.textContent ?? "";
    expect(text).not.toContain("gross_margin");
    expect(text).not.toContain("total_cost");
  });

  it("OrderStatusTimeline hides internal events from customer", () => {
    render(<OrderStatusTimeline events={EVENTS} currentStatus="confirmed" customerOnly />);
    expect(screen.queryByText("Synchronisé avec ERP interne")).not.toBeInTheDocument();
    expect(screen.queryByText("Interne IDS")).not.toBeInTheDocument();
  });
});
