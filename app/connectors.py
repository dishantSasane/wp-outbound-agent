from __future__ import annotations

import hashlib
import hmac
import re
import uuid

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import require_roles
from app.config import settings
from app.database import get_db
from app.errors import APIError
from app.models import ConsentRecord, Customer, DeveloperConfig, Lead, LeadSourceEvent, User

router = APIRouter(prefix="/api/v1/lead-sources", tags=["lead-sources"])
PHONE = re.compile(r"^\+[1-9][0-9]{7,14}$")


class LeadPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    event_id: str = Field(alias="eventId", min_length=1, max_length=160)
    phone: str
    name: str | None = Field(default=None, max_length=160)
    has_whatsapp_opt_in: bool = Field(alias="hasWhatsAppOptIn")
    consent_provenance: str = Field(alias="consentProvenance", min_length=3, max_length=160)
    preferences: dict = Field(default_factory=dict)


def _ingest(db: Session, developer_id: uuid.UUID, source: str, payload: LeadPayload, request_hash: str) -> tuple[LeadSourceEvent, bool]:
    if not PHONE.fullmatch(payload.phone):
        raise APIError(422, "INVALID_PHONE", "Phone must use E.164 format")
    existing = db.scalar(select(LeadSourceEvent).where(LeadSourceEvent.developer_id == developer_id,
                                                       LeadSourceEvent.source == source,
                                                       LeadSourceEvent.external_event_id == payload.event_id))
    if existing:
        if existing.request_hash != request_hash:
            raise APIError(422, "IDEMPOTENCY_MISMATCH", "Event ID was reused with a different payload")
        return existing, True
    customer = db.scalar(select(Customer).where(Customer.developer_id == developer_id,
                                                 Customer.sender_id == payload.phone))
    if customer is None:
        customer = Customer(developer_id=developer_id, sender_id=payload.phone)
        db.add(customer)
        db.flush()
    lead = db.scalar(select(Lead).where(Lead.customer_id == customer.id))
    if lead is None:
        lead = Lead(developer_id=developer_id, customer_id=customer.id, source=source,
                    preferences={**payload.preferences, **({"name": payload.name} if payload.name else {})})
        db.add(lead)
        db.flush()
    consent = ConsentRecord(developer_id=developer_id, customer_id=customer.id, channel="WHATSAPP",
                            purpose="PROPERTY_ENQUIRY", status="ACTIVE" if payload.has_whatsapp_opt_in else "ABSENT",
                            provenance=payload.consent_provenance)
    event = LeadSourceEvent(developer_id=developer_id, source=source, external_event_id=payload.event_id,
                            request_hash=request_hash, lead_id=lead.id, status="ACCEPTED")
    db.add_all([consent, event])
    db.commit()
    return event, False


@router.post("/website/events", status_code=202)
async def website_event(request: Request, db: Session = Depends(get_db)):
    if not settings.website_webhook_secret:
        raise APIError(503, "CONNECTOR_NOT_CONFIGURED", "Website connector is not configured")
    raw = await request.body()
    supplied = request.headers.get("X-Breakpoint-Signature", "")
    expected = hmac.new(settings.website_webhook_secret.encode(), raw, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(supplied, expected):
        raise APIError(401, "INVALID_SIGNATURE", "Webhook signature is invalid")
    try:
        payload = LeadPayload.model_validate_json(raw)
    except Exception as exc:
        raise APIError(422, "INVALID_LEAD_EVENT", "Lead event payload is invalid") from exc
    developer = db.scalar(select(DeveloperConfig).where(DeveloperConfig.slug == settings.tenant_slug))
    canonical = payload.model_dump_json(by_alias=True, exclude_none=True).encode()
    event, replayed = _ingest(db, developer.id, "WEBSITE", payload, hashlib.sha256(canonical).hexdigest())
    return {"data": {"eventId": str(event.id), "status": event.status, "replayed": replayed},
            "requestId": request.state.request_id}


@router.post("/{source}/fixture-events", status_code=202)
def fixture_event(source: str, payload: LeadPayload, request: Request,
                  user: User = Depends(require_roles("DEVELOPER_ADMIN")), db: Session = Depends(get_db)):
    normalized = source.upper().replace("-", "_")
    if settings.environment not in {"local", "test", "provider_sandbox"} or normalized not in {"GOOGLE_SHEETS", "META_LEAD_ADS"}:
        raise APIError(404, "NOT_FOUND", "Resource was not found")
    raw = payload.model_dump_json(by_alias=True, exclude_none=True).encode()
    event, replayed = _ingest(db, user.developer_id, normalized, payload, hashlib.sha256(raw).hexdigest())
    return {"data": {"eventId": str(event.id), "status": event.status, "replayed": replayed},
            "requestId": request.state.request_id}
