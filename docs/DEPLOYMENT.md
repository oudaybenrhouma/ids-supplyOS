# IDS SupplyOS — Deployment Guide

> **Version:** 2.0 (supersedes scaffold)
> **Status:** Authoritative
> **Created:** 2026-07-28
> **Last Updated:** 2026-07-28

---

## Table of Contents

1. [Local Development (Docker Compose)](#1-local-development-docker-compose)
2. [Production Docker Strategy](#2-production-docker-strategy)
3. [Environment Variables Reference](#3-environment-variables-reference)
4. [CI/CD Pipeline](#4-cicd-pipeline)
5. [Database Migration Process](#5-database-migration-process)
6. [Backup & Restore Process](#6-backup--restore-process)
7. [Scaling Plan](#7-scaling-plan)
8. [Maintenance & Runbook](#8-maintenance--runbook)

---

## 1. Local Development (Docker Compose)

### 1.1 Prerequisites

| Tool | Version |
|---|---|
| Docker + Docker Compose | ≥ 2.20 |
| Python | ≥ 3.12 |
| Node.js | ≥ 20 LTS |
| pnpm | ≥ 9 |

### 1.2 First-Time Setup

```bash
# 1. Clone and enter the repository
git clone <repo-url> ids-supplyos
cd ids-supplyos

# 2. Create your local .env file
cp .env.example .env
# Edit .env — change all CHANGE_ME_ values
# Development defaults in .env.example are safe for local use

# 3. Start infrastructure services only (PostgreSQL, Redis, MinIO, Mailhog)
docker compose up -d postgres redis minio mailhog

# 4. Wait for PostgreSQL to be healthy
docker compose ps   # All should show "healthy"

# 5. Set up Python backend
cd apps/api
python -m venv .venv
source .venv/bin/activate        # Linux/macOS
# .venv\Scripts\activate         # Windows
pip install -e ".[dev]"

# 6. Run database migrations
alembic upgrade head

# 7. Seed development data
python -c "from infra.scripts.seed_dev import seed; seed()"
# Creates IDS org, demo customer org, sample products, users

# 8. Start the API (with hot reload)
uvicorn app.main:app --reload --port 8000

# 9. In a separate terminal — start the Celery worker
cd apps/api
source .venv/bin/activate
celery -A app.infrastructure.celery.celery_app worker \
    --loglevel=info \
    --queues=default,email,ai,files,scheduled \
    --concurrency=2

# 10. In a separate terminal — start Celery Beat (scheduled jobs)
celery -A app.infrastructure.celery.celery_app beat \
    --loglevel=info \
    --scheduler=celery.beat:PersistentScheduler

# 11. In a separate terminal — start the frontend
cd apps/web
pnpm install
pnpm dev
```

### 1.3 Service URLs (Development)

| Service | URL | Credentials |
|---|---|---|
| API | http://localhost:8000 | — |
| API Docs (Swagger) | http://localhost:8000/api/v1/docs | — |
| Frontend | http://localhost:3000 | — |
| MinIO Console | http://localhost:9001 | `ids_minio_user` / (from .env) |
| Mailhog (email viewer) | http://localhost:8025 | — |
| PostgreSQL | localhost:5432 | From .env `POSTGRES_*` |
| Redis | localhost:6379 | — |

### 1.4 Development Seed Credentials

After running the seed script, these accounts are available:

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

**These credentials must NEVER be used in staging or production.**

### 1.5 Full Docker Stack (Alternative)

To run everything in Docker (no local Python/Node needed):

```bash
docker compose up --build
```

This builds and starts all services including api, worker, and web. Hot reload does not work in this mode.

### 1.6 MinIO Bucket Initialisation

MinIO buckets must be created on first run:

```bash
# Install MinIO client
brew install minio/stable/mc    # macOS
# or download from https://dl.min.io/client/mc/release/

# Configure client
mc alias set local http://localhost:9000 ids_minio_user <password-from-env>

# Create buckets
mc mb local/ids-documents
mc mb local/ids-products
mc mb local/ids-exports

# Set all buckets to private (no public access)
mc anonymous set none local/ids-documents
mc anonymous set none local/ids-products
mc anonymous set none local/ids-exports
```

A convenience script: `infra/scripts/create_buckets.sh`

### 1.7 Running Tests

```bash
# Backend — unit tests only (no DB required, fast)
cd apps/api
pytest app/tests/unit -m unit -v

# Backend — integration tests (requires running PostgreSQL)
pytest app/tests/integration -m integration -v

# Backend — all tests with coverage report
pytest --cov=app --cov-report=html --cov-report=term-missing

# Frontend — type checking
cd apps/web
pnpm type-check

# Frontend — unit tests
pnpm test

# Frontend — lint
pnpm lint

# Backend — lint
cd apps/api
ruff check app/

# Backend — type check
mypy app/ --ignore-missing-imports
```

### 1.8 Generating OpenAPI TypeScript Client

After any API schema change:

```bash
# Requires API to be running at localhost:8000
cd apps/web
pnpm generate:api
# Writes to src/types/api.d.ts — do not edit manually
```

---

## 2. Production Docker Strategy

### 2.1 MVP Production Architecture

**Single VPS/VM — minimum spec:**

| Resource | Minimum | Recommended |
|---|---|---|
| vCPU | 4 | 8 |
| RAM | 8 GB | 16 GB |
| Disk | 50 GB SSD | 100 GB SSD |
| Network | 100 Mbps | 1 Gbps |
| OS | Ubuntu 22.04 LTS | Ubuntu 22.04 LTS |

**Tunisian cloud providers:** OVH Tunisia, or European cloud (OVH France, Hetzner) with low latency.

### 2.2 Container Layout (Production)

```
Server
  ├── nginx         — TLS termination, rate limiting, reverse proxy
  ├── api           — FastAPI (uvicorn, 4 workers)
  ├── worker-A      — Celery: default + email queues (concurrency=4)
  ├── worker-B      — Celery: ai + files queues (concurrency=2)
  ├── beat          — Celery Beat: scheduled tasks
  ├── web           — Next.js standalone (Node.js)
  ├── postgres      — PostgreSQL 16 (mounted volume)
  ├── redis         — Redis 7 (mounted volume, persistence enabled)
  └── minio         — MinIO (mounted volume)
```

### 2.3 Production Docker Compose Override

```yaml
# docker-compose.prod.yml — applied on top of docker-compose.yml
version: "3.9"

services:
  api:
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4 --no-reload
    restart: always
    deploy:
      resources:
        limits:
          memory: 2G

  worker-a:
    build:
      context: ./apps/api
      target: production
    command: celery -A app.infrastructure.celery.celery_app worker
             --loglevel=info --queues=default,email --concurrency=4
    restart: always

  worker-b:
    build:
      context: ./apps/api
      target: production
    command: celery -A app.infrastructure.celery.celery_app worker
             --loglevel=info --queues=ai,files --concurrency=2
    restart: always

  beat:
    build:
      context: ./apps/api
      target: production
    command: celery -A app.infrastructure.celery.celery_app beat
             --loglevel=info --scheduler=celery.beat:PersistentScheduler
    restart: always

  postgres:
    restart: always
    deploy:
      resources:
        limits:
          memory: 4G
    environment:
      POSTGRES_INITDB_ARGS: "--data-checksums"

  redis:
    command: redis-server --maxmemory 512mb --maxmemory-policy allkeys-lru
             --save 60 1 --appendonly yes  # Persistence enabled
    restart: always

  nginx:
    volumes:
      - ./infra/nginx/nginx.prod.conf:/etc/nginx/conf.d/default.conf:ro
      - /etc/letsencrypt:/etc/letsencrypt:ro
    ports:
      - "80:80"
      - "443:443"
    restart: always
    profiles: []  # Always start in production (remove profile restriction)
```

Deploy with:
```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

### 2.4 Production Nginx Configuration

```nginx
# /infra/nginx/nginx.prod.conf

# Rate limiting zones
limit_req_zone $binary_remote_addr zone=login:10m rate=10r/m;
limit_req_zone $binary_remote_addr zone=api:10m rate=300r/m;
limit_req_zone $binary_remote_addr zone=upload:10m rate=10r/5m;

# Upstream pools
upstream api {
    server api:8000;
    keepalive 32;
}

upstream web {
    server web:3000;
    keepalive 16;
}

# HTTP → HTTPS redirect
server {
    listen 80;
    server_name supplyos.ids.tn;
    return 301 https://$host$request_uri;
}

# Main HTTPS server
server {
    listen 443 ssl http2;
    server_name supplyos.ids.tn;

    # TLS
    ssl_certificate /etc/letsencrypt/live/supplyos.ids.tn/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/supplyos.ids.tn/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
    ssl_prefer_server_ciphers on;
    ssl_session_cache shared:SSL:10m;

    # Security headers
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Content-Type-Options nosniff always;
    add_header X-Frame-Options DENY always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;

    # Auth endpoint — strict rate limit
    location /api/v1/auth/login {
        limit_req zone=login burst=5 nodelay;
        limit_req_status 429;
        proxy_pass http://api;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Request-ID $request_id;
    }

    # File upload — size limit and rate limit
    location /api/v1/files/upload {
        limit_req zone=upload burst=3 nodelay;
        client_max_body_size 30m;
        proxy_pass http://api;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Request-ID $request_id;
        proxy_read_timeout 120s;
    }

    # General API
    location /api/ {
        limit_req zone=api burst=50 nodelay;
        client_max_body_size 5m;
        proxy_pass http://api;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Request-ID $request_id;
        proxy_read_timeout 60s;
    }

    # Health endpoints (no rate limit — used by monitoring)
    location /health {
        proxy_pass http://api/health;
        access_log off;
    }

    location /ready {
        proxy_pass http://api/ready;
        access_log off;
    }

    # Frontend (Next.js)
    location / {
        proxy_pass http://web;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
    }
}
```

### 2.5 TLS Certificate Management

```bash
# Install Certbot
apt install certbot python3-certbot-nginx

# Obtain certificate (before starting Nginx)
certbot certonly --standalone -d supplyos.ids.tn

# Auto-renewal (add to crontab)
0 12 * * * certbot renew --quiet --post-hook "docker compose restart nginx"
```

### 2.6 Multi-Stage Dockerfile (Backend)

```dockerfile
# apps/api/Dockerfile

FROM python:3.12-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev libmagic1 curl && rm -rf /var/lib/apt/lists/*

FROM base AS development
COPY pyproject.toml .
RUN pip install -e ".[dev]"
COPY . .
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]

FROM base AS production
COPY pyproject.toml .
RUN pip install -e "."    # No dev extras
COPY . .
RUN addgroup --system ids && adduser --system --group ids
USER ids
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
```

---

## 3. Environment Variables Reference

### 3.1 Complete Variable List

All variables must exist in `.env`. Defaults shown are for **development only**.

```bash
# ── Application ──────────────────────────────────────────────────
APP_ENV=development              # development | staging | production
APP_SECRET_KEY=CHANGE_ME_32     # ≥32 random bytes — used for session signing
APP_DEBUG=true                   # false in production
APP_HOST=0.0.0.0
APP_PORT=8000
FRONTEND_URL=http://localhost:3000
ALLOWED_ORIGINS=http://localhost:3000  # Comma-separated in production

# ── Database ──────────────────────────────────────────────────────
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=ids_supplyos
POSTGRES_USER=ids_user
POSTGRES_PASSWORD=CHANGE_ME_DB_PASSWORD
DATABASE_URL=postgresql+asyncpg://ids_user:CHANGE_ME_DB_PASSWORD@localhost:5432/ids_supplyos

# ── Redis ─────────────────────────────────────────────────────────
REDIS_URL=redis://localhost:6379/0
CELERY_BROKER_URL=redis://localhost:6379/1
CELERY_RESULT_BACKEND=redis://localhost:6379/2

# ── JWT / Auth ────────────────────────────────────────────────────
JWT_SECRET_KEY=CHANGE_ME_64_BYTES   # ≥64 random bytes
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7
COOKIE_SECURE=false              # true in production
COOKIE_SAMESITE=lax

# ── Object Storage ────────────────────────────────────────────────
STORAGE_BACKEND=minio            # minio | s3
STORAGE_ENDPOINT=http://localhost:9000
STORAGE_ACCESS_KEY=ids_minio_user
STORAGE_SECRET_KEY=CHANGE_ME_MINIO_SECRET
STORAGE_BUCKET_DOCUMENTS=ids-documents
STORAGE_BUCKET_PRODUCTS=ids-products
STORAGE_BUCKET_EXPORTS=ids-exports
STORAGE_REGION=us-east-1
STORAGE_USE_SSL=false            # true in production with S3/SSL MinIO

# ── Email ─────────────────────────────────────────────────────────
EMAIL_BACKEND=smtp               # smtp | mailhog | sendgrid
SMTP_HOST=localhost
SMTP_PORT=1025
SMTP_USER=
SMTP_PASSWORD=
SMTP_TLS=false                   # true in production
EMAIL_FROM_ADDRESS=no-reply@ids-supplyos.tn
EMAIL_FROM_NAME=IDS SupplyOS

# ── AI Provider ───────────────────────────────────────────────────
AI_PROVIDER=openai               # openai | azure_openai | anthropic | local
OPENAI_API_KEY=CHANGE_ME_OPENAI_KEY
OPENAI_MODEL=gpt-4o
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
AI_MAX_TOKENS=4096
AI_TEMPERATURE=0.1

# ── Rate Limiting ─────────────────────────────────────────────────
RATE_LIMIT_AUTH_PER_MINUTE=10
RATE_LIMIT_AI_PER_MINUTE=20
RATE_LIMIT_API_PER_MINUTE=300

# ── Logging ───────────────────────────────────────────────────────
LOG_LEVEL=INFO                   # DEBUG | INFO | WARNING | ERROR
LOG_FORMAT=json                  # json in production; text in development

# ── Sentry ────────────────────────────────────────────────────────
SENTRY_DSN=                      # Set in production
SENTRY_ENVIRONMENT=development
SENTRY_TRACES_SAMPLE_RATE=0.1   # 10% performance sampling

# ── Feature Flags ─────────────────────────────────────────────────
FEATURE_AI_ENABLED=true
FEATURE_MANAGED_INVENTORY=false
FEATURE_SUPPLIER_PORTAL=false
FEATURE_MARKETPLACE=false
```

### 3.2 Production-Specific Values

These values MUST differ from development defaults in production:

| Variable | Development | Production Requirement |
|---|---|---|
| `APP_ENV` | `development` | `production` |
| `APP_DEBUG` | `true` | `false` |
| `APP_SECRET_KEY` | Placeholder | ≥32 cryptographically random bytes |
| `JWT_SECRET_KEY` | Placeholder | ≥64 cryptographically random bytes |
| `POSTGRES_PASSWORD` | Placeholder | Complex random password |
| `STORAGE_SECRET_KEY` | Placeholder | Complex random password |
| `COOKIE_SECURE` | `false` | `true` |
| `ALLOWED_ORIGINS` | `http://localhost:3000` | `https://supplyos.ids.tn` |
| `STORAGE_USE_SSL` | `false` | `true` (if using SSL MinIO) |
| `SMTP_TLS` | `false` | `true` |
| `LOG_FORMAT` | `text` | `json` |
| `SENTRY_DSN` | Empty | Valid Sentry DSN |

### 3.3 Generating Secure Secrets

```bash
# Generate APP_SECRET_KEY (32 bytes = 256 bits)
python -c "import secrets; print(secrets.token_urlsafe(32))"

# Generate JWT_SECRET_KEY (64 bytes = 512 bits)
python -c "import secrets; print(secrets.token_urlsafe(64))"

# Generate database password
python -c "import secrets; import string; chars = string.ascii_letters + string.digits + '!@#$%'; print(''.join(secrets.choice(chars) for _ in range(32)))"
```

---

## 4. CI/CD Pipeline

### 4.1 Pipeline Overview

```
Feature Branch Push
  │
  ├── [Backend] ruff check (lint)
  ├── [Backend] mypy --strict (type check)
  ├── [Backend] pytest -m unit (unit tests — no DB)
  ├── [Frontend] pnpm lint
  ├── [Frontend] pnpm type-check
  └── [Frontend] pnpm test
  
Pull Request to main
  │
  ├── All feature branch checks
  ├── [Backend] pytest -m integration (integration tests — PostgreSQL container)
  ├── [Backend] Alembic migration validation:
  │     alembic upgrade head → verify schema → alembic downgrade -1 → alembic upgrade head
  ├── [Security] pip-audit (Python dependency vulnerabilities)
  ├── [Security] pnpm audit (Node.js dependency vulnerabilities)
  ├── [Build] docker build --target production (validate Dockerfile)
  └── [Preview] Deploy to staging environment (optional)

Merge to main
  │
  ├── All PR checks (must pass)
  ├── [Build] Build production Docker images
  ├── [Build] Tag images with git SHA: ids-api:a1b2c3d, ids-web:a1b2c3d
  ├── [Push] Push images to container registry
  └── [Deploy] Deploy to staging (automatic)

Production Deployment (manual gate)
  │
  ├── IDS engineering approval
  ├── [Pre-deploy] Create database backup
  ├── [Deploy] Rolling deploy to production
  └── [Post-deploy] Smoke tests (health endpoint, login)
```

### 4.2 GitHub Actions Workflow (Example)

```yaml
# .github/workflows/ci.yml

name: CI
on:
  push:
    branches: [main, develop, 'feat/*', 'fix/*']
  pull_request:
    branches: [main]

jobs:
  backend-unit:
    runs-on: ubuntu-22.04
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: '3.12' }
      - run: pip install -e ".[dev]"
        working-directory: apps/api
      - run: ruff check app/
        working-directory: apps/api
      - run: mypy app/ --ignore-missing-imports
        working-directory: apps/api
      - run: pytest app/tests/unit -m unit -v
        working-directory: apps/api
        env:
          APP_SECRET_KEY: ci-test-key-32-chars-minimum
          JWT_SECRET_KEY: ci-test-jwt-key-64-chars-minimum-for-tests
          DATABASE_URL: postgresql+asyncpg://test:test@localhost/test

  backend-integration:
    runs-on: ubuntu-22.04
    if: github.event_name == 'pull_request'
    services:
      postgres:
        image: postgres:16-alpine
        env:
          POSTGRES_DB: ids_test
          POSTGRES_USER: ids_test
          POSTGRES_PASSWORD: ids_test
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: '3.12' }
      - run: pip install -e ".[dev]"
        working-directory: apps/api
      - run: alembic upgrade head
        working-directory: apps/api
        env:
          DATABASE_URL: postgresql+asyncpg://ids_test:ids_test@localhost/ids_test
      - run: pytest app/tests/integration -m integration -v
        working-directory: apps/api

  frontend:
    runs-on: ubuntu-22.04
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: '20' }
      - run: npm install -g pnpm
      - run: pnpm install
        working-directory: apps/web
      - run: pnpm lint && pnpm type-check && pnpm test
        working-directory: apps/web
```

---

## 5. Database Migration Process

### 5.1 Creating a Migration

After modifying SQLAlchemy models:

```bash
cd apps/api
source .venv/bin/activate

# Generate migration from model changes (compare models to DB)
alembic revision --autogenerate -m "add_managed_inventory_contracts"

# Review the generated file in alembic/versions/
# Verify: both upgrade() and downgrade() are correct
# Verify: no sensitive data in default values
# Verify: migration is backward-compatible with previous app version

# Apply to local development DB
alembic upgrade head

# Verify
alembic current
```

### 5.2 Migration Naming

```
{seq:04}_{description}.py

Examples:
  0001_initial_schema.py
  0002_add_brands_table.py
  0003_add_managed_inventory.py
  0010_add_pgvector_and_ai_tables.py
```

### 5.3 Production Migration Procedure

**Always follow this sequence:**

```bash
# Step 1 — Take a database backup BEFORE migrating
pg_dump -Fc ids_supplyos > /backups/pre-migration-$(date +%Y%m%d_%H%M%S).dump

# Step 2 — Verify the migration on staging first
# (migration must have been run on staging in the PR pipeline)

# Step 3 — Check current migration state
alembic current

# Step 4 — Apply migration
alembic upgrade head

# Step 5 — Verify
alembic current
# Should show: 0003 (head)

# Step 6 — Restart API and worker containers
docker compose restart api worker

# Step 7 — Run smoke tests
curl https://supplyos.ids.tn/health
curl https://supplyos.ids.tn/ready

# Step 8 — Monitor for 5 minutes
# Watch logs: docker compose logs -f api
# Check Sentry for new errors
```

### 5.4 Migration Rollback

```bash
# Roll back one step
alembic downgrade -1

# Roll back to a specific revision
alembic downgrade 0002

# View history
alembic history --verbose

# Show what would change (dry run)
alembic upgrade head --sql   # Prints SQL without executing
```

### 5.5 Migration Rules (Enforced)

1. **Never edit an applied migration.** Create a new one.
2. **Every migration has both `upgrade()` and `downgrade()`.**
3. **Backward-compatible only.** Adding columns: nullable or with default. Removing columns: 3-step process.
4. **Test both directions in CI** (upgrade → downgrade → upgrade).
5. **No sensitive data in migrations** (no hardcoded passwords, keys, or pricing).

### 5.6 Backward-Compatible Column Removal (3-Step)

```python
# Step 1 (migration 0003): Make column nullable
op.alter_column("products", "old_field", nullable=True)

# Deploy app version that stops writing to old_field

# Step 2 (migration 0004): Deploy new app version that reads new_field instead

# Step 3 (migration 0005): Drop old column
op.drop_column("products", "old_field")
```

---

## 6. Backup & Restore Process

### 6.1 Database Backup

**Automated daily backup (cron):**

```bash
#!/bin/bash
# infra/scripts/backup_db.sh

DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR=/var/backups/ids-supplyos
BACKUP_FILE="${BACKUP_DIR}/db_${DATE}.dump.gz"

mkdir -p "${BACKUP_DIR}"

# Create backup
pg_dump \
  -h "${POSTGRES_HOST}" \
  -U "${POSTGRES_USER}" \
  -d "${POSTGRES_DB}" \
  --format=custom \
  | gzip > "${BACKUP_FILE}"

echo "Backup created: ${BACKUP_FILE} ($(du -sh ${BACKUP_FILE} | cut -f1))"

# Retain only last 30 days
find "${BACKUP_DIR}" -name "db_*.dump.gz" -mtime +30 -delete

echo "Old backups purged."
```

Add to crontab:
```bash
# Daily at 02:00 Africa/Tunis
0 2 * * * /opt/ids-supplyos/infra/scripts/backup_db.sh >> /var/log/ids-backup.log 2>&1
```

### 6.2 Object Storage Backup

```bash
#!/bin/bash
# infra/scripts/backup_storage.sh

# Mirror all buckets to backup location
mc mirror local/ids-documents backup/ids-documents
mc mirror local/ids-products backup/ids-products
mc mirror local/ids-exports backup/ids-exports

echo "Storage backup completed."
```

For production, `backup` alias should point to an offsite S3-compatible location.

### 6.3 Database Restore Procedure

```bash
#!/bin/bash
# infra/scripts/restore_db.sh

BACKUP_FILE=$1

if [ -z "${BACKUP_FILE}" ]; then
  echo "Usage: restore_db.sh <backup_file.dump.gz>"
  exit 1
fi

echo "WARNING: This will replace the current database. Press Ctrl+C to cancel."
sleep 5

# Step 1: Stop services
docker compose stop api worker beat

# Step 2: Drop and recreate database
psql -h "${POSTGRES_HOST}" -U postgres -c "DROP DATABASE IF EXISTS ids_supplyos;"
psql -h "${POSTGRES_HOST}" -U postgres -c "CREATE DATABASE ids_supplyos OWNER ids_user;"

# Step 3: Restore
gunzip -c "${BACKUP_FILE}" | pg_restore \
  -h "${POSTGRES_HOST}" \
  -U "${POSTGRES_USER}" \
  -d "${POSTGRES_DB}" \
  --format=custom \
  --no-acl \
  --no-owner

# Step 4: Run any outstanding migrations
alembic upgrade head

# Step 5: Restart services
docker compose start api worker beat

echo "Database restored from ${BACKUP_FILE}"
```

### 6.4 Restore Verification

After restore:
```bash
# Verify row counts
psql -h localhost -U ids_user -d ids_supplyos -c "
SELECT
  (SELECT COUNT(*) FROM organizations) AS orgs,
  (SELECT COUNT(*) FROM users) AS users,
  (SELECT COUNT(*) FROM rfqs) AS rfqs,
  (SELECT COUNT(*) FROM quotes) AS quotes,
  (SELECT COUNT(*) FROM orders) AS orders;
"

# Verify health
curl http://localhost:8000/ready
```

### 6.5 Backup Retention Policy

| Backup Type | Retention | Storage |
|---|---|---|
| Daily DB backup | 30 days | Local volume |
| Weekly DB backup | 90 days | Offsite (V2) |
| Pre-migration backup | 30 days | Local volume |
| Object storage mirror | Continuous | Offsite (V2) |

---

## 7. Scaling Plan

### 7.1 MVP Baseline Targets

| Metric | Target |
|---|---|
| Concurrent authenticated users | 500 |
| Active customer organizations | 200 |
| API p95 response time | ≤ 500ms |
| Dashboard load time | ≤ 3 seconds |
| Database size (Year 1) | < 50 GB |
| Object storage (Year 1) | < 200 GB |

### 7.2 Stage 1 — Single Server (MVP: 0–200 orgs)

```
Single server, docker compose
  API: uvicorn --workers 4
  DB:  PostgreSQL 16 on same server
  Redis: single instance (512 MB)
  Storage: MinIO on same server or AWS S3
```

**Optimisations at this stage:**
- SQLAlchemy connection pool: `pool_size=20, max_overflow=10`
- Redis as query cache for dashboard aggregations (TTL 60 seconds)
- All indexes defined in DATABASE.md are applied
- Celery worker concurrency: 4 (default + email) + 2 (AI + files)

### 7.3 Stage 2 — Horizontal Scaling (V2: 200–1,000 orgs)

```
Load balancer (Nginx or cloud LB)
  ├── api-1: uvicorn --workers 4
  ├── api-2: uvicorn --workers 4
  ├── api-3: uvicorn --workers 4

PostgreSQL:
  ├── Primary: all writes
  └── Replica: dashboard/analytics reads (read_replica_url env var)

Redis: Sentinel (1 primary + 2 replicas)

MinIO: → replaced with AWS S3 (no capacity concern)

Celery workers:
  ├── worker-email-1, worker-email-2 (email queue)
  ├── worker-ai-1 (AI queue — may need GPU instance)
  └── worker-default-1, worker-default-2 (default queue)
```

**Statelessness guarantee:** API and worker containers are fully stateless. No local file storage, no in-memory sessions. Horizontal scaling requires no coordination.

### 7.4 Stage 3 — Database Scaling (V3: 1,000+ orgs)

When single PostgreSQL primary becomes a bottleneck:
1. **Connection pooling:** Add PgBouncer between API and PostgreSQL
2. **Read replicas:** Route read-heavy queries (compliance library, product search) to replicas
3. **Table partitioning:** Partition `audit_logs` and `notifications` by date
4. **pgvector:** If AI vector search degrades, migrate `document_chunks` to dedicated Weaviate/Pinecone

---

## 8. Maintenance & Runbook

### 8.1 Routine Maintenance Tasks

#### Daily (Automated)
- Database backup at 02:00
- Compliance expiry alert job at 07:00
- Quote expiry job at 01:00
- User session purge at 03:00
- Notification purge at 03:30

#### Weekly (Manual Review)
- Check Sentry for new error types
- Review failed Celery tasks in Redis dead letter
- Check disk usage (logs, backups, storage volumes)
- Review audit log for tenant isolation violations (query: `action = 'tenant_isolation_violation_attempt'`)

#### Monthly
- Review and rotate secrets if due
- Test database restore procedure
- Check TLS certificate expiry (`certbot certificates`)
- Review and action pip/npm security advisories
- Performance review: average API response times, slow query log

### 8.2 Common Operations

#### Restart a service
```bash
docker compose restart api       # Restart API (graceful)
docker compose restart worker    # Restart Celery workers
docker compose restart nginx     # Reload Nginx config
```

#### View live logs
```bash
docker compose logs -f api       # API logs
docker compose logs -f worker    # Celery worker logs
docker compose logs -f beat      # Celery Beat logs
docker compose logs -f nginx     # Nginx access/error logs
```

#### Check queue depth
```bash
docker compose exec redis redis-cli llen celery
docker compose exec redis redis-cli llen email
docker compose exec redis redis-cli llen ai
```

#### Check active sessions
```bash
docker compose exec postgres psql -U ids_user -d ids_supplyos -c "
SELECT COUNT(*) FROM user_sessions WHERE is_revoked = false AND expires_at > now();
"
```

#### Force-expire a user's sessions (security incident)
```bash
docker compose exec postgres psql -U ids_user -d ids_supplyos -c "
UPDATE user_sessions SET is_revoked = true, revoked_at = now()
WHERE user_id = 'USER-UUID-HERE' AND is_revoked = false;
"
```

#### Check disk usage
```bash
df -h                            # Overall disk
du -sh /var/backups/ids-supplyos # Backup size
docker system df                 # Docker volumes and images
```

### 8.3 Rollback Procedure

If a deployment causes issues:

```bash
# 1. Identify the previous working image tag
docker images ids-api | head -5   # Shows recent images with tags

# 2. Roll back to previous image
docker compose down api worker
docker tag ids-api:<previous-sha> ids-api:rollback
# Update docker-compose.prod.yml to use rollback tag
docker compose up -d api worker

# 3. Roll back migration if needed
alembic downgrade -1

# 4. Verify
curl https://supplyos.ids.tn/health
curl https://supplyos.ids.tn/ready
```

### 8.4 Emergency Response

#### API is returning 500 errors
```bash
# 1. Check logs immediately
docker compose logs --tail=100 api

# 2. Check Sentry for exception details

# 3. Check database connectivity
docker compose exec api curl http://localhost:8000/ready

# 4. If DB connectivity issue:
docker compose restart postgres
docker compose restart api

# 5. If code bug: rollback (see §8.3)
```

#### Compliance alert job not running
```bash
# Check Celery Beat is running
docker compose ps beat

# Check Beat logs
docker compose logs --tail=50 beat

# Manually trigger the job
docker compose exec api python -c "
from app.infrastructure.celery.tasks.compliance import check_expiry
check_expiry.delay()
"
```

#### Database disk full
```bash
# Check size
docker compose exec postgres psql -U ids_user -d ids_supplyos -c "
SELECT pg_size_pretty(pg_database_size('ids_supplyos'));
"

# Purge old sessions and notifications immediately
docker compose exec postgres psql -U ids_user -d ids_supplyos -c "
DELETE FROM user_sessions WHERE expires_at < now() - interval '7 days';
DELETE FROM notifications WHERE is_read = true AND read_at < now() - interval '30 days';
VACUUM ANALYZE;
"

# Expand disk on cloud provider if needed
# Then restart postgres container
```

### 8.5 SSL Certificate Renewal

```bash
# Check expiry
certbot certificates

# Force renewal (normally automatic)
certbot renew --force-renewal

# Reload Nginx after renewal
docker compose restart nginx
```

### 8.6 Onboarding a New Customer Organization

```bash
# 1. Log into the platform as IDS_ADMIN
# 2. Navigate to Admin > Organisations > Nouvelle organisation
# 3. Fill in company details, assign IDS sales rep
# 4. Create CUSTOMER_ADMIN user account
# 5. Provide credentials to customer out-of-band (email + phone call)
# 6. Customer logs in and changes password on first login
# 7. Customer creates additional users with CUSTOMER_ADMIN role
# 8. IDS_ENGINEER uploads initial compliance documents if available
```

### 8.7 Planned Maintenance Window

For planned maintenance requiring service downtime:

```bash
# 1. Notify customers (email notification, in-app banner) — 24h advance notice

# 2. Enable maintenance mode (Nginx → static maintenance page)
# Add to nginx.prod.conf:
# return 503 "Maintenance en cours. Retour prévu à 10h00.";

# 3. Perform maintenance (migration, upgrade, etc.)

# 4. Remove maintenance mode

# 5. Verify all services healthy

# 6. Send "service restored" notification
```
