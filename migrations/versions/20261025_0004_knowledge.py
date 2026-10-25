"""add approval-gated knowledge pipeline

Revision ID: 20261025_0004
Revises: 429c08c219a2
"""
from alembic import op
import sqlalchemy as sa

revision = "20261025_0004"
down_revision = "429c08c219a2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("documents",
        sa.Column("id", sa.Uuid(), nullable=False), sa.Column("developer_id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False), sa.Column("owner_user_id", sa.Uuid(), nullable=False),
        sa.Column("filename", sa.String(240), nullable=False), sa.Column("declared_mime_type", sa.String(120), nullable=False),
        sa.Column("status", sa.String(40), nullable=False), sa.Column("current_version", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["developer_id"], ["developer_config.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["owner_user_id"], ["users.id"], ondelete="RESTRICT"))
    op.create_index(op.f("ix_documents_developer_id"), "documents", ["developer_id"])
    op.create_index(op.f("ix_documents_project_id"), "documents", ["project_id"])
    op.create_index(op.f("ix_documents_status"), "documents", ["status"])
    op.create_table("document_versions",
        sa.Column("id", sa.Uuid(), nullable=False), sa.Column("developer_id", sa.Uuid(), nullable=False),
        sa.Column("document_id", sa.Uuid(), nullable=False), sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("object_key", sa.String(500), nullable=False), sa.Column("checksum_sha256", sa.String(64), nullable=False),
        sa.Column("detected_mime_type", sa.String(120), nullable=False), sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("extracted_text", sa.Text(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("document_id", "version"),
        sa.UniqueConstraint("developer_id", "checksum_sha256"), sa.UniqueConstraint("object_key"),
        sa.ForeignKeyConstraint(["developer_id"], ["developer_config.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["document_id"], ["documents.id"], ondelete="CASCADE"))
    op.create_index(op.f("ix_document_versions_developer_id"), "document_versions", ["developer_id"])
    op.create_index(op.f("ix_document_versions_document_id"), "document_versions", ["document_id"])
    op.create_table("extracted_fields",
        sa.Column("id", sa.Uuid(), nullable=False), sa.Column("document_version_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(80), nullable=False), sa.Column("candidate_value", sa.JSON(), nullable=False),
        sa.Column("source_reference", sa.String(160), nullable=False), sa.Column("has_conflict", sa.Boolean(), nullable=False),
        sa.Column("reviewed_by_user_id", sa.Uuid(), nullable=True), sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("document_version_id", "name"),
        sa.ForeignKeyConstraint(["document_version_id"], ["document_versions.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["reviewed_by_user_id"], ["users.id"], ondelete="SET NULL"))
    op.create_index(op.f("ix_extracted_fields_document_version_id"), "extracted_fields", ["document_version_id"])
    op.create_table("catalog_publications",
        sa.Column("id", sa.Uuid(), nullable=False), sa.Column("developer_id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False), sa.Column("document_version_id", sa.Uuid(), nullable=False),
        sa.Column("actor_user_id", sa.Uuid(), nullable=False), sa.Column("event_type", sa.String(32), nullable=False),
        sa.Column("snapshot_before", sa.JSON(), nullable=False), sa.Column("snapshot_after", sa.JSON(), nullable=False),
        sa.Column("effective_at", sa.DateTime(timezone=True), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"), sa.ForeignKeyConstraint(["developer_id"], ["developer_config.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["document_version_id"], ["document_versions.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["actor_user_id"], ["users.id"], ondelete="RESTRICT"))
    for column in ("developer_id", "project_id", "document_version_id", "event_type"):
        op.create_index(op.f(f"ix_catalog_publications_{column}"), "catalog_publications", [column])
    op.create_table("document_chunks",
        sa.Column("id", sa.Uuid(), nullable=False), sa.Column("developer_id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False), sa.Column("document_version_id", sa.Uuid(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False), sa.Column("content_hash", sa.String(64), nullable=False),
        sa.Column("is_approved", sa.Boolean(), nullable=False), sa.Column("source_reference", sa.String(160), nullable=False),
        sa.PrimaryKeyConstraint("id"), sa.ForeignKeyConstraint(["developer_id"], ["developer_config.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["document_version_id"], ["document_versions.id"], ondelete="CASCADE"))
    for column in ("developer_id", "project_id", "document_version_id", "is_approved"):
        op.create_index(op.f(f"ix_document_chunks_{column}"), "document_chunks", [column])
    op.create_table("property_media",
        sa.Column("id", sa.Uuid(), nullable=False), sa.Column("developer_id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False), sa.Column("owner_user_id", sa.Uuid(), nullable=False),
        sa.Column("filename", sa.String(240), nullable=False), sa.Column("mime_type", sa.String(120), nullable=False),
        sa.Column("object_key", sa.String(500), nullable=False), sa.Column("checksum_sha256", sa.String(64), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False), sa.Column("status", sa.String(32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("object_key"), sa.ForeignKeyConstraint(["developer_id"], ["developer_config.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["owner_user_id"], ["users.id"], ondelete="RESTRICT"))
    for column in ("developer_id", "project_id", "status"):
        op.create_index(op.f(f"ix_property_media_{column}"), "property_media", [column])


def downgrade() -> None:
    op.drop_table("property_media")
    op.drop_table("document_chunks")
    op.drop_table("catalog_publications")
    op.drop_table("extracted_fields")
    op.drop_table("document_versions")
    op.drop_table("documents")
