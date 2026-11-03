"""add provider_message_id to outbox_messages for delivery worker

Revision ID: 20261103_0010
Revises: 20261103_0009
"""
import sqlalchemy as sa
from alembic import op

revision = "20261103_0010"
down_revision = "20261103_0009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("outbox_messages", sa.Column("provider_message_id", sa.String(160), nullable=True))


def downgrade() -> None:
    op.drop_column("outbox_messages", "provider_message_id")
