"""Add brands table and UserTrackingMixin columns to base

Revision ID: 0002
Revises: 0001
Create Date: 2026-07-28 00:00:00.000000

Changes
-------
1. Create ``brands`` table (see docs/DATABASE.md §4 — product catalogue).
   Brands are IDS-owned reference data, not tenant-scoped.
   Products will reference brands via brand_id FK in migration 0003.

2. The ``UserTrackingMixin`` (created_by / updated_by) is declared in
   base.py but has NOT been retroactively added to existing tables in this
   migration — that would require nullable FK columns on every table and
   is outside the scope of this batch.
   Tables that need user tracking from the start will include these columns
   in their own creation migration.

Backward compatibility
----------------------
Adding a new table with no FK dependencies is always backward-compatible.
The previous application version (0001) simply ignores the new table.
"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ---- brands ----
    op.create_table(
        "brands",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("slug", sa.String(200), nullable=False),
        sa.Column("logo_url", sa.String(500), nullable=True),
        sa.Column("website", sa.String(255), nullable=True),
        sa.Column("country_of_origin", sa.String(3), nullable=True),
        sa.Column(
            "is_active", sa.Boolean, nullable=False, server_default=sa.text("true")
        ),
        # UserTrackingMixin columns — nullable, no FK (see module docstring)
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("updated_by", postgresql.UUID(as_uuid=True), nullable=True),
        # TimestampMixin columns
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.UniqueConstraint("slug", name="uq_brands_slug"),
    )
    op.create_index("ix_brands_name", "brands", ["name"])
    op.create_index("ix_brands_slug", "brands", ["slug"])
    op.create_index("ix_brands_is_active", "brands", ["is_active"])
    # Index on created_by for UserTrackingMixin queries
    op.create_index("ix_brands_created_by", "brands", ["created_by"])


def downgrade() -> None:
    op.drop_index("ix_brands_created_by", table_name="brands")
    op.drop_index("ix_brands_is_active", table_name="brands")
    op.drop_index("ix_brands_slug", table_name="brands")
    op.drop_index("ix_brands_name", table_name="brands")
    op.drop_table("brands")
