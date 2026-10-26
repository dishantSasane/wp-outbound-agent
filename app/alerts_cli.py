"""Dispatch pending operational alerts by email. Run on a schedule (e.g. every 5 minutes).

No-ops safely when SMTP settings are not configured (see alerts.smtp_configured).
"""
from sqlalchemy.orm import Session

from app.alerts import deliver_pending_alerts, smtp_configured
from app.database import engine


if __name__ == "__main__":
    if not smtp_configured():
        print("SMTP alert delivery is not configured; no alerts were sent.")
    else:
        with Session(engine) as db:
            print(f"Delivered {deliver_pending_alerts(db)} alert(s).")
