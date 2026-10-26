import hashlib
import hmac
import json

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import engine
from app.models import ConsentRecord, Customer, Lead, LeadSourceEvent


def _payload(event_id="web-1", opt_in=True):
    return {
        "eventId": event_id,
        "phone": "+919876543210",
        "name": "Aarav Shah",
        "hasWhatsAppOptIn": opt_in,
        "consentProvenance": "website checkbox v1",
        "preferences": {"location": "Powai"},
    }


def test_website_connector_verifies_signature_deduplicates_and_records_consent(client, monkeypatch):
    monkeypatch.setattr(settings, "website_webhook_secret", "test-webhook-secret")
    raw = json.dumps(_payload(), separators=(",", ":")).encode()
    signature = hmac.new(b"test-webhook-secret", raw, hashlib.sha256).hexdigest()

    first = client.post("/api/v1/lead-sources/website/events", content=raw,
                        headers={"Content-Type": "application/json", "X-Breakpoint-Signature": signature})
    replay = client.post("/api/v1/lead-sources/website/events", content=raw,
                         headers={"Content-Type": "application/json", "X-Breakpoint-Signature": signature})

    assert first.status_code == 202
    assert replay.status_code == 202
    assert replay.json()["data"]["replayed"] is True
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(Customer)) == 1
        assert db.scalar(select(func.count()).select_from(Lead)) == 1
        assert db.scalar(select(func.count()).select_from(LeadSourceEvent)) == 1
        assert db.scalar(select(ConsentRecord.status)) == "ACTIVE"


def test_website_connector_rejects_bad_signature(client, monkeypatch):
    monkeypatch.setattr(settings, "website_webhook_secret", "test-webhook-secret")
    response = client.post("/api/v1/lead-sources/website/events", json=_payload(),
                           headers={"X-Breakpoint-Signature": "bad"})
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "INVALID_SIGNATURE"


def test_google_fixture_has_no_outreach_consent_without_opt_in(client, admin_headers):
    response = client.post("/api/v1/lead-sources/google-sheets/fixture-events",
                           json=_payload("sheet-row-1", opt_in=False), headers=admin_headers)
    assert response.status_code == 202
    with Session(engine) as db:
        assert db.scalar(select(ConsentRecord.status)) == "ABSENT"
