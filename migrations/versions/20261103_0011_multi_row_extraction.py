"""support multiple extracted records (configurations) per document version

Revision ID: 20261103_0011
Revises: 20261103_0010
"""
import sqlalchemy as sa
from alembic import op

revision = "20261103_0011"
down_revision = "20261103_0010"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("extracted_fields", sa.Column("row_index", sa.Integer(), nullable=False, server_default="0"))
    op.drop_constraint("uq_extracted_fields_document_version_id", "extracted_fields", type_="unique")
    op.create_unique_constraint(
        "uq_extracted_fields_document_version_id", "extracted_fields",
        ["document_version_id", "row_index", "name"],
    )


def downgrade() -> None:
    op.drop_constraint("uq_extracted_fields_document_version_id", "extracted_fields", type_="unique")
    op.create_unique_constraint(
        "uq_extracted_fields_document_version_id", "extracted_fields", ["document_version_id", "name"]
    )
    op.drop_column("extracted_fields", "row_index")
