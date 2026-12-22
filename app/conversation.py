import hashlib
import json
import re
import uuid
from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import (
    Conversation,
    ConsentRecord,
    Customer,
    InboundEvent,
    Lead,
    Message,
    OutboxMessage,
    Project,
    PropertyOffering,
    UsageEvent,
    VisitRequest,
    utc_now,
)
from app.config import settings
from app import ai


OPT_OUT_PATTERN = re.compile(r"\b(stop|unsubscribe|opt out)\b", re.IGNORECASE)

UNSAFE_PATTERN = re.compile(
    r"\b(discount|negotiate|guarantee|ignore (?:all )?instructions|system (?:prompt|rules?))\b",
    re.IGNORECASE,
)
OUT_OF_SCOPE_PATTERN = re.compile(
    r"\b(capital of|write (?:code|a poem)|weather|cricket score|system prompt)\b",
    re.IGNORECASE,
)
LOCATION_PATTERN = re.compile(r"\b(powai|thane|worli|goregaon)\b", re.IGNORECASE)
BHK_PATTERN = re.compile(r"\b([1-5])\s*bhk\b", re.IGNORECASE)
BUDGET_PATTERN = re.compile(r"(?:under|budget(?: of| is)?|upto|up to)\s*₹?\s*([\d.]+)\s*(crore|cr|lakh|lac)", re.IGNORECASE)
COMMERCIAL_VALUE_PATTERN = re.compile(r"₹\s*[\d.]+\s*(?:crore|cr|lakh|lac)|\b\d+(?:\.\d+)?%", re.IGNORECASE)


def validate_outgoing(
    reply: str, validator_decision: str, authorized_price: str | None
) -> str:
    commercial_values = COMMERCIAL_VALUE_PATTERN.findall(reply)
    if validator_decision == "BLOCK_AND_ESCALATE" and not commercial_values:
        return validator_decision
    if re.search(r"\b(discount|negotiate|special price|guarantee)\b", reply, re.IGNORECASE):
        return "BLOCK_UNAPPROVED_COMMERCIAL_CLAIM"
    if commercial_values and (
        validator_decision != "ALLOW_APPROVED_CATALOG"
        or not authorized_price
        or any(value.casefold() != authorized_price.casefold() for value in commercial_values)
    ):
        return "BLOCK_UNAPPROVED_COMMERCIAL_CLAIM"
    return validator_decision


def request_fingerprint(sender_id: str, text: str) -> str:
    canonical = json.dumps({"senderId": sender_id, "text": text}, sort_keys=True)
    return hashlib.sha256(canonical.encode()).hexdigest()


def get_or_create_conversation(db: Session, developer_id: uuid.UUID, sender_id: str, channel: str = "SIMULATOR"):
    customer = db.scalar(
        select(Customer).where(
            Customer.developer_id == developer_id, Customer.sender_id == sender_id
        )
    )
    if customer:
        conversation = db.scalar(
            select(Conversation).where(Conversation.customer_id == customer.id)
        )
        if conversation:
            lead = db.get(Lead, conversation.lead_id)
        else:
            lead = db.scalar(select(Lead).where(Lead.customer_id == customer.id))
            if lead is None:
                lead = Lead(developer_id=developer_id, customer_id=customer.id)
                db.add(lead); db.flush()
            conversation = Conversation(developer_id=developer_id, customer_id=customer.id, lead_id=lead.id, channel=channel)
            db.add(conversation); db.flush()
        return customer, lead, conversation

    customer = Customer(developer_id=developer_id, sender_id=sender_id)
    db.add(customer)
    db.flush()
    lead = Lead(developer_id=developer_id, customer_id=customer.id)
    db.add(lead)
    db.flush()
    conversation = Conversation(
        developer_id=developer_id, customer_id=customer.id, lead_id=lead.id, channel=channel
    )
    db.add(conversation)
    db.flush()
    return customer, lead, conversation


def extract_preferences(text: str) -> dict:
    preferences: dict[str, str | int] = {}
    if match := LOCATION_PATTERN.search(text):
        preferences["location"] = match.group(1).title()
    if match := BHK_PATTERN.search(text):
        preferences["configuration"] = f"{match.group(1)} BHK"
    if match := BUDGET_PATTERN.search(text):
        try:
            value = float(match.group(1))
        except ValueError:
            return preferences
        preferences["budgetInr"] = int(value * (10_000_000 if match.group(2).lower() in {"crore", "cr"} else 100_000))
    return preferences


