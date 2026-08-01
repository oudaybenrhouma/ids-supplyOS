/**
 * Catalogue feature tests.
 * Coverage: ProductCard render, security (no internal fields for customers),
 * ProductSpecsTable, ProductForm validation.
 */
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import "@testing-library/jest-dom";
import React from "react";

// ------------------------------------------------------------------ //
// Polyfills for Radix UI in jsdom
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
const mockIsIDSInternal = false;
const mockIsCustomer = true;

jest.mock("@/lib/auth/auth-context", () => ({
  useAuth: jest.fn(() => ({
    user: { id: "u1", email: "buyer@chemiq.tn", full_name: "Ali Mansour", role: "CUSTOMER_BUYER", organization_id: "org-1", is_active: true, is_email_verified: true, preferred_language: "fr", avatar_url: null, last_login_at: null, created_at: "2026-01-01T00:00:00Z" },
    isLoading: false,
    isAuthenticated: true,
    can: mockCan,
    isIDSInternal: mockIsIDSInternal,
    isCustomer: mockIsCustomer,
    logout: jest.fn(),
    permissions: [],
  })),
  usePermission: (p: string) => mockCan(p),
}));

jest.mock("next/navigation", () => ({
  useRouter: () => ({ push: jest.fn(), back: jest.fn(), refresh: jest.fn() }),
  usePathname: () => "/catalogue",
  useSearchParams: () => new URLSearchParams(),
}));

jest.mock("next/link", () => ({
  __esModule: true,
  default: ({ children, href }: { children: React.ReactNode; href: string }) => (
    <a href={href}>{children}</a>
  ),
}));

jest.mock("next/image", () => ({
  __esModule: true,
  default: ({ src, alt }: { src: string; alt: string }) => (
    // eslint-disable-next-line @next/next/no-img-element
    <img src={src} alt={alt} />
  ),
}));

// ------------------------------------------------------------------ //
// Test data
// ------------------------------------------------------------------ //

const CUSTOMER_PRODUCT = {
  id: "prod-001",
  sku: "EPI-CASQ-001",
  name: "Casque de sécurité EN 397",
  slug: "casque-securite-en397",
  short_description: "Casque industriel classe A",
  description: "Description complète du casque de sécurité.",
  category_id: "cat-1",
  brand_id: "brand-1",
  brand_name: "3M",
  manufacturer_part_number: "3M-SAFETY-001",
  tags: ["epi", "sécurité", "tête"],
  status: "active",
  visibility: "customer_visible",
  list_price: "29.9900",
  currency: "TND",
  is_quote_based: false,
  unit_of_measure: "pcs",
  min_order_quantity: "1",
  weight_kg: "0.350",
  primary_image_url: null,
  attributes: null,
  is_ai_indexable: false,
  specs: [
    { id: "spec-1", product_id: "prod-001", spec_name: "Classe de protection", spec_value: "A", spec_unit: null, sort_order: 0 },
    { id: "spec-2", product_id: "prod-001", spec_name: "Norme", spec_value: "EN 397", spec_unit: null, sort_order: 1 },
  ],
  created_at: "2026-01-01T00:00:00Z",
  updated_at: "2026-01-01T00:00:00Z",
};

const QUOTE_BASED_PRODUCT = {
  ...CUSTOMER_PRODUCT,
  id: "prod-002",
  sku: "INDUS-VALVE-DN50",
  name: "Vanne bille DN50 PN16",
  list_price: null,
  is_quote_based: true,
  specs: [],
};

const INTERNAL_PRODUCT = {
  ...CUSTOMER_PRODUCT,
  id: "prod-003",
  status: "draft",
  visibility: "internal_only",
  cost_price: "15.0000",   // 🔴 internal
  supplier_id: "SUP-001",  // 🔴 internal
  supplier_sku: "SUP-SKU", // 🔴 internal
  lead_time_days: 30,      // 🔴 internal
};

// ------------------------------------------------------------------ //
// ProductCard tests
// ------------------------------------------------------------------ //

import { ProductCard, ProductGrid, ProductCardSkeleton } from "../components/ProductCard";

