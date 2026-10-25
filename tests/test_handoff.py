from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import engine
from app.models import AuditEvent, Message, OutboxMessage


def start_conversation(client, admin_headers, event_id="handoff-start"):
    response = client.post(
        "/api/v1/assistant/simulator/messages",
        headers={**admin_headers, "Idempotency-Key": event_id},
        json={
            "senderId": "+919999000002",
            "eventId": event_id,
            "text": "Hello",
        },
    )
    assert response.status_code == 202
    return response.json()["data"]


def test_advisor_claim_uses_optimistic_version_and_writes_audit(client, admin_headers):
    conversation = start_conversation(client, admin_headers)
    response = client.post(
        f"/api/v1/conversations/{conversation['conversationId']}/claim",
        headers={"Authorization": "Bearer test-advisor-token", "X-Request-ID": "claim-1"},
        json={"expectedVersion": conversation["conversationVersion"]},
    )

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["ownershipState"] == "HUMAN_ACTIVE"
    assert data["version"] == conversation["conversationVersion"] + 1
    with Session(engine) as db:
        event = db.scalar(select(AuditEvent).where(AuditEvent.action == "CONVERSATION_CLAIMED"))
        assert event.request_id == "claim-1"


def test_stale_claim_is_rejected_with_current_version(client, admin_headers):
    conversation = start_conversation(client, admin_headers)
    headers = {"Authorization": "Bearer test-advisor-token"}
    first = client.post(
        f"/api/v1/conversations/{conversation['conversationId']}/claim",
        headers=headers,
        json={"expectedVersion": conversation["conversationVersion"]},
    )
    stale = client.post(
        f"/api/v1/conversations/{conversation['conversationId']}/claim",
        headers=headers,
        json={"expectedVersion": conversation["conversationVersion"]},
    )

    assert first.status_code == 200
    assert stale.status_code == 409
    assert stale.json()["error"]["code"] == "VERSION_CONFLICT"


def test_bot_reply_is_blocked_while_human_owns_conversation(client, admin_headers):
    conversation = start_conversation(client, admin_headers)
    client.post(
        f"/api/v1/conversations/{conversation['conversationId']}/claim",
        headers={"Authorization": "Bearer test-advisor-token"},
        json={"expectedVersion": conversation["conversationVersion"]},
    )
    response = client.post(
        "/api/v1/assistant/simulator/messages",
        headers={**admin_headers, "Idempotency-Key": "during-human"},
        json={
            "senderId": "+919999000002",
            "eventId": "during-human",
            "text": "I need a 2 BHK in Powai under 2 crore",
        },
    )

    assert response.status_code == 202
    data = response.json()["data"]
    assert data["reply"] is None
    assert data["deliveryStatus"] == "BLOCKED_HUMAN_OWNED"
    assert data["validatorDecision"] == "BLOCK_HUMAN_ACTIVE"
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(Message)) == 3
        assert db.scalar(select(func.count()).select_from(OutboxMessage)) == 1


def test_owner_can_release_conversation_to_assistant(client, admin_headers):
    conversation = start_conversation(client, admin_headers)
    headers = {"Authorization": "Bearer test-advisor-token"}
    claimed = client.post(
        f"/api/v1/conversations/{conversation['conversationId']}/claim",
        headers=headers,
        json={"expectedVersion": conversation["conversationVersion"]},
    ).json()["data"]
    released = client.post(
        f"/api/v1/conversations/{conversation['conversationId']}/release",
        headers=headers,
        json={"expectedVersion": claimed["version"]},
    )

    assert released.status_code == 200
    assert released.json()["data"]["ownershipState"] == "BOT_ACTIVE"
    assert released.json()["data"]["version"] == claimed["version"] + 1

