/**
 * Managed Inventory feature tests.
 * Coverage:
 *   - StockLevelBar renders correctly for low/out/ok states
 *   - StockStatusBadge shows correct label
 *   - InventoryItemCard renders item data
 *   - getStockUrgency logic
 *   - getStockFillPercent logic
 *   - INVENTORY_LOCATION_STATUS_LABELS completeness
 *   - CONSUMPTION_EVENT_TYPE_LABELS completeness
 *   - REPLENISHMENT_STATUS_LABELS completeness
 *   - RecordConsumptionDialog renders and validates
 *   - StockCountDialog renders and validates
 *   - LocationForm renders and validates
 *   - AddItemForm renders and validates
 */
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import "@testing-library/jest-dom";
import React from "react";

// Polyfill ResizeObserver for Radix UI components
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
      email: "maint@factory.tn",
      full_name: "Ali Maintenance",
      role: "CUSTOMER_MAINTENANCE",
      organization_id: "org-test-1",
      site_id: "site-1",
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
    permissions: ["inventory:read", "inventory:manage"],
  })),
  usePermission: (p: string) => mockCan(p),
}));

jest.mock("next/navigation", () => ({
  useRouter: () => ({ push: jest.fn(), back: jest.fn() }),
  usePathname: () => "/managed-inventory",
  useSearchParams: () => new URLSearchParams(),
  useParams: () => ({ id: "loc-001" }),
}));

jest.mock("next/link", () => ({
  __esModule: true,
  default: ({ children, href }: { children: React.ReactNode; href: string }) => (
    <a href={href}>{children}</a>
  ),
}));

const mockMutate = jest.fn();
const mockMutateAsync = jest.fn();
jest.mock("@tanstack/react-query", () => ({
  useQuery: jest.fn(() => ({ data: null, isLoading: false, error: null, refetch: jest.fn() })),
  useMutation: jest.fn(() => ({
    mutate: mockMutate,
    mutateAsync: mockMutateAsync,
    isPending: false,
  })),
  useQueryClient: () => ({ invalidateQueries: jest.fn() }),
}));

// ------------------------------------------------------------------ //
// Test data
// ------------------------------------------------------------------ //

const ITEM_OK = {
  id: "item-001",
  location_id: "loc-001",
  organization_id: "org-test-1",
  product_id: "prod-aaaa-bbbb-cccc-dddd-eeee",
  current_quantity: "50",
  min_quantity: "10",
  max_quantity: "100",
  unit_of_measure: "pcs",
  reorder_point: "15",
  reorder_quantity: "40",
  is_active: true,
  is_low_stock: false,
  quantity_to_reorder: "0",
  last_count_at: null,
  last_count_by: null,
  notes: null,
  created_at: "2026-01-01T00:00:00Z",
  updated_at: "2026-06-01T00:00:00Z",
};

const ITEM_LOW = {
  ...ITEM_OK,
  id: "item-002",
  current_quantity: "8",
  is_low_stock: true,
  quantity_to_reorder: "32",
};

const ITEM_OUT = {
  ...ITEM_OK,
  id: "item-003",
  current_quantity: "0",
  is_low_stock: true,
  quantity_to_reorder: "50",
};

// ------------------------------------------------------------------ //
// Pure function tests
// ------------------------------------------------------------------ //

import {
  getStockUrgency,
  getStockFillPercent,
  INVENTORY_LOCATION_STATUS_LABELS,
  CONSUMPTION_EVENT_TYPE_LABELS,
  REPLENISHMENT_STATUS_LABELS,
} from "@/types/inventory";

describe("getStockUrgency", () => {
  it("returns 'ok' for normal stock", () => {
    expect(getStockUrgency(ITEM_OK)).toBe("ok");
  });

  it("returns 'low' for low stock (>0 but is_low_stock=true)", () => {
    expect(getStockUrgency(ITEM_LOW)).toBe("low");
  });

  it("returns 'out' for zero stock", () => {
    expect(getStockUrgency(ITEM_OUT)).toBe("out");
  });

  it("returns 'out' when current_quantity is 0 regardless of is_low_stock", () => {
    expect(getStockUrgency({ ...ITEM_OK, current_quantity: "0", is_low_stock: false })).toBe("out");
  });
});