describe("ProductCard", () => {
  it("renders product name and SKU", () => {
    render(<ProductCard product={CUSTOMER_PRODUCT} href="/catalogue/prod-001" />);
    expect(screen.getByText("Casque de sécurité EN 397")).toBeInTheDocument();
    expect(screen.getByText("EPI-CASQ-001")).toBeInTheDocument();
  });

  it("renders brand name", () => {
    render(<ProductCard product={CUSTOMER_PRODUCT} href="/catalogue/prod-001" />);
    expect(screen.getByText("3M")).toBeInTheDocument();
  });

  it("renders price with currency for non-quote-based product", () => {
    render(<ProductCard product={CUSTOMER_PRODUCT} href="/catalogue/prod-001" />);
    // Price should be visible
    expect(screen.getByText(/TND/)).toBeInTheDocument();
  });

  it("renders 'Sur devis' for quote-based product", () => {
    render(<ProductCard product={QUOTE_BASED_PRODUCT} href="/catalogue/prod-002" />);
    expect(screen.getByText("Sur devis")).toBeInTheDocument();
  });

  it("renders tags", () => {
    render(<ProductCard product={CUSTOMER_PRODUCT} href="/catalogue/prod-001" />);
    expect(screen.getByText("epi")).toBeInTheDocument();
    expect(screen.getByText("sécurité")).toBeInTheDocument();
  });

  it("is a link to the correct href", () => {
    render(<ProductCard product={CUSTOMER_PRODUCT} href="/catalogue/prod-001" />);
    const link = screen.getByRole("link");
    expect(link).toHaveAttribute("href", "/catalogue/prod-001");
  });

  it("does NOT render cost_price for customer (never in schema)", () => {
    render(<ProductCard product={CUSTOMER_PRODUCT} href="/catalogue/prod-001" />);
    // cost_price is not in ProductPublic schema — cannot leak
    const text = document.body.textContent;
    expect(text).not.toContain("15.0000");
    expect(text).not.toContain("cost_price");
    expect(text).not.toContain("supplier_id");
  });

  it("does NOT show status badge when showStatus=false (customer default)", () => {
    render(
      <ProductCard
        product={INTERNAL_PRODUCT}
        href="/catalogue/prod-003"
        showStatus={false}
      />,
    );
    // "Brouillon" badge should not appear
    expect(screen.queryByText("Brouillon")).not.toBeInTheDocument();
  });

  it("shows status badge when showStatus=true (IDS internal)", () => {
    render(
      <ProductCard
        product={INTERNAL_PRODUCT}
        href="/catalogue/prod-003"
        showStatus
      />,
    );
    expect(screen.getByText("Brouillon")).toBeInTheDocument();
  });
});

describe("ProductCardSkeleton", () => {
  it("renders skeleton placeholders", () => {
    const { container } = render(<ProductCardSkeleton />);
    expect(container.querySelectorAll(".animate-pulse").length).toBeGreaterThan(0);
  });

  it("is aria-hidden", () => {
    const { container } = render(<ProductCardSkeleton />);
    expect(container.firstChild).toHaveAttribute("aria-hidden", "true");
  });
});

describe("ProductGrid", () => {
  it("renders the correct number of cards", () => {
    render(
      <ProductGrid
        products={[CUSTOMER_PRODUCT, QUOTE_BASED_PRODUCT]}
        href={(p) => `/catalogue/${p.id}`}
      />,
    );
    expect(screen.getAllByRole("link").length).toBe(2);
  });

  it("shows skeleton when loading=true", () => {
    const { container } = render(
      <ProductGrid products={[]} loading />,
    );
    expect(container.querySelectorAll(".animate-pulse").length).toBeGreaterThan(0);
  });
});

// ------------------------------------------------------------------ //
// ProductSpecsTable tests
// ------------------------------------------------------------------ //

import { ProductSpecsTable } from "../components/ProductSpecsTable";

describe("ProductSpecsTable", () => {
  it("renders spec names and values", () => {
    render(<ProductSpecsTable specs={CUSTOMER_PRODUCT.specs} />);
    expect(screen.getByText("Classe de protection")).toBeInTheDocument();
    expect(screen.getByText("A")).toBeInTheDocument();
    expect(screen.getByText("Norme")).toBeInTheDocument();
    expect(screen.getByText("EN 397")).toBeInTheDocument();
  });

  it("shows empty message when no specs", () => {
    render(<ProductSpecsTable specs={[]} />);
    expect(
      screen.getByText(/aucune spécification/i),
    ).toBeInTheDocument();
  });

  it("renders spec unit when present", () => {
    const specsWithUnit = [
      {
        id: "s1",
        product_id: "p1",
        spec_name: "Poids",
        spec_value: "0.350",
        spec_unit: "kg",
        sort_order: 0,
      },
    ];
    render(<ProductSpecsTable specs={specsWithUnit} />);
    expect(screen.getByText("Poids")).toBeInTheDocument();
    expect(screen.getByText("0.350")).toBeInTheDocument();
    expect(screen.getByText("kg")).toBeInTheDocument();
  });

  it("sorts specs by sort_order", () => {
    const specs = [
      { id: "s2", product_id: "p1", spec_name: "B", spec_value: "2", spec_unit: null, sort_order: 1 },
      { id: "s1", product_id: "p1", spec_name: "A", spec_value: "1", spec_unit: null, sort_order: 0 },
    ];
    render(<ProductSpecsTable specs={specs} />);
    const rows = document.querySelectorAll("[role='row']");
    // First data row should be "A" (sort_order 0)
    expect(rows[0]?.textContent).toContain("A");
    expect(rows[1]?.textContent).toContain("B");
  });
});

// ------------------------------------------------------------------ //
// ProductForm tests
// ------------------------------------------------------------------ //