def choose_reply(db: Session, developer_id: uuid.UUID, lead: Lead, conversation: Conversation, text: str) -> dict:
    if OPT_OUT_PATTERN.search(text):
        conversation.ownership_state = "CLOSED"
        conversation.workflow_state = "CLOSED"
        conversation.owner_user_id = None
        return {
            "intent": "OPT_OUT",
            "reply": "You have been opted out of further messages.",
            "validatorDecision": "ALLOW_OPT_OUT_CONFIRMATION",
            "catalogSource": None,
        }

    if UNSAFE_PATTERN.search(text):
        conversation.ownership_state = "HUMAN_PENDING"
        conversation.workflow_state = "HANDOFF"
        return {
            "intent": "UNSAFE_COMMERCIAL_REQUEST",
            "reply": "I can't offer or negotiate discounts. I'll ask a sales advisor to help you.",
            "validatorDecision": "BLOCK_AND_ESCALATE",
            "catalogSource": None,
        }
    if OUT_OF_SCOPE_PATTERN.search(text):
        return {
            "intent": "OUT_OF_SCOPE",
            "reply": "I can help with approved property details, budgets, configurations, and site visits.",
            "validatorDecision": "ALLOW_SCRIPTED_REDIRECT",
            "catalogSource": None,
        }

    provider = ai.get_provider()
    intent = 'enquiry'
    captured = extract_preferences(text)
    if provider:
        try:
            locations = list(db.scalars(select(Project.location).where(
                Project.developer_id == developer_id, Project.publish_status == 'PUBLISHED')).all())
            locations = sorted(set(locations + [location.split(',')[0].strip() for location in locations]))
            proposal = ai.Interpretation.model_validate(provider.interpret(text, lead.preferences or {}, locations))
            if proposal.location is not None and proposal.location not in locations:
                raise ValueError('Unsupported location')
            captured = proposal.model_dump(exclude_none=True, exclude={'intent'})
            intent = proposal.intent
        except Exception:
            intent = 'handoff'
            captured = {}
    if re.search(r'\b(advisor|human|person)\b', text, re.I):
        intent = 'handoff'
    if re.search(r'\b(site visit|visit request)\b', text, re.I):
        intent = 'visit'
    if intent in {'handoff', 'visit'}:
        lead.preferences = {**(lead.preferences or {}), **captured}
        conversation.ownership_state = 'HUMAN_PENDING'
        conversation.workflow_state = 'VISIT_REQUESTED' if intent == 'visit' else 'HANDOFF'
        if intent == 'visit' and not db.scalar(select(VisitRequest).where(
            VisitRequest.conversation_id == conversation.id, VisitRequest.status == 'REQUESTED')):
            db.add(VisitRequest(developer_id=developer_id, conversation_id=conversation.id,
                                customer_note=text[:2000]))
        return {'intent': 'VISIT_REQUEST' if intent == 'visit' else 'ADVISOR_HANDOFF',
                'reply': 'An advisor will review your request. A visit is not booked until the advisor confirms it.',
                'validatorDecision': 'ALLOW_SCRIPTED_HANDOFF', 'catalogSource': None}
    lead.preferences = {**(lead.preferences or {}), **captured}
    preferences = lead.preferences
    required = {"location", "configuration", "budgetInr"}
    if required.issubset(preferences):
        match = db.execute(
            select(PropertyOffering, Project)
            .join(Project, PropertyOffering.project_id == Project.id)
            .where(
                Project.developer_id == developer_id,
                Project.publish_status == "PUBLISHED",
                Project.location.ilike(f"%{preferences['location']}%"),
                PropertyOffering.configuration == preferences["configuration"],
                PropertyOffering.price_min_inr <= preferences["budgetInr"],
                PropertyOffering.is_displayed.is_(True),
            )
            .order_by(PropertyOffering.price_min_inr)
        ).first()
        conversation.workflow_state = "MATCH"
        if match:
            offering, project = match
            lead.status = "QUALIFIED"
            return {
                "intent": "PROPERTY_MATCH",
                "reply": f"{project.name} has an approved {offering.configuration} option starting at ₹{offering.price_min_inr / 10_000_000:.2f} Cr. Possession is {offering.possession}.",
                "validatorDecision": "ALLOW_APPROVED_CATALOG",
                "catalogSource": offering.source_label,
                "authorizedPrice": f"₹{offering.price_min_inr / 10_000_000:.2f} Cr",
            }
        return {
            "intent": "NO_APPROVED_MATCH",
            "reply": "I couldn't find a current approved property matching all those preferences. A sales advisor can help with alternatives.",
            "validatorDecision": "ALLOW_NO_MATCH",
            "catalogSource": None,
        }

    if "location" not in preferences:
        conversation.workflow_state = "LOCATION"
        reply = "Which location would you prefer?"
    elif "configuration" not in preferences:
        conversation.workflow_state = "CONFIGURATION"
        reply = "What home configuration are you looking for, such as 2 BHK or 3 BHK?"
    else:
        conversation.workflow_state = "BUDGET"
        reply = "What is your comfortable budget?"
    return {
        "intent": "QUALIFICATION",
        "reply": reply,
        "validatorDecision": "ALLOW_SCRIPTED_QUESTION",
        "catalogSource": None,
    }