describe("getStockFillPercent", () => {
  it("returns 50 for half-full stock", () => {
    expect(getStockFillPercent(ITEM_OK)).toBe(50);
  });

  it("returns 0 for empty stock", () => {
    expect(getStockFillPercent(ITEM_OUT)).toBe(0);
  });

  it("returns 0 when max_quantity is 0", () => {
    expect(getStockFillPercent({ ...ITEM_OK, max_quantity: "0" })).toBe(0);
  });

  it("caps at 100 even if current > max", () => {
    expect(getStockFillPercent({ ...ITEM_OK, current_quantity: "150", max_quantity: "100" })).toBe(100);
  });

  it("returns 8 for low stock item", () => {
    expect(getStockFillPercent(ITEM_LOW)).toBe(8);
  });
});

describe("INVENTORY_LOCATION_STATUS_LABELS", () => {
  const expectedStatuses = ["proposed", "active", "paused", "cancelled"];
  it.each(expectedStatuses)("has label for status %s", (status) => {
    expect(INVENTORY_LOCATION_STATUS_LABELS).toHaveProperty(status);
    expect(typeof INVENTORY_LOCATION_STATUS_LABELS[status as keyof typeof INVENTORY_LOCATION_STATUS_LABELS]).toBe("string");
  });
});

describe("CONSUMPTION_EVENT_TYPE_LABELS", () => {
  const expected = ["consumption", "adjustment", "count_correction", "return"];
  it.each(expected)("has label for event type %s", (type) => {
    expect(CONSUMPTION_EVENT_TYPE_LABELS).toHaveProperty(type);
    expect(typeof CONSUMPTION_EVENT_TYPE_LABELS[type as keyof typeof CONSUMPTION_EVENT_TYPE_LABELS]).toBe("string");
  });
});

describe("REPLENISHMENT_STATUS_LABELS", () => {
  const expected = ["draft", "submitted", "fulfilled", "cancelled"];
  it.each(expected)("has label for replenishment status %s", (status) => {
    expect(REPLENISHMENT_STATUS_LABELS).toHaveProperty(status);
  });
});

// ------------------------------------------------------------------ //
// Component: StockLevelBar
// ------------------------------------------------------------------ //

import { StockLevelBar } from "@/features/inventory/components/StockLevelBar";

describe("StockLevelBar", () => {
  it("renders progressbar with correct aria attributes", () => {
    render(<StockLevelBar item={ITEM_OK} />);
    const bar = screen.getByRole("progressbar");
    expect(bar).toBeInTheDocument();
    expect(bar).toHaveAttribute("aria-valuenow", "50");
    expect(bar).toHaveAttribute("aria-valuemin", "0");
    expect(bar).toHaveAttribute("aria-valuemax", "100");
  });

  it("shows min, current, and max labels", () => {
    render(<StockLevelBar item={ITEM_OK} />);
    // Min label
    expect(screen.getByText(/Min:/)).toBeInTheDocument();
    // Max label
    expect(screen.getByText(/Max:/)).toBeInTheDocument();
    // Current qty (50 pcs)
    expect(screen.getByText(/50/)).toBeInTheDocument();
  });

  it("shows 0% fill for out-of-stock item", () => {
    render(<StockLevelBar item={ITEM_OUT} />);
    const bar = screen.getByRole("progressbar");
    expect(bar).toHaveAttribute("aria-valuenow", "0");
  });

  it("does not show labels when showLabels=false", () => {
    render(<StockLevelBar item={ITEM_OK} showLabels={false} />);
    expect(screen.queryByText(/Min:/)).not.toBeInTheDocument();
  });
});

// ------------------------------------------------------------------ //
// Component: StockStatusBadge
// ------------------------------------------------------------------ //

import { StockStatusBadge } from "@/features/inventory/components/StockStatusBadge";

describe("StockStatusBadge", () => {
  it("shows 'En stock' for normal item", () => {
    render(<StockStatusBadge item={ITEM_OK} />);
    expect(screen.getByText("En stock")).toBeInTheDocument();
  });

  it("shows 'Stock faible' for low stock item", () => {
    render(<StockStatusBadge item={ITEM_LOW} />);
    expect(screen.getByText("Stock faible")).toBeInTheDocument();
  });

  it("shows 'Épuisé' for empty item", () => {
    render(<StockStatusBadge item={ITEM_OUT} />);
    expect(screen.getByText("Épuisé")).toBeInTheDocument();
  });
});

// ------------------------------------------------------------------ //
// Component: InventoryItemCard
// ------------------------------------------------------------------ //

import { InventoryItemCard } from "@/features/inventory/components/InventoryItemCard";

