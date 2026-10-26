from datetime import timedelta

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.database import engine
from app.models import Message, utc_now
from app.retention_cli import purge_expired_messages
from test_simulator import send_simulator_message


def test_purge_expired_messages_removes_only_past_retention(client, admin_headers):
    send_simulator_message(client, admin_headers, "I want a 2 BHK in Powai", event_id="retain-1")

    with Session(engine) as db:
        assert db.query(Message).count() >= 1
        db.execute(update(Message).values(retention_expires_at=utc_now() - timedelta(days=1)))
        db.commit()

    purged = purge_expired_messages()

    assert purged >= 1
    with Session(engine) as db:
        assert db.query(Message).count() == 0


def test_purge_expired_messages_keeps_future_retention(client, admin_headers):
    send_simulator_message(client, admin_headers, "I want a 2 BHK in Powai", event_id="retain-2")

    purged = purge_expired_messages()

    assert purged == 0
    with Session(engine) as db:
        assert db.query(Message).count() >= 1
