import uuid

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.auth import require_roles
from app.database import get_db
from app.errors import APIError
from app.models import AuditEvent, Conversation, User


router = APIRouter(prefix="/api/v1/conversations", tags=["conversations"])


class OwnershipChange(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expectedVersion: int = Field(ge=1)


def conflict_or_not_found(db: Session, developer_id: uuid.UUID, conversation_id: uuid.UUID):
    current = db.scalar(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.developer_id == developer_id,
        )
    )
    if current is None:
        raise APIError(404, "CONVERSATION_NOT_FOUND", "Conversation was not found")
    raise APIError(
        409,
        "VERSION_CONFLICT",
        "Conversation ownership changed; refresh and retry",
        {"currentVersion": current.version, "ownershipState": current.ownership_state},
    )


def ownership_response(conversation_id: uuid.UUID, ownership_state: str, version: int):
    return {
        "conversationId": str(conversation_id),
        "ownershipState": ownership_state,
        "version": version,
    }


@router.post("/{conversation_id}/claim")
def claim_conversation(
    conversation_id: uuid.UUID,
    body: OwnershipChange,
    request: Request,
    user: User = Depends(
        require_roles("SALES_ADVISOR", "SALES_MANAGER", "DEVELOPER_ADMIN")
    ),
    db: Session = Depends(get_db),
):
    row = db.execute(
        update(Conversation)
        .where(
            Conversation.id == conversation_id,
            Conversation.developer_id == user.developer_id,
            Conversation.version == body.expectedVersion,
            Conversation.ownership_state.in_(["BOT_ACTIVE", "HUMAN_PENDING"]),
            Conversation.owner_user_id.is_(None),
        )
        .values(
            ownership_state="HUMAN_ACTIVE",
            owner_user_id=user.id,
            version=Conversation.version + 1,
        )
        .returning(Conversation.version)
    ).first()
    if row is None:
        conflict_or_not_found(db, user.developer_id, conversation_id)
    db.add(
        AuditEvent(
            developer_id=user.developer_id,
            actor_user_id=user.id,
            action="CONVERSATION_CLAIMED",
            subject_type="CONVERSATION",
            subject_id=str(conversation_id),
            request_id=request.state.request_id,
        )
    )
    db.commit()
    return {
        "data": ownership_response(conversation_id, "HUMAN_ACTIVE", row.version),
        "requestId": request.state.request_id,
    }


@router.post("/{conversation_id}/release")
def release_conversation(
    conversation_id: uuid.UUID,
    body: OwnershipChange,
    request: Request,
    user: User = Depends(
        require_roles("SALES_ADVISOR", "SALES_MANAGER", "DEVELOPER_ADMIN")
    ),
    db: Session = Depends(get_db),
):
    row = db.execute(
        update(Conversation)
        .where(
            Conversation.id == conversation_id,
            Conversation.developer_id == user.developer_id,
            Conversation.version == body.expectedVersion,
            Conversation.ownership_state == "HUMAN_ACTIVE",
            Conversation.owner_user_id == user.id,
        )
        .values(
            ownership_state="BOT_ACTIVE",
            owner_user_id=None,
            version=Conversation.version + 1,
        )
        .returning(Conversation.version)
    ).first()
    if row is None:
        conflict_or_not_found(db, user.developer_id, conversation_id)
    db.add(
        AuditEvent(
            developer_id=user.developer_id,
            actor_user_id=user.id,
            action="CONVERSATION_RELEASED",
            subject_type="CONVERSATION",
            subject_id=str(conversation_id),
            request_id=request.state.request_id,
        )
    )
    db.commit()
    return {
        "data": ownership_response(conversation_id, "BOT_ACTIVE", row.version),
        "requestId": request.state.request_id,
    }
