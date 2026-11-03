"""Dispatch pending outbound WhatsApp messages. Run on a schedule (e.g. every minute).

No-ops safely when no transport is configured (see outbox.TRANSPORTS).
"""
from sqlalchemy.orm import Session

from app.database import engine
from app.outbox import deliver_pending_outbox


if __name__ == "__main__":
    with Session(engine) as db:
        print(f"Delivered {deliver_pending_outbox(db)} outbound message(s).")
