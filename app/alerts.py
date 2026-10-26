"""Operational alert email delivery.

Alerts are already persisted by app/sales.py and friends (OperationalAlert).
This adapter delivers undelivered OPEN alerts by email when SMTP settings
are configured. Without them, it stays a no-op rather than claiming delivery
(see docs/runbooks/PROVIDER_SETUP.md email-alerts blocker).
"""
import smtplib
from email.message import EmailMessage

from sqlalchemy import select
from sqlalchemy.orm import Session

import uuid

from app.config import settings
from app.models import OperationalAlert, utc_now


def record_alert(db: Session, developer_id: uuid.UUID, category: str, severity: str, summary: str) -> None:
    db.add(OperationalAlert(developer_id=developer_id, category=category, severity=severity, summary=summary))


def smtp_configured() -> bool:
    return bool(
        settings.alert_smtp_host and settings.alert_email_from and settings.alert_email_to
    )


def _send(summary: str, category: str, severity: str) -> None:
    message = EmailMessage()
    message["Subject"] = f"[{severity}] {category}"
    message["From"] = settings.alert_email_from
    message["To"] = settings.alert_email_to
    message.set_content(summary)
    with smtplib.SMTP(settings.alert_smtp_host, settings.alert_smtp_port, timeout=10) as client:
        client.starttls()
        if settings.alert_smtp_username:
            client.login(settings.alert_smtp_username, settings.alert_smtp_password or "")
        client.send_message(message)


def deliver_pending_alerts(db: Session) -> int:
    """Send and mark delivered every OPEN alert without delivered_at. Returns count sent."""
    if not smtp_configured():
        return 0
    pending = db.scalars(
        select(OperationalAlert).where(
            OperationalAlert.status == "OPEN", OperationalAlert.delivered_at.is_(None)
        )
    ).all()
    sent = 0
    for alert in pending:
        _send(alert.summary, alert.category, alert.severity)
        alert.delivered_at = utc_now()
        sent += 1
    if sent:
        db.commit()
    return sent
