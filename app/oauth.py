"""Google OAuth login for production. Replaces the local/test dev-login for real
deployments: each deployment is one developer's isolated database (ADR-003), so
authenticating here only ever grants access within this one tenant — there is no
query path that could leak into another developer's data even if this flow were
compromised, because there is no shared database to leak across.

Security properties:
- PKCE + a random `state` nonce stored only in an httponly cookie (never a URL
  param an attacker could forge), checked on callback — stops CSRF/code-injection.
- The ID token's signature, issuer, audience and expiry are verified by Google's
  own `google-auth` library against Google's live public keys — never hand-rolled,
  never trusts an unverified claim from the client.
- No self-registration: a Google account only gets in if an admin already created
  a matching `User` row for this tenant (same rule as the old dev-login).
- First successful login pins `google_subject` to that email, so a future OAuth
  response for the same email string from a *different* Google account (e.g. after
  the address was deleted and recreated elsewhere) is rejected, not silently trusted.
- Sessions are random, hashed, expiring, and individually revocable via
  `UserSession` — unlike the old dev-login cookie, which *was* the permanent secret
  itself and could never be invalidated short of rotating that user's whole token.
"""
import base64
import hashlib
import secrets
import uuid
from datetime import timedelta
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, Depends, Request, Response
from google.auth.transport.requests import Request as GoogleAuthRequest
from google.oauth2 import id_token as google_id_token
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import hash_token
from app.config import settings
from app.database import get_db
from app.errors import APIError
from app.models import DeveloperConfig, User, UserSession, utc_now

router = APIRouter(prefix="/api/v1/auth/oauth/google", tags=["oauth"])

AUTHORIZATION_ENDPOINT = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_ENDPOINT = "https://oauth2.googleapis.com/token"
STATE_COOKIE = "breakpoint_oauth_state"


def _require_configured() -> None:
    if not settings.google_oauth_client_id or not settings.google_oauth_client_secret or not settings.app_base_url:
        raise APIError(503, "OAUTH_NOT_CONFIGURED", "Google OAuth is not configured for this deployment")


def _redirect_uri() -> str:
    return f"{settings.app_base_url.rstrip('/')}/api/v1/auth/oauth/google/callback"


def _pkce_challenge(verifier: str) -> str:
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


@router.get("/start", include_in_schema=False)
def start(response: Response):
    _require_configured()
    state = secrets.token_urlsafe(32)
    verifier = secrets.token_urlsafe(64)
    response.set_cookie(
        STATE_COOKIE,
        f"{state}.{verifier}",
        httponly=True,
        secure=not settings.local_insecure_cookie,
        samesite="lax",  # must survive the top-level redirect back from accounts.google.com
        max_age=600,
        path="/api/v1/auth/oauth/google",
    )
    params = {
        "client_id": settings.google_oauth_client_id,
        "redirect_uri": _redirect_uri(),
        "response_type": "code",
        "scope": "openid email",
        "state": state,
        "code_challenge": _pkce_challenge(verifier),
        "code_challenge_method": "S256",
        "prompt": "select_account",
    }
    return Response(status_code=302, headers={"Location": f"{AUTHORIZATION_ENDPOINT}?{urlencode(params)}"})


@router.get("/callback", include_in_schema=False)
def callback(request: Request, response: Response, code: str, state: str, db: Session = Depends(get_db)):
    _require_configured()
    cookie_value = request.cookies.get(STATE_COOKIE, "")
    response.delete_cookie(STATE_COOKIE, path="/api/v1/auth/oauth/google")
    try:
        expected_state, verifier = cookie_value.split(".", 1)
    except ValueError:
        raise APIError(401, "OAUTH_STATE_INVALID", "OAuth session expired or is invalid; try signing in again")
    if not secrets.compare_digest(expected_state, state):
        raise APIError(401, "OAUTH_STATE_INVALID", "OAuth session expired or is invalid; try signing in again")

    token_response = httpx.post(
        TOKEN_ENDPOINT,
        data={
            "code": code,
            "client_id": settings.google_oauth_client_id,
            "client_secret": settings.google_oauth_client_secret,
            "redirect_uri": _redirect_uri(),
            "grant_type": "authorization_code",
            "code_verifier": verifier,
        },
        timeout=10,
    )
    if token_response.status_code != 200:
        raise APIError(401, "OAUTH_EXCHANGE_FAILED", "Could not complete sign-in with Google")
    raw_id_token = token_response.json().get("id_token")
    if not raw_id_token:
        raise APIError(401, "OAUTH_EXCHANGE_FAILED", "Could not complete sign-in with Google")

    try:
        claims = google_id_token.verify_oauth2_token(
            raw_id_token, GoogleAuthRequest(), audience=settings.google_oauth_client_id
        )
    except ValueError:
        raise APIError(401, "OAUTH_TOKEN_INVALID", "Could not verify Google sign-in")
    if not claims.get("email_verified"):
        raise APIError(403, "OAUTH_EMAIL_UNVERIFIED", "This Google account's email is not verified")

    email = claims["email"].lower()
    subject = claims["sub"]
    user = db.scalar(
        select(User)
        .join(DeveloperConfig, User.developer_id == DeveloperConfig.id)
        .where(DeveloperConfig.slug == settings.tenant_slug, User.google_subject == subject)
    )
    if user is None:
        user = db.scalar(
            select(User)
            .join(DeveloperConfig, User.developer_id == DeveloperConfig.id)
            .where(
                DeveloperConfig.slug == settings.tenant_slug,
                User.email == email,
                User.google_subject.is_(None),
            )
        )
        if user is None:
            raise APIError(403, "ACCOUNT_NOT_PROVISIONED", "This account has not been invited to this workspace")
        user.google_subject = subject  # first login pins the Google account to this user
    if user.status != "ACTIVE":
        raise APIError(403, "ACCOUNT_INACTIVE", "Account access is inactive")

    session_token = secrets.token_urlsafe(48)
    db.add(
        UserSession(
            id=uuid.uuid4(),
            user_id=user.id,
            token_hash=hash_token(session_token),
            created_at=utc_now(),
            expires_at=utc_now() + timedelta(hours=settings.oauth_session_hours),
        )
    )
    db.commit()

    response.set_cookie(
        "breakpoint_session",
        session_token,
        httponly=True,
        secure=not settings.local_insecure_cookie,
        samesite="strict",
        max_age=settings.oauth_session_hours * 60 * 60,
        path="/",
    )
    response.status_code = 302
    response.headers["Location"] = "/"
    return response
