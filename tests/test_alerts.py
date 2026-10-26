from unittest.mock import MagicMock, patch

from sqlalchemy.orm import Session

from app.alerts import deliver_pending_alerts, record_alert, smtp_configured
from app.config import settings
from app.database import engine
from app.models import DeveloperConfig, OperationalAlert


def _developer_id():
    with Session(engine) as db:
        return db.query(DeveloperConfig).first().id


def test_smtp_not_configured_is_a_safe_noop(client, admin_headers):
    assert smtp_configured() is False
    with Session(engine) as db:
        record_alert(db, _developer_id(), "TEST", "WARNING", "unit test alert")
        db.commit()
        sent = deliver_pending_alerts(db)
    assert sent == 0
    with Session(engine) as db:
        alert = db.query(OperationalAlert).one()
        assert alert.delivered_at is None


def test_configured_smtp_delivers_and_marks_alert(client, admin_headers, monkeypatch):
    monkeypatch.setattr(settings, "alert_smtp_host", "smtp.example.test")
    monkeypatch.setattr(settings, "alert_email_from", "alerts@example.test")
    monkeypatch.setattr(settings, "alert_email_to", "ops@example.test")

    with Session(engine) as db:
        record_alert(db, _developer_id(), "TEST", "WARNING", "unit test alert")
        db.commit()

    smtp_instance = MagicMock()
    smtp_instance.__enter__.return_value = smtp_instance
    with patch("app.alerts.smtplib.SMTP", return_value=smtp_instance) as smtp_cls:
        with Session(engine) as db:
            sent = deliver_pending_alerts(db)

    assert sent == 1
    smtp_cls.assert_called_once()
    smtp_instance.send_message.assert_called_once()
    with Session(engine) as db:
        alert = db.query(OperationalAlert).one()
        assert alert.delivered_at is not None
