def test_me_rejects_missing_token(client):
    response = client.get("/api/v1/me")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTHENTICATION_REQUIRED"


def test_local_login_uses_http_only_cookie(client):
    login = client.post(
        "/api/v1/auth/development-login", json={"token": "test-admin-token"}
    )

    assert login.status_code == 200
    cookie = login.headers["set-cookie"].lower()
    assert "httponly" in cookie
    assert "samesite=strict" in cookie
    assert client.get("/api/v1/me").status_code == 200
    assert client.post("/api/v1/auth/logout").status_code == 204


def test_login_page_is_served_without_exposing_a_token(client):
    response = client.get("/login.html")

    assert response.status_code == 200
    assert "Welcome back" in response.text
    assert "test-admin-token" not in response.text


def test_me_rejects_invalid_token_without_leaking_details(client):
    response = client.get(
        "/api/v1/me", headers={"Authorization": "Bearer definitely-invalid"}
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "INVALID_CREDENTIALS"
    assert "token" not in response.text.lower()


def test_me_returns_tenant_scoped_identity(client, admin_headers):
    response = client.get("/api/v1/me", headers=admin_headers)

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["email"] == "admin@aster-living.test"
    assert data["tenantSlug"] == "aster-living"
    assert data["roles"] == ["DEVELOPER_ADMIN"]


def test_team_requires_admin_role(client):
    response = client.get(
        "/api/v1/team", headers={"Authorization": "Bearer test-advisor-token"}
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


def test_admin_can_list_team_with_pagination(client, admin_headers):
    response = client.get("/api/v1/team?page=1&pageSize=20", headers=admin_headers)

    assert response.status_code == 200
    body = response.json()
    assert body["pagination"] == {
        "page": 1,
        "pageSize": 20,
        "totalItems": 2,
        "totalPages": 1,
    }
    assert {member["email"] for member in body["data"]} == {
        "admin@aster-living.test",
        "advisor@aster-living.test",
    }


def test_success_response_echoes_valid_request_id(client, admin_headers):
    response = client.get("/api/v1/me", headers=admin_headers)

    assert response.json()["requestId"] == "test-request"


def test_untrusted_request_id_is_replaced(client, admin_headers):
    headers = {**admin_headers, "X-Request-ID": "bad value with spaces"}
    response = client.get("/api/v1/me", headers=headers)

    assert response.status_code == 200
    assert response.json()["requestId"] != "bad value with spaces"


def test_valid_token_from_another_tenant_is_rejected(client):
    other_id = uuid.uuid4()
    with Session(engine) as db:
        other = DeveloperConfig(
            id=other_id,
            slug="other-developer",
            display_name="Other Developer",
            timezone="Asia/Kolkata",
        )
        role = Role(developer_id=other_id, name="DEVELOPER_ADMIN")
        user = User(
            developer_id=other_id,
            email="admin@other.test",
            display_name="Other Admin",
            token_hash=hash_token("other-valid-token"),
            roles=[role],
        )
        db.add_all([other, role, user])
        db.commit()

    response = client.get(
        "/api/v1/me", headers={"Authorization": "Bearer other-valid-token"}
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "INVALID_CREDENTIALS"

import uuid

from sqlalchemy.orm import Session

from app.auth import hash_token
from app.database import engine
from app.models import DeveloperConfig, Role, User


