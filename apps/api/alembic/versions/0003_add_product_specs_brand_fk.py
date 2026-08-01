"""Add product_specs table; add brand_id FK to products; add new product columns

Revision ID: 0003
Revises: 0002
Create Date: 2026-07-29 00:00:00.000000

Changes
-------
1. Add product_specs table — structured key-value technical specs per product.
2. Add brand_id FK (nullable) to products → brands.
   The legacy `brand` VARCHAR column is kept for backward compat.
3. Add is_ai_indexable BOOLEAN to products (for future RAG pipeline).
4. Add min_order_quantity NUMERIC to products.
5. Add lead_time_days INTEGER to products (🔴 internal only).

Backward compatibility
----------------------
All new product columns are nullable — the previous app version (0002)
ignores unknown columns.  product_specs is a new table with no impact on
existing product reads.

Data migration note
-------------------
Existing `products.brand` VARCHAR values are NOT automatically migrated to
`products.brand_id`.  IDS_ENGINEER must re-link products to brands via the
admin API.  The VARCHAR is retained and kept nullable so old rows remain valid.
"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0003"
down_revision: Union[str, None] = "0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ---------------------------------------------------------------- #
    # 1. product_specs table
    # ---------------------------------------------------------------- #
    op.create_table(
        "product_specs",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "product_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("products.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("spec_name", sa.String(200), nullable=False),
        sa.Column("spec_value", sa.String(500), nullable=False),
        sa.Column("spec_unit", sa.String(50), nullable=True),
        sa.Column("sort_order", sa.Integer, nullable=False, server_default="0"),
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
    )
    op.create_index("ix_product_specs_product_id", "product_specs", ["product_id"])
    op.create_index("ix_product_specs_name", "product_specs", ["spec_name"])

    # ---------------------------------------------------------------- #
    # 2. New columns on products
    # ---------------------------------------------------------------- #
    op.add_column(
        "products",
        sa.Column(
            "brand_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("brands.id", ondelete="SET NULL"),
            nullable=True,
        ),
    )
    op.create_index("ix_products_brand_id", "products", ["brand_id"])

    op.add_column(
        "products",
        sa.Column(
            "is_ai_indexable",
            sa.Boolean,
            nullable=False,
            server_default=sa.text("false"),
        ),
    )

    op.add_column(
        "products",
        sa.Column("min_order_quantity", sa.Numeric(18, 4), nullable=True),
    )

    op.add_column(
        "products",
        sa.Column("lead_time_days", sa.Integer, nullable=True),
    )

    # Composite index for common catalogue filter pattern
    op.create_index(
        "ix_products_category_status", "products", ["category_id", "status"]
    )


def downgrade() -> None:
    op.drop_index("ix_products_category_status", table_name="products")
    op.drop_column("products", "lead_time_days")
    op.drop_column("products", "min_order_quantity")
    op.drop_column("products", "is_ai_indexable")
    op.drop_index("ix_products_brand_id", table_name="products")
    op.drop_column("products", "brand_id")

    op.drop_index("ix_product_specs_name", table_name="product_specs")
    op.drop_index("ix_product_specs_product_id", table_name="product_specs")
    op.drop_table("product_specs")
