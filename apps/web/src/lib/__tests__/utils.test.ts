/**
 * Unit tests for utility functions.
 * These run without any browser/DOM context — pure TypeScript.
 */
import {
  cn,
  formatCurrency,
  formatQuantity,
  formatFileSize,
  formatDateOnly,
  getInitials,
  truncate,
  buildUrl,
  daysUntil,
} from "../utils";

describe("cn()", () => {
  it("merges class names", () => {
    expect(cn("a", "b")).toBe("a b");
  });

  it("deduplicates tailwind classes (merge)", () => {
    expect(cn("p-2", "p-4")).toBe("p-4");
  });

  it("handles falsy values", () => {
    expect(cn("a", false && "b", undefined, null as never, "c")).toBe("a c");
  });
});

describe("formatCurrency()", () => {
  it("formats a number with currency", () => {
    const result = formatCurrency(1190.0, "TND");
    expect(result).toContain("1");
    expect(result).toContain("TND");
  });

  it("returns — for null", () => {
    expect(formatCurrency(null)).toBe("—");
  });

  it("returns — for empty string", () => {
    expect(formatCurrency("")).toBe("—");
  });

  it("handles string amounts", () => {
    const result = formatCurrency("1190.0000", "TND");
    expect(result).toContain("TND");
  });
});

describe("formatQuantity()", () => {
  it("appends unit", () => {
    expect(formatQuantity("10.0000", "pcs")).toContain("pcs");
  });

  it("returns — for null", () => {
    expect(formatQuantity(null)).toBe("—");
  });

  it("strips trailing zeros", () => {
    const result = formatQuantity("10.0000", "kg");
    expect(result).not.toContain(".0000");
  });
});

describe("formatFileSize()", () => {
  it("formats bytes", () => {
    expect(formatFileSize(0)).toBe("0 B");
    expect(formatFileSize(1024)).toBe("1.0 KB");
    expect(formatFileSize(1024 * 1024)).toBe("1.0 MB");
  });

  it("returns — for null", () => {
    expect(formatFileSize(null)).toBe("—");
  });
});

describe("formatDateOnly()", () => {
  it("formats YYYY-MM-DD as DD/MM/YYYY", () => {
    expect(formatDateOnly("2026-07-31")).toBe("31/07/2026");
  });

  it("returns — for null", () => {
    expect(formatDateOnly(null)).toBe("—");
  });
});

describe("getInitials()", () => {
  it("extracts two initials", () => {
    expect(getInitials("Mohamed Ayari")).toBe("MA");
  });

  it("handles single name", () => {
    expect(getInitials("Karim")).toBe("K");
  });

  it("returns ? for null", () => {
    expect(getInitials(null)).toBe("?");
  });

  it("uppercases", () => {
    expect(getInitials("ahmed ben ali")).toBe("AB");
  });
});

describe("truncate()", () => {
  it("truncates long strings", () => {
    const long = "a".repeat(100);
    const result = truncate(long, 20);
    expect(result.length).toBe(20);
    expect(result.endsWith("…")).toBe(true);
  });

  it("does not truncate short strings", () => {
    expect(truncate("hello", 20)).toBe("hello");
  });

  it("returns empty string for null", () => {
    expect(truncate(null)).toBe("");
  });
});

describe("buildUrl()", () => {
  it("appends query params", () => {
    const url = buildUrl("/rfqs", { page: 2, status: "submitted" });
    expect(url).toContain("page=2");
    expect(url).toContain("status=submitted");
  });

  it("skips null/undefined values", () => {
    const url = buildUrl("/rfqs", { page: 1, status: null });
    expect(url).not.toContain("status");
  });
});

describe("daysUntil()", () => {
  it("returns null for null input", () => {
    expect(daysUntil(null)).toBeNull();
  });

  it("returns a number for a valid date", () => {
    const future = new Date();
    future.setDate(future.getDate() + 30);
    const dateStr = future.toISOString().split("T")[0]!;
    const result = daysUntil(dateStr);
    expect(result).toBeGreaterThanOrEqual(28);
    expect(result).toBeLessThanOrEqual(31);
  });
});
