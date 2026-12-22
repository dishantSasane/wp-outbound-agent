"""Durable webhook receipts."""
from alembic import op
import sqlalchemy as sa
revision = '20261221_0013'
down_revision = '20261221_0012'
branch_labels = depends_on = None

def upgrade():
    op.create_table('webhook_receipts',
        sa.Column('id', sa.Uuid(), primary_key=True),
        sa.Column('developer_id', sa.Uuid(), sa.ForeignKey('developer_config.id'), nullable=False),
        sa.Column('provider_event_id', sa.String(120), nullable=False),
        sa.Column('sender_id', sa.String(40), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('request_hash', sa.String(64), nullable=False),
        sa.Column('status', sa.String(24), nullable=False),
        sa.Column('attempts', sa.Integer(), nullable=False),
        sa.Column('received_at', sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint('developer_id', 'provider_event_id'))
    op.create_index('ix_webhook_receipts_status', 'webhook_receipts', ['status'])

def downgrade():
    op.drop_table('webhook_receipts')
