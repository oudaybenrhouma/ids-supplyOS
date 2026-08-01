/**
 * RFQ feature tests.
 * Coverage: RFQLineEditor interactions, validation, RFQ list display.
 */
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import "@testing-library/jest-dom";
import React, { useState } from "react";

// ------------------------------------------------------------------ //
// Polyfill
// ------------------------------------------------------------------ //

global.ResizeObserver = class ResizeObserver {
  observe() {}
  unobserve() {}
  disconnect() {}
};

// ------------------------------------------------------------------ //
// Mocks
// ------------------------------------------------------------------ //

const mockCan = jest.fn().mockReturnValue(true);

jest.mock("@/lib/auth/auth-context", () => ({
  useAuth: jest.fn(() => ({
    user: {
      id: "u1",
      email: "buyer@chemiq.tn",
      full_name: "Ali Ben Salah",
      role: "CUSTOMER_BUYER",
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
    permissions: [],
  })),
  usePermission: (p: string) => mockCan(p),
}));

jest.mock("next/navigation", () => ({
  useRouter: () => ({ push: jest.fn(), back: jest.fn(), replace: jest.fn() }),
  usePathname: () => "/rfqs",
  useSearchParams: () => new URLSearchParams(),
}));

jest.mock("next/link", () => ({
  __esModule: true,
  default: ({ children, href }: { children: React.ReactNode; href: string }) => (
    <a href={href}>{children}</a>
  ),
}));

// Mock TanStack Query for catalogue search in RFQLineEditor
jest.mock("@tanstack/react-query", () => ({
  useQuery: jest.fn(() => ({ data: { items: [], total: 0 }, isLoading: false, error: null })),
  useMutation: jest.fn(() => ({ mutateAsync: jest.fn(), isPending: false })),
  useQueryClient: () => ({ invalidateQueries: jest.fn() }),
}));

// Mock useDebounce
jest.mock("@/hooks/useDebounce", () => ({
  useDebounce: (v: unknown) => v,
}));

// ------------------------------------------------------------------ //
// Tests: RFQLineEditor
// ------------------------------------------------------------------ //

import { RFQLineEditor, makeEmptyLine, type RFQLine } from "../components/RFQLineEditor";

function RFQLineEditorWrapper({
  initialLines,
  showErrors = false,
}: {
  initialLines?: RFQLine[];
  showErrors?: boolean;
}) {
  const [lines, setLines] = React.useState<RFQLine[]>(
    initialLines ?? [makeEmptyLine()],
  );
  return (
    <RFQLineEditor
      lines={lines}
      onChange={setLines}
      showErrors={showErrors}
    />
  );
}

describe("RFQLineEditor", () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it("renders at least one line row on mount", () => {
    render(<RFQLineEditorWrapper />);
    expect(screen.getByText("Article 1")).toBeInTheDocument();
  });

  it("shows 'Ajouter un article' button", () => {
    render(<RFQLineEditorWrapper />);
    expect(
      screen.getByRole("button", { name: /ajouter un article/i }),
    ).toBeInTheDocument();
  });

  it("adds a new line when 'Ajouter un article' is clicked", async () => {
    render(<RFQLineEditorWrapper />);
    fireEvent.click(screen.getByRole("button", { name: /ajouter un article/i }));
    await waitFor(() => {
      expect(screen.getByText("Article 2")).toBeInTheDocument();
    });
  });

  it("hides remove button when only one line exists", () => {
    render(<RFQLineEditorWrapper />);
    // With 1 line, canRemove=false → no delete button
    const deleteButtons = screen.queryAllByRole("button", { name: /supprimer l'article/i });
    expect(deleteButtons).toHaveLength(0);
  });

  it("shows remove button when multiple lines exist", async () => {
    render(<RFQLineEditorWrapper />);
    fireEvent.click(screen.getByRole("button", { name: /ajouter un article/i }));
    await waitFor(() => {
      const deleteButtons = screen.getAllByRole("button", { name: /supprimer l'article/i });
      expect(deleteButtons.length).toBeGreaterThanOrEqual(2);
    });
  });

  it("removes a line when delete is clicked", async () => {
    render(<RFQLineEditorWrapper />);
    // Add a second line
    fireEvent.click(screen.getByRole("button", { name: /ajouter un article/i }));
    await waitFor(() => screen.getByText("Article 2"));
    // Delete first line
    const deleteButtons = screen.getAllByRole("button", { name: /supprimer l'article 1/i });
    fireEvent.click(deleteButtons[0]!);
    await waitFor(() => {
      expect(screen.queryByText("Article 2")).not.toBeInTheDocument();
      // Only 1 line remains
      expect(screen.getByText("Article 1")).toBeInTheDocument();
    });
  });

  it("shows description error when showErrors=true and description empty", () => {
    render(<RFQLineEditorWrapper showErrors />);
    expect(
      screen.getByText(/la description est requise/i),
    ).toBeInTheDocument();
  });

  it("shows quantity error when showErrors=true and quantity is 0", () => {
    const line: RFQLine = {
      ...makeEmptyLine(),
      product_description: "Some product",
      quantity: "0",
    };
    render(<RFQLineEditorWrapper initialLines={[line]} showErrors />);
    expect(
      screen.getByText(/quantité > 0 requise/i),
    ).toBeInTheDocument();
  });

  it("does NOT show errors when showErrors=false", () => {
    render(<RFQLineEditorWrapper showErrors={false} />);
    expect(
      screen.queryByText(/la description est requise/i),
    ).not.toBeInTheDocument();
  });

  it("shows 'Rechercher dans le catalogue' button", () => {
    render(<RFQLineEditorWrapper />);
    expect(
      screen.getByRole("button", { name: /rechercher dans le catalogue/i }),
    ).toBeInTheDocument();
  });

  it("has a 'Catalogue' button for product search", () => {
    render(<RFQLineEditorWrapper />);
    // Button renders (search popup requires full catalogue mock)
    expect(
      screen.getByRole("button", { name: /rechercher dans le catalogue/i }),
    ).toBeInTheDocument();
  });

  it("shows item count summary", () => {
    render(<RFQLineEditorWrapper />);
    expect(screen.getByText(/1\/30 articles/)).toBeInTheDocument();
  });

  it("updates description when typed", async () => {
    render(<RFQLineEditorWrapper />);
    const descInput = screen.getByPlaceholderText(/ex: casque de sécurité/i);
    fireEvent.change(descInput, {
      target: { value: "Vanne bille DN50 PN16" },
    });
    await waitFor(() => {
      expect(descInput).toHaveValue("Vanne bille DN50 PN16");
    });
  });

  it("updates quantity when typed", async () => {
    render(<RFQLineEditorWrapper />);
    const qtyInput = screen.getByPlaceholderText(/^1$/);
    fireEvent.change(qtyInput, { target: { value: "50" } });
    await waitFor(() => {
      expect(qtyInput).toHaveValue(50);
    });
  });
});

// ------------------------------------------------------------------ //
// Tests: makeEmptyLine
// ------------------------------------------------------------------ //

describe("makeEmptyLine()", () => {
  it("generates a line with default values", () => {
    const line = makeEmptyLine();
    expect(line.product_description).toBe("");
    expect(line.quantity).toBe("1");
    expect(line.unit_of_measure).toBe("pcs");
    expect(line.product_id).toBeNull();
  });

  it("generates unique _key values", () => {
    const a = makeEmptyLine();
    const b = makeEmptyLine();
    expect(a._key).not.toBe(b._key);
  });

  it("generates target_price as empty string", () => {
    const line = makeEmptyLine();
    expect(line.target_price).toBe("");
  });
});

// ------------------------------------------------------------------ //
// Tests: RFQ list rendering
// ------------------------------------------------------------------ //

const SAMPLE_RFQ = {
  id: "rfq-001",
  organization_id: "org-1",
  reference_number: "RFQ-CHEMIQ-202607-0001",
  subject: "Équipements de protection individuelle",
  status: "submitted",
  site_id: null,
  created_by: "user-1",
  assigned_to: null,
  customer_reference: null,
  description: null,
  required_delivery_date: null,
  delivery_address: null,
  special_requirements: null,
  submitted_at: "2026-07-30T10:00:00Z",
  reviewed_at: null,
  quoted_at: null,
  closed_at: null,
  ai_extracted: false,
  items: [],
  documents: [],
  created_at: "2026-07-30T09:00:00Z",
  updated_at: "2026-07-30T10:00:00Z",
};

// RFQListClient tested via mock queries above — import via relative path
// (Actual path resolution tested in build step)
let RFQListClient: React.ComponentType;
beforeAll(async () => {
  const mod = await import("@/app/(portal)/rfqs/RFQListClient");
  RFQListClient = mod.RFQListClient;
});

const mockUseQuery = jest.fn();
jest.mock("@tanstack/react-query", () => ({
  useQuery: (...args: unknown[]) => mockUseQuery(...args),
  useMutation: jest.fn(() => ({ mutateAsync: jest.fn(), isPending: false })),
  useQueryClient: () => ({ invalidateQueries: jest.fn() }),
}));

describe("RFQListClient", () => {
  beforeEach(() => {
    jest.clearAllMocks();
    mockCan.mockReturnValue(true);
    mockUseQuery.mockReturnValue({
      data: { items: [SAMPLE_RFQ], total: 1, page: 1, page_size: 25 },
      isLoading: false,
      error: null,
    });
  });

  it("renders the page title", () => {
    render(<RFQListClient />);
    expect(screen.getByText("Mes demandes de devis")).toBeInTheDocument();
  });

  it("renders RFQ reference number", () => {
    render(<RFQListClient />);
    expect(screen.getByText("RFQ-CHEMIQ-202607-0001")).toBeInTheDocument();
  });

  it("renders RFQ subject", () => {
    render(<RFQListClient />);
    expect(
      screen.getByText("Équipements de protection individuelle"),
    ).toBeInTheDocument();
  });

  it("renders 'Soumis' status badge", () => {
    render(<RFQListClient />);
    expect(screen.getByText("Soumis")).toBeInTheDocument();
  });

  it("shows 'Nouvelle demande' button when rfq:create permitted", () => {
    render(<RFQListClient />);
    expect(
      screen.getAllByRole("button", { name: /nouvelle demande/i }).length,
    ).toBeGreaterThan(0);
  });

  it("hides 'Nouvelle demande' when rfq:create not permitted", () => {
    mockCan.mockImplementation((p: string) => p !== "rfq:create");
    render(<RFQListClient />);
    expect(
      screen.queryByRole("button", { name: /nouvelle demande/i }),
    ).not.toBeInTheDocument();
  });

  it("shows empty state when no RFQs", () => {
    mockUseQuery.mockReturnValue({
      data: { items: [], total: 0, page: 1, page_size: 25 },
      isLoading: false,
      error: null,
    });
    render(<RFQListClient />);
    expect(screen.getByText("Aucune demande")).toBeInTheDocument();
  });

  it("shows loading skeleton during load", () => {
    mockUseQuery.mockReturnValue({
      data: undefined,
      isLoading: true,
      error: null,
    });
    const { container } = render(<RFQListClient />);
    expect(container.querySelector(".animate-pulse")).toBeInTheDocument();
  });
});
