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
    rows = extraction.json()["data"]["rows"]
    assert len(rows) == 1
    fields = rows[0]["fields"]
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


def test_multi_row_csv_extracts_and_publishes_each_configuration_independently(client, admin_headers):
    created = client.post(
        "/api/v1/documents/upload-init",
        headers=admin_headers,
        json={
            "projectId": _project_id(),
            "filename": "catalog.csv",
            "declaredMimeType": "text/csv",
            "sizeBytes": 300,
        },
    )
    document_id = created.json()["data"]["id"]
    content = (
        "configuration,price_min_inr,carpet_area_sqft,possession\n"
        "2 BHK,19500000,780,December 2027\n"
        "3 BHK,26500000,1240,December 2027\n"
        "4 BHK,42000000,1800,June 2028\n"
    ).encode()
    uploaded = client.put(
        f"/api/v1/documents/{document_id}/content",
        headers={**admin_headers, "Content-Type": "text/csv"},
        content=content,
    )
    assert uploaded.status_code == 200
    assert uploaded.json()["data"]["rowCount"] == 3
    assert uploaded.json()["data"]["requiresManualEntry"] is False

    extraction = client.get(f"/api/v1/documents/{document_id}/extraction", headers=admin_headers)
    rows = extraction.json()["data"]["rows"]
    assert len(rows) == 3
    assert {r["rowIndex"] for r in rows} == {0, 1, 2}
    second_row_config = next(f["candidateValue"] for row in rows if row["rowIndex"] == 1
                             for f in row["fields"] if f["name"] == "configuration")
    assert second_row_config == "3 BHK"

    with Session(engine) as db:
        from app.models import Project
        project_id = db.scalar(select(Project.id))
        from app.models import PropertyOffering
        db.add(PropertyOffering(project_id=project_id, configuration="3 BHK",
                                carpet_area_sqft=1, price_min_inr=1, possession="x", source_label="x"))
        db.commit()

    published = client.post(
        f"/api/v1/documents/{document_id}/publish",
        headers=admin_headers,
        json={"expectedVersion": 1, "rowIndex": 1, "effectiveAt": "2026-10-25T10:00:00Z"},
    )
    assert published.status_code == 200
    with Session(engine) as db:
        from app.models import PropertyOffering
        offering = db.scalar(select(PropertyOffering).where(PropertyOffering.configuration == "3 BHK"))
        assert offering.price_min_inr == 26_500_000


def test_pdf_upload_succeeds_and_requires_manual_field_entry(client, admin_headers):
    created = client.post(
        "/api/v1/documents/upload-init",
        headers=admin_headers,
        json={
            "projectId": _project_id(),
            "filename": "brochure.pdf",
            "declaredMimeType": "application/pdf",
            "sizeBytes": 500,
        },
    )
    document_id = created.json()["data"]["id"]
    pdf_bytes = (
        b"%PDF-1.4\n1 0 obj<< /Type /Catalog /Pages 2 0 R >>endobj\n"
        b"2 0 obj<< /Type /Pages /Kids [3 0 R] /Count 1 >>endobj\n"
        b"3 0 obj<< /Type /Page /Parent 2 0 R /Resources << /Font << /F1 4 0 R >> >> "
        b"/MediaBox [0 0 300 300] /Contents 5 0 R >>endobj\n"
        b"4 0 obj<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>endobj\n"
        b"5 0 obj<< /Length 58 >>\nstream\n"
        b"BT /F1 18 Tf 20 150 Td (Aster Heights price list) Tj ET\n"
        b"endstream\nendobj\n"
        b"xref\n0 6\n0000000000 65535 f \ntrailer<< /Size 6 /Root 1 0 R >>\nstartxref\n0\n%%EOF"
    )
    uploaded = client.put(
        f"/api/v1/documents/{document_id}/content",
        headers={**admin_headers, "Content-Type": "application/pdf"},
        content=pdf_bytes,
    )
    assert uploaded.status_code == 200, uploaded.text
    assert uploaded.json()["data"]["rowCount"] == 0
    assert uploaded.json()["data"]["requiresManualEntry"] is True

    extraction = client.get(f"/api/v1/documents/{document_id}/extraction", headers=admin_headers)
    assert extraction.json()["data"]["rows"] == []
    assert extraction.json()["data"]["requiresManualEntry"] is True

    reviewed = client.post(
        f"/api/v1/documents/{document_id}/review",
        headers=admin_headers,
        json={
            "expectedVersion": 1,
            "rowIndex": 0,
            "fields": [
                {"name": "configuration", "value": "2 BHK"},
                {"name": "price_min_inr", "value": 19_500_000},
                {"name": "carpet_area_sqft", "value": 780},
                {"name": "possession", "value": "December 2027"},
            ],
        },
    )
    assert reviewed.status_code == 200, reviewed.text

    published = client.post(
        f"/api/v1/documents/{document_id}/publish",
        headers=admin_headers,
        json={"expectedVersion": 1, "rowIndex": 0, "effectiveAt": "2026-10-25T10:00:00Z"},
    )
    assert published.status_code == 200, published.text
    with Session(engine) as db:
        from app.models import PropertyOffering
        assert db.scalar(select(PropertyOffering.price_min_inr)) == 19_500_000


def test_long_published_text_is_split_into_multiple_searchable_chunks(client, admin_headers):
    long_paragraphs = "\n".join(f"Paragraph {i}: " + ("word " * 100) for i in range(40))
    document_id, version = _upload_csv(client, admin_headers)
    with Session(engine) as db:
        from app.models import DocumentVersion
        db.query(DocumentVersion).filter_by(document_id=uuid.UUID(document_id)).update(
            {"extracted_text": long_paragraphs}
        )
        db.commit()
    client.post(
        f"/api/v1/documents/{document_id}/publish",
        headers=admin_headers,
        json={"expectedVersion": version, "effectiveAt": "2026-10-25T10:00:00Z"},
    )
    with Session(engine) as db:
        from app.models import DocumentChunk
        chunk_count = db.scalar(select(DocumentChunk.id).where(DocumentChunk.is_approved.is_(True)))
        all_chunks = db.scalars(select(DocumentChunk).where(DocumentChunk.is_approved.is_(True))).all()
        assert len(all_chunks) > 1
        assert all(len(c.text) <= 1600 for c in all_chunks)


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
