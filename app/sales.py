from __future__ import annotations

import re
import uuid
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Header, Query, Request
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import and_, or_, select, update
from sqlalchemy.orm import Session

from app.alerts import record_alert
from app.auth import current_user, require_roles
from app.database import get_db
from app.errors import APIError
from app.models import (Appointment, AuditEvent, ConsentRecord, Conversation, Customer, Lead,
                        Message, OutboxMessage, Project, ScheduledFollowup, User, utc_now)

router = APIRouter(prefix="/api/v1", tags=["sales-operations"])
SALES_ROLES = ("DEVELOPER_ADMIN", "SALES_MANAGER", "SALES_ADVISOR")


class AdvisorMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1, max_length=2000)
    expected_version: int = Field(alias="expectedVersion", ge=1)


class AppointmentCreate(BaseModel):
    lead_id: uuid.UUID = Field(alias="leadId")
    project_id: uuid.UUID = Field(alias="projectId")
    assigned_user_id: uuid.UUID = Field(alias="assignedUserId")
    starts_at: datetime = Field(alias="startsAt")
    ends_at: datetime = Field(alias="endsAt")

    @model_validator(mode="after")
    def valid_window(self):
        if self.ends_at <= self.starts_at or self.ends_at - self.starts_at > timedelta(hours=4):
            raise ValueError("appointment window is invalid")
        return self


class AppointmentStatus(BaseModel):
    status: str = Field(pattern="^(CONFIRMED|CANCELLED|COMPLETED|NO_SHOW)$")
    expected_version: int = Field(alias="expectedVersion", ge=1)


class FollowupCreate(BaseModel):
    customer_id: uuid.UUID = Field(alias="customerId")
    template_name: str = Field(alias="templateName", pattern=r"^[A-Za-z0-9_.-]{1,120}$")
    scheduled_at: datetime = Field(alias="scheduledAt")


@router.get("/conversations")
def conversations(request: Request, user: User = Depends(require_roles(*SALES_ROLES)), db: Session = Depends(get_db)):
    rows = db.execute(select(Conversation, Customer, Lead).join(Customer, Conversation.customer_id == Customer.id)
                      .join(Lead, Conversation.lead_id == Lead.id)
                      .where(Conversation.developer_id == user.developer_id).order_by(Conversation.updated_at.desc()).limit(100)).all()
    return {"data": [{"id": str(c.id), "senderId": customer.sender_id, "customerId": str(customer.id),
                      "leadId": str(lead.id), "source": lead.source,
                      "workflowState": c.workflow_state, "ownershipState": c.ownership_state,
                      "ownerUserId": str(c.owner_user_id) if c.owner_user_id else None, "version": c.version,
                      "preferences": lead.preferences} for c, customer, lead in rows], "requestId": request.state.request_id}


@router.get("/conversations/{conversation_id}/messages")
def conversation_messages(conversation_id: uuid.UUID, request: Request, user: User = Depends(require_roles(*SALES_ROLES)), db: Session = Depends(get_db)):
    conversation = db.scalar(select(Conversation).where(Conversation.id == conversation_id,
                                                         Conversation.developer_id == user.developer_id))
    if conversation is None:
        raise APIError(404, "CONVERSATION_NOT_FOUND", "Conversation was not found")
    messages = db.scalars(select(Message).where(Message.conversation_id == conversation.id).order_by(Message.sent_at).limit(200)).all()
    return {"data": [{"id": str(m.id), "direction": m.direction, "text": m.content,
                      "deliveryStatus": m.delivery_status, "sentAt": m.sent_at.isoformat()} for m in messages],
            "requestId": request.state.request_id}


