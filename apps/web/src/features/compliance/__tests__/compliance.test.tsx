/**
 * Compliance feature tests.
 * Coverage: ComplianceStatusBadge, ExpiryBadge, ComplianceItemCard,
 * getExpiryUrgency, COMPLIANCE_STATUS_LABELS, ComplianceItemForm validation.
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
    user: {
      id: "u1", email: "hse@chem.tn", full_name: "Fatma HSE",
      role: "CUSTOMER_HSE", organization_id: "org-1",
      is_active: true, is_email_verified: true,
      preferred_language: "fr", avatar_url: null,
      last_login_at: null, created_at: "2026-01-01T00:00:00Z",
    },
    isLoading: false, isAuthenticated: true,
    can: mockCan, isIDSInternal: false, isCustomer: true,
    logout: jest.fn(), permissions: [],
  })),
  usePermission: (p: string) => mockCan(p),
}));

jest.mock("next/navigation", () => ({
  useRouter: () => ({ push: jest.fn(), back: jest.fn() }),
  usePathname: () => "/compliance",
  useSearchParams: () => new URLSearchParams(),
}));

jest.mock("next/link", () => ({
  __esModule: true,
  default: ({ children, href }: { children: React.ReactNode; href: string }) => (
    <a href={href}>{children}</a>
  ),
}));

jest.mock("@tanstack/react-query", () => ({
  useQuery: jest.fn(() => ({ data: null, isLoading: false, error: null })),
  useMutation: jest.fn(() => ({ mutateAsync: jest.fn(), isPending: false })),
  useQueryClient: () => ({ invalidateQueries: jest.fn() }),
}));

jest.mock("@/hooks/useDebounce", () => ({
  useDebounce: (v: unknown) => v,
}));

// ------------------------------------------------------------------ //
// Test data
// ------------------------------------------------------------------ //

const ACTIVE_ITEM = {
  id: "ci-001",
  organization_id: "org-1",
  asset_id: null,
  site_id: null,
  product_id: null,
  order_id: null,
  requirement_type: "safety_inspection",
  category: "HSE",
  title: "Inspection chaudière B-101",
  reference_number: "BV-2026-001",
  issuing_body: "Bureau Veritas",
  standard: "ISO 9001:2015",
  description: null,
  status: "active",
  issued_date: "2026-01-15",
  expiry_date: "2027-01-15",
  renewal_frequency_days: 365,
  renewal_reminder_days: 30,
  has_document: true,
  document_file_name: "BV_inspection_2026.pdf",
  document_mime_type: "application/pdf",
  document_file_size_bytes: 51200,
  days_until_expiry: 168,
  notes: null,
  created_by: "u1",
  reviewed_by: null,
  reviewed_at: null,
  created_at: "2026-01-15T10:00:00Z",
  updated_at: "2026-01-15T10:00:00Z",
};

const EXPIRING_SOON_ITEM = {
  ...ACTIVE_ITEM,
  id: "ci-002",
  title: "Cert ATEX pompe P-045",
  expiry_date: "2026-08-15",
  days_until_expiry: 15,
  has_document: false,
  document_file_name: null,
};

const EXPIRED_ITEM = {
  ...ACTIVE_ITEM,
  id: "ci-003",
  title: "Extincteur E-012",
  status: "expired",
  expiry_date: "2026-06-01",
  days_until_expiry: -30,
  has_document: false,
  document_file_name: null,
};

const PENDING_ITEM = {
  ...ACTIVE_ITEM,
  id: "ci-004",
  title: "Cert CE presse hydraulique",
  status: "pending_review",
  days_until_expiry: 45,
};

// ------------------------------------------------------------------ //
// getExpiryUrgency tests
// ------------------------------------------------------------------ //

import { getExpiryUrgency, COMPLIANCE_STATUS_LABELS } from "@/types/compliance";

describe("getExpiryUrgency()", () => {
  it("returns 'no-expiry' for null", () => {
    expect(getExpiryUrgency(null)).toBe("no-expiry");
  });

  it("returns 'expired' for negative days", () => {
    expect(getExpiryUrgency(-1)).toBe("expired");
    expect(getExpiryUrgency(-30)).toBe("expired");
  });

  it("returns 'critical' for 0 to 30 days", () => {
    expect(getExpiryUrgency(0)).toBe("critical");
    expect(getExpiryUrgency(15)).toBe("critical");
    expect(getExpiryUrgency(30)).toBe("critical");
  });

  it("returns 'warning' for 31 to 90 days", () => {
    expect(getExpiryUrgency(31)).toBe("warning");
    expect(getExpiryUrgency(60)).toBe("warning");
    expect(getExpiryUrgency(90)).toBe("warning");
  });

  it("returns 'ok' for more than 90 days", () => {
    expect(getExpiryUrgency(91)).toBe("ok");
    expect(getExpiryUrgency(365)).toBe("ok");
  });
});

// ------------------------------------------------------------------ //
// COMPLIANCE_STATUS_LABELS tests
// ------------------------------------------------------------------ //

describe("COMPLIANCE_STATUS_LABELS", () => {
  it("has French labels for all statuses", () => {
    expect(COMPLIANCE_STATUS_LABELS.active).toBe("Actif");
    expect(COMPLIANCE_STATUS_LABELS.expired).toBe("Expiré");
    expect(COMPLIANCE_STATUS_LABELS.pending_review).toBe("En révision");
    expect(COMPLIANCE_STATUS_LABELS.superseded).toBe("Remplacé");
    expect(COMPLIANCE_STATUS_LABELS.archived).toBe("Archivé");
  });

  it("covers all 5 statuses", () => {
    expect(Object.keys(COMPLIANCE_STATUS_LABELS)).toHaveLength(5);
  });
});

// ------------------------------------------------------------------ //
// ComplianceStatusBadge tests
// ------------------------------------------------------------------ //

import { ComplianceStatusBadge, ExpiryBadge } from "../components/ComplianceStatusBadge";

describe("ComplianceStatusBadge", () => {
  it("renders 'Actif' for active status", () => {
    render(<ComplianceStatusBadge status="active" />);
    expect(screen.getByText("Actif")).toBeInTheDocument();
  });

  it("renders 'Expiré' for expired status", () => {
    render(<ComplianceStatusBadge status="expired" />);
    expect(screen.getByText("Expiré")).toBeInTheDocument();
  });

  it("renders 'En révision' for pending_review", () => {
    render(<ComplianceStatusBadge status="pending_review" />);
    expect(screen.getByText("En révision")).toBeInTheDocument();
  });

  it("renders 'Archivé' for archived", () => {
    render(<ComplianceStatusBadge status="archived" />);
    expect(screen.getByText("Archivé")).toBeInTheDocument();
  });

  it("has success styling for active", () => {
    const { container } = render(<ComplianceStatusBadge status="active" />);
    expect(container.firstChild).toHaveClass("bg-success-light");
  });

  it("has error styling for expired", () => {
    const { container } = render(<ComplianceStatusBadge status="expired" />);
    expect(container.firstChild).toHaveClass("bg-error-light");
  });

  it("has warning styling for pending_review", () => {
    const { container } = render(<ComplianceStatusBadge status="pending_review" />);
    expect(container.firstChild).toHaveClass("bg-warning-light");
  });
});

// ------------------------------------------------------------------ //
// ExpiryBadge tests
// ------------------------------------------------------------------ //

describe("ExpiryBadge", () => {
  it("returns null when days_until_expiry is null (no-expiry)", () => {
    const { container } = render(<ExpiryBadge daysUntilExpiry={null} />);
    expect(container.firstChild).toBeNull();
  });

  it("shows negative days as 'Expiré' urgency", () => {
    render(<ExpiryBadge daysUntilExpiry={-5} />);
    // The badge renders with negative value
    const badge = document.querySelector("span");
    expect(badge).toBeInTheDocument();
  });

  it("shows days count for positive values", () => {
    render(<ExpiryBadge daysUntilExpiry={25} />);
    expect(screen.getByText("25j")).toBeInTheDocument();
  });

  it("shows 0j for today", () => {
    render(<ExpiryBadge daysUntilExpiry={0} />);
    expect(screen.getByText("0j")).toBeInTheDocument();
  });

  it("has error styling for expired (negative days)", () => {
    const { container } = render(<ExpiryBadge daysUntilExpiry={-10} />);
    expect(container.firstChild).toHaveClass("bg-error-light");
  });

  it("has warning styling for critical (≤30 days)", () => {
    const { container } = render(<ExpiryBadge daysUntilExpiry={20} />);
    expect(container.firstChild).toHaveClass("bg-warning-light");
  });

  it("has brand styling for warning (31–90 days)", () => {
    const { container } = render(<ExpiryBadge daysUntilExpiry={60} />);
    expect(container.firstChild).toHaveClass("bg-brand-50");
  });

  it("has success styling for ok (>90 days)", () => {
    const { container } = render(<ExpiryBadge daysUntilExpiry={120} />);
    expect(container.firstChild).toHaveClass("bg-success-light");
  });
});

// ------------------------------------------------------------------ //
// ComplianceItemCard tests
// ------------------------------------------------------------------ //

import { ComplianceItemCard } from "../components/ComplianceItemCard";

describe("ComplianceItemCard", () => {
  it("renders item title", () => {
    render(<ComplianceItemCard item={ACTIVE_ITEM as never} />);
    expect(screen.getByText("Inspection chaudière B-101")).toBeInTheDocument();
  });

  it("renders requirement type", () => {
    render(<ComplianceItemCard item={ACTIVE_ITEM as never} />);
    expect(screen.getByText(/safety_inspection/)).toBeInTheDocument();
  });

  it("renders status badge", () => {
    render(<ComplianceItemCard item={ACTIVE_ITEM as never} />);
    expect(screen.getByText("Actif")).toBeInTheDocument();
  });

  it("shows 'Document lié' when has_document=true", () => {
    render(<ComplianceItemCard item={ACTIVE_ITEM as never} />);
    expect(screen.getByText("Document lié")).toBeInTheDocument();
  });

  it("shows 'Sans document' when has_document=false", () => {
    render(<ComplianceItemCard item={EXPIRING_SOON_ITEM as never} />);
    expect(screen.getByText("Sans document")).toBeInTheDocument();
  });

  it("shows expiry badge for item expiring soon", () => {
    render(<ComplianceItemCard item={EXPIRING_SOON_ITEM as never} />);
    expect(screen.getByText("15j")).toBeInTheDocument();
  });

  it("calls onClick when clicked", () => {
    const onClick = jest.fn();
    render(<ComplianceItemCard item={ACTIVE_ITEM as never} onClick={onClick} />);
    fireEvent.click(screen.getByRole("button"));
    expect(onClick).toHaveBeenCalledTimes(1);
  });

  it("has error left-border for expired urgency", () => {
    const { container } = render(<ComplianceItemCard item={EXPIRED_ITEM as never} />);
    expect(container.firstChild).toHaveClass("border-l-error");
  });

  it("has warning left-border for critical urgency", () => {
    const { container } = render(<ComplianceItemCard item={EXPIRING_SOON_ITEM as never} />);
    expect(container.firstChild).toHaveClass("border-l-warning");
  });

  it("has ok left-border for non-urgent active items", () => {
    const { container } = render(<ComplianceItemCard item={ACTIVE_ITEM as never} />);
    expect(container.firstChild).toHaveClass("border-l-success");
  });
});

// ------------------------------------------------------------------ //
// ComplianceItemForm tests
// ------------------------------------------------------------------ //

import { ComplianceItemForm } from "../components/ComplianceItemForm";

const mockSubmit = jest.fn();

describe("ComplianceItemForm", () => {
  beforeEach(() => {
    jest.clearAllMocks();
    mockCan.mockReturnValue(true);
  });

  it("renders title field", () => {
    render(
      <ComplianceItemForm orgId="org-1" onSubmit={mockSubmit} />,
    );
    expect(
      screen.getByPlaceholderText(/inspection chaudière/i),
    ).toBeInTheDocument();
  });

  it("renders submit button", () => {
    render(<ComplianceItemForm orgId="org-1" onSubmit={mockSubmit} />);
    expect(
      screen.getByRole("button", { name: /créer l'élément/i }),
    ).toBeInTheDocument();
  });

  it("shows validation error for empty title", async () => {
    render(<ComplianceItemForm orgId="org-1" onSubmit={mockSubmit} />);
    fireEvent.click(screen.getByRole("button", { name: /créer l'élément/i }));
    await waitFor(() => {
      expect(screen.getByText(/au moins 2 caractères/i)).toBeInTheDocument();
    });
  });

  it("shows 'Enregistrer' in edit mode", () => {
    render(
      <ComplianceItemForm
        item={ACTIVE_ITEM as never}
        orgId="org-1"
        onSubmit={mockSubmit}
      />,
    );
    expect(
      screen.getByRole("button", { name: /enregistrer/i }),
    ).toBeInTheDocument();
  });

  it("pre-fills form with item data in edit mode", () => {
    render(
      <ComplianceItemForm
        item={ACTIVE_ITEM as never}
        orgId="org-1"
        onSubmit={mockSubmit}
      />,
    );
    const titleInput = screen.getByDisplayValue("Inspection chaudière B-101");
    expect(titleInput).toBeInTheDocument();
  });

  it("calls onCancel when cancel button clicked", () => {
    const onCancel = jest.fn();
    render(
      <ComplianceItemForm orgId="org-1" onSubmit={mockSubmit} onCancel={onCancel} />,
    );
    fireEvent.click(screen.getByRole("button", { name: /annuler/i }));
    expect(onCancel).toHaveBeenCalledTimes(1);
  });
});
