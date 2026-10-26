"""add idempotent lead source events

Revision ID: 20261025_0005
Revises: 20261025_0004
"""
from alembic import op
import sqlalchemy as sa

revision = "20261025_0005"
down_revision = "20261025_0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("lead_source_events",
        sa.Column("id", sa.Uuid(), nullable=False), sa.Column("developer_id", sa.Uuid(), nullable=False),
        sa.Column("source", sa.String(40), nullable=False), sa.Column("external_event_id", sa.String(160), nullable=False),
        sa.Column("request_hash", sa.String(64), nullable=False), sa.Column("lead_id", sa.Uuid(), nullable=True),
        sa.Column("status", sa.String(32), nullable=False), sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("developer_id", "source", "external_event_id"),
        sa.ForeignKeyConstraint(["developer_id"], ["developer_config.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["lead_id"], ["leads.id"], ondelete="SET NULL"))
    for column in ("developer_id", "source", "lead_id", "status"):
        op.create_index(op.f(f"ix_lead_source_events_{column}"), "lead_source_events", [column])


def downgrade() -> None:
    op.drop_table("lead_source_events")
