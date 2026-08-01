/**
 * Component unit tests — render smoke tests + accessibility checks.
 * Tests confirm components mount without errors and expose correct ARIA.
 * No Storybook required — these are plain Jest + @testing-library/react.
 */
import { render, screen, fireEvent } from "@testing-library/react";
import "@testing-library/jest-dom";
import React from "react";

// ------------------------------------------------------------------ //
// Button
// ------------------------------------------------------------------ //

import { Button } from "../Button";

describe("Button", () => {
  it("renders children", () => {
    render(<Button>Soumettre</Button>);
    expect(screen.getByRole("button", { name: "Soumettre" })).toBeInTheDocument();
  });

  it("is disabled when loading=true", () => {
    render(<Button loading>Chargement</Button>);
    const btn = screen.getByRole("button");
    expect(btn).toBeDisabled();
    expect(btn).toHaveAttribute("aria-busy", "true");
  });

  it("shows loadingText when loading", () => {
    render(<Button loading loadingText="Envoi en cours…">Envoyer</Button>);
    expect(screen.getByText("Envoi en cours…")).toBeInTheDocument();
  });

  it("applies variant class", () => {
    render(<Button variant="destructive">Supprimer</Button>);
    const btn = screen.getByRole("button");
    expect(btn.className).toContain("bg-error");
  });
});

// ------------------------------------------------------------------ //
// Input
// ------------------------------------------------------------------ //

import { Input } from "../Input";

describe("Input", () => {
  it("renders with placeholder", () => {
    render(<Input placeholder="Rechercher…" />);
    expect(screen.getByPlaceholderText("Rechercher…")).toBeInTheDocument();
  });

  it("sets aria-invalid when error=true", () => {
    render(<Input error />);
    const input = screen.getByRole("textbox");
    expect(input).toHaveAttribute("aria-invalid", "true");
  });

  it("accepts type prop", () => {
    render(<Input type="email" placeholder="email" />);
    expect(screen.getByPlaceholderText("email")).toHaveAttribute("type", "email");
  });

  it("fires onChange", () => {
    const onChange = jest.fn();
    render(<Input onChange={onChange} placeholder="test" />);
    fireEvent.change(screen.getByPlaceholderText("test"), {
      target: { value: "hello" },
    });
    expect(onChange).toHaveBeenCalledTimes(1);
  });
});

// ------------------------------------------------------------------ //
// Badge / StatusBadge
// ------------------------------------------------------------------ //

import { Badge, StatusBadge } from "../Badge";

describe("Badge", () => {
  it("renders children", () => {
    render(<Badge>Actif</Badge>);
    expect(screen.getByText("Actif")).toBeInTheDocument();
  });

  it("renders dot when dot=true", () => {
    const { container } = render(<Badge dot variant="success">Succès</Badge>);
    // The dot is a span with rounded-full inside the badge
    const dot = container.querySelector(".rounded-full");
    expect(dot).toBeInTheDocument();
  });
});

describe("StatusBadge — RFQ statuses", () => {
  const rfqStatuses = [
    ["draft",     "Brouillon"],
    ["submitted", "Soumis"],
    ["in_review", "En cours d'examen"],
    ["quoted",    "Devisé"],
    ["converted", "Converti"],
    ["cancelled", "Annulé"],
  ] as const;

  rfqStatuses.forEach(([status, label]) => {
    it(`renders French label for ${status}`, () => {
      render(<StatusBadge status={status} type="rfq" />);
      expect(screen.getByText(label)).toBeInTheDocument();
    });
  });
});

describe("StatusBadge — Quote statuses", () => {
  it("renders 'Accepté' for accepted", () => {
    render(<StatusBadge status="accepted" type="quote" />);
    expect(screen.getByText("Accepté")).toBeInTheDocument();
  });

  it("renders 'Expiré' for expired", () => {
    render(<StatusBadge status="expired" type="quote" />);
    expect(screen.getByText("Expiré")).toBeInTheDocument();
  });
});

