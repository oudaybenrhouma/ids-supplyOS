"""add customer_assets, compliance_items, compliance_events tables

Revision ID: 0006
Revises: 0005
Create Date: 2026-07-29

New tables:
  customer_assets      — physical assets at customer sites (equipment, vessels,
                         machinery) that require compliance tracking
  compliance_items     — a single compliance requirement attached to an asset,
                         site, product, or organisation; has expiry tracking
  compliance_events    — immutable event/activity log on a compliance item
                         (reminder sent, document attached, reviewed, closed)

Design notes:
  - customer_assets and compliance_items are both tenant-scoped (org_id required).
  - compliance_items.status uses DocumentStatus values: active/expired/
    pending_review/superseded/archived (reuses existing enum).
  - expiry_date on compliance_items is the critical field:
    the service computes "expiring soon" windows (30/60/90 days) in Python,
    not in SQL, to stay database-agnostic.
  - compliance_events are append-only (never update/delete).
  - Existing compliance_documents table (migration 0001) is preserved and
    can be linked FROM a compliance_item via the file_key/doc columns.
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0006"
down_revision: str = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ------------------------------------------------------------------ #
    # customer_assets
    # ------------------------------------------------------------------ #
    op.create_table(
        "customer_assets",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        # Tenant scope
        sa.Column(
            "organization_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organizations.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "site_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organization_sites.id", ondelete="SET NULL"),
            nullable=True,
        ),
        # Identity
        sa.Column("name", sa.String(300), nullable=False),
        sa.Column("asset_code", sa.String(100), nullable=True),   # customer's internal code
        sa.Column("asset_type", sa.String(100), nullable=False),  # equipment/vessel/pump/valve/…
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("manufacturer", sa.String(200), nullable=True),
        sa.Column("model_number", sa.String(200), nullable=True),
        sa.Column("serial_number", sa.String(200), nullable=True),
        # Location (within a site)
        sa.Column("location_detail", sa.String(500), nullable=True),  # e.g. "Hall B, Line 3"
        # Status
        sa.Column("is_active", sa.Boolean, nullable=False, server_default="true"),
        # Optional product link (e.g. asset was ordered from IDS)
        sa.Column(
            "product_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("products.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("commissioned_date", sa.Date, nullable=True),
        sa.Column("decommissioned_date", sa.Date, nullable=True),
        sa.Column("notes", sa.Text, nullable=True),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=True),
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
    op.create_index("ix_assets_org", "customer_assets", ["organization_id"])
    op.create_index("ix_assets_site", "customer_assets", ["site_id"])
    op.create_index("ix_assets_org_active", "customer_assets", ["organization_id", "is_active"])
    op.create_index("ix_assets_type", "customer_assets", ["asset_type"])

    # ------------------------------------------------------------------ #
    # compliance_items
    # ------------------------------------------------------------------ #
    op.create_table(
        "compliance_items",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        # Tenant scope (required)
        sa.Column(
            "organization_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organizations.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        # Entity links (all optional; at least one recommended)
        sa.Column(
            "asset_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("customer_assets.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "site_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organization_sites.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "product_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("products.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "order_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("orders.id", ondelete="SET NULL"),
            nullable=True,
        ),
        # Classification
        sa.Column("requirement_type", sa.String(100), nullable=False),
        # e.g. safety_inspection / calibration / fire_extinguisher /
        #      atex_certification / pressure_vessel_test / iso_9001 / etc.
        sa.Column("category", sa.String(100), nullable=True),
        # Identity
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("reference_number", sa.String(200), nullable=True),
        sa.Column("issuing_body", sa.String(300), nullable=True),
        sa.Column("standard", sa.String(200), nullable=True),  # ISO 9001 / ATEX / CE / OSHA
        sa.Column("description", sa.Text, nullable=True),
        # Status (DocumentStatus: active/expired/pending_review/superseded/archived)
        sa.Column("status", sa.String(30), nullable=False, server_default="active"),
        # Validity / expiry
        sa.Column("issued_date", sa.Date, nullable=True),
        sa.Column("expiry_date", sa.Date, nullable=True),
        sa.Column("renewal_frequency_days", sa.Integer, nullable=True),  # 365 = annual
        sa.Column("renewal_reminder_days", sa.Integer, nullable=False, server_default="30"),
        sa.Column("last_reminder_sent_at", sa.DateTime(timezone=True), nullable=True),
        # Document link (optional — points to a compliance_document record)
        sa.Column("document_file_key", sa.String(500), nullable=True),
        sa.Column("document_file_name", sa.String(500), nullable=True),
        sa.Column("document_mime_type", sa.String(100), nullable=True),
        sa.Column("document_file_size_bytes", sa.Integer, nullable=True),
        # Notes and audit
        sa.Column("notes", sa.Text, nullable=True),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("reviewed_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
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
    op.create_index("ix_compliance_items_org", "compliance_items", ["organization_id"])
    op.create_index("ix_compliance_items_asset", "compliance_items", ["asset_id"])
    op.create_index("ix_compliance_items_site", "compliance_items", ["site_id"])
    op.create_index("ix_compliance_items_org_status", "compliance_items",
                    ["organization_id", "status"])
    op.create_index("ix_compliance_items_expiry", "compliance_items", ["expiry_date", "status"])
    op.create_index("ix_compliance_items_type", "compliance_items", ["requirement_type"])

    # ------------------------------------------------------------------ #
    # compliance_events
    # ------------------------------------------------------------------ #
    op.create_table(
        "compliance_events",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "compliance_item_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("compliance_items.id", ondelete="CASCADE"),
            nullable=False,
        ),
        # What happened
        sa.Column("event_type", sa.String(100), nullable=False),
        # e.g. reminder_sent / document_attached / reviewed / status_changed /
        #      renewal_submitted / completed / overridden
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("actor_user_id", postgresql.UUID(as_uuid=True), nullable=True),
        # Completion tracking
        sa.Column("is_completed", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_by", postgresql.UUID(as_uuid=True), nullable=True),
        # Optional due date for this specific event (e.g. "renewal due by 2026-09-01")
        sa.Column("due_date", sa.Date, nullable=True),
        # Metadata
        sa.Column("metadata", postgresql.JSONB, nullable=True),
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
    op.create_index("ix_compliance_events_item", "compliance_events", ["compliance_item_id"])
    op.create_index("ix_compliance_events_type", "compliance_events", ["event_type"])
    op.create_index("ix_compliance_events_due", "compliance_events",
                    ["due_date", "is_completed"])


def downgrade() -> None:
    op.drop_index("ix_compliance_events_due", table_name="compliance_events")
    op.drop_index("ix_compliance_events_type", table_name="compliance_events")
    op.drop_index("ix_compliance_events_item", table_name="compliance_events")
    op.drop_table("compliance_events")

    op.drop_index("ix_compliance_items_type", table_name="compliance_items")
    op.drop_index("ix_compliance_items_expiry", table_name="compliance_items")
    op.drop_index("ix_compliance_items_org_status", table_name="compliance_items")
    op.drop_index("ix_compliance_items_site", table_name="compliance_items")
    op.drop_index("ix_compliance_items_asset", table_name="compliance_items")
    op.drop_index("ix_compliance_items_org", table_name="compliance_items")
    op.drop_table("compliance_items")

    op.drop_index("ix_assets_type", table_name="customer_assets")
    op.drop_index("ix_assets_org_active", table_name="customer_assets")
    op.drop_index("ix_assets_site", table_name="customer_assets")
    op.drop_index("ix_assets_org", table_name="customer_assets")
    op.drop_table("customer_assets")
