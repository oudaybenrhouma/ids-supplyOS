#!/usr/bin/env python3
"""
IDS SupplyOS — Production Admin Seed Script

Creates the minimum required data for a fresh production deployment:
  - IDS organisation (is_ids_tenant=True)
  - One IDS_ADMIN user (credentials from environment variables)

All credentials are read from environment variables — no passwords
are hardcoded in this script or in any config file.

Usage:
  # Set environment variables (never store in shell history):
  export DATABASE_URL="postgresql+asyncpg://..."
  export SEED_ADMIN_EMAIL="admin@ids.tn"
  export SEED_ADMIN_PASSWORD="<strong-password>"
  export SEED_ADMIN_FIRST_NAME="Admin"
  export SEED_ADMIN_LAST_NAME="IDS"
  export SEED_IDS_ORG_NAME="IDS Tunisia"
  export SEED_IDS_ORG_SLUG="ids"

  python infra/scripts/seed_admin.py

Required environment variables:
  DATABASE_URL            PostgreSQL asyncpg connection string
  SEED_ADMIN_EMAIL        Admin user email address
  SEED_ADMIN_PASSWORD     Admin user password (min 8 chars, 1 uppercase, 1 digit)

Optional environment variables (have safe defaults):
  SEED_ADMIN_FIRST_NAME   Default: "Admin"
  SEED_ADMIN_LAST_NAME    Default: "IDS"
  SEED_IDS_ORG_NAME       Default: "IDS Tunisia"
  SEED_IDS_ORG_SLUG       Default: "ids"
  SEED_IDS_ORG_COUNTRY    Default: "TN"

Safety checks:
  - Exits with code 1 if DATABASE_URL, SEED_ADMIN_EMAIL, or
    SEED_ADMIN_PASSWORD are not set.
  - Exits with code 0 (no-op) if an IDS tenant organisation already
    exists — safe to run multiple times.
  - Exits with code 1 if the admin email already exists.

This script is intentionally separate from seed_dev.py:
  seed_dev.py     — Development only, full fixture data, hardcoded dev password
  seed_admin.py   — Production safe, reads secrets from env, idempotent
"""
from __future__ import annotations

import asyncio
import os
import sys
import uuid

# ---- Path setup -------------------------------------------------------
# Allow running from the repo root: python infra/scripts/seed_admin.py
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../apps/api"))

import structlog
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

log = structlog.get_logger("seed_admin")


# ------------------------------------------------------------------ #
# Credential validation
# ------------------------------------------------------------------ #

def _require_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        log.error("missing_required_env_var", var=name)
        print(f"ERROR: Environment variable {name!r} is required but not set.", file=sys.stderr)
        sys.exit(1)
    return value


def _validate_password(password: str) -> None:
    """Enforce minimum password policy before hashing."""
    errors = []
    if len(password) < 8:
        errors.append("must be at least 8 characters")
    if not any(c.isupper() for c in password):
        errors.append("must contain at least one uppercase letter")
    if not any(c.isdigit() for c in password):
        errors.append("must contain at least one digit")
    if errors:
        msg = "Password is too weak: " + "; ".join(errors)
        print(f"ERROR: {msg}", file=sys.stderr)
        sys.exit(1)


async def _hash_password(plain: str) -> str:
    """Hash with bcrypt cost factor 12 — same as app/core/security.py."""
    try:
        import bcrypt
        salt = bcrypt.gensalt(rounds=12)
        return bcrypt.hashpw(plain.encode("utf-8"), salt).decode("utf-8")
    except ImportError:
        from passlib.context import CryptContext  # type: ignore[import]
        ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")
        return ctx.hash(plain)


# ------------------------------------------------------------------ #
# Seed logic
# ------------------------------------------------------------------ #