@router.post("/conversations/{conversation_id}/messages", status_code=202)
def advisor_message(conversation_id: uuid.UUID, payload: AdvisorMessage, request: Request,
                    idempotency_key: str = Header(alias="Idempotency-Key", min_length=8, max_length=160),
                    user: User = Depends(require_roles(*SALES_ROLES)), db: Session = Depends(get_db)):
    if re.search(r"\b(discount|guaranteed return|special price)\b", payload.text, re.I):
        raise APIError(422, "COMMERCIAL_CLAIM_BLOCKED", "Unapproved commercial claims are blocked")
    existing = db.scalar(select(OutboxMessage).where(OutboxMessage.developer_id == user.developer_id,
                                                      OutboxMessage.idempotency_key == idempotency_key))
    if existing:
        return {"data": {"messageId": str(existing.message_id), "replayed": True}, "requestId": request.state.request_id}
    conversation = db.scalar(select(Conversation).where(Conversation.id == conversation_id,
                                                         Conversation.developer_id == user.developer_id))
    if conversation is None:
        raise APIError(404, "CONVERSATION_NOT_FOUND", "Conversation was not found")
    if conversation.version != payload.expected_version:
        raise APIError(409, "VERSION_CONFLICT", "Conversation changed; refresh and retry")
    if conversation.ownership_state != "HUMAN_ACTIVE" or conversation.owner_user_id != user.id:
        raise APIError(409, "HUMAN_OWNERSHIP_REQUIRED", "Claim the conversation before replying")
    message = Message(developer_id=user.developer_id, conversation_id=conversation.id, direction="OUTBOUND",
                      content=payload.text, delivery_status="ACCEPTED", request_id=request.state.request_id,
                      retention_expires_at=utc_now() + timedelta(days=30))
    db.add(message); db.flush()
    db.add(OutboxMessage(developer_id=user.developer_id, conversation_id=conversation.id, message_id=message.id,
                         idempotency_key=idempotency_key, transport=conversation.channel, status="ACCEPTED", origin="ADVISOR"))
    conversation.version += 1
    db.commit()
    return {"data": {"messageId": str(message.id), "conversationVersion": conversation.version,
                     "deliveryStatus": "ACCEPTED", "replayed": False}, "requestId": request.state.request_id}


@router.post("/appointments", status_code=201)
def create_appointment(payload: AppointmentCreate, request: Request, user: User = Depends(require_roles(*SALES_ROLES)), db: Session = Depends(get_db)):
    lead = db.scalar(select(Lead).where(Lead.id == payload.lead_id, Lead.developer_id == user.developer_id))
    project = db.scalar(select(Project).where(Project.id == payload.project_id, Project.developer_id == user.developer_id))
    assigned = db.scalar(select(User).where(User.id == payload.assigned_user_id, User.developer_id == user.developer_id))
    if not lead or not project or not assigned:
        raise APIError(404, "APPOINTMENT_RESOURCE_NOT_FOUND", "Lead, project, or representative was not found")
    overlap = db.scalar(select(Appointment.id).where(Appointment.developer_id == user.developer_id,
                                                     Appointment.assigned_user_id == assigned.id,
                                                     Appointment.status.in_(["PENDING_CONFIRMATION", "CONFIRMED"]),
                                                     Appointment.starts_at < payload.ends_at,
                                                     Appointment.ends_at > payload.starts_at))
    if overlap:
        raise APIError(409, "APPOINTMENT_CONFLICT", "Representative already has an overlapping appointment")
    item = Appointment(developer_id=user.developer_id, lead_id=lead.id, project_id=project.id,
                       assigned_user_id=assigned.id, starts_at=payload.starts_at, ends_at=payload.ends_at)
    db.add(item); db.commit()
    return {"data": {"id": str(item.id), "status": item.status, "version": item.version,
                     "syncStatus": item.sync_status}, "requestId": request.state.request_id}


