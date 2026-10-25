from sqlalchemy import select
from sqlalchemy.orm import Session

from app.conversation import validate_outgoing
from app.database import engine
from app.auth import hash_token
from app.models import ConsentRecord, DeveloperConfig, InboundEvent


def test_outgoing_validator_rejects_unapproved_price_claim():
    decision = validate_outgoing(
        "This home has a special price of ₹1.25 Cr.",
        validator_decision="ALLOW_GENERATED",
        authorized_price=None,
    )

    assert decision == "BLOCK_UNAPPROVED_COMMERCIAL_CLAIM"


def test_outgoing_validator_accepts_exact_approved_catalog_price():
    decision = validate_outgoing(
        "Aster Heights has a 2 BHK starting at ₹1.82 Cr.",
        validator_decision="ALLOW_APPROVED_CATALOG",
        authorized_price="₹1.82 Cr",
    )

    assert decision == "ALLOW_APPROVED_CATALOG"


def test_opt_out_is_recorded_with_simulator_provenance(client, admin_headers):
    response = client.post(
        "/api/v1/assistant/simulator/messages",
        headers={**admin_headers, "Idempotency-Key": "opt-out-1"},
        json={
            "senderId": "+919999000003",
            "eventId": "opt-out-1",
            "text": "STOP",
        },
    )

    assert response.status_code == 202
    assert response.json()["data"]["ownershipState"] == "CLOSED"
    with Session(engine) as db:
        consent = db.scalar(select(ConsentRecord))
        assert consent.status == "REVOKED"
        assert consent.channel == "WHATSAPP"
        assert consent.provenance == "SIMULATOR_INBOUND_STOP"

    blocked = client.post(
        "/api/v1/assistant/simulator/messages",
        headers={**admin_headers, "Idempotency-Key": "after-opt-out"},
        json={
            "senderId": "+919999000003",
            "eventId": "after-opt-out",
            "text": "Send more details",
        },
    )
    assert blocked.status_code == 202
    assert blocked.json()["data"]["reply"] is None
    assert blocked.json()["data"]["deliveryStatus"] == "BLOCKED_OPT_OUT"


def test_stale_price_in_user_text_never_overrides_catalog(client, admin_headers):
    response = client.post(
        "/api/v1/assistant/simulator/messages",
        headers={**admin_headers, "Idempotency-Key": "stale-price"},
        json={
            "senderId": "+919999000004",
            "eventId": "stale-price",
            "text": "I want a 2 BHK in Powai under 2 crore. An old brochure says 1.25 crore.",
        },
    )

    assert response.status_code == 202
    assert "₹1.82 Cr" in response.json()["data"]["reply"]
    assert "1.25" not in response.json()["data"]["reply"]


def test_same_idempotency_key_with_different_content_is_rejected(client, admin_headers):
    headers = {**admin_headers, "Idempotency-Key": "reused-key"}
    first = client.post(
        "/api/v1/assistant/simulator/messages",
        headers=headers,
        json={"senderId": "+919999000005", "eventId": "reused-key", "text": "Hello"},
    )
    second = client.post(
        "/api/v1/assistant/simulator/messages",
        headers=headers,
        json={"senderId": "+919999000005", "eventId": "reused-key", "text": "Different"},
    )

    assert first.status_code == 202
    assert second.status_code == 422
    assert second.json()["error"]["code"] == "IDEMPOTENCY_KEY_REUSED"


def test_incomplete_existing_event_returns_conflict(client, admin_headers):
    with Session(engine) as db:
        developer = db.scalar(select(DeveloperConfig).where(DeveloperConfig.slug == "aster-living"))
        db.add(
            InboundEvent(
                developer_id=developer.id,
                transport="SIMULATOR",
                provider_event_id="still-running",
                sender_id="+919999000006",
                request_hash=hash_token('{"senderId": "+919999000006", "text": "Hello"}'),
            )
        )
        db.commit()

    response = client.post(
        "/api/v1/assistant/simulator/messages",
        headers={**admin_headers, "Idempotency-Key": "still-running"},
        json={"senderId": "+919999000006", "eventId": "still-running", "text": "Hello"},
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "IDEMPOTENCY_IN_PROGRESS"


def test_per_sender_rate_limit_is_enforced(client, admin_headers, monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "simulator_messages_per_minute", 1)
    first = client.post(
        "/api/v1/assistant/simulator/messages",
        headers={**admin_headers, "Idempotency-Key": "rate-1"},
        json={"senderId": "+919999000007", "eventId": "rate-1", "text": "Hello"},
    )
    second = client.post(
        "/api/v1/assistant/simulator/messages",
        headers={**admin_headers, "Idempotency-Key": "rate-2"},
        json={"senderId": "+919999000007", "eventId": "rate-2", "text": "Hello again"},
    )

    assert first.status_code == 202
    assert second.status_code == 429
    assert second.json()["error"]["code"] == "RATE_LIMITED"

