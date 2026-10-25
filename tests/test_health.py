def test_liveness_is_public_and_safe(client):
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json()["data"] == {"status": "ok"}
    assert response.json()["requestId"]
    assert "databaseUrl" not in response.text
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["cache-control"] == "no-store"


def test_readiness_requires_authentication(client):
    response = client.get("/api/v1/health/readiness")

    assert response.status_code == 401
    body = response.json()
    assert body["error"]["code"] == "AUTHENTICATION_REQUIRED"
    assert body["error"]["requestId"]


def test_readiness_checks_database_for_admin(client, admin_headers):
    response = client.get("/api/v1/health/readiness", headers=admin_headers)

    assert response.status_code == 200
    assert response.json()["data"] == {"status": "ready", "database": "ok"}