@router.get("/appointments")
def list_appointments(request: Request, user: User = Depends(require_roles(*SALES_ROLES)), db: Session = Depends(get_db)):
    items = db.scalars(select(Appointment).where(Appointment.developer_id == user.developer_id)
                       .order_by(Appointment.starts_at).limit(100)).all()
    return {"data": [{"id": str(item.id), "leadId": str(item.lead_id), "projectId": str(item.project_id),
                      "assignedUserId": str(item.assigned_user_id), "startsAt": item.starts_at.isoformat(),
                      "endsAt": item.ends_at.isoformat(), "status": item.status, "version": item.version,
                      "syncStatus": item.sync_status} for item in items], "requestId": request.state.request_id}


@router.patch("/appointments/{appointment_id}")
def update_appointment(appointment_id: uuid.UUID, payload: AppointmentStatus, request: Request,
                       user: User = Depends(require_roles(*SALES_ROLES)), db: Session = Depends(get_db)):
    if payload.status == 'CONFIRMED' and 'SALES_ADVISOR' not in {role.name for role in user.roles}:
        raise APIError(403, 'FORBIDDEN', 'Only a sales advisor can confirm a visit')
    row = db.execute(update(Appointment).where(Appointment.id == appointment_id,
                                               Appointment.developer_id == user.developer_id,
                                               Appointment.version == payload.expected_version)
                     .values(status=payload.status, version=Appointment.version + 1)
                     .returning(Appointment.version)).first()
    if row is None:
        if db.scalar(select(Appointment.id).where(Appointment.id == appointment_id,
                                                  Appointment.developer_id == user.developer_id)):
            raise APIError(409, "VERSION_CONFLICT", "Appointment changed; refresh and retry")
        raise APIError(404, "APPOINTMENT_NOT_FOUND", "Appointment was not found")
    db.commit()
    return {"data": {"id": str(appointment_id), "status": payload.status, "version": row.version},
            "requestId": request.state.request_id}


@router.post("/followups", status_code=201)
def create_followup(payload: FollowupCreate, request: Request,
                    idempotency_key: str = Header(alias="Idempotency-Key", min_length=8, max_length=160),
                    user: User = Depends(require_roles(*SALES_ROLES)), db: Session = Depends(get_db)):
    customer = db.scalar(select(Customer).where(Customer.id == payload.customer_id,
                                                 Customer.developer_id == user.developer_id))
    if customer is None:
        raise APIError(404, "CUSTOMER_NOT_FOUND", "Customer was not found")
    consent = db.scalar(select(ConsentRecord).where(ConsentRecord.customer_id == customer.id,
                                                     ConsentRecord.channel == "WHATSAPP")
                        .order_by(ConsentRecord.recorded_at.desc()).limit(1))
    conversation = db.scalar(select(Conversation).where(Conversation.customer_id == customer.id))
    allowed = consent is not None and consent.status == "ACTIVE" and (conversation is None or conversation.ownership_state != "CLOSED")
    status = "SCHEDULED" if allowed else "BLOCKED_OPT_OUT"
    existing = db.scalar(select(ScheduledFollowup).where(ScheduledFollowup.developer_id == user.developer_id,
                                                         ScheduledFollowup.idempotency_key == idempotency_key))
    if existing:
        return {"data": {"id": str(existing.id), "status": existing.status, "replayed": True}, "requestId": request.state.request_id}
    item = ScheduledFollowup(developer_id=user.developer_id, customer_id=customer.id,
                             template_name=payload.template_name, scheduled_at=payload.scheduled_at,
                             status=status, idempotency_key=idempotency_key, created_by_user_id=user.id)
    db.add(item)
    if status == "BLOCKED_OPT_OUT":
        record_alert(db, user.developer_id, "FOLLOWUP_BLOCKED_OPT_OUT", "WARNING",
                     f"Follow-up '{payload.template_name}' suppressed: no active WhatsApp consent")
    db.commit()
    return {"data": {"id": str(item.id), "status": item.status, "replayed": False}, "requestId": request.state.request_id}


