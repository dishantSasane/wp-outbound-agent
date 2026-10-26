"""Purge messages past their retention_expires_at (30-day default, see models.Message).

Run on a schedule (daily cron). Deletes only Message rows; it never touches
leads, appointments, consent or audit records, which are retained per
docs/11-OPERATIONS-AND-SECURITY.md's structured-data exception.
"""
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.database import engine
from app.models import Message, utc_now


def purge_expired_messages() -> int:
    with Session(engine) as db:
        result = db.execute(delete(Message).where(Message.retention_expires_at <= utc_now()))
        db.commit()
        return result.rowcount or 0


if __name__ == "__main__":
    print(f"Purged {purge_expired_messages()} expired message(s).")