async def seed(session: AsyncSession) -> None:
    """
    Create the IDS organisation and admin user if they don't exist.

    Idempotent: if the IDS tenant already exists, logs a warning and exits.
    """
    # ---- Check idempotency ----
    existing_org = await session.execute(
        text("SELECT id FROM organizations WHERE is_ids_tenant = true LIMIT 1")
    )
    if existing_org.scalar_one_or_none() is not None:
        log.warning(
            "seed_admin_skipped",
            reason="IDS tenant organisation already exists",
        )
        print("INFO: IDS tenant organisation already exists — skipping seed (idempotent).")
        return

    # ---- Read and validate credentials from environment ----
    database_url = _require_env("DATABASE_URL")
    admin_email = _require_env("SEED_ADMIN_EMAIL")
    admin_password = _require_env("SEED_ADMIN_PASSWORD")
    _validate_password(admin_password)

    admin_first_name = os.environ.get("SEED_ADMIN_FIRST_NAME", "Admin").strip()
    admin_last_name = os.environ.get("SEED_ADMIN_LAST_NAME", "IDS").strip()
    org_name = os.environ.get("SEED_IDS_ORG_NAME", "IDS Tunisia").strip()
    org_slug = os.environ.get("SEED_IDS_ORG_SLUG", "ids").strip()
    org_country = os.environ.get("SEED_IDS_ORG_COUNTRY", "TN").strip()

    # ---- Check for duplicate admin email ----
    existing_email = await session.execute(
        text("SELECT id FROM users WHERE email = :email LIMIT 1"),
        {"email": admin_email.lower()},
    )
    if existing_email.scalar_one_or_none() is not None:
        print(
            f"ERROR: A user with email {admin_email!r} already exists.",
            file=sys.stderr,
        )
        sys.exit(1)

    # ---- Create IDS organisation ----
    ids_org_id = uuid.uuid4()
    await session.execute(
        text("""
            INSERT INTO organizations (id, name, slug, country, is_ids_tenant, is_active)
            VALUES (:id, :name, :slug, :country, true, true)
        """),
        {
            "id": ids_org_id,
            "name": org_name,
            "slug": org_slug,
            "country": org_country,
        },
    )
    log.info("created_ids_organisation", name=org_name, slug=org_slug)

    # ---- Create IDS_ADMIN user ----
    hashed_pw = await _hash_password(admin_password)
    admin_id = uuid.uuid4()
    await session.execute(
        text("""
            INSERT INTO users (
                id, organization_id, email, hashed_password,
                first_name, last_name, role,
                is_active, is_email_verified, preferred_language
            )
            VALUES (
                :id, :org_id, :email, :pw,
                :first, :last, 'IDS_ADMIN',
                true, true, 'fr'
            )
        """),
        {
            "id": admin_id,
            "org_id": ids_org_id,
            "email": admin_email.lower(),
            "pw": hashed_pw,
            "first": admin_first_name,
            "last": admin_last_name,
        },
    )
    log.info(
        "created_admin_user",
        email=admin_email,
        role="IDS_ADMIN",
        org_id=str(ids_org_id),
    )

    # ---- Audit log entry ----
    await session.execute(
        text("""
            INSERT INTO audit_logs (
                id, actor_user_id, actor_role, organization_id,
                entity_type, entity_id, action, description
            )
            VALUES (
                gen_random_uuid(), :actor_id, 'IDS_ADMIN', :org_id,
                'user', :entity_id, 'user_created',
                'Initial admin user created via seed_admin.py'
            )
        """),
        {
            "actor_id": admin_id,
            "org_id": ids_org_id,
            "entity_id": str(admin_id),
        },
    )

    await session.commit()
    log.info("seed_admin_complete")


# ------------------------------------------------------------------ #
# Entry point
# ------------------------------------------------------------------ #

async def main() -> None:
    database_url = os.environ.get("DATABASE_URL", "")
    if not database_url:
        print("ERROR: DATABASE_URL environment variable is required.", file=sys.stderr)
        sys.exit(1)

    print()
    print("  IDS SupplyOS — Production Admin Seed")
    print(f"  Database: {database_url.split('@')[-1] if '@' in database_url else '(hidden)'}")
    print()

    from sqlalchemy.pool import NullPool
    engine = create_async_engine(database_url, echo=False, poolclass=NullPool)
    factory = async_sessionmaker(engine, expire_on_commit=False)

    async with factory() as session:
        await seed(session)

    await engine.dispose()
    print()
    print("  ✓ Admin seed complete.")
    print()
    print(f"  Login: {os.environ.get('SEED_ADMIN_EMAIL', '(see SEED_ADMIN_EMAIL)')}")
    print("  Role:  IDS_ADMIN")
    print()


if __name__ == "__main__":
    asyncio.run(main())