describe("InventoryItemCard", () => {
  it("renders without crashing", () => {
    render(<InventoryItemCard item={ITEM_OK} />);
    expect(screen.getByRole("button")).toBeDisabled(); // no onClick → disabled
  });

  it("calls onClick when clicked", () => {
    const onClick = jest.fn();
    render(<InventoryItemCard item={ITEM_OK} onClick={onClick} />);
    fireEvent.click(screen.getByRole("button"));
    expect(onClick).toHaveBeenCalledTimes(1);
  });

  it("shows truncated product ID", () => {
    render(<InventoryItemCard item={ITEM_OK} />);
    // Product ID slice(0, 8) = "prod-aaa"
    expect(screen.getByText(/prod-aaa/)).toBeInTheDocument();
  });

  it("shows 'Inactif' for inactive items", () => {
    render(<InventoryItemCard item={{ ...ITEM_OK, is_active: false }} />);
    expect(screen.getByText("Inactif")).toBeInTheDocument();
  });

  it("does not show extra info in compact mode", () => {
    // compact=true hides the reorder info
    render(<InventoryItemCard item={ITEM_OK} compact />);
    expect(screen.queryByText(/À réapprovisionner/)).not.toBeInTheDocument();
  });
});

// ------------------------------------------------------------------ //
// Component: RecordConsumptionDialog
// ------------------------------------------------------------------ //

import { RecordConsumptionDialog } from "@/features/inventory/components/RecordConsumptionDialog";

describe("RecordConsumptionDialog", () => {
  const defaultProps = {
    item: ITEM_OK,
    orgId: "org-test-1",
    open: true,
    onClose: jest.fn(),
    onSuccess: jest.fn(),
  };

  it("renders dialog when open=true", () => {
    render(<RecordConsumptionDialog {...defaultProps} />);
    expect(screen.getByText("Enregistrer un événement de stock")).toBeInTheDocument();
  });

  it("shows current stock info", () => {
    render(<RecordConsumptionDialog {...defaultProps} />);
    expect(screen.getByText(/Stock actuel/)).toBeInTheDocument();
    expect(screen.getByText(/50/)).toBeInTheDocument();
  });

  it("disables submit button when quantity is empty", () => {
    render(<RecordConsumptionDialog {...defaultProps} />);
    // The submit button should be disabled when quantity field is empty
    const submitBtn = screen.getByRole("button", { name: /Enregistrer/i });
    // quantity is empty so button is disabled
    expect(submitBtn).toBeDisabled();
  });

  it("does not render when open=false", () => {
    render(<RecordConsumptionDialog {...defaultProps} open={false} />);
    expect(screen.queryByText("Enregistrer un événement de stock")).not.toBeInTheDocument();
  });
});

// ------------------------------------------------------------------ //
// Component: StockCountDialog
// ------------------------------------------------------------------ //

import { StockCountDialog } from "@/features/inventory/components/StockCountDialog";

describe("StockCountDialog", () => {
  const defaultProps = {
    item: ITEM_OK,
    orgId: "org-test-1",
    open: true,
    onClose: jest.fn(),
    onSuccess: jest.fn(),
  };

  it("renders dialog when open=true", () => {
    render(<StockCountDialog {...defaultProps} />);
    expect(screen.getByText("Comptage physique")).toBeInTheDocument();
  });

  it("shows current quantity", () => {
    render(<StockCountDialog {...defaultProps} />);
    expect(screen.getByText(/Stock système actuel/)).toBeInTheDocument();
    expect(screen.getByText(/50/)).toBeInTheDocument();
  });

  it("disables submit when quantity is empty", () => {
    render(<StockCountDialog {...defaultProps} />);
    const submitBtn = screen.getByText("Valider le comptage");
    expect(submitBtn).toBeDisabled();
  });

  it("enables submit when quantity is entered", () => {
    render(<StockCountDialog {...defaultProps} />);
    const input = screen.getByPlaceholderText("0");
    fireEvent.change(input, { target: { value: "45" } });
    const submitBtn = screen.getByText("Valider le comptage");
    expect(submitBtn).not.toBeDisabled();
  });

  it("shows delta when quantity differs from current", () => {
    render(<StockCountDialog {...defaultProps} />);
    const input = screen.getByPlaceholderText("0");
    fireEvent.change(input, { target: { value: "45" } });
    expect(screen.getByText(/Delta/)).toBeInTheDocument();
    expect(screen.getByText(/-5.00 pcs/)).toBeInTheDocument();
  });
});

