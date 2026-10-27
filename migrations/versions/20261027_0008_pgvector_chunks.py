"""add pgvector embeddings to approved document chunks

Revision ID: 20261027_0008
Revises: 20261026_0007
"""
from alembic import op
from pgvector.sqlalchemy import Vector

revision = "20261027_0008"
down_revision = "20261026_0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.add_column("document_chunks", __import__("sqlalchemy").Column("embedding", Vector(32), nullable=True))
    op.execute(
        "CREATE INDEX ix_document_chunks_embedding_hnsw ON document_chunks "
        "USING hnsw (embedding vector_cosine_ops)"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_document_chunks_embedding_hnsw")
    op.drop_column("document_chunks", "embedding")
