import uuid
from datetime import timedelta

import httpx
from sqlalchemy.orm import Session

from app import oauth
from app.auth import hash_token
from app.config import settings
from app.database import engine
from app.models import Role, User, UserSession, utc_now


def test_oauth_start_requires_configuration(client):
    response = client.get("/api/v1/auth/oauth/google/start", follow_redirects=False)

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "OAUTH_NOT_CONFIGURED"


def test_oauth_callback_rejects_missing_or_mismatched_state(client, monkeypatch):
    monkeypatch.setattr(settings, "google_oauth_client_id", "test-client-id")
    monkeypatch.setattr(settings, "google_oauth_client_secret", "test-client-secret")
    monkeypatch.setattr(settings, "app_base_url", "https://example.test")

    response = client.get(
        "/api/v1/auth/oauth/google/callback?code=x&state=attacker-supplied",
        follow_redirects=False,
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "OAUTH_STATE_INVALID"


def test_oauth_callback_rejects_unprovisioned_google_account(client, monkeypatch):
    monkeypatch.setattr(settings, "google_oauth_client_id", "test-client-id")
    monkeypatch.setattr(settings, "google_oauth_client_secret", "test-client-secret")
    monkeypatch.setattr(settings, "app_base_url", "https://example.test")
    monkeypatch.setattr(
        httpx, "post", lambda *a, **k: httpx.Response(200, json={"id_token": "fake"})
    )
    monkeypatch.setattr(
        oauth.google_id_token,
        "verify_oauth2_token",
        lambda *a, **k: {
            "email": "stranger@example.com",
            "email_verified": True,
            "sub": "google-subject-123",
        },
    )
    client.cookies.set("breakpoint_oauth_state", "abc.verifier-value")

    response = client.get(
        "/api/v1/auth/oauth/google/callback?code=real-code&state=abc",
        follow_redirects=False,
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "ACCOUNT_NOT_PROVISIONED"


def test_oauth_callback_logs_in_a_pre_provisioned_user_and_pins_subject(client, monkeypatch):
    with Session(engine) as db:
        role = db.query(Role).filter_by(name="SALES_ADVISOR").first()
        new_user = User(
            developer_id=role.developer_id,
            email="oauth-user@example.com",
            display_name="OAuth User",
            token_hash=None,
            roles=[role],
        )
        db.add(new_user)
        db.commit()

    monkeypatch.setattr(settings, "google_oauth_client_id", "test-client-id")
    monkeypatch.setattr(settings, "google_oauth_client_secret", "test-client-secret")
    monkeypatch.setattr(settings, "app_base_url", "https://example.test")
    monkeypatch.setattr(
        httpx, "post", lambda *a, **k: httpx.Response(200, json={"id_token": "fake"})
    )
    monkeypatch.setattr(
        oauth.google_id_token,
        "verify_oauth2_token",
        lambda *a, **k: {
            "email": "oauth-user@example.com",
            "email_verified": True,
            "sub": "google-subject-456",
        },
    )
    client.cookies.set("breakpoint_oauth_state", "abc.verifier-value")

    response = client.get(
        "/api/v1/auth/oauth/google/callback?code=real-code&state=abc",
        follow_redirects=False,
    )

    assert response.status_code == 302
    assert response.headers["location"] == "/"
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie

    me = client.get("/api/v1/me")
    assert me.status_code == 200
    assert me.json()["data"]["email"] == "oauth-user@example.com"

    with Session(engine) as db:
        refreshed = db.query(User).filter_by(email="oauth-user@example.com").one()
        assert refreshed.google_subject == "google-subject-456"


def test_session_is_revoked_on_logout_and_can_no_longer_authenticate(client):
    with Session(engine) as db:
        admin = db.query(User).filter_by(email="admin@aster-living.test").one()
        session_token = "a-fresh-oauth-session-token"
        db.add(
            UserSession(
                id=uuid.uuid4(),
                user_id=admin.id,
                token_hash=hash_token(session_token),
                created_at=utc_now(),
                expires_at=utc_now() + timedelta(hours=1),
            )
        )
        db.commit()
    client.cookies.set("breakpoint_session", session_token)

    assert client.get("/api/v1/me").status_code == 200
    assert client.post("/api/v1/auth/logout").status_code == 204
    assert client.get("/api/v1/me").status_code == 401
