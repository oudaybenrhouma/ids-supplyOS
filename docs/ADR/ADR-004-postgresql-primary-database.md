# ADR-004 — PostgreSQL as Primary Database

> **Status:** Accepted
> **Date:** 2026-07-28
> **Deciders:** IDS Engineering Lead
> **Supersedes:** N/A

---

## Context

IDS SupplyOS requires a persistent relational database for all business data: organisations, users, products, RFQs, quotes, orders, compliance documents, audit logs, and CRM activities. The database must support:

- ACID transactions (quote acceptance → order creation must be atomic)
- UUID primary keys with server-side generation
- Complex filtering queries with multi-column indexes
- JSONB for semi-structured data (product attributes, AI metadata)
- Timezone-aware timestamps
- Future: vector similarity search for AI (RAG over compliance documents)
- Decimal/Numeric arithmetic for financial calculations
- Full-text search (trigram and tsvector)

---

## Decision

**PostgreSQL 16** as the sole primary database for all persistent business data.

Redis is used as a **secondary store only** for: Celery broker, Celery result backend, rate-limit counters, and short-lived session caches. Redis is NOT the source of truth for any business entity.

---

## Rationale

### PostgreSQL over MySQL / MariaDB

| Feature | PostgreSQL 16 | MySQL 8.x |
|---|---|---|
| JSONB with indexing | Native, mature | JSON (no binary format) |
| UUID generation | `gen_random_uuid()` built-in | Requires UUID function |
| pgvector (AI embeddings) | Extension available | Not available |
| Full-text search | `pg_trgm`, `tsvector` | Basic FULLTEXT only |
| Array columns | Native | Workaround with JSON |
| Window functions | Fully supported | Supported |
| Timezone handling | `timestamptz` native | Limited |
| NUMERIC precision | Full | Full |
| Alembic support | Mature | Mature |
| SQLAlchemy support | First-class | First-class |
| ACID compliance | Full (default) | Depends on storage engine |

### PostgreSQL over MongoDB / NoSQL

IDS SupplyOS has highly relational data:
- A quote has line items which reference products which belong to categories
- An order references a quote, line items, and events
- Compliance documents reference organizations, sites, products, and orders

A NoSQL document store would require either:
1. Denormalization (data duplication, consistency risk for financial records)
2. Application-level joins (worse performance than SQL joins at this scale)

Financial data (quotes, orders) **requires ACID transactions**. NoSQL databases generally provide eventual consistency, not ACID. A partially-written quote (some items persisted, some not) is a data integrity failure for a commercial platform.

### PostgreSQL over managed NewSQL (Cockroach, PlanetScale)

At MVP scale (< 50 GB, 500 concurrent users, single region), the operational complexity of distributed SQL provides no benefit. PostgreSQL on a well-tuned single server comfortably handles 1,000+ RFQs/day. Distributed SQL adds:
- Network latency on every write (cross-node coordination)
- Significantly higher cost
- Operational complexity

These costs are not justified until the platform scales to multi-region or hundreds of thousands of concurrent users — well beyond the MVP horizon.

### Redis as Secondary Store (Not Primary)

Redis provides:
- Sub-millisecond latency for Celery task queuing
- Atomic counters for rate limiting
- Short-lived caching (pre-signed URL results, session lookup caching)

Redis does NOT store:
- User sessions (stored in `user_sessions` PostgreSQL table)
- Business records of any kind
- Audit logs

If Redis is unavailable, the platform degrades (background jobs queue, rate limiting relaxes) but does NOT lose business data.

---

## Key PostgreSQL Features Used

| Feature | Usage |
|---|---|
| `gen_random_uuid()` | All primary keys |
| `timestamptz` | All date/time columns |
| `NUMERIC(18,4)` | All monetary amounts |
| `NUMERIC(5,4)` | Percentages (TVA, margins) |
| `JSONB` | Product attributes, AI metadata, audit log state snapshots |
| `ARRAY(String)` | Product tags |
| `pg_trgm` | Full-text product search (`CREATE INDEX products_name_trgm ON products USING GIN (name gin_trgm_ops)`) |
| `pgcrypto` | `gen_random_uuid()` availability |
| `pgvector` (V2) | Embedding storage for AI RAG pipeline |
| Partial indexes | `CREATE INDEX ON quotes (organization_id) WHERE status = 'sent'` |
| Composite indexes | `(organization_id, status)` for common list queries |

---

## Migration Strategy

- **Tool:** Alembic (async-compatible via psycopg2 for migration operations)
- **Driver:** `asyncpg` for application runtime queries
- **Schema as code:** SQLAlchemy 2.0 ORM models are the source of truth
- **Forward-only migrations:** In production, never edit an applied migration — create a new one
- **Backward compatibility:** Every migration must be backward-compatible with the previous app version for zero-downtime deployments

---

## Consequences

**Positive:**
- Single database technology — no polyglot persistence complexity
- ACID transactions for quote acceptance → order creation (atomicity guaranteed)
- pgvector is ready to add as an extension when AI RAG is needed (V2) — no new service required
- pg_trgm enables full-text product search without Elasticsearch
- Alembic provides complete schema history and rollback capability
- Excellent SQLAlchemy 2.0 async support

**Negative / Trade-offs:**
- Horizontal write scaling requires read replicas and eventually sharding — acceptable beyond 1,000 orgs
- pgvector is suitable for MVP AI (thousands of document chunks) but may need replacement at millions of chunks

---

## Review Trigger

Reconsider if:
- Write throughput requires horizontal partitioning (sharding or distributed SQL)
- Vector search requires billions of embeddings (dedicated vector DB like Weaviate/Pinecone)
- Multi-region active-active write is required (explore CockroachDB/Aurora Global)
