# ============================================================
# IDS SupplyOS API — Multi-stage Dockerfile
# ============================================================

# ---- Base ----
FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# System deps (libpq for psycopg2, libmagic for file validation)
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev \
    libmagic1 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# ---- Dependencies ----
FROM base AS dependencies

COPY pyproject.toml .
RUN pip install -e ".[dev]"

# ---- Development ----
FROM dependencies AS development

COPY . .
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]

# ---- Production ----
FROM base AS production

# Install only runtime dependencies
COPY pyproject.toml .
RUN pip install -e "."

COPY . .

# Create non-root user
RUN addgroup --system ids && adduser --system --group ids
USER ids

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
