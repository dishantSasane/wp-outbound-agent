import uuid
import base64

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import engine
from app.models import Project, PropertyOffering


def _project_id() -> str:
    with Session(engine) as db:
        return str(db.scalar(select(Project.id)))


def _upload_csv(client, headers, price: int = 19_500_000):
    created = client.post(
        "/api/v1/documents/upload-init",
        headers=headers,
        json={
            "projectId": _project_id(),
            "filename": "prices.csv",
            "declaredMimeType": "text/csv",
            "sizeBytes": 120,
        },
    )
    assert created.status_code == 201
    document_id = created.json()["data"]["id"]
    content = (
        "configuration,price_min_inr,carpet_area_sqft,possession\n"
        f"2 BHK,{price},780,December 2027\n"
    ).encode()
    completed = client.put(
        f"/api/v1/documents/{document_id}/content",
        headers={**headers, "Content-Type": "text/csv"},
        content=content,
    )
    assert completed.status_code == 200
    return document_id, completed.json()["data"]["version"]


def test_upload_rejects_signature_mismatch_and_advisor(client):
    advisor = {"Authorization": "Bearer test-advisor-token"}
    denied = client.post(
        "/api/v1/documents/upload-init",
        headers=advisor,
        json={
            "projectId": _project_id(),
            "filename": "prices.csv",
            "declaredMimeType": "text/csv",
            "sizeBytes": 20,
        },
    )
    assert denied.status_code == 403

    document_id, _ = _upload_csv(client, {"Authorization": "Bearer test-admin-token"})
    second = client.post(
        "/api/v1/documents/upload-init",
        headers={"Authorization": "Bearer test-admin-token"},
        json={
            "projectId": _project_id(),
            "filename": "fake.pdf",
            "declaredMimeType": "application/pdf",
            "sizeBytes": 10,
        },
    )
    fake_id = second.json()["data"]["id"]
    mismatch = client.put(
        f"/api/v1/documents/{fake_id}/content",
        headers={"Authorization": "Bearer test-admin-token", "Content-Type": "application/pdf"},
        content=b"not a pdf",
    )
    assert mismatch.status_code == 422
    assert mismatch.json()["error"]["code"] == "UNSAFE_DOCUMENT"
    assert uuid.UUID(document_id)


def test_publish_requires_current_version_and_rollback_preserves_history(client, admin_headers):
    document_id, version = _upload_csv(client, admin_headers)
    extraction = client.get(f"/api/v1/documents/{document_id}/extraction", headers=admin_headers)
    assert extraction.status_code == 200
    fields = extraction.json()["data"]["fields"]
    assert any(field["name"] == "price_min_inr" and field["candidateValue"] == 19_500_000 for field in fields)

    stale = client.post(
        f"/api/v1/documents/{document_id}/publish",
        headers=admin_headers,
        json={"expectedVersion": version + 1, "effectiveAt": "2026-10-25T10:00:00Z"},
    )
    assert stale.status_code == 409

    published = client.post(
        f"/api/v1/documents/{document_id}/publish",
        headers=admin_headers,
        json={"expectedVersion": version, "effectiveAt": "2026-10-25T10:00:00Z"},
    )
    assert published.status_code == 200
    publication_id = published.json()["data"]["publicationId"]
    with Session(engine) as db:
        assert db.scalar(select(PropertyOffering.price_min_inr)) == 19_500_000

    rolled_back = client.post(
        f"/api/v1/documents/{document_id}/rollback",
        headers=admin_headers,
        json={"publicationId": publication_id},
    )
    assert rolled_back.status_code == 200
    assert rolled_back.json()["data"]["eventType"] == "ROLLBACK"
    with Session(engine) as db:
        assert db.scalar(select(PropertyOffering.price_min_inr)) == 18_200_000
    search = client.get("/api/v1/knowledge/search?q=December", headers=admin_headers)
    assert search.status_code == 200
    assert search.json()["data"] == []


def test_only_approved_chunks_are_retrievable(client, admin_headers):
    document_id, version = _upload_csv(client, admin_headers)
    before = client.get("/api/v1/knowledge/search?q=December", headers=admin_headers)
    assert before.json()["data"] == []
    client.post(
        f"/api/v1/documents/{document_id}/publish",
        headers=admin_headers,
        json={"expectedVersion": version, "effectiveAt": "2026-10-25T10:00:00Z"},
    )
    after = client.get("/api/v1/knowledge/search?q=December", headers=admin_headers)
    assert len(after.json()["data"]) == 1
    assert after.json()["data"][0]["documentId"] == document_id


def test_media_bytes_require_authentication(client, admin_headers):
    # One-pixel PNG fixture.
    png = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=")
    uploaded = client.post(
        f"/api/v1/media?projectId={_project_id()}&filename=floor-plan.png",
        headers={**admin_headers, "Content-Type": "image/png"},
        content=png,
    )
    assert uploaded.status_code == 201
    media_id = uploaded.json()["data"]["id"]
    assert client.get(f"/api/v1/media/{media_id}/content").status_code == 401
    fetched = client.get(f"/api/v1/media/{media_id}/content", headers=admin_headers)
    assert fetched.status_code == 200
    assert fetched.content == png
