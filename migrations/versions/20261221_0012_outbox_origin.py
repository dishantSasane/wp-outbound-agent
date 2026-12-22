"""Record outbound origin for dispatch policy; legacy rows fail closed as bot replies."""
from alembic import op
import sqlalchemy as sa

revision = '20261221_0012'
down_revision = '20261103_0011'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('outbox_messages', sa.Column('origin', sa.String(16), nullable=False, server_default='BOT'))


def downgrade():
    op.drop_column('outbox_messages', 'origin')
