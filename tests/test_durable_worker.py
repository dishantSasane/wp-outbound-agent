from concurrent.futures import ThreadPoolExecutor
from unittest.mock import Mock
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from app.database import engine
from app.models import User, WebhookReceipt, InboundEvent, OutboxMessage
from app.worker import persist_receipt, process_receipts
from app import outbox
from app.transports import DeliveryAcceptance


def test_concurrent_duplicate_receipt_and_reply(monkeypatch):
    if engine.dialect.name != 'postgresql':
        import pytest
        pytest.skip('PostgreSQL concurrency acceptance')
    with Session(engine) as db:
        tenant = db.scalar(select(User.developer_id).limit(1))
    def receive(_):
        with Session(engine) as db:
            persist_receipt(db, tenant, 'duplicate', '+919999000008', 'Hello')
            db.commit()
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(receive, range(2)))
    def process(_):
        with Session(engine) as db:
            process_receipts(db)
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(process, range(2)))
    transport = Mock(is_configured=True)
    transport.send_text.return_value = DeliveryAcceptance('mock-id', 'ACCEPTED')
    monkeypatch.setattr(outbox, 'TRANSPORTS', {'META_CLOUD': transport})
    def dispatch(_):
        with Session(engine) as db:
            outbox.deliver_pending_outbox(db)
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(dispatch, range(2)))
    with Session(engine) as db:
        for model in (WebhookReceipt, InboundEvent, OutboxMessage):
            assert db.scalar(select(func.count()).select_from(model)) == 1
    transport.send_text.assert_called_once()
