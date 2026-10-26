"""add sales operations

Revision ID: 20261025_0006
Revises: 20261025_0005
"""
from alembic import op
import sqlalchemy as sa

revision = "20261025_0006"
down_revision = "20261025_0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("appointments",
        sa.Column("id", sa.Uuid(), nullable=False), sa.Column("developer_id", sa.Uuid(), nullable=False),
        sa.Column("lead_id", sa.Uuid(), nullable=False), sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("assigned_user_id", sa.Uuid(), nullable=False), sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=False), sa.Column("status", sa.String(40), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False), sa.Column("provider_event_id", sa.String(160), nullable=True),
        sa.Column("sync_status", sa.String(40), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"), sa.ForeignKeyConstraint(["developer_id"], ["developer_config.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["lead_id"], ["leads.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["assigned_user_id"], ["users.id"], ondelete="RESTRICT"))
    for column in ("developer_id", "lead_id", "project_id", "assigned_user_id", "starts_at", "status"):
        op.create_index(op.f(f"ix_appointments_{column}"), "appointments", [column])
    op.create_table("scheduled_followups",
        sa.Column("id", sa.Uuid(), nullable=False), sa.Column("developer_id", sa.Uuid(), nullable=False),
        sa.Column("customer_id", sa.Uuid(), nullable=False), sa.Column("template_name", sa.String(120), nullable=False),
        sa.Column("scheduled_at", sa.DateTime(timezone=True), nullable=False), sa.Column("status", sa.String(40), nullable=False),
        sa.Column("idempotency_key", sa.String(160), nullable=False), sa.Column("created_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("developer_id", "idempotency_key"),
        sa.ForeignKeyConstraint(["developer_id"], ["developer_config.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["customer_id"], ["customers.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"))
    for column in ("developer_id", "customer_id", "scheduled_at", "status"):
        op.create_index(op.f(f"ix_scheduled_followups_{column}"), "scheduled_followups", [column])
    op.create_table("operational_alerts",
        sa.Column("id", sa.Uuid(), nullable=False), sa.Column("developer_id", sa.Uuid(), nullable=False),
        sa.Column("category", sa.String(80), nullable=False), sa.Column("severity", sa.String(24), nullable=False),
        sa.Column("summary", sa.String(240), nullable=False), sa.Column("status", sa.String(32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["developer_id"], ["developer_config.id"], ondelete="CASCADE"))
    for column in ("developer_id", "category", "severity", "status"):
        op.create_index(op.f(f"ix_operational_alerts_{column}"), "operational_alerts", [column])


def downgrade() -> None:
    op.drop_table("operational_alerts")
    op.drop_table("scheduled_followups")
    op.drop_table("appointments")
