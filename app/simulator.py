from typing import Annotated

from fastapi import APIRouter, Depends, Header, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.auth import require_roles
from app.config import settings
from app.conversation import process_simulator_message
from app.database import get_db
from app.errors import APIError
from app.models import User


router = APIRouter(prefix="/api/v1/assistant/simulator", tags=["simulator"])


class SimulatorMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    senderId: str = Field(pattern=r"^\+[1-9]\d{7,14}$")
    eventId: str = Field(min_length=1, max_length=120, pattern=r"^[A-Za-z0-9._:-]+$")
    text: str = Field(min_length=1, max_length=2000)


@router.post("/messages", status_code=202)
def send_simulator_message(
    body: SimulatorMessage,
    request: Request,
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=120)],
    simulator_failure: Annotated[
        str | None, Header(alias="X-Simulator-Failure", pattern=r"^before_reply$")
    ] = None,
    user: User = Depends(require_roles("DEVELOPER_ADMIN")),
    db: Session = Depends(get_db),
):
    if settings.environment not in {"local", "test"}:
        raise APIError(404, "NOT_FOUND", "Resource not found")
    if idempotency_key != body.eventId:
        raise APIError(422, "IDEMPOTENCY_MISMATCH", "Idempotency key must match eventId")
    try:
        payload, duplicate = process_simulator_message(
            db,
            user.developer_id,
            body.senderId,
            body.eventId,
            body.text,
            request.state.request_id,
            simulator_failure,
        )
    except RuntimeError as exc:
        db.rollback()
        if str(exc) == "SIMULATED_FAILURE":
            raise APIError(503, "SIMULATED_FAILURE", "Injected simulator failure") from exc
        raise
    except ValueError as exc:
        if str(exc) == "IDEMPOTENCY_PAYLOAD_MISMATCH":
            raise APIError(422, "IDEMPOTENCY_KEY_REUSED", "Idempotency key was reused with different content") from exc
        if str(exc) == "IDEMPOTENCY_IN_PROGRESS":
            raise APIError(409, "IDEMPOTENCY_IN_PROGRESS", "The original request is still processing") from exc
        if str(exc) == "RATE_LIMITED":
            raise APIError(429, "RATE_LIMITED", "Too many simulator messages; retry later") from exc
        raise
    return JSONResponse(
        {"data": payload, "requestId": request.state.request_id},
        status_code=200 if duplicate else 202,
    )
