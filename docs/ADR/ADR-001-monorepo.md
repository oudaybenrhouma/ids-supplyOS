# ADR-001 — Monorepo Structure

> **Status:** Accepted
> **Date:** 2026-07-28
> **Deciders:** IDS Engineering Lead
> **Supersedes:** N/A

---

## Context

IDS SupplyOS requires a Python FastAPI backend, a Next.js frontend, shared documentation, infrastructure configuration, a generated OpenAPI TypeScript client, and a shared test fixtures package. A decision was needed on whether to organize these as separate repositories or a single monorepo.

The team is small (2–5 engineers in MVP phase). The platform is a single product. The backend and frontend are tightly coupled: the API schema directly drives the frontend TypeScript client.

---

## Decision

**Use a monorepo** with `pnpm` workspaces for the JavaScript packages and a flat Python project for the backend.

```
ids-supplyos/
  apps/
    api/          ← FastAPI backend (Python)
    web/          ← Next.js frontend (TypeScript)
  packages/
    generated-api-client/   ← OpenAPI-generated TS client
    shared-docs/            ← Shared documentation assets
  infra/                    ← Docker, Nginx, deployment scripts
  docs/                     ← Architecture, PRD, ADRs, etc.
  docker-compose.yml
  .env.example
```

---

## Rationale

**Arguments for monorepo:**

1. **Atomic commits across API and frontend.** When an API endpoint changes its response schema, the frontend change and the API change ship in the same PR. No version mismatches between repositories.

2. **OpenAPI client generation.** `pnpm generate:api` reads the running backend's OpenAPI spec and writes TypeScript types to `packages/generated-api-client/`. This only works cleanly when both live in the same repo.

3. **Shared CI.** A single GitHub Actions / CI pipeline runs lint, type check, tests, and build for all apps in one pass. No cross-repo CI orchestration required.

4. **Single `docker-compose.yml`.** All services started with one command. Development friction is minimal.

5. **Documentation co-located.** PRD, architecture docs, ADRs, and deployment guides live alongside the code they describe. No link rot.

6. **Consistent versioning.** A single git tag (`v1.2.0`) covers both the API and the frontend. No version matrix to maintain.

**Arguments against monorepo (considered and rejected):**

| Concern | Response |
|---|---|
| Build times increase as repo grows | Mitigated by Next.js code splitting, incremental builds, and running tests only for changed modules in CI |
| Cannot deploy API and web independently | They share the same deployment cycle for MVP; independent deployment via image tagging is added in V2 when needed |
| Access control per sub-project | Not required at this stage — all engineers have full access |
| Large repo complexity | The repo is structured with clear `apps/` and `packages/` boundaries, making navigation explicit |

---

## Consequences

**Positive:**
- API and frontend changes are always synchronized
- One `git clone` sets up the entire project
- Shared tooling (ESLint, Prettier, ruff, pyproject) is consistent

**Negative / Trade-offs:**
- As the team grows, monorepo tooling (Turborepo, Nx, or similar) may be needed to manage selective builds
- A breaking change to the API schema requires simultaneous frontend update (cannot defer independently)

**Neutral:**
- Separate Docker images are still built and deployed for `api` and `web` — monorepo does not mean mono-container

---

## Review Trigger

Reconsider this decision if:
- The team grows beyond 15 engineers and different teams own API vs. frontend independently
- The API is consumed by more than 2 clients (mobile app, third-party integrations) that require independent release cycles