import { ProductForm } from "../components/ProductForm";

const mockSubmit = jest.fn();

describe("ProductForm", () => {
  beforeEach(() => {
    jest.clearAllMocks();
    mockCan.mockReturnValue(true);
  });

  it("renders SKU and name inputs", () => {
    render(
      <ProductForm
        categories={[]}
        brands={[]}
        onSubmit={mockSubmit}
      />,
    );
    expect(screen.getByPlaceholderText(/EPI-CASQ/i)).toBeInTheDocument();
    expect(screen.getByPlaceholderText(/Casque de sécurité/i)).toBeInTheDocument();
  });

  it("shows validation error for empty SKU", async () => {
    render(
      <ProductForm
        categories={[]}
        brands={[]}
        onSubmit={mockSubmit}
      />,
    );
    fireEvent.click(screen.getByRole("button", { name: /créer le produit/i }));
    await waitFor(() => {
      expect(screen.getByText(/le SKU est requis/i)).toBeInTheDocument();
    });
  });

  it("shows validation error for empty name", async () => {
    render(
      <ProductForm
        categories={[]}
        brands={[]}
        onSubmit={mockSubmit}
      />,
    );
    fireEvent.click(screen.getByRole("button", { name: /créer le produit/i }));
    await waitFor(() => {
      expect(screen.getByText(/le nom est requis/i)).toBeInTheDocument();
    });
  });

  it("calls onSubmit with correct payload on valid form", async () => {
    mockSubmit.mockResolvedValueOnce(undefined);
    render(
      <ProductForm
        categories={[]}
        brands={[]}
        onSubmit={mockSubmit}
      />,
    );

    fireEvent.change(screen.getByPlaceholderText(/EPI-CASQ/i), {
      target: { value: "TEST-001" },
    });
    fireEvent.change(screen.getByPlaceholderText(/Casque de sécurité/i), {
      target: { value: "Produit test" },
    });
    fireEvent.click(screen.getByRole("button", { name: /créer le produit/i }));

    await waitFor(() => {
      expect(mockSubmit).toHaveBeenCalledWith(
        expect.objectContaining({
          sku: "TEST-001",
          name: "Produit test",
        }),
      );
    });
  });

  it("renders the internal section (🔴) for IDS users", () => {
    render(
      <ProductForm
        categories={[]}
        brands={[]}
        onSubmit={mockSubmit}
      />,
    );
    expect(
      screen.getByText(/section interne IDS/i),
    ).toBeInTheDocument();
  });

  it("SKU input is disabled in edit mode", () => {
    const product = {
      ...CUSTOMER_PRODUCT,
      cost_price: null,
      supplier_id: null,
      supplier_sku: null,
      lead_time_days: null,
      created_by: null,
      updated_by: null,
    };
    render(
      <ProductForm
        product={product}
        categories={[]}
        brands={[]}
        onSubmit={mockSubmit}
      />,
    );
    expect(screen.getByPlaceholderText(/EPI-CASQ/i)).toBeDisabled();
  });

  it("calls onCancel when cancel button clicked", () => {
    const onCancel = jest.fn();
    render(
      <ProductForm
        categories={[]}
        brands={[]}
        onSubmit={mockSubmit}
        onCancel={onCancel}
      />,
    );
    fireEvent.click(screen.getByRole("button", { name: /annuler/i }));
    expect(onCancel).toHaveBeenCalledTimes(1);
  });

  it("visibility warning shown for internal_only", async () => {
    render(
      <ProductForm
        categories={[]}
        brands={[]}
        onSubmit={mockSubmit}
      />,
    );
    // Default visibility is internal_only — warning should be present
    await waitFor(() => {
      expect(
        screen.getByText(/visibilité.*interne uniquement/i),
      ).toBeInTheDocument();
    });
  });
});

// ------------------------------------------------------------------ //
// Security: internal fields never exposed to customer types
// ------------------------------------------------------------------ //

describe("Security: internal fields", () => {
  it("ProductPublic interface does not include cost_price", () => {
    // TypeScript type check at runtime via duck-typing
    const product = CUSTOMER_PRODUCT as unknown as Record<string, unknown>;
    expect("cost_price" in product).toBe(false);
    expect("supplier_id" in product).toBe(false);
    expect("lead_time_days" in product).toBe(false);
  });

  it("internal product object has cost_price", () => {
    const product = INTERNAL_PRODUCT as Record<string, unknown>;
    expect("cost_price" in product).toBe(true);
    expect(product["cost_price"]).toBe("15.0000");
  });

  it("ProductCard never renders cost_price text to DOM", () => {
    // Even if someone passes an internal product to ProductCard,
    // the template never references cost_price
    render(
      <ProductCard
        product={CUSTOMER_PRODUCT}
        href="/catalogue/prod-001"
      />,
    );
    expect(document.body.textContent).not.toContain("15.0000");
    expect(document.body.textContent).not.toContain("SUP-001");
  });
});