describe("StatusBadge — Order statuses", () => {
  it("renders 'Livré' for delivered", () => {
    render(<StatusBadge status="delivered" type="order" />);
    expect(screen.getByText("Livré")).toBeInTheDocument();
  });
});

// ------------------------------------------------------------------ //
// Alert
// ------------------------------------------------------------------ //

import { Alert, SuccessAlert, ErrorAlert, WarningAlert } from "../Alert";

describe("Alert", () => {
  it("renders with role=alert", () => {
    render(<Alert>Contenu d&apos;alerte</Alert>);
    expect(screen.getByRole("alert")).toBeInTheDocument();
  });

  it("renders title", () => {
    render(<Alert title="Titre">Corps</Alert>);
    expect(screen.getByText("Titre")).toBeInTheDocument();
  });

  it("SuccessAlert has correct class", () => {
    const { container } = render(<SuccessAlert>OK</SuccessAlert>);
    expect(container.firstChild).toHaveClass("border-success");
  });

  it("ErrorAlert has correct class", () => {
    const { container } = render(<ErrorAlert>Erreur</ErrorAlert>);
    expect(container.firstChild).toHaveClass("border-error");
  });
});

// ------------------------------------------------------------------ //
// Spinner
// ------------------------------------------------------------------ //

import { Spinner, InlineLoader } from "../Spinner";

describe("Spinner", () => {
  it("renders with role=status", () => {
    render(<Spinner />);
    expect(screen.getByRole("status")).toBeInTheDocument();
  });

  it("uses custom aria-label", () => {
    render(<Spinner label="Traitement en cours…" />);
    expect(screen.getByLabelText("Traitement en cours…")).toBeInTheDocument();
  });
});

describe("InlineLoader", () => {
  it("renders message", () => {
    render(<InlineLoader message="Patientez…" />);
    expect(screen.getByText("Patientez…")).toBeInTheDocument();
  });
});

// ------------------------------------------------------------------ //
// EmptyState
// ------------------------------------------------------------------ //

import { EmptyState } from "../EmptyState";

describe("EmptyState", () => {
  it("renders title and description", () => {
    render(
      <EmptyState
        title="Aucune demande"
        description="Commencez par créer une demande."
      />,
    );
    expect(screen.getByText("Aucune demande")).toBeInTheDocument();
    expect(screen.getByText("Commencez par créer une demande.")).toBeInTheDocument();
  });

  it("renders action button", () => {
    const onClick = jest.fn();
    render(
      <EmptyState
        title="Vide"
        action={{ label: "Créer", onClick }}
      />,
    );
    fireEvent.click(screen.getByRole("button", { name: "Créer" }));
    expect(onClick).toHaveBeenCalledTimes(1);
  });
});

// ------------------------------------------------------------------ //
// FormField
// ------------------------------------------------------------------ //

import { FormField, Textarea, Checkbox, Switch } from "../FormField";

describe("FormField", () => {
  it("renders label", () => {
    render(
      <FormField label="Sujet">
        <input />
      </FormField>,
    );
    expect(screen.getByText("Sujet")).toBeInTheDocument();
  });

  it("renders required asterisk", () => {
    render(
      <FormField label="Email" required>
        <input />
      </FormField>,
    );
    expect(screen.getByText("*")).toBeInTheDocument();
  });

  it("renders error message with role=alert", () => {
    render(
      <FormField label="Email" error="L'email est invalide">
        <input />
      </FormField>,
    );
    const err = screen.getByRole("alert");
    expect(err).toHaveTextContent("L'email est invalide");
  });

  it("renders hint text", () => {
    render(
      <FormField label="Code" hint="5 caractères minimum">
        <input />
      </FormField>,
    );
    expect(screen.getByText("5 caractères minimum")).toBeInTheDocument();
  });
});

