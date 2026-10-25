"""index inbound sender for throttling

Revision ID: 429c08c219a2
Revises: e785b437efe8
Create Date: 2026-10-25 20:37:15.251726
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '429c08c219a2'
down_revision: Union[str, None] = 'e785b437efe8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('inbound_events', sa.Column('sender_id', sa.String(length=40), nullable=True))
    op.execute(
        sa.text(
            """
            UPDATE inbound_events AS event
            SET sender_id = customer.sender_id
            FROM conversations AS conversation
            JOIN customers AS customer ON customer.id = conversation.customer_id
            WHERE event.conversation_id = conversation.id
            """
        )
    )
    op.execute(
        sa.text(
            "UPDATE inbound_events SET sender_id = 'legacy:' || CAST(id AS varchar) WHERE sender_id IS NULL"
        )
    )
    op.alter_column('inbound_events', 'sender_id', nullable=False)
    op.create_index(op.f('ix_inbound_events_sender_id'), 'inbound_events', ['sender_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_inbound_events_sender_id'), table_name='inbound_events')
    op.drop_column('inbound_events', 'sender_id')

