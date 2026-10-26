"""add operational alert delivery tracking

Revision ID: 20261026_0007
Revises: 20261025_0006
"""
from alembic import op
import sqlalchemy as sa

revision = "20261026_0007"
down_revision = "20261025_0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("operational_alerts", sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("operational_alerts", "delivered_at")