describe("Textarea", () => {
  it("renders with placeholder", () => {
    render(<Textarea placeholder="Décrivez…" />);
    expect(screen.getByPlaceholderText("Décrivez…")).toBeInTheDocument();
  });

  it("has default minRows=3", () => {
    render(<Textarea />);
    const ta = document.querySelector("textarea");
    expect(ta).toHaveAttribute("rows", "3");
  });
});

describe("Checkbox", () => {
  it("renders label when provided", () => {
    render(<Checkbox label="J'accepte" />);
    expect(screen.getByText("J'accepte")).toBeInTheDocument();
  });
});

// ------------------------------------------------------------------ //
// PageHeader
// ------------------------------------------------------------------ //

import { PageHeader } from "../PageHeader";

describe("PageHeader", () => {
  it("renders title", () => {
    render(<PageHeader title="Demandes de devis" />);
    expect(screen.getByRole("heading", { name: "Demandes de devis" })).toBeInTheDocument();
  });

  it("renders subtitle", () => {
    render(<PageHeader title="Titre" subtitle="Sous-titre" />);
    expect(screen.getByText("Sous-titre")).toBeInTheDocument();
  });

  it("renders back link when backHref provided", () => {
    render(<PageHeader title="Détail" backHref="/rfqs" backLabel="Retour" />);
    expect(screen.getByRole("link", { name: /retour/i })).toHaveAttribute("href", "/rfqs");
  });
});

// ------------------------------------------------------------------ //
// StateViews
// ------------------------------------------------------------------ //

import { LoadingState, ErrorState, EmptyListState } from "../StateViews";

describe("LoadingState", () => {
  it("has role=status on outer wrapper", () => {
    render(<LoadingState />);
    // Multiple role=status elements exist (outer div + Spinner); getAllByRole works
    const statuses = screen.getAllByRole("status");
    expect(statuses.length).toBeGreaterThanOrEqual(1);
  });

  it("shows custom message", () => {
    render(<LoadingState message="Récupération des données…" />);
    expect(screen.getByText("Récupération des données…")).toBeInTheDocument();
  });
});

describe("ErrorState", () => {
  it("has role=alert", () => {
    render(<ErrorState />);
    expect(screen.getByRole("alert")).toBeInTheDocument();
  });

  it("shows retry button when onRetry provided", () => {
    const onRetry = jest.fn();
    render(<ErrorState onRetry={onRetry} retryLabel="Réessayer" />);
    fireEvent.click(screen.getByRole("button", { name: /réessayer/i }));
    expect(onRetry).toHaveBeenCalledTimes(1);
  });
});

describe("EmptyListState", () => {
  it("renders title and description", () => {
    render(
      <EmptyListState
        title="Aucun résultat"
        description="Modifiez vos filtres."
      />,
    );
    expect(screen.getByText("Aucun résultat")).toBeInTheDocument();
    expect(screen.getByText("Modifiez vos filtres.")).toBeInTheDocument();
  });
});

// ------------------------------------------------------------------ //
// KPICard
// ------------------------------------------------------------------ //

import { KPICard } from "../KPICard";
import { FileText as FT } from "lucide-react";

describe("KPICard", () => {
  it("renders label and value", () => {
    render(<KPICard label="Demandes actives" value={12} />);
    expect(screen.getByText("Demandes actives")).toBeInTheDocument();
    expect(screen.getByText("12")).toBeInTheDocument();
  });

  it("renders unit when provided", () => {
    render(<KPICard label="Total" value="1 190" unit="TND" />);
    expect(screen.getByText("TND")).toBeInTheDocument();
  });

  it("renders skeleton when loading=true", () => {
    const { container } = render(<KPICard label="KPI" value={0} loading />);
    expect(container.querySelector(".animate-pulse")).toBeInTheDocument();
  });

  it("renders as Link when href provided", () => {
    render(<KPICard label="Lien" value={5} href="/rfqs" />);
    expect(screen.getByRole("link")).toHaveAttribute("href", "/rfqs");
  });
});
