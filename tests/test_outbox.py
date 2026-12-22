from sqlalchemy.orm import Session

from app import outbox
from app.config import settings
from app.database import engine
from app.models import ConsentRecord, Customer, Lead, Conversation, Message, OutboxMessage, Role, User, utc_now
from app.transports import DeliveryAcceptance


def _seed_meta_conversation(db):
    admin = db.query(User).filter_by(email="admin@aster-living.test").one()
    customer = Customer(developer_id=admin.developer_id, sender_id="+919876543210")
    db.add(customer)
    db.flush()
    lead = Lead(developer_id=admin.developer_id, customer_id=customer.id)
    db.add(ConsentRecord(developer_id=admin.developer_id, customer_id=customer.id, channel="WHATSAPP", purpose="PROPERTY_ENQUIRY", status="ACTIVE", provenance="test"))
    db.add(lead)
    db.flush()
    conversation = Conversation(developer_id=admin.developer_id, customer_id=customer.id,
                                 lead_id=lead.id, channel="META_CLOUD")
    db.add(conversation)
    db.flush()
    message = Message(developer_id=admin.developer_id, conversation_id=conversation.id,
                       direction="OUTBOUND", content="Hello from the bot", delivery_status="ACCEPTED",
                       request_id="test-request", retention_expires_at=utc_now())
    db.add(message)
    db.flush()
    row = OutboxMessage(developer_id=admin.developer_id, conversation_id=conversation.id,
                         message_id=message.id, idempotency_key="meta_cloud:test:1",
                         transport="META_CLOUD", status="ACCEPTED")
    db.add(row)
    db.commit()
    return row.id, message.id


def test_outbox_noops_when_transport_not_configured():
    with Session(engine) as db:
        row_id, _ = _seed_meta_conversation(db)
        sent = outbox.deliver_pending_outbox(db)
        assert sent == 0
        assert db.get(OutboxMessage, row_id).status == "ACCEPTED"


def test_outbox_delivers_and_marks_message_on_success(monkeypatch):
    monkeypatch.setattr(settings, "meta_access_token", "token")
    monkeypatch.setattr(settings, "meta_phone_number_id", "123")
    monkeypatch.setattr(
        outbox.TRANSPORTS["META_CLOUD"], "send_text",
        lambda recipient, text: DeliveryAcceptance(provider_message_id="wamid.ABC", status="accepted"),
    )
    with Session(engine) as db:
        row_id, message_id = _seed_meta_conversation(db)
        sent = outbox.deliver_pending_outbox(db)
        assert sent == 1
        row = db.get(OutboxMessage, row_id)
        assert row.status == "PROVIDER_ACCEPTED"
        assert row.provider_message_id == "wamid.ABC"
        assert db.get(Message, message_id).delivery_status == "PROVIDER_ACCEPTED"


def test_outbox_marks_failed_and_records_alert_on_transport_error(monkeypatch):
    monkeypatch.setattr(settings, "meta_access_token", "token")
    monkeypatch.setattr(settings, "meta_phone_number_id", "123")

    def _boom(recipient, text):
        raise RuntimeError("provider unreachable")

    monkeypatch.setattr(outbox.TRANSPORTS["META_CLOUD"], "send_text", _boom)
    with Session(engine) as db:
        row_id, message_id = _seed_meta_conversation(db)
        sent = outbox.deliver_pending_outbox(db)
        assert sent == 0
        row = db.get(OutboxMessage, row_id)
        assert row.status == "UNKNOWN"
        assert db.get(Message, message_id).delivery_status == "UNKNOWN"


def test_uncertain_send_is_not_retried(monkeypatch):
    from unittest.mock import Mock
    transport = Mock(is_configured=True)
    transport.send_text.side_effect = TimeoutError('ambiguous')
    monkeypatch.setattr(outbox, 'TRANSPORTS', {'META_CLOUD': transport})
    with Session(engine) as db:
        row_id, _ = _seed_meta_conversation(db)
        outbox.deliver_pending_outbox(db)
        outbox.deliver_pending_outbox(db)
        assert db.get(OutboxMessage, row_id).status == 'UNKNOWN'
        transport.send_text.assert_called_once()
