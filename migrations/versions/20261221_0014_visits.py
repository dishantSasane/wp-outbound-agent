"""Advisor-confirmed visit requests."""
from alembic import op
import sqlalchemy as sa
revision = '20261221_0014'
down_revision = '20261221_0013'
branch_labels = depends_on = None

def upgrade():
    op.create_table('visit_requests',
        sa.Column('id', sa.Uuid(), primary_key=True),
        sa.Column('developer_id', sa.Uuid(), sa.ForeignKey('developer_config.id'), nullable=False),
        sa.Column('conversation_id', sa.Uuid(), sa.ForeignKey('conversations.id'), nullable=False),
        sa.Column('customer_note', sa.Text(), nullable=False),
        sa.Column('status', sa.String(24), nullable=False),
        sa.Column('appointment_id', sa.Uuid(), sa.ForeignKey('appointments.id')),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False))

def downgrade():
    op.drop_table('visit_requests')
