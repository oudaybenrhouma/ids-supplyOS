# ADR-005 — REST API over GraphQL or gRPC

> **Status:** Accepted
> **Date:** 2026-07-28
> **Deciders:** IDS Engineering Lead
> **Supersedes:** N/A

---

## Context

IDS SupplyOS requires an API layer between the FastAPI backend and the Next.js frontend (and any future clients: mobile app, ERP integration, supplier portal). The choices evaluated were:

1. **REST** (HTTP + JSON, OpenAPI documented)
2. **GraphQL** (query language over HTTP, schema-defined)
3. **gRPC** (binary protocol, proto-defined contracts)

---

## Decision

**REST API** over `/api/v1/` with JSON request/response bodies, documented via auto-generated OpenAPI (Swagger).

---

## Rationale

### REST over GraphQL

**Arguments for GraphQL that were considered:**
- Clients can request exactly the fields they need
- Single endpoint (`/graphql`) instead of many resource URLs
- Strong schema typing (SDL)
- Good for complex, nested queries

**Why GraphQL was rejected:**

| Concern | Detail |
|---|---|
| **Security complexity** | Preventing over-fetching and N+1 attacks requires DataLoader, query depth limits, and field-level permissions — all additional infrastructure. REST endpoints are simpler to secure: each endpoint has an explicit permission check. |
| **Cost/margin field leak risk** | With GraphQL, a schema misconfiguration could allow a customer to query `quote { lineItems { unitCost } }`. With REST, the customer schema `QuoteCustomerSchema` simply does not include `unit_cost`. The protection is in the serializer, not the query language. |
| **OpenAPI client generation** | FastAPI auto-generates OpenAPI 3.1 specs. `openapi-typescript` converts this to fully-typed TypeScript clients. GraphQL requires `graphql-codegen` and a separate schema. REST generation is simpler and already works. |
| **Caching** | REST GET requests are HTTP-cacheable (CDN, browser, TanStack Query). GraphQL POST requests are not natively cacheable. |
| **Team familiarity** | The engineering team has REST expertise. GraphQL adds a learning curve with no clear benefit for this use case. |
| **Pagination and filtering** | REST pagination (`?page=1&page_size=25`) and filtering (`?status=sent&org_id=...`) are simple query parameters. GraphQL connection-based pagination adds complexity. |
| **File uploads** | REST handles multipart/form-data natively. GraphQL multipart upload is a non-standard extension. |

**The specific use case does not require GraphQL:**
IDS SupplyOS serves two clients (IDS portal, customer portal) from one known backend. There are no external third-party API consumers that need flexible querying. The "client specifies exactly what it needs" benefit of GraphQL is minimal when the clients are built by the same team as the server.

### REST over gRPC

**Why gRPC was rejected:**

| Concern | Detail |
|---|---|
| **Browser compatibility** | gRPC requires `grpc-web` proxy or HTTP/2 with specific headers. REST works natively in all browsers. |
| **Human readability** | REST over JSON is readable in browser DevTools. gRPC binary format requires tooling to inspect. |
| **Next.js integration** | REST + axios integrates trivially. gRPC from a Next.js frontend requires additional configuration. |
| **Not a backend-to-backend scenario** | gRPC excels for service-to-service communication (e.g., between microservices). IDS SupplyOS has a monolith backend — gRPC adds no value. |
| **Tooling ecosystem** | REST has OpenAPI, Postman, curl, browser. gRPC tooling is less ubiquitous. |

---

## API Design Conventions (Enforced)

### URL Patterns
```
Collection:      GET  /api/v1/rfqs
Single resource: GET  /api/v1/rfqs/{id}
Create:          POST /api/v1/rfqs
Update:          PATCH /api/v1/rfqs/{id}
Delete:          DELETE /api/v1/rfqs/{id}   (restricted — rarely used)

Status transitions (MUST use sub-resources, not PATCH status):
  POST /api/v1/rfqs/{id}/submit
  POST /api/v1/rfqs/{id}/cancel
  POST /api/v1/quotes/{id}/approve
  POST /api/v1/quotes/{id}/accept
  POST /api/v1/orders/{id}/ship
```

Reasoning for sub-resource status transitions:
- Makes permission enforcement explicit: `approve` requires `quote:approve` permission; `send` requires `quote:send`
- Makes audit logging unambiguous: one action, one log entry, one event notification
- Prevents "PATCH the status" bugs where a misconfigured payload could set an invalid status

### Versioning
Single version (`/api/v1/`) in the URL for MVP. A breaking change introduces `/api/v2/` with a migration period. Non-breaking changes (adding fields, new endpoints) do not require version increment.

### Idempotency
Quote creation and Order creation endpoints support `Idempotency-Key` header. If the same key is sent within 24 hours, the original response is returned. This prevents double-submission when the customer's browser retries after a network timeout.

### OpenAPI Client Generation
```bash
# Backend generates spec at:
GET /api/v1/openapi.json

# Frontend generates types:
pnpm generate:api
# → runs: openapi-typescript http://localhost:8000/api/v1/openapi.json -o src/types/api.d.ts

# Typed API calls in frontend:
const rfq = await apiGet<components["schemas"]["RFQResponse"]>(`/rfqs/${id}`)
```

This eliminates manually maintained TypeScript interfaces that drift from the backend schema.

---

## Consequences

**Positive:**
- FastAPI auto-generates always-current OpenAPI 3.1 documentation
- TypeScript client is generated from the spec — no manual type duplication
- HTTP caching works for GET endpoints (TanStack Query + browser cache)
- Permission checks are explicit per endpoint — no field-level filtering errors
- Customer schema (`QuoteCustomerSchema`) structurally excludes internal fields — no accidental leakage

**Negative / Trade-offs:**
- Multiple round-trips needed for some complex dashboard views (mitigated by dedicated dashboard endpoints that aggregate data server-side)
- Frontend must know which fields to request — no client-driven selection (acceptable: we own both client and server)
- URL proliferation for sub-resource actions (acceptable: REST semantics are correct for state machines)

---

## Review Trigger

Reconsider if:
- A third-party developer ecosystem requires a flexible query API (GraphQL adds value when external clients need custom queries)
- A mobile app needs to minimize data transfer for expensive cellular data (GraphQL field selection could reduce payload size)
- Backend-to-backend microservice communication is added (gRPC would be appropriate for that specific inter-service channel)
