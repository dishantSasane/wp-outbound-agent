from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import engine
from app.models import Customer, Lead, OperationalAlert, Project, User, utc_now


def _conversation(client, headers):
    response = client.post("/api/v1/assistant/simulator/messages", headers={**headers, "Idempotency-Key": "sales-setup-1"}, json={
        "senderId": "+919111111111", "eventId": "sales-setup-1", "text": "Powai 2 BHK under 2 crore"
    })
    return response.json()["data"]


def test_advisor_reply_requires_claim_and_replays_idempotently(client, admin_headers):
    conversation = _conversation(client, admin_headers)
    conversation_id = conversation["conversationId"]
    payload = {"text": "I can help arrange your visit.", "expectedVersion": conversation["conversationVersion"]}
    denied = client.post(f"/api/v1/conversations/{conversation_id}/messages", headers={**admin_headers, "Idempotency-Key": "reply-intent-1"}, json=payload)
    assert denied.status_code == 409

    claimed = client.post(f"/api/v1/conversations/{conversation_id}/claim", headers=admin_headers,
                          json={"expectedVersion": conversation["conversationVersion"]})
    payload["expectedVersion"] = claimed.json()["data"]["version"]
    first = client.post(f"/api/v1/conversations/{conversation_id}/messages",
                        headers={**admin_headers, "Idempotency-Key": "reply-intent-1"}, json=payload)
    replay = client.post(f"/api/v1/conversations/{conversation_id}/messages",
                         headers={**admin_headers, "Idempotency-Key": "reply-intent-1"}, json=payload)
    assert first.status_code == 202
    assert replay.status_code == 202
    assert replay.json()["data"]["replayed"] is True
    assert replay.json()["data"]["messageId"] == first.json()["data"]["messageId"]


def test_manual_appointment_rejects_overlap_and_stale_update(client, admin_headers):
    _conversation(client, admin_headers)
    with Session(engine) as db:
        lead_id = str(db.scalar(select(Lead.id)))
        project_id = str(db.scalar(select(Project.id)))
        user_id = str(db.scalar(select(User.id).where(User.email == "admin@aster-living.test")))
    start = utc_now() + timedelta(days=2)
    body = {"leadId": lead_id, "projectId": project_id, "assignedUserId": user_id,
            "startsAt": start.isoformat(), "endsAt": (start + timedelta(hours=1)).isoformat()}
    created = client.post("/api/v1/appointments", headers=admin_headers, json=body)
    assert created.status_code == 201
    assert created.json()["data"]["status"] == "PENDING_CONFIRMATION"
    assert created.json()["data"]["syncStatus"] == "NOT_CONNECTED"
    assert client.post("/api/v1/appointments", headers=admin_headers, json=body).status_code == 409

    appointment_id = created.json()["data"]["id"]
    confirmed = client.patch(f"/api/v1/appointments/{appointment_id}", headers={"Authorization": "Bearer test-advisor-token"},
                             json={"status": "CONFIRMED", "expectedVersion": 1})
    assert confirmed.status_code == 200
    stale = client.patch(f"/api/v1/appointments/{appointment_id}", headers=admin_headers,
                         json={"status": "CANCELLED", "expectedVersion": 1})
    assert stale.status_code == 409


def test_followup_is_blocked_without_active_consent(client, admin_headers):
    _conversation(client, admin_headers)
    with Session(engine) as db:
        customer_id = str(db.scalar(select(Customer.id)))
    response = client.post("/api/v1/followups", headers={**admin_headers, "Idempotency-Key": "followup-intent-1"},
                           json={"customerId": customer_id, "templateName": "visit_reminder_v1",
                                 "scheduledAt": (utc_now() + timedelta(days=1)).isoformat()})
    assert response.status_code == 201
    assert response.json()["data"]["status"] == "BLOCKED_OPT_OUT"
    with Session(engine) as db:
        alert = db.scalar(select(OperationalAlert))
        assert alert is not None
        assert alert.category == "FOLLOWUP_BLOCKED_OPT_OUT"
        assert alert.status == "OPEN"