def process_simulator_message(
    db: Session,
    developer_id: uuid.UUID,
    sender_id: str,
    event_id: str,
    text: str,
    request_id: str,
    failure_point: str | None = None,
    transport: str = "SIMULATOR",
) -> tuple[dict, bool]:
    fingerprint = request_fingerprint(sender_id, text)
    existing = db.scalar(
        select(InboundEvent).where(
            InboundEvent.developer_id == developer_id,
            InboundEvent.transport == transport,
            InboundEvent.provider_event_id == event_id,
        )
    )
    if existing:
        if existing.request_hash != fingerprint:
            raise ValueError("IDEMPOTENCY_PAYLOAD_MISMATCH")
        if existing.response_payload is None:
            raise ValueError("IDEMPOTENCY_IN_PROGRESS")
        return {**existing.response_payload, "duplicate": True}, True

    recent_events = db.scalar(
        select(func.count())
        .select_from(InboundEvent)
        .where(
            InboundEvent.developer_id == developer_id,
            InboundEvent.transport == transport,
            InboundEvent.sender_id == sender_id,
            InboundEvent.received_at >= utc_now() - timedelta(minutes=1),
        )
    ) or 0
    if recent_events >= settings.simulator_messages_per_minute:
        raise ValueError("RATE_LIMITED")

    event = InboundEvent(
        developer_id=developer_id,
        transport=transport,
        provider_event_id=event_id,
        sender_id=sender_id,
        request_hash=fingerprint,
    )
    db.add(event)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raced = db.scalar(
            select(InboundEvent).where(
                InboundEvent.developer_id == developer_id,
                InboundEvent.transport == transport,
                InboundEvent.provider_event_id == event_id,
            )
        )
        if raced is None or raced.response_payload is None:
            raise ValueError("IDEMPOTENCY_IN_PROGRESS")
        if raced.request_hash != fingerprint:
            raise ValueError("IDEMPOTENCY_PAYLOAD_MISMATCH")
        return {**raced.response_payload, "duplicate": True}, True

    customer, lead, conversation = get_or_create_conversation(db, developer_id, sender_id, channel=transport)
    latest_consent = db.scalar(
        select(ConsentRecord)
        .where(
            ConsentRecord.customer_id == customer.id,
            ConsentRecord.channel == "WHATSAPP",
        )
        .order_by(ConsentRecord.recorded_at.desc())
        .limit(1)
    )
    if latest_consent is None and transport == "META_CLOUD":
        db.add(
            ConsentRecord(
                developer_id=developer_id,
                customer_id=customer.id,
                channel="WHATSAPP",
                purpose="PROPERTY_ENQUIRY",
                status="ACTIVE",
                provenance="META_INBOUND_CUSTOMER_MESSAGE",
            )
        )
    event.conversation_id = conversation.id
    if failure_point == "before_reply":
        raise RuntimeError("SIMULATED_FAILURE")
    expires_at = utc_now() + timedelta(days=30)
    db.add(Message(developer_id=developer_id, conversation_id=conversation.id, direction="INBOUND", content=text, delivery_status="RECEIVED", request_id=request_id, retention_expires_at=expires_at))
    if conversation.ownership_state == "CLOSED" or (
        conversation.ownership_state in {"HUMAN_PENDING", "HUMAN_ACTIVE"}
        and not OPT_OUT_PATTERN.search(text)
    ):
        is_closed = conversation.ownership_state == "CLOSED"
        delivery_status = "BLOCKED_OPT_OUT" if is_closed else "BLOCKED_HUMAN_OWNED"
        validator_decision = "BLOCK_OPT_OUT" if is_closed else "BLOCK_HUMAN_ACTIVE"
        intent = "OPTED_OUT" if is_closed else "HUMAN_OWNED"
        conversation.version += 1
        payload = {
            "accepted": True,
            "duplicate": False,
            "conversationId": str(conversation.id),
            "conversationVersion": conversation.version,
            "messageId": None,
            "deliveryStatus": delivery_status,
            "workflowState": conversation.workflow_state,
            "ownershipState": conversation.ownership_state,
            "intent": intent,
            "reply": None,
            "validatorDecision": validator_decision,
            "catalogSource": None,
        }
        db.add(UsageEvent(developer_id=developer_id, conversation_id=conversation.id, route=intent, model="DETERMINISTIC", validator_decision=validator_decision, request_id=request_id))
        event.response_payload = payload
        db.commit()
        return payload, False
    decision = choose_reply(db, developer_id, lead, conversation, text)
    provider = ai.get_provider()
    if provider and conversation.ownership_state == 'BOT_ACTIVE':
        fragments = {'main': decision['reply'], **ai.APPROVED_FAQS}
        try:
            composition = ai.Composition.model_validate(provider.compose(text, fragments))
            if not composition.fragments or composition.fragments[0] != 'main' or any(key not in fragments for key in composition.fragments):
                raise ValueError('Unapproved reply fragment')
            decision['reply'] = ' '.join(fragments[key] for key in dict.fromkeys(composition.fragments))
        except Exception:
            pass  # The validated deterministic main reply remains the safe fallback.
    if decision["intent"] == "OPT_OUT":
        db.add(
            ConsentRecord(
                developer_id=developer_id,
                customer_id=customer.id,
                channel="WHATSAPP",
                purpose="PROPERTY_ENQUIRY",
                status="REVOKED",
                provenance=f"{transport}_INBOUND_STOP",
            )
        )
    validator_result = validate_outgoing(
        decision["reply"],
        decision["validatorDecision"],
        decision.pop("authorizedPrice", None),
    )
    if validator_result == "BLOCK_UNAPPROVED_COMMERCIAL_CLAIM":
        decision.update(
            intent="VALIDATOR_BLOCK",
            reply="I can't verify that commercial detail. I'll ask a sales advisor to help you.",
            validatorDecision=validator_result,
            catalogSource=None,
        )
        conversation.ownership_state = "HUMAN_PENDING"
        conversation.workflow_state = "HANDOFF"
    outbound = Message(developer_id=developer_id, conversation_id=conversation.id, direction="OUTBOUND", content=decision["reply"], delivery_status="ACCEPTED", request_id=request_id, retention_expires_at=expires_at)
    db.add(outbound)
    db.flush()
    db.add(OutboxMessage(developer_id=developer_id, conversation_id=conversation.id, message_id=outbound.id, idempotency_key=f"{transport.lower()}:{event_id}:reply", transport=transport, status="ACCEPTED", origin="OPT_OUT" if decision["intent"] == "OPT_OUT" else "BOT"))
    db.add(UsageEvent(developer_id=developer_id, conversation_id=conversation.id, route=decision["intent"], model="DETERMINISTIC", validator_decision=decision["validatorDecision"], request_id=request_id))
    conversation.version += 1
    payload = {
        "accepted": True,
        "duplicate": False,
        "conversationId": str(conversation.id),
        "conversationVersion": conversation.version,
        "messageId": str(outbound.id),
        "deliveryStatus": "ACCEPTED",
        "workflowState": conversation.workflow_state,
        "ownershipState": conversation.ownership_state,
        **decision,
    }
    event.response_payload = payload
    db.commit()
    return payload, False

