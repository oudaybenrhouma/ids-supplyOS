/**
 * Auth form tests — render, validation feedback, and accessibility.
 * Uses @testing-library/react. No real API calls (mocked).
 */
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import "@testing-library/jest-dom";
import React from "react";

// ------------------------------------------------------------------ //
// Mock setup — must be at top level before imports
// ------------------------------------------------------------------ //

const mockLogin = jest.fn();
const mockChangePassword = jest.fn();

jest.mock("@/lib/auth/auth-context", () => ({
  useAuth: jest.fn(() => ({
    user: null,
    isLoading: false,
    isAuthenticated: false,
    login: mockLogin,
    logout: jest.fn(),
    logoutAll: jest.fn(),
    changePassword: mockChangePassword,
    can: jest.fn().mockReturnValue(true),
    isIDSInternal: false,
    isCustomer: false,
    refreshUser: jest.fn(),
    permissions: [],
  })),
  usePermission: () => false,
}));

const mockPush = jest.fn();
jest.mock("next/navigation", () => ({
  useRouter: () => ({ push: mockPush, replace: jest.fn() }),
  usePathname: () => "/auth/login",
  useSearchParams: () => new URLSearchParams(),
}));

jest.mock("next/link", () => ({
  __esModule: true,
  default: ({ children, href }: { children: React.ReactNode; href: string }) => (
    <a href={href}>{children}</a>
  ),
}));

const mockApiPost = jest.fn();
jest.mock("@/lib/api/client", () => ({
  apiPost: (...args: unknown[]) => mockApiPost(...args),
  apiGet: jest.fn(),
  getErrorMessage: (err: unknown) =>
    err instanceof Error ? err.message : "Erreur",
  isAPIError: () => false,
}));

// ------------------------------------------------------------------ //
// Imports after mocks
// ------------------------------------------------------------------ //

import { LoginForm } from "../LoginForm";
import { ForgotPasswordForm } from "../ForgotPasswordForm";
import { ChangePasswordForm } from "../ChangePasswordForm";

// ------------------------------------------------------------------ //
// LoginForm tests
// ------------------------------------------------------------------ //

describe("LoginForm", () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it("renders email and password fields", () => {
    render(<LoginForm />);
    expect(screen.getByPlaceholderText("vous@entreprise.tn")).toBeInTheDocument();
    expect(screen.getByPlaceholderText("••••••••")).toBeInTheDocument();
  });

  it("renders submit button", () => {
    render(<LoginForm />);
    expect(
      screen.getByRole("button", { name: /se connecter/i }),
    ).toBeInTheDocument();
  });

  it("shows email validation error when form submitted empty", async () => {
    render(<LoginForm />);
    fireEvent.click(screen.getByRole("button", { name: /se connecter/i }));
    await waitFor(() => {
      expect(screen.getByText(/l'email est requis/i)).toBeInTheDocument();
    });
  });

  it("shows email format error for invalid email", async () => {
    render(<LoginForm />);
    fireEvent.change(screen.getByPlaceholderText("vous@entreprise.tn"), {
      target: { value: "not-an-email" },
    });
    fireEvent.click(screen.getByRole("button", { name: /se connecter/i }));
    await waitFor(() => {
      expect(screen.getByText(/adresse email invalide/i)).toBeInTheDocument();
    });
  });

  it("shows password length error when too short", async () => {
    render(<LoginForm />);
    fireEvent.change(screen.getByPlaceholderText("vous@entreprise.tn"), {
      target: { value: "test@ids.tn" },
    });
    fireEvent.change(screen.getByPlaceholderText("••••••••"), {
      target: { value: "short" },
    });
    fireEvent.click(screen.getByRole("button", { name: /se connecter/i }));
    await waitFor(() => {
      expect(screen.getByText(/au moins 8 caractères/i)).toBeInTheDocument();
    });
  });

  it("calls login() with credentials on valid submit", async () => {
    mockLogin.mockResolvedValueOnce(undefined);
    render(<LoginForm />);
    fireEvent.change(screen.getByPlaceholderText("vous@entreprise.tn"), {
      target: { value: "test@ids.tn" },
    });
    fireEvent.change(screen.getByPlaceholderText("••••••••"), {
      target: { value: "Password123!" },
    });
    fireEvent.click(screen.getByRole("button", { name: /se connecter/i }));
    await waitFor(() => {
      expect(mockLogin).toHaveBeenCalledWith({
        email: "test@ids.tn",
        password: "Password123!",
      });
    });
  });

  it("shows error text on login failure", async () => {
    mockLogin.mockRejectedValueOnce(new Error("Erreur de connexion"));
    render(<LoginForm />);
    fireEvent.change(screen.getByPlaceholderText("vous@entreprise.tn"), {
      target: { value: "test@ids.tn" },
    });
    fireEvent.change(screen.getByPlaceholderText("••••••••"), {
      target: { value: "wrongpassword" },
    });
    fireEvent.click(screen.getByRole("button", { name: /se connecter/i }));
    await waitFor(() => {
      // Some error text should be visible
      const alerts = document.querySelectorAll("[role='alert']");
      const allText = document.body.innerText;
      expect(alerts.length > 0 || allText.includes("Erreur")).toBeTruthy();
    });
  });

  it("forgot-password link is present", () => {
    render(<LoginForm />);
    expect(screen.getByText(/mot de passe oublié/i)).toBeInTheDocument();
  });

  it("show/hide password toggle works", () => {
    render(<LoginForm />);
    const passwordInput = screen.getByPlaceholderText("••••••••");
    expect(passwordInput).toHaveAttribute("type", "password");

    fireEvent.click(screen.getByLabelText(/afficher le mot de passe/i));
    expect(passwordInput).toHaveAttribute("type", "text");

    fireEvent.click(screen.getByLabelText(/masquer le mot de passe/i));
    expect(passwordInput).toHaveAttribute("type", "password");
  });
});

// ------------------------------------------------------------------ //
// ForgotPasswordForm tests
// ------------------------------------------------------------------ //

describe("ForgotPasswordForm", () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  const getEmailInput = () =>
    document.querySelector("input[type='email']") as HTMLInputElement;

  it("renders email field and submit button", () => {
    render(<ForgotPasswordForm />);
    expect(getEmailInput()).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: /envoyer le lien/i }),
    ).toBeInTheDocument();
  });

  it("shows validation error on empty submit", async () => {
    render(<ForgotPasswordForm />);
    fireEvent.click(screen.getByRole("button", { name: /envoyer le lien/i }));
    await waitFor(() => {
      const errors = document.querySelectorAll(".text-error, [role='alert']");
      expect(errors.length).toBeGreaterThan(0);
    });
  });

  it("shows success state after valid submission", async () => {
    mockApiPost.mockResolvedValueOnce(undefined);
    render(<ForgotPasswordForm />);
    fireEvent.change(getEmailInput(), { target: { value: "test@example.tn" } });
    fireEvent.click(screen.getByRole("button", { name: /envoyer le lien/i }));
    await waitFor(() => {
      expect(screen.getByText(/vérifiez votre boîte email/i)).toBeInTheDocument();
    });
  });

  it("shows error message when API fails", async () => {
    mockApiPost.mockRejectedValueOnce(new Error("Network error"));
    render(<ForgotPasswordForm />);
    fireEvent.change(getEmailInput(), { target: { value: "test@example.tn" } });
    fireEvent.click(screen.getByRole("button", { name: /envoyer le lien/i }));
    await waitFor(() => {
      expect(screen.getByText(/impossible de traiter/i)).toBeInTheDocument();
    });
  });

  it("has back to login link", () => {
    render(<ForgotPasswordForm />);
    const backLinks = screen.getAllByText(/retour à la connexion/i);
    expect(backLinks.length).toBeGreaterThan(0);
  });
});