// ------------------------------------------------------------------ //
// Component: LocationForm
// ------------------------------------------------------------------ //

import { LocationForm } from "@/features/inventory/components/LocationForm";

describe("LocationForm", () => {
  const defaultProps = {
    orgId: "org-test-1",
    siteId: "site-1",
    onSuccess: jest.fn(),
    onCancel: jest.fn(),
  };

  it("renders create form", () => {
    render(<LocationForm {...defaultProps} />);
    expect(screen.getByText("Créer l'emplacement")).toBeInTheDocument();
  });

  it("renders edit form with existing data", () => {
    const existing = {
      id: "loc-001",
      organization_id: "org-test-1",
      site_id: "site-1",
      name: "Magasin A",
      location_code: "WH-A",
      description: "Desc",
      location_type: "Magasin",
      status: "active" as const,
      managed_by_user_id: null,
      notes: null,
      created_by: null,
      created_at: "2026-01-01T00:00:00Z",
      updated_at: "2026-06-01T00:00:00Z",
    };
    render(<LocationForm {...defaultProps} existing={existing} />);
    expect(screen.getByText("Mettre à jour")).toBeInTheDocument();
    expect(screen.getByDisplayValue("Magasin A")).toBeInTheDocument();
    expect(screen.getByDisplayValue("WH-A")).toBeInTheDocument();
  });

  it("shows validation error on empty name submit", async () => {
    render(<LocationForm {...defaultProps} />);
    // Clear the required input value (bypass native validation by submitting form directly)
    const form = document.querySelector("form") as HTMLFormElement;
    const nameInput = screen.getByPlaceholderText(/Magasin principal/i) as HTMLInputElement;
    // Remove required attribute so JS validation runs
    nameInput.removeAttribute("required");
    fireEvent.submit(form);
    await waitFor(() => {
      expect(screen.getByText(/Le nom est obligatoire/)).toBeInTheDocument();
    });
  });

  it("calls onCancel when cancel is clicked", () => {
    render(<LocationForm {...defaultProps} />);
    fireEvent.click(screen.getByText("Annuler"));
    expect(defaultProps.onCancel).toHaveBeenCalled();
  });
});

// ------------------------------------------------------------------ //
// Component: AddItemForm
// ------------------------------------------------------------------ //

import { AddItemForm } from "@/features/inventory/components/AddItemForm";

describe("AddItemForm", () => {
  const defaultProps = {
    locationId: "loc-001",
    orgId: "org-test-1",
    onSuccess: jest.fn(),
    onCancel: jest.fn(),
  };

  it("renders add item form", () => {
    render(<AddItemForm {...defaultProps} />);
    expect(screen.getByText("Ajouter l'article")).toBeInTheDocument();
  });

  it("shows validation error when product ID is missing", async () => {
    render(<AddItemForm {...defaultProps} />);
    // Submit form directly to bypass HTML5 native validation
    const form = document.querySelector("form") as HTMLFormElement;
    fireEvent.submit(form);
    await waitFor(() => {
      expect(screen.getByText(/L'ID produit est requis/)).toBeInTheDocument();
    });
  });

  it("shows error when max < min", async () => {
    render(<AddItemForm {...defaultProps} />);

    // Fill product ID
    const productInput = screen.getByPlaceholderText(/xxxxxxxx/);
    fireEvent.change(productInput, { target: { value: "prod-id-123" } });

    // Get all number inputs by type
    const numberInputs = document
      .querySelectorAll("input[type='number']");
    // First: min, second: max, third: current
    const minInput = numberInputs[0]!;
    const maxInput = numberInputs[1]!;
    fireEvent.change(minInput, { target: { value: "50" } });
    fireEvent.change(maxInput, { target: { value: "10" } }); // max < min

    // Remove required from product field so our JS validation runs
    productInput.removeAttribute("required");

    const form = document.querySelector("form") as HTMLFormElement;
    fireEvent.submit(form);
    await waitFor(() => {
      expect(
        screen.getByText(/La quantité maximale doit être ≥ à la quantité minimale/),
      ).toBeInTheDocument();
    });
  });

  it("calls onCancel when cancel is clicked", () => {
    render(<AddItemForm {...defaultProps} />);
    fireEvent.click(screen.getByText("Annuler"));
    expect(defaultProps.onCancel).toHaveBeenCalled();
  });
});
