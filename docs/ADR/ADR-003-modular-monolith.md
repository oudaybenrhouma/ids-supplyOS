# ADR-003 — Modular Monolith over Microservices

> **Status:** Accepted
> **Date:** 2026-07-28
> **Deciders:** IDS Engineering Lead
> **Supersedes:** N/A

---

## Context

IDS SupplyOS has 11 MVP product modules (Auth, Organisations, Catalogue, RFQ, Quote, Order, Compliance, CRM, Notifications, Dashboards, Background Jobs) with plans for AI and Managed Inventory in V2. A decision was needed on whether to deploy these as a microservices architecture or as a single deployable backend.

The team is small (2–5 engineers). The platform is a greenfield MVP. The business requires the platform to be operational and generating revenue within months, not years.

---

## Decision

**Implement IDS SupplyOS as a modular monolith.** All modules live in a single FastAPI application. Modules are separated by directory structure and enforced architectural boundaries, not by network calls. The system is designed so that individual modules can be extracted into separate services if traffic or team growth demands it.

---

## What "Modular Monolith" Means Here

```
Single Python process / single deployable:
  app/
    interfaces/routers/auth.py       ← Auth module interface
    interfaces/routers/rfq.py        ← RFQ module interface
    interfaces/routers/quotes.py     ← Quote module interface
    ...
    application/services/auth_service.py
    application/services/rfq_service.py
    application/services/quote_service.py
    ...
    infrastructure/database/models/  ← Shared database (single PostgreSQL)
    infrastructure/storage/          ← Shared MinIO client
    infrastructure/email/            ← Shared email adapter
```

**Bounded context rules (enforced):**
- A service in one module does NOT import from another module's service directly
- Cross-module communication happens via:
  1. Shared database (read each other's tables via repository)
  2. Events dispatched to Celery (async decoupling)
  3. Direct service-layer method calls ONLY when the dependency is intentional and documented

**Example of correct cross-module call:**
```python
# QuoteService creates an Order when a quote is accepted
# This is intentional and documented. OrderService is directly called.
async def accept_quote(self, quote_id, user):
    quote = await self.quote_repo.get(quote_id)
    quote.status = QuoteStatus.ACCEPTED
    # Cross-module — explicitly allowed and tested
    order = await self.order_service.create_from_quote(quote, user)
    await self.celery.send_task("notify_quote_accepted", quote_id)
```

---

## Rationale Against Microservices for MVP

### The cost of premature microservices is high

| Concern | Microservices cost | Monolith cost |
|---|---|---|
| Network latency between modules | Always present (REST / gRPC) | Zero (in-process) |
| Distributed tracing | Required (Jaeger, Zipkin) | Request ID in logs |
| Service discovery | Required (Consul, K8s DNS) | Not needed |
| Distributed transactions | Complex (sagas, 2PC) | Single ACID transaction |
| Local development | Complex (multiple services, ports) | `docker compose up` |
| Deployment complexity | High (per-service CI/CD) | Simple (one pipeline) |
| Team coordination overhead | High (API contracts between teams) | Low (one codebase) |
| Debugging | Hard (logs scattered) | Easy (single log stream) |

For a 2–5 person team building an MVP, microservices would consume 40–60% of engineering effort on infrastructure concerns rather than product features.

### The domain does not require microservices scale at MVP

- **Traffic:** 500 concurrent users, 200 organisations — easily served by a single FastAPI process with 4 uvicorn workers
- **Data:** Single PostgreSQL handles all MVP modules without contention at this scale
- **Team:** A single team owns the entire backend — there are no inter-team API contracts to manage
- **Deployment frequency:** All modules deploy together at MVP — no independent release cadence required

### The monolith boundary is ready for extraction

The Clean Architecture + module directory structure ensures:
- Each module's service depends only on its own repositories and domain objects
- Cross-module calls are explicit and documented
- The AI module (`infrastructure/ai/`) is already abstracted as a separate layer
- A future AI microservice would only need to:
  1. Extract `application/services/ai_service.py` + `infrastructure/ai/`
  2. Replace direct calls with HTTP/gRPC calls using the same interface

---

## Module Boundary Enforcement

At code level, enforce via a custom `ruff` rule (or a pre-commit check):

```
Forbidden (cross-module service import):
  from app.application.services.order_service import OrderService
  → imported inside app.application.services.rfq_service

Allowed:
  from app.infrastructure.database.repositories.rfq_repository import RFQRepository
  → imported inside app.application.services.rfq_service
  (repositories are infrastructure — they serve any module)
```

The acceptable cross-module dependency graph:

```
quote_service → order_service (explicit, creation only)
rfq_service → notification_service (event dispatch only)
compliance_service → notification_service (alert dispatch only)
dashboard_service → all repositories (read-only aggregation, no business logic)
```

All other cross-module calls route through Celery tasks (async events).

---

## Consequences

**Positive:**
- MVP ships faster (months, not a year)
- Simpler debugging — one log stream, one call stack
- Single database transaction for complex operations (quote acceptance → order creation)
- New developers productive immediately — one codebase to understand
- Clean Architecture boundaries make future extraction straightforward

**Negative / Trade-offs:**
- Cannot independently scale the AI module (entire API process scales together)
- A bug in any module can crash the entire process (mitigated by process supervisor + health checks)
- Modules share the same database schema (schema changes affect all modules)

---

## Extraction Path (when needed)

If the AI module needs dedicated GPU infrastructure or the Compliance module needs to scale independently:

```
Step 1: Verify that the module's service has no hidden cross-module imports
Step 2: Add a Celery task or HTTP adapter at the cross-module call boundary
Step 3: Extract the module's service + infrastructure to a new Python project
Step 4: Update the adapter in the monolith to call the new service via HTTP
Step 5: Deploy the new service with its own Dockerfile and scale independently
```

This extraction is possible precisely because the monolith was built with module boundaries from the start.

---

## Review Trigger

Reconsider if:
- A single module needs to scale beyond the rest of the system (AI inference during peak RFQ periods)
- Different teams need to own and deploy modules independently
- A module has fundamentally different availability requirements (compliance is critical, AI is best-effort)
