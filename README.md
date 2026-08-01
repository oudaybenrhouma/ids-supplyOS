# IDS SupplyOS

**Enterprise B2B Industrial Procurement & Operations Platform**

IDS SupplyOS is the digital backbone of IDS, an industrial distributor in Tunisia. It enables customer procurement, maintenance, and HSE teams to request quotes, reorder products, track orders, manage compliance documents, and access certificates — while empowering IDS internal teams with CRM, catalogue management, AI-assisted workflows, and operational dashboards.

---

## Quick Start

### Prerequisites

| Tool | Version |
|---|---|
| Docker + Docker Compose | ≥ 2.20 |
| Python | ≥ 3.12 |
| Node.js | ≥ 20 LTS |
| pnpm | ≥ 9 |

> **Tip:** Run `make help` to see all available development commands.

### First-Time Setup

```bash
# 1. Clone and enter the repository
git clone <repo-url> ids-supplyos && cd ids-supplyos

# 2. Copy and configure environment variables
cp .env.example .env
# Edit .env — replace all CHANGE_ME_ placeholders with real values

# 3. Start local infrastructure (PostgreSQL, Redis, MinIO, Mailhog)
make infra
# or: docker compose up -d postgres redis minio mailhog

# 4. Set up Python backend
make api-setup
# or: cd apps/api && python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"

# 5. Apply database migrations
make migrate
# or: cd apps/api && source .venv/bin/activate && alembic upgrade head

# 6. Create MinIO buckets
make buckets

# 7. Seed development data (creates IDS org, demo customer, sample products)
make seed

# 8. Install frontend dependencies
make web-setup
# or: pnpm install

# 9. Start the API (in one terminal)
make api

# 10. Start Celery worker (in another terminal)
make worker

# 11. Start the frontend (in another terminal)
make web
```

### Service URLs

| Service | URL | Notes |
|---|---|---|
| API | http://localhost:8000 | FastAPI backend |
| API Docs | http://localhost:8000/api/v1/docs | Swagger UI |
| Frontend | http://localhost:3000 | Next.js web app |
| MinIO Console | http://localhost:9001 | Object storage UI |
| Mailhog | http://localhost:8025 | Email catcher (dev only) |
| PostgreSQL | localhost:5432 | See `.env` for credentials |

### Full Docker Stack (Alternative)

```bash
# Run everything in Docker — no local Python/Node required
make up
# or: docker compose up --build
```

---

## Development Seed Accounts

After running `make seed`, these test accounts are available:

| Role | Email | Password |
|---|---|---|
| `IDS_ADMIN` | admin@ids.tn | DevPassword1! |
| `IDS_MANAGER` | manager@ids.tn | DevPassword1! |
| `IDS_SALES` | sales@ids.tn | DevPassword1! |
| `IDS_ENGINEER` | engineer@ids.tn | DevPassword1! |
| `IDS_WAREHOUSE` | warehouse@ids.tn | DevPassword1! |
| `CUSTOMER_ADMIN` | admin@demo-client.tn | DevPassword1! |
| `CUSTOMER_BUYER` | buyer@demo-client.tn | DevPassword1! |
| `CUSTOMER_HSE` | hse@demo-client.tn | DevPassword1! |

> ⚠️ **These credentials must NEVER be used in staging or production.**

---

## Repository Structure

```
ids-supplyos/
  apps/
    api/              FastAPI backend (Python 3.12)
    web/              Next.js 14 frontend (TypeScript)
  packages/
    generated-api-client/   OpenAPI → TypeScript (pnpm generate:api)
    shared-docs/            Shared documentation assets
  infra/
    docker/           Docker init scripts
    nginx/            Nginx configuration
    scripts/          Dev utility scripts
  docs/               Architecture, PRD, ADRs, standards
  docker-compose.yml
  Makefile            Development commands (run `make help`)
  pnpm-workspace.yaml
  .env.example
```

---

## Common Commands

```bash
make help             # All available commands
make infra            # Start local infrastructure
make migrate          # Apply DB migrations
make migrate-create MSG="add_field_x"  # New migration
make test-unit        # Unit tests (fast, no DB)
make test-integration # Integration tests (requires DB)
make lint             # Run linters
make fmt              # Auto-format code
make type-check       # Run mypy + tsc
make generate-client  # Regenerate TypeScript API client
make seed             # Re-seed dev data
make clean            # Remove Python caches
```

---

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | Next.js 14 App Router · React · TypeScript · Tailwind CSS · shadcn/ui |
| State | TanStack Query · React Hook Form · Zod · Zustand (UI only) |
| Backend | Python 3.12 · FastAPI · Pydantic v2 · SQLAlchemy 2.0 |
| Database | PostgreSQL 16 |
| Cache / Queue | Redis 7 · Celery |
| Storage | MinIO (S3-compatible) |
| Auth | JWT + httpOnly cookies · RBAC |
| AI | Provider-agnostic (OpenAI / local LLM) |
| Infra | Docker · Nginx |

---

## Documentation

| Document | Purpose |
|---|---|
| [docs/PRD.md](docs/PRD.md) | Product Requirements |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | System architecture |
| [docs/DATABASE.md](docs/DATABASE.md) | Schema reference |
| [docs/API.md](docs/API.md) | REST API reference |
| [docs/SECURITY.md](docs/SECURITY.md) | Security model |
| [docs/FRONTEND_PLAN.md](docs/FRONTEND_PLAN.md) | Frontend page map + flows |
| [docs/UI_UX.md](docs/UI_UX.md) | Design system |
| [docs/REPO_STANDARDS.md](docs/REPO_STANDARDS.md) | Coding standards |
| [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) | Deployment guide |
| [docs/PROJECT_MEMORY.md](docs/PROJECT_MEMORY.md) | Living project state |
| [docs/ADR/](docs/ADR/) | Architecture Decision Records |

---

## Licence

Proprietary — IDS Tunisia. All rights reserved.
