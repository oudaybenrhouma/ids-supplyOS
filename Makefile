# ============================================================
# IDS SupplyOS — Makefile
# Quick-reference commands for local development.
# Run `make help` for available targets.
# ============================================================

.DEFAULT_GOAL := help
.PHONY: help infra infra-down api worker web test test-unit test-integration \
        migrate migrate-create buckets seed lint type-check fmt generate-client \
        clean logs status

# ---- Colours ------------------------------------------------
CYAN  := \033[0;36m
GREEN := \033[0;32m
RESET := \033[0m

# ============================================================
# Help
# ============================================================

help: ## Show this help
	@echo ""
	@echo "  $(CYAN)IDS SupplyOS — Development Commands$(RESET)"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
	  | awk 'BEGIN {FS = ":.*?## "}; {printf "  $(GREEN)%-22s$(RESET) %s\n", $$1, $$2}'
	@echo ""

# ============================================================
# Infrastructure
# ============================================================

infra: ## Start local infrastructure (postgres, redis, minio, mailhog)
	docker compose up -d postgres redis minio mailhog
	@echo "$(GREEN)✓ Infrastructure started$(RESET)"
	@echo "  PostgreSQL : localhost:5432"
	@echo "  Redis      : localhost:6379"
	@echo "  MinIO API  : http://localhost:9000"
	@echo "  MinIO UI   : http://localhost:9001"
	@echo "  Mailhog UI : http://localhost:8025"

infra-down: ## Stop and remove local infrastructure containers
	docker compose down
	@echo "$(GREEN)✓ Infrastructure stopped$(RESET)"

infra-clean: ## Stop infrastructure AND delete all volumes (data loss!)
	docker compose down -v
	@echo "$(GREEN)✓ Infrastructure stopped and volumes removed$(RESET)"

status: ## Show status of all local services
	docker compose ps

logs: ## Tail logs for all running services
	docker compose logs -f

logs-api: ## Tail API service logs
	docker compose logs -f api

logs-worker: ## Tail Celery worker logs
	docker compose logs -f worker

# ============================================================
# Backend
# ============================================================

api: ## Start the FastAPI dev server (requires infra)
	cd apps/api && \
	  source .venv/bin/activate && \
	  uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

worker: ## Start Celery worker (requires infra + venv)
	cd apps/api && \
	  source .venv/bin/activate && \
	  celery -A app.infrastructure.celery.celery_app worker \
	    --loglevel=info \
	    --queues=default,email,ai,files,scheduled \
	    --concurrency=2

beat: ## Start Celery Beat scheduler (requires infra + venv)
	cd apps/api && \
	  source .venv/bin/activate && \
	  celery -A app.infrastructure.celery.celery_app beat \
	    --loglevel=info

api-setup: ## Set up Python venv and install deps for backend
	cd apps/api && \
	  python3 -m venv .venv && \
	  .venv/bin/pip install -e ".[dev]"
	@echo "$(GREEN)✓ Backend venv ready at apps/api/.venv$(RESET)"

# ============================================================
# Database
# ============================================================

migrate: ## Apply all pending Alembic migrations
	cd apps/api && \
	  source .venv/bin/activate && \
	  alembic upgrade head

migrate-create: ## Create a new Alembic migration (MSG required: make migrate-create MSG="add_x")
	@if [ -z "$(MSG)" ]; then echo "Error: MSG is required. Usage: make migrate-create MSG=\"description\""; exit 1; fi
	cd apps/api && \
	  source .venv/bin/activate && \
	  alembic revision --autogenerate -m "$(MSG)"

migrate-status: ## Show current migration state
	cd apps/api && source .venv/bin/activate && alembic current

migrate-history: ## Show migration history
	cd apps/api && source .venv/bin/activate && alembic history --verbose

migrate-down: ## Roll back one migration
	cd apps/api && source .venv/bin/activate && alembic downgrade -1

# ============================================================
# Object Storage
# ============================================================

buckets: ## Create MinIO buckets for local development
	chmod +x infra/scripts/create_buckets.sh && infra/scripts/create_buckets.sh

# ============================================================
# Seed
# ============================================================

seed: ## Seed development database with test data
	cd apps/api && \
	  source .venv/bin/activate && \
	  python infra/scripts/seed_dev.py

# ============================================================
# Frontend
# ============================================================

web: ## Start the Next.js dev server
	cd apps/web && pnpm dev

web-setup: ## Install frontend Node.js dependencies
	pnpm install
	@echo "$(GREEN)✓ Frontend deps installed$(RESET)"

web-build: ## Build frontend for production
	cd apps/web && pnpm build

generate-client: ## Generate TypeScript client from OpenAPI spec (API must be running)
	cd apps/web && pnpm generate:api
	@echo "$(GREEN)✓ API client generated at apps/web/src/types/api.d.ts$(RESET)"

# ============================================================
# Code Quality
# ============================================================

lint: ## Run all linters (ruff + eslint)
	@echo "$(CYAN)→ Python (ruff)$(RESET)"
	cd apps/api && source .venv/bin/activate && ruff check app/
	@echo "$(CYAN)→ TypeScript (eslint)$(RESET)"
	cd apps/web && pnpm lint

fmt: ## Auto-format all code (ruff + prettier)
	@echo "$(CYAN)→ Python (ruff format)$(RESET)"
	cd apps/api && source .venv/bin/activate && ruff format app/
	@echo "$(CYAN)→ TypeScript (prettier)$(RESET)"
	cd apps/web && pnpm format

type-check: ## Run type checkers (mypy + tsc)
	@echo "$(CYAN)→ Python (mypy)$(RESET)"
	cd apps/api && source .venv/bin/activate && mypy app/ --ignore-missing-imports
	@echo "$(CYAN)→ TypeScript (tsc)$(RESET)"
	cd apps/web && pnpm type-check

# ============================================================
# Tests
# ============================================================

test: test-unit test-integration ## Run all tests

test-unit: ## Run backend unit tests (no DB required)
	cd apps/api && \
	  source .venv/bin/activate && \
	  pytest app/tests/unit -m unit -v --tb=short

test-integration: ## Run backend integration tests (requires running DB)
	cd apps/api && \
	  source .venv/bin/activate && \
	  pytest app/tests/integration -m integration -v --tb=short

test-cov: ## Run all backend tests with HTML coverage report
	cd apps/api && \
	  source .venv/bin/activate && \
	  pytest --cov=app --cov-report=html --cov-report=term-missing

test-web: ## Run frontend tests
	cd apps/web && pnpm test

# ============================================================
# Full stack
# ============================================================

up: ## Start full Docker stack (all services including api + web)
	docker compose up --build

down: ## Stop full Docker stack
	docker compose down

# ============================================================
# Utilities
# ============================================================

clean: ## Remove Python bytecode, caches, build artefacts
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".ruff_cache" -exec rm -rf {} + 2>/dev/null || true
	@echo "$(GREEN)✓ Cleaned$(RESET)"
