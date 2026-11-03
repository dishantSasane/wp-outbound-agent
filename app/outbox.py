"""Outbound message delivery worker.

app/conversation.py and app/sales.py write OutboxMessage rows with
status="ACCEPTED" but never call a transport — this is the missing piece
that actually dispatches them. Run on a schedule (e.g. every minute) via
app/outbox_cli.py, same pattern as app/alerts_cli.py / app/retention_cli.py.

Stays a safe no-op when the relevant transport isn't configured, same
convention as alerts.smtp_configured() — never claims delivery that didn't
happen.
"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.alerts import record_alert
from app.models import Conversation, Customer, Message, OutboxMessage, utc_now
from app.transports import MetaCloudTransport

TRANSPORTS = {"META_CLOUD": MetaCloudTransport()}


def deliver_pending_outbox(db: Session, batch_size: int = 100) -> int:
    """Send and mark every ACCEPTED outbox row for a configured transport. Returns count sent."""
    sent = 0
    for transport_name, transport in TRANSPORTS.items():
        if not transport.is_configured:
            continue
        pending = db.scalars(
            select(OutboxMessage)
            .where(OutboxMessage.transport == transport_name, OutboxMessage.status == "ACCEPTED")
            .order_by(OutboxMessage.created_at)
            .limit(batch_size)
        ).all()
        for row in pending:
            message = db.get(Message, row.message_id)
            conversation = db.get(Conversation, row.conversation_id)
            customer = db.get(Customer, conversation.customer_id) if conversation else None
            if message is None or customer is None:
                row.status = "FAILED"
                record_alert(db, row.developer_id, "OUTBOX_DELIVERY_FAILED", "CRITICAL",
                             f"Outbox message {row.id} references a missing conversation/customer")
                db.commit()
                continue
            try:
                result = transport.send_text(customer.sender_id, message.content)
            except Exception as exc:
                row.status = "FAILED"
                message.delivery_status = "FAILED"
                record_alert(db, row.developer_id, "OUTBOX_DELIVERY_FAILED", "CRITICAL",
                             f"Outbox message {row.id} failed to send via {transport_name}: {exc}")
                db.commit()
                continue
            row.status = "DELIVERED"
            row.provider_message_id = result.provider_message_id
            message.delivery_status = "DELIVERED"
            db.commit()
            sent += 1
    return sent
