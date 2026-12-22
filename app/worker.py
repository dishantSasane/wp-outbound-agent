"""Durable receipt worker. Run with python -m app.worker; no network on receipt."""
from sqlalchemy import select, text
from sqlalchemy.orm import Session
from app.models import WebhookReceipt
from app.conversation import process_simulator_message, request_fingerprint


def persist_receipt(db, developer_id, event_id, sender, content):
    from sqlalchemy.dialects.postgresql import insert
    from app.errors import APIError
    fingerprint = request_fingerprint(sender, content)
    values = dict(developer_id=developer_id, provider_event_id=event_id,
                  sender_id=sender, content=content, request_hash=fingerprint)
    if db.bind.dialect.name == 'postgresql':
        inserted = db.execute(insert(WebhookReceipt).values(**values).on_conflict_do_nothing().returning(WebhookReceipt.id)).scalar()
    else:
        inserted = None
        if not db.scalar(select(WebhookReceipt).where(WebhookReceipt.developer_id == developer_id, WebhookReceipt.provider_event_id == event_id)):
            row = WebhookReceipt(**values); db.add(row); db.flush(); inserted = row.id
    row = db.scalar(select(WebhookReceipt).where(WebhookReceipt.developer_id == developer_id, WebhookReceipt.provider_event_id == event_id))
    if row.request_hash != fingerprint:
        raise APIError(422, 'IDEMPOTENCY_MISMATCH', 'Event ID reused with different content')
    return row, inserted is None


def process_receipts(db: Session, batch_size=100):
    ids = db.scalars(select(WebhookReceipt.id).where(WebhookReceipt.status == 'PENDING').order_by(WebhookReceipt.received_at).limit(batch_size)).all()
    for receipt_id in ids:
        row = db.get(WebhookReceipt, receipt_id)
        try:
            # Transaction-scoped lock also covers initial customer creation.
            if db.bind.dialect.name == 'postgresql':
                db.execute(text('SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))'), {'key': f'{row.developer_id}:{row.sender_id}'})
            db.refresh(row)
            if row.status != 'PENDING':
                db.rollback(); continue
            process_simulator_message(db, row.developer_id, row.sender_id, row.provider_event_id,
                                      row.content, str(row.id), transport='META_CLOUD')
            row.status = 'PROCESSED'
            db.commit()
        except Exception:
            db.rollback()
            row = db.get(WebhookReceipt, receipt_id)
            row.attempts += 1
            if row.attempts >= 3:
                row.status = 'FAILED'
            db.commit()


if __name__ == '__main__':
    from app.database import engine
    from app.outbox import deliver_pending_outbox
    with Session(engine) as db:
        process_receipts(db)
        deliver_pending_outbox(db)