@router.get("/followups")
def list_followups(request: Request, user: User = Depends(require_roles(*SALES_ROLES)), db: Session = Depends(get_db)):
    items = db.scalars(select(ScheduledFollowup).where(ScheduledFollowup.developer_id == user.developer_id)
                       .order_by(ScheduledFollowup.scheduled_at.desc()).limit(100)).all()
    return {"data": [{"id": str(item.id), "customerId": str(item.customer_id),
                      "templateName": item.template_name, "scheduledAt": item.scheduled_at.isoformat(),
                      "status": item.status} for item in items], "requestId": request.state.request_id}


@router.get('/visit-requests')
def visit_requests(user: User = Depends(require_roles(*SALES_ROLES)), db: Session = Depends(get_db)):
    from app.models import VisitRequest
    rows = db.scalars(select(VisitRequest).where(VisitRequest.developer_id == user.developer_id).order_by(VisitRequest.created_at.desc()).limit(100))
    return {'data': [{'id': str(row.id), 'conversationId': str(row.conversation_id),
                     'note': row.customer_note, 'status': row.status} for row in rows]}


class VisitConfirmation(BaseModel):
    project_id: uuid.UUID = Field(alias='projectId')
    starts_at: datetime = Field(alias='startsAt')
    ends_at: datetime = Field(alias='endsAt')


@router.post('/visit-requests/{request_id}/confirm')
def confirm_visit(request_id: uuid.UUID, payload: VisitConfirmation,
                  user: User = Depends(require_roles('SALES_ADVISOR')), db: Session = Depends(get_db)):
    from app.models import VisitRequest
    row = db.scalar(select(VisitRequest).where(VisitRequest.id == request_id,
                    VisitRequest.developer_id == user.developer_id).with_for_update())
    if row is None:
        raise APIError(404, 'NOT_FOUND', 'Visit request not found')
    if row.appointment_id:
        return {'data': {'appointmentId': str(row.appointment_id), 'status': row.status}}
    conversation = db.get(Conversation, row.conversation_id)
    if conversation.ownership_state != 'HUMAN_ACTIVE' or conversation.owner_user_id != user.id:
        raise APIError(409, 'HUMAN_OWNERSHIP_REQUIRED', 'Claim this conversation first')
    if payload.starts_at.tzinfo is None or payload.ends_at.tzinfo is None or payload.starts_at <= utc_now() or not timedelta(0) < payload.ends_at - payload.starts_at <= timedelta(hours=4):
        raise APIError(422, 'INVALID_WINDOW', 'Provide a future timezone-aware visit window of at most four hours')
    project = db.scalar(select(Project).where(Project.id == payload.project_id, Project.developer_id == user.developer_id, Project.publish_status == 'PUBLISHED'))
    if not project:
        raise APIError(404, 'NOT_FOUND', 'Published project not found')
    # Serialize availability checks for this advisor.
    db.scalar(select(User.id).where(User.id == user.id).with_for_update())
    if db.scalar(select(Appointment.id).where(Appointment.assigned_user_id == user.id,
            Appointment.status.in_(['CONFIRMED', 'PENDING_CONFIRMATION']),
            Appointment.starts_at < payload.ends_at, Appointment.ends_at > payload.starts_at)):
        raise APIError(409, 'APPOINTMENT_CONFLICT', 'Advisor has an overlapping visit')
    item = Appointment(developer_id=user.developer_id, lead_id=conversation.lead_id,
                       project_id=project.id, assigned_user_id=user.id, starts_at=payload.starts_at,
                       ends_at=payload.ends_at, status='CONFIRMED')
    db.add(item); db.flush()
    row.appointment_id = item.id; row.status = 'CONFIRMED'
    db.add(AuditEvent(developer_id=user.developer_id, actor_user_id=user.id, action='VISIT_CONFIRMED',
                     subject_type='VISIT_REQUEST', subject_id=str(row.id), request_id=str(row.id)))
    db.commit()
    return {'data': {'appointmentId': str(item.id), 'status': row.status}}
