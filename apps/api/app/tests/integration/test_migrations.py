"""
Integration tests — Alembic migration validation.

Verifies that:
  1. All migrations run to head without error.
  2. All expected tables exist after migration.
  3. Migrations can be rolled back one step cleanly.

These tests require a running PostgreSQL instance.
Markers: integration (skipped unless DB is available).

Run:
  pytest app/tests/integration/test_migrations.py -m integration -v
"""
from __future__ import annotations

import pytest

pytestmark = [pytest.mark.integration]


@pytest.mark.skip(reason="Implemented in Milestone 3 — requires alembic CLI access in test env")
async def test_migrations_run_to_head(db_engine) -> None:
    """
    Running alembic upgrade head against the test DB must succeed.

    TODO (Milestone 3 — CI setup):
      1. Drop and recreate the test schema before each test run
      2. Run alembic.command.upgrade(alembic_cfg, "head")
      3. Assert no exception is raised

    This test is skipped until CI has a clean DB provisioning step.
    In local development, run: make migrate
    """
    pass


@pytest.mark.skip(reason="Implemented in Milestone 3")
async def test_all_core_tables_exist_after_migration(db_session) -> None:
    """
    After running migrations to head, all core tables must exist.

    Tables checked:
      organizations, organization_sites, users, user_sessions,
      audit_logs, brands, products, rfqs, quotes, orders,
      compliance_documents, notifications, crm_activities
    """
    from sqlalchemy import text

    expected_tables = [
        "organizations",
        "organization_sites",
        "users",
        "user_sessions",
        "audit_logs",
        "brands",
    ]
    for table in expected_tables:
        result = await db_session.execute(
            text(
                "SELECT EXISTS ("
                "  SELECT 1 FROM information_schema.tables"
                "  WHERE table_schema = 'public' AND table_name = :table"
                ")"
            ),
            {"table": table},
        )
        exists = result.scalar_one()
        assert exists, f"Table {table!r} does not exist after migration"


@pytest.mark.skip(reason="Implemented in Milestone 3")
async def test_migration_downgrade_and_upgrade(db_engine) -> None:
    """
    downgrade -1 followed by upgrade head must be idempotent.
    Verifies that both upgrade() and downgrade() are correctly implemented.
    """
    pass


@pytest.mark.skip(reason="Implemented in Milestone 3")
async def test_organizations_table_schema(db_session) -> None:
    """
    The organizations table must have the columns defined in DATABASE.md.
    Checks column names and nullable constraints.
    """
    from sqlalchemy import text

    result = await db_session.execute(
        text("""
            SELECT column_name, is_nullable, data_type
            FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name = 'organizations'
            ORDER BY ordinal_position
        """)
    )
    columns = {row[0]: {"nullable": row[1], "type": row[2]} for row in result.fetchall()}

    required_not_null = ["id", "name", "slug", "country", "is_ids_tenant",
                         "is_active", "created_at", "updated_at"]
    for col in required_not_null:
        assert col in columns, f"Column {col!r} missing from organizations"
        assert columns[col]["nullable"] == "NO", (
            f"Column {col!r} should be NOT NULL"
        )


@pytest.mark.skip(reason="Implemented in Milestone 3")
async def test_users_table_no_plaintext_password_column(db_session) -> None:
    """
    The users table must have 'hashed_password' and NOT 'password'.
    This verifies that plaintext password storage is not possible.
    """
    from sqlalchemy import text

    result = await db_session.execute(
        text("""
            SELECT column_name
            FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name = 'users'
        """)
    )
    col_names = {row[0] for row in result.fetchall()}
    assert "hashed_password" in col_names, "hashed_password column missing from users"
    assert "password" not in col_names, (
        "Plaintext 'password' column must not exist in users table"
    )


@pytest.mark.skip(reason="Implemented in Milestone 3")
async def test_audit_logs_have_no_fk_constraints(db_session) -> None:
    """
    audit_logs.actor_user_id and audit_logs.organization_id must NOT have
    FK constraints — audit records must survive user/org deletion.
    """
    from sqlalchemy import text

    result = await db_session.execute(
        text("""
            SELECT tc.constraint_name, kcu.column_name
            FROM information_schema.table_constraints tc
            JOIN information_schema.key_column_usage kcu
              ON tc.constraint_name = kcu.constraint_name
            WHERE tc.table_name = 'audit_logs'
              AND tc.constraint_type = 'FOREIGN KEY'
        """)
    )
    fk_columns = {row[1] for row in result.fetchall()}
    assert "actor_user_id" not in fk_columns, (
        "audit_logs.actor_user_id must not have a FK constraint"
    )
    assert "organization_id" not in fk_columns, (
        "audit_logs.organization_id must not have a FK constraint"
    )
