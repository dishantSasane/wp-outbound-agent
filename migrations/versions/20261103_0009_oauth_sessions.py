"""add google OAuth subject pinning and revocable user sessions

Revision ID: 20261103_0009
Revises: 20261027_0008
"""
import sqlalchemy as sa
from alembic import op

revision = "20261103_0009"
down_revision = "20261027_0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column("users", "token_hash", existing_type=sa.String(64), nullable=True)
    op.add_column("users", sa.Column("google_subject", sa.String(255), nullable=True))
    op.create_unique_constraint("uq_users_google_subject", "users", ["google_subject"])
    op.create_table(
        "user_sessions",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("token_hash", sa.String(64), nullable=False, unique=True, index=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_table("user_sessions")
    op.drop_constraint("uq_users_google_subject", "users", type_="unique")
    op.drop_column("users", "google_subject")
    op.alter_column("users", "token_hash", existing_type=sa.String(64), nullable=False)
