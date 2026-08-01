"""add erp_order_id and erp sync fields to orders; add order_documents table

Revision ID: 0005
Revises: 0004
Create Date: 2026-07-29

Changes:
  - orders.erp_order_id       VARCHAR(100) NULLABLE — external ERP reference
  - orders.erp_synced_at      TIMESTAMPTZ NULLABLE — last successful ERP sync
  - orders.erp_sync_status    VARCHAR(30)  NULLABLE — pending/synced/failed
  - order_documents table     — delivery notes, invoices attached to orders

Design notes:
  - erp_order_id is nullable: MVP doesn't require ERP integration.
    Set when Odoo/SAP confirms the order. Indexed for ERP→SupplyOS lookups.
  - erp_sync_status is informational: actual sync state is in Celery tasks.
  - order_documents mirrors rfq_documents/quote_documents pattern.
    is_customer_visible flag controls what customer portal shows.
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0005"
down_revision: str = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ------------------------------------------------------------------ #
    # Add ERP integration fields to orders
    # ------------------------------------------------------------------ #
    op.add_column(
        "orders",
        sa.Column("erp_order_id", sa.String(100), nullable=True),
    )
    op.add_column(
        "orders",
        sa.Column("erp_synced_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "orders",
        sa.Column("erp_sync_status", sa.String(30), nullable=True),
    )
    op.create_index("ix_orders_erp_order_id", "orders", ["erp_order_id"])
    op.create_index("ix_orders_erp_sync_status", "orders", ["erp_sync_status"])

    # ------------------------------------------------------------------ #
    # order_documents — delivery notes, invoices, packing lists
    # ------------------------------------------------------------------ #
    op.create_table(
        "order_documents",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "order_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("orders.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("document_type", sa.String(50), nullable=False),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("file_key", sa.String(500), nullable=False),
        sa.Column("file_name", sa.String(500), nullable=False),
        sa.Column("file_size_bytes", sa.Integer, nullable=True),
        sa.Column("mime_type", sa.String(100), nullable=True),
        sa.Column("uploaded_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "is_customer_visible",
            sa.Boolean,
            nullable=False,
            server_default="true",
        ),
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
    op.create_index("ix_order_documents_order_id", "order_documents", ["order_id"])
    op.create_index(
        "ix_order_documents_type", "order_documents", ["document_type"]
    )


def downgrade() -> None:
    op.drop_index("ix_order_documents_type", table_name="order_documents")
    op.drop_index("ix_order_documents_order_id", table_name="order_documents")
    op.drop_table("order_documents")

    op.drop_index("ix_orders_erp_sync_status", table_name="orders")
    op.drop_index("ix_orders_erp_order_id", table_name="orders")
    op.drop_column("orders", "erp_sync_status")
    op.drop_column("orders", "erp_synced_at")
    op.drop_column("orders", "erp_order_id")
