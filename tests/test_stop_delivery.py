import uuid
from unittest.mock import Mock

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import outbox
from app.conversation import process_simulator_message
from app.database import engine
from app.models import ConsentRecord, Conversation, OutboxMessage, User
from app.transports import DeliveryAcceptance


def send(db, text, event):
    user = db.scalar(select(User).where(User.email == 'admin@aster-living.test'))
    return process_simulator_message(db, user.developer_id, '+919999000099', event, text, event, transport='META_CLOUD')[0]


@pytest.mark.parametrize('state', ['BOT_ACTIVE', 'HUMAN_PENDING', 'HUMAN_ACTIVE'])
def test_stop_precedes_ownership_and_discount(state):
    with Session(engine) as db:
        first = send(db, 'Hello', 'first')
        conversation = db.get(Conversation, uuid.UUID(first['conversationId']))
        conversation.ownership_state = state
        db.commit()
        result = send(db, 'STOP sending discount offers', 'stop')
        assert result['intent'] == 'OPT_OUT'
        assert conversation.ownership_state == 'CLOSED'
        assert db.scalar(select(ConsentRecord).order_by(ConsentRecord.recorded_at.desc())).status == 'REVOKED'


@pytest.mark.parametrize('state', ['HUMAN_PENDING', 'HUMAN_ACTIVE'])
def test_handoff_pauses_generation(state):
    with Session(engine) as db:
        first = send(db, 'Hello', 'first')
        conversation = db.get(Conversation, uuid.UUID(first['conversationId']))
        conversation.ownership_state = state
        db.commit()
        assert send(db, 'Powai', 'next')['reply'] is None


@pytest.mark.parametrize('change', ['stop', 'HUMAN_PENDING', 'HUMAN_ACTIVE', 'revoked'])
def test_queue_rechecks_current_policy(monkeypatch, change):
    transport = Mock(is_configured=True)
    transport.send_text.return_value = DeliveryAcceptance('mock-id', 'ACCEPTED')
    monkeypatch.setattr(outbox, 'TRANSPORTS', {'META_CLOUD': transport})
    with Session(engine) as db:
        first = send(db, 'Hello', 'first')
        conversation = db.get(Conversation, uuid.UUID(first['conversationId']))
        if change == 'stop':
            send(db, 'STOP', 'stop')
        elif change == 'revoked':
            db.add(ConsentRecord(developer_id=conversation.developer_id, customer_id=conversation.customer_id,
                                 channel='WHATSAPP', purpose='PROPERTY_ENQUIRY', status='REVOKED', provenance='test'))
            db.commit()
        else:
            conversation.ownership_state = change
            db.commit()
        outbox.deliver_pending_outbox(db)
        row = db.scalar(select(OutboxMessage).where(OutboxMessage.message_id == uuid.UUID(first['messageId'])))
        assert row.status.startswith('BLOCKED_')
        assert transport.send_text.call_count == (1 if change == 'stop' else 0)
        if change == 'stop':
            assert transport.send_text.call_args.args[1] == 'You have been opted out of further messages.'


def test_dispatch_refreshes_cached_ownership(monkeypatch):
    transport = Mock(is_configured=True)
    monkeypatch.setattr(outbox, 'TRANSPORTS', {'META_CLOUD': transport})
    with Session(engine, expire_on_commit=False) as worker:
        first = send(worker, 'Hello', 'first')
        conversation = worker.get(Conversation, uuid.UUID(first['conversationId']))
        with Session(engine) as operator:
            current = operator.get(Conversation, conversation.id)
            current.ownership_state = 'HUMAN_ACTIVE'
            operator.commit()
        assert conversation.ownership_state == 'BOT_ACTIVE'
        assert outbox.deliver_pending_outbox(worker) == 0
        transport.send_text.assert_not_called()


def test_advisor_reply_remains_deliverable_during_takeover(monkeypatch):
    transport = Mock(is_configured=True)
    transport.send_text.return_value = DeliveryAcceptance('mock-id', 'ACCEPTED')
    monkeypatch.setattr(outbox, 'TRANSPORTS', {'META_CLOUD': transport})
    with Session(engine) as db:
        first = send(db, 'Hello', 'first')
        conversation = db.get(Conversation, uuid.UUID(first['conversationId']))
        conversation.ownership_state = 'HUMAN_ACTIVE'
        row = db.scalar(select(OutboxMessage))
        row.origin = 'ADVISOR'
        db.commit()
        assert outbox.deliver_pending_outbox(db) == 1
        transport.send_text.assert_called_once()
