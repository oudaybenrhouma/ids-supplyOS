"""add file_objects and document_records tables

Revision ID: 0004
Revises: 0003
Create Date: 2026-07-29

New tables:
  file_objects      — central registry of uploaded files in object storage
  document_records  — enriched document metadata linked to business entities

Design decisions:
  - FileObject is purely a storage record (bucket, key, mime, size, checksum)
  - DocumentRecord enriches with domain metadata and entity links
  - Organization-scoped for tenant isolation; NULL = IDS-global (product docs)
  - Soft-delete on FileObject via is_deleted; hard-delete handled by Celery
  - All FK links to entity tables use SET NULL so deleting an entity
    does not cascade-delete document records (audit trail preservation)
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers
revision: str = "0004"
down_revision: str = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ------------------------------------------------------------------ #
    # file_objects
    # ------------------------------------------------------------------ #
    op.create_table(
        "file_objects",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("organizations.id", ondelete="SET NULL"), nullable=True),
        sa.Column("bucket", sa.String(200), nullable=False),
        sa.Column("storage_key", sa.String(1000), nullable=False, unique=True),
        sa.Column("original_filename", sa.String(500), nullable=False),
        sa.Column("mime_type", sa.String(100), nullable=False),
        sa.Column("size_bytes", sa.BigInteger, nullable=False, server_default="0"),
        sa.Column("is_deleted", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("uploaded_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("checksum_sha256", sa.String(64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )
    op.create_index("ix_file_objects_org_deleted", "file_objects", ["organization_id", "is_deleted"])
    op.create_index("ix_file_objects_uploaded_by", "file_objects", ["uploaded_by"])
    op.create_index("ix_file_objects_mime_type", "file_objects", ["mime_type"])

    # ------------------------------------------------------------------ #
    # document_records
    # ------------------------------------------------------------------ #
    op.create_table(
        "document_records",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("file_object_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("file_objects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=True),
        sa.Column("document_type", sa.String(50), nullable=False),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("language", sa.String(5), nullable=False, server_default="fr"),
        sa.Column("version", sa.String(50), nullable=True),
        sa.Column("reference_number", sa.String(200), nullable=True),
        sa.Column("issuing_body", sa.String(300), nullable=True),
        sa.Column("certification_standard", sa.String(200), nullable=True),
        sa.Column("notes", sa.Text, nullable=True),
        sa.Column("issued_date", sa.String(20), nullable=True),
        sa.Column("expiry_date", sa.String(20), nullable=True),
        sa.Column("is_internal", sa.Boolean, nullable=False, server_default="false"),
        # Entity links (all nullable)
        sa.Column("product_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("products.id", ondelete="SET NULL"), nullable=True),
        sa.Column("site_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("organization_sites.id", ondelete="SET NULL"), nullable=True),
        sa.Column("rfq_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("rfqs.id", ondelete="SET NULL"), nullable=True),
        sa.Column("quote_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("quotes.id", ondelete="SET NULL"), nullable=True),
        sa.Column("order_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("orders.id", ondelete="SET NULL"), nullable=True),
        sa.Column("status", sa.String(30), nullable=False, server_default="active"),
        sa.Column("archived_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )
    op.create_index("ix_doc_records_org_type", "document_records", ["organization_id", "document_type"])
    op.create_index("ix_doc_records_product", "document_records", ["product_id"])
    op.create_index("ix_doc_records_expiry", "document_records", ["expiry_date", "status"])
    op.create_index("ix_doc_records_org_status", "document_records", ["organization_id", "status"])
    op.create_index("ix_doc_records_file_object", "document_records", ["file_object_id"])


def downgrade() -> None:
    op.drop_index("ix_doc_records_file_object", table_name="document_records")
    op.drop_index("ix_doc_records_org_status", table_name="document_records")
    op.drop_index("ix_doc_records_expiry", table_name="document_records")
    op.drop_index("ix_doc_records_product", table_name="document_records")
    op.drop_index("ix_doc_records_org_type", table_name="document_records")
    op.drop_table("document_records")

    op.drop_index("ix_file_objects_mime_type", table_name="file_objects")
    op.drop_index("ix_file_objects_uploaded_by", table_name="file_objects")
    op.drop_index("ix_file_objects_org_deleted", table_name="file_objects")
    op.drop_table("file_objects")
