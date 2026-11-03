import hashlib
import hmac
from collections.abc import Callable

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.errors import APIError
from app.config import settings
from app.models import DeveloperConfig, User, UserSession, utc_now


bearer = HTTPBearer(auto_error=False)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    cookie_token = request.cookies.get("breakpoint_session")
    supplied_token = (
        credentials.credentials
        if credentials is not None and credentials.scheme.lower() == "bearer"
        else cookie_token
    )
    if not supplied_token:
        raise APIError(401, "AUTHENTICATION_REQUIRED", "Authentication is required")
    supplied_hash = hash_token(supplied_token)

    # OAuth-issued session: random, expiring, individually revocable (checked first;
    # falls through to the static-token path below for dev-login/API bearer tokens).
    session = db.scalar(
        select(UserSession).where(
            UserSession.token_hash == supplied_hash,
            UserSession.revoked_at.is_(None),
            UserSession.expires_at > utc_now(),
        )
    )
    if session is not None:
        user = session.user
        if user.status != "ACTIVE":
            raise APIError(403, "ACCOUNT_INACTIVE", "Account access is inactive")
        request.state.user = user
        request.state.session = session
        return user

    user = db.scalar(
        select(User)
        .join(DeveloperConfig, User.developer_id == DeveloperConfig.id)
        .where(
            User.token_hash == supplied_hash,
            DeveloperConfig.slug == settings.tenant_slug,
        )
    )
    if user is None or not user.token_hash or not hmac.compare_digest(user.token_hash, supplied_hash):
        raise APIError(401, "INVALID_CREDENTIALS", "Credentials are invalid")
    if user.status != "ACTIVE":
        raise APIError(403, "ACCOUNT_INACTIVE", "Account access is inactive")
    request.state.user = user
    return user


def require_roles(*allowed: str) -> Callable:
    def dependency(user: User = Depends(current_user)) -> User:
        if not {role.name for role in user.roles}.intersection(allowed):
            raise APIError(403, "FORBIDDEN", "You do not have permission for this action")
        return user

    return dependency