// ------------------------------------------------------------------ //
// ChangePasswordForm tests
// ------------------------------------------------------------------ //

describe("ChangePasswordForm", () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  const getPasswordInputs = () => {
    const inputs = Array.from(
      document.querySelectorAll("input"),
    ) as HTMLInputElement[];
    return inputs.filter(
      (i) => i.type === "password" || i.type === "text",
    );
  };

  it("renders three password inputs", () => {
    render(<ChangePasswordForm />);
    expect(getPasswordInputs().length).toBeGreaterThanOrEqual(3);
  });

  it("renders warning about session revocation", () => {
    render(<ChangePasswordForm />);
    expect(
      screen.getByText(/déconnectera toutes vos sessions/i),
    ).toBeInTheDocument();
  });

  it("submit button is disabled when form is pristine", () => {
    render(<ChangePasswordForm />);
    expect(
      screen.getByRole("button", { name: /changer le mot de passe/i }),
    ).toBeDisabled();
  });

  it("shows mismatch error when new passwords differ", async () => {
    render(<ChangePasswordForm />);
    const [current, newPwd, confirm] = getPasswordInputs();
    fireEvent.change(current!, { target: { value: "OldPass1!" } });
    fireEvent.change(newPwd!, { target: { value: "NewPass1!" } });
    fireEvent.change(confirm!, { target: { value: "DifferentPass1!" } });
    fireEvent.click(
      screen.getByRole("button", { name: /changer le mot de passe/i }),
    );
    await waitFor(() => {
      expect(screen.getByText(/ne correspondent pas/i)).toBeInTheDocument();
    });
  });

  it("shows error when new password same as current", async () => {
    render(<ChangePasswordForm />);
    const [current, newPwd, confirm] = getPasswordInputs();
    fireEvent.change(current!, { target: { value: "SamePass1!" } });
    fireEvent.change(newPwd!, { target: { value: "SamePass1!" } });
    fireEvent.change(confirm!, { target: { value: "SamePass1!" } });
    fireEvent.click(
      screen.getByRole("button", { name: /changer le mot de passe/i }),
    );
    await waitFor(() => {
      expect(screen.getByText(/doit être différent/i)).toBeInTheDocument();
    });
  });

  it("calls changePassword on valid submission", async () => {
    mockChangePassword.mockResolvedValueOnce(undefined);
    render(<ChangePasswordForm />);
    const [current, newPwd, confirm] = getPasswordInputs();
    fireEvent.change(current!, { target: { value: "OldPass1!" } });
    fireEvent.change(newPwd!, { target: { value: "NewPass1!" } });
    fireEvent.change(confirm!, { target: { value: "NewPass1!" } });
    fireEvent.click(
      screen.getByRole("button", { name: /changer le mot de passe/i }),
    );
    await waitFor(() => {
      expect(mockChangePassword).toHaveBeenCalledWith({
        current_password: "OldPass1!",
        new_password: "NewPass1!",
      });
    });
  });
});
