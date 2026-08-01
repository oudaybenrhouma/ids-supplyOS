"""add managed inventory tables

Revision ID: 0007
Revises: 0006
Create Date: 2026-07-30

New tables:
  managed_inventory_locations  — a named stock cabinet/cupboard/cage at a site
  managed_inventory_items      — one product tracked at one location with min/max
  consumption_events           — immutable log of product consumed from a location
  replenishment_orders         — IDS-generated replenishment recommendation/draft RFQ

Design notes:
  - All tables are tenant-scoped (organization_id required).
  - managed_inventory_locations are physical places within an organization_site.
    Example: "Safety cabinet Hall A", "Workshop consumables shelf 3".
  - managed_inventory_items track current_quantity, min_quantity, max_quantity.
    The service enforces min <= max and current_quantity >= 0.
  - consumption_events are append-only (never update or delete).
    They record who consumed what, when, and how much.
  - replenishment_orders are IDS-generated recommendations.
    They do NOT create actual orders — they surface low-stock items to IDS.
    A Celery task or IDS sales rep converts them to RFQs/orders later.
  - No IoT/vending hardware integration in this migration.
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0007"
down_revision: str = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ------------------------------------------------------------------ #
    # managed_inventory_locations
    # ------------------------------------------------------------------ #
    op.create_table(
        "managed_inventory_locations",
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
            sa.ForeignKey("organization_sites.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        # Identity
        sa.Column("name", sa.String(300), nullable=False),
        sa.Column("location_code", sa.String(50), nullable=True),   # e.g. "CAB-A1"
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("location_type", sa.String(100), nullable=True),  # cabinet/shelf/cage/bin
        # Status (ManagedInventoryStatus)
        sa.Column("status", sa.String(30), nullable=False, server_default="active"),
        # Managed by (IDS contact)
        sa.Column("managed_by_user_id", postgresql.UUID(as_uuid=True), nullable=True),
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
    op.create_index("ix_inv_loc_org", "managed_inventory_locations", ["organization_id"])
    op.create_index("ix_inv_loc_site", "managed_inventory_locations", ["site_id"])
    op.create_index(
        "ix_inv_loc_org_status",
        "managed_inventory_locations",
        ["organization_id", "status"],
    )

    # ------------------------------------------------------------------ #
    # managed_inventory_items
    # ------------------------------------------------------------------ #
    op.create_table(
        "managed_inventory_items",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "location_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("managed_inventory_locations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "organization_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organizations.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "product_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("products.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        # Quantities (all non-negative; enforced in service)
        sa.Column("current_quantity", sa.Numeric(18, 4), nullable=False, server_default="0"),
        sa.Column("min_quantity", sa.Numeric(18, 4), nullable=False, server_default="0"),
        sa.Column("max_quantity", sa.Numeric(18, 4), nullable=False, server_default="0"),
        sa.Column("unit_of_measure", sa.String(30), nullable=False, server_default="pcs"),
        # Reorder fields
        sa.Column("reorder_point", sa.Numeric(18, 4), nullable=True),   # trigger below this
        sa.Column("reorder_quantity", sa.Numeric(18, 4), nullable=True), # order this much
        # Status
        sa.Column("is_active", sa.Boolean, nullable=False, server_default="true"),
        sa.Column("last_count_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_count_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("notes", sa.Text, nullable=True),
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
    op.create_index("ix_inv_items_location", "managed_inventory_items", ["location_id"])
    op.create_index("ix_inv_items_org", "managed_inventory_items", ["organization_id"])
    op.create_index("ix_inv_items_product", "managed_inventory_items", ["product_id"])
    op.create_index(
        "ix_inv_items_org_product",
        "managed_inventory_items",
        ["organization_id", "product_id"],
    )
    # Unique: one product per location (prevents duplicate tracking)
    op.create_unique_constraint(
        "uq_inv_item_location_product",
        "managed_inventory_items",
        ["location_id", "product_id"],
    )

    # ------------------------------------------------------------------ #
    # consumption_events
    # ------------------------------------------------------------------ #
    op.create_table(
        "consumption_events",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "inventory_item_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("managed_inventory_items.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "organization_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organizations.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        # What was consumed
        sa.Column("quantity_consumed", sa.Numeric(18, 4), nullable=False),
        sa.Column("quantity_before", sa.Numeric(18, 4), nullable=False),  # snapshot
        sa.Column("quantity_after", sa.Numeric(18, 4), nullable=False),   # snapshot
        # Context
        sa.Column("event_type", sa.String(50), nullable=False, server_default="consumption"),
        # consumption / adjustment / count_correction / return
        sa.Column("recorded_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("notes", sa.Text, nullable=True),
        # Optional link to a work order / asset / compliance item
        sa.Column("reference_id", sa.String(200), nullable=True),
        sa.Column("reference_type", sa.String(50), nullable=True),  # asset / order / compliance
        sa.Column(
            "consumed_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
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
    op.create_index("ix_consumption_item", "consumption_events", ["inventory_item_id"])
    op.create_index("ix_consumption_org", "consumption_events", ["organization_id"])
    op.create_index("ix_consumption_at", "consumption_events", ["consumed_at"])

    # ------------------------------------------------------------------ #
    # replenishment_orders
    # ------------------------------------------------------------------ #
    op.create_table(
        "replenishment_orders",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "organization_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organizations.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "location_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("managed_inventory_locations.id", ondelete="SET NULL"),
            nullable=True,
        ),
        # Status: draft / submitted / cancelled / fulfilled
        sa.Column("status", sa.String(30), nullable=False, server_default="draft"),
        # Optional link to an RFQ created from this recommendation
        sa.Column(
            "rfq_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("rfqs.id", ondelete="SET NULL"),
            nullable=True,
        ),
        # Summary
        sa.Column("item_count", sa.Integer, nullable=False, server_default="0"),
        sa.Column("notes", sa.Text, nullable=True),
        sa.Column("generated_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("fulfilled_at", sa.DateTime(timezone=True), nullable=True),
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
    op.create_index("ix_replenishment_org", "replenishment_orders", ["organization_id"])
    op.create_index("ix_replenishment_status", "replenishment_orders", ["status"])
    op.create_index("ix_replenishment_location", "replenishment_orders", ["location_id"])


def downgrade() -> None:
    op.drop_index("ix_replenishment_location", "replenishment_orders")
    op.drop_index("ix_replenishment_status", "replenishment_orders")
    op.drop_index("ix_replenishment_org", "replenishment_orders")
    op.drop_table("replenishment_orders")

    op.drop_index("ix_consumption_at", "consumption_events")
    op.drop_index("ix_consumption_org", "consumption_events")
    op.drop_index("ix_consumption_item", "consumption_events")
    op.drop_table("consumption_events")

    op.drop_constraint("uq_inv_item_location_product", "managed_inventory_items")
    op.drop_index("ix_inv_items_org_product", "managed_inventory_items")
    op.drop_index("ix_inv_items_product", "managed_inventory_items")
    op.drop_index("ix_inv_items_org", "managed_inventory_items")
    op.drop_index("ix_inv_items_location", "managed_inventory_items")
    op.drop_table("managed_inventory_items")

    op.drop_index("ix_inv_loc_org_status", "managed_inventory_locations")
    op.drop_index("ix_inv_loc_site", "managed_inventory_locations")
    op.drop_index("ix_inv_loc_org", "managed_inventory_locations")
    op.drop_table("managed_inventory_locations")
