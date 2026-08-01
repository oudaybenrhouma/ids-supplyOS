/**
 * Auth type and helper function tests.
 * Pure unit tests — no React, no browser.
 */
import {
  isIDSInternal,
  isCustomerRole,
  IDS_INTERNAL_ROLES,
  CUSTOMER_ROLES,
  QUOTE_APPROVER_ROLES,
  QUOTE_ACCEPTOR_ROLES,
  type UserRole,
} from "../types";

// ------------------------------------------------------------------ //
// Role classification
// ------------------------------------------------------------------ //

describe("isIDSInternal()", () => {
  const idsCases: UserRole[] = [
    "IDS_ADMIN",
    "IDS_MANAGER",
    "IDS_SALES",
    "IDS_ENGINEER",
    "IDS_WAREHOUSE",
    "IDS_SUPPORT",
  ];

  idsCases.forEach((role) => {
    it(`returns true for ${role}`, () => {
      expect(isIDSInternal(role)).toBe(true);
    });
  });

  const nonIdsCases: UserRole[] = [
    "CUSTOMER_ADMIN",
    "CUSTOMER_BUYER",
    "CUSTOMER_HSE",
    "SUPPLIER_USER",
    "PARTNER_USER",
  ];

  nonIdsCases.forEach((role) => {
    it(`returns false for ${role}`, () => {
      expect(isIDSInternal(role)).toBe(false);
    });
  });
});

describe("isCustomerRole()", () => {
  const customerCases: UserRole[] = [
    "CUSTOMER_ADMIN",
    "CUSTOMER_BUYER",
    "CUSTOMER_APPROVER",
    "CUSTOMER_HSE",
    "CUSTOMER_MAINTENANCE",
  ];

  customerCases.forEach((role) => {
    it(`returns true for ${role}`, () => {
      expect(isCustomerRole(role)).toBe(true);
    });
  });

  it("returns false for IDS_ADMIN", () => {
    expect(isCustomerRole("IDS_ADMIN")).toBe(false);
  });

  it("returns false for SUPPLIER_USER", () => {
    expect(isCustomerRole("SUPPLIER_USER")).toBe(false);
  });
});

// ------------------------------------------------------------------ //
// Role set membership
// ------------------------------------------------------------------ //

describe("IDS_INTERNAL_ROLES set", () => {
  it("contains all 6 IDS roles", () => {
    expect(IDS_INTERNAL_ROLES.size).toBe(6);
  });

  it("does not contain CUSTOMER_ADMIN", () => {
    expect(IDS_INTERNAL_ROLES.has("CUSTOMER_ADMIN")).toBe(false);
  });
});

describe("CUSTOMER_ROLES set", () => {
  it("contains all 5 customer roles", () => {
    expect(CUSTOMER_ROLES.size).toBe(5);
  });

  it("does not contain IDS_ADMIN", () => {
    expect(CUSTOMER_ROLES.has("IDS_ADMIN")).toBe(false);
  });
});

describe("QUOTE_APPROVER_ROLES", () => {
  it("includes IDS_ADMIN and IDS_MANAGER", () => {
    expect(QUOTE_APPROVER_ROLES.has("IDS_ADMIN")).toBe(true);
    expect(QUOTE_APPROVER_ROLES.has("IDS_MANAGER")).toBe(true);
  });

  it("excludes IDS_SALES from approval", () => {
    expect(QUOTE_APPROVER_ROLES.has("IDS_SALES")).toBe(false);
  });
});

describe("QUOTE_ACCEPTOR_ROLES", () => {
  it("includes CUSTOMER_ADMIN and CUSTOMER_APPROVER", () => {
    expect(QUOTE_ACCEPTOR_ROLES.has("CUSTOMER_ADMIN")).toBe(true);
    expect(QUOTE_ACCEPTOR_ROLES.has("CUSTOMER_APPROVER")).toBe(true);
  });

  it("excludes CUSTOMER_BUYER from acceptance", () => {
    expect(QUOTE_ACCEPTOR_ROLES.has("CUSTOMER_BUYER")).toBe(false);
  });

  it("excludes IDS roles from customer acceptance (human-in-the-loop)", () => {
    expect(QUOTE_ACCEPTOR_ROLES.has("IDS_ADMIN")).toBe(false);
    expect(QUOTE_ACCEPTOR_ROLES.has("IDS_SALES")).toBe(false);
  });
});

// ------------------------------------------------------------------ //
// Mutual exclusivity
// ------------------------------------------------------------------ //

describe("Role set mutual exclusivity", () => {
  it("IDS and customer roles do not overlap", () => {
    const idsRoles = Array.from(IDS_INTERNAL_ROLES);
    idsRoles.forEach((role) => {
      expect(CUSTOMER_ROLES.has(role)).toBe(false);
    });
  });
});
