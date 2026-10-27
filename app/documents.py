from __future__ import annotations

import csv
import hashlib
import io
import math
import re
import uuid
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import Response
from docx import Document as DocxDocument
from openpyxl import load_workbook
from PIL import Image
from pypdf import PdfReader
from pydantic import BaseModel, Field
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.auth import current_user, require_roles
from app.config import settings
from app.database import get_db
from app.errors import APIError
from app.models import (AuditEvent, CatalogPublication, Document, DocumentChunk,
                        DocumentVersion, ExtractedField, Project, PropertyMedia, PropertyOffering, User, utc_now)
from app.storage import storage

router = APIRouter(prefix="/api/v1")
MANAGERS = ("DEVELOPER_ADMIN", "DATA_MANAGER", "AUTHORIZED_APPROVER")
APPROVERS = ("DEVELOPER_ADMIN", "AUTHORIZED_APPROVER")
ALLOWED = {".csv": "text/csv", ".pdf": "application/pdf",
           ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
           ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"}
MEDIA_ALLOWED = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}


def _embedding(text: str) -> list[float]:
    """Deterministic bounded embedding for local retrieval; provider embeddings can replace it."""
    values = [0.0] * 32
    for token in re.findall(r"[a-z0-9]+", text.casefold()):
        digest = hashlib.sha256(token.encode()).digest()
        index = digest[0] % len(values)
        values[index] += 1.0 if digest[1] & 1 else -1.0
    norm = math.sqrt(sum(value * value for value in values)) or 1.0
    return [value / norm for value in values]


class UploadInit(BaseModel):
    project_id: uuid.UUID = Field(alias="projectId")
    filename: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9._ -]{0,239}$")
    declared_mime_type: str = Field(alias="declaredMimeType", max_length=120)
    size_bytes: int = Field(alias="sizeBytes", ge=1)


class PublishInput(BaseModel):
    expected_version: int = Field(alias="expectedVersion", ge=1)
    effective_at: datetime = Field(alias="effectiveAt")


class RollbackInput(BaseModel):
    publication_id: uuid.UUID = Field(alias="publicationId")


class ReviewField(BaseModel):
    name: str = Field(pattern="^(configuration|price_min_inr|carpet_area_sqft|possession)$")
    value: str | int


class ReviewInput(BaseModel):
    expected_version: int = Field(alias="expectedVersion", ge=1)
    fields: list[ReviewField] = Field(min_length=1, max_length=4)


def _document(db: Session, user: User, document_id: uuid.UUID) -> Document:
    item = db.scalar(select(Document).where(Document.id == document_id, Document.developer_id == user.developer_id))
    if item is None:
        raise APIError(404, "DOCUMENT_NOT_FOUND", "Document was not found")
    return item


def _detect(filename: str, content: bytes) -> str | None:
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf" and content.startswith(b"%PDF-"):
        return "application/pdf"
    if suffix == ".csv" and b"\x00" not in content:
        try:
            content.decode("utf-8")
            return "text/csv"
        except UnicodeDecodeError:
            return None
    if suffix in {".docx", ".xlsx"} and content.startswith(b"PK\x03\x04"):
        return ALLOWED[suffix]
    return None


def _extract_csv(content: bytes) -> tuple[str, list[tuple[str, object, str]]]:
    text = content.decode("utf-8")
    rows = list(csv.DictReader(io.StringIO(text)))
    if not rows:
        raise APIError(422, "EMPTY_EXTRACTION", "Document contains no extractable rows")
    row = rows[0]
    required = {"configuration", "price_min_inr", "carpet_area_sqft", "possession"}
    if not required.issubset(row):
        raise APIError(422, "INVALID_CATALOG_DOCUMENT", "CSV catalog columns are incomplete")
    try:
        values = {
            "configuration": row["configuration"].strip(),
            "price_min_inr": int(row["price_min_inr"]),
            "carpet_area_sqft": int(row["carpet_area_sqft"]),
            "possession": row["possession"].strip(),
        }
    except (TypeError, ValueError) as exc:
        raise APIError(422, "INVALID_CATALOG_DOCUMENT", "CSV catalog values are invalid") from exc
    return text, [(name, value, f"CSV row 2, column {name}") for name, value in values.items()]


def _extract_structured(content: bytes, mime_type: str) -> tuple[str, list[tuple[str, object, str]]]:
    if mime_type == "text/csv":
        return _extract_csv(content)
    stream = io.BytesIO(content)
    if mime_type.endswith("spreadsheetml.sheet"):
        sheet = load_workbook(stream, read_only=True, data_only=True).active
        rows = list(sheet.iter_rows(values_only=True))
        if len(rows) < 2:
            raise APIError(422, "EMPTY_EXTRACTION", "Workbook contains no extractable rows")
        output = io.StringIO()
        csv.writer(output).writerows(rows)
        return _extract_csv(output.getvalue().encode())
    if mime_type.endswith("wordprocessingml.document"):
        doc = DocxDocument(stream)
        text = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
        if doc.tables:
            rows = [[cell.text for cell in row.cells] for row in doc.tables[0].rows]
            output = io.StringIO()
            csv.writer(output).writerows(rows)
            _, fields = _extract_csv(output.getvalue().encode())
            return text or output.getvalue(), fields
        raise APIError(422, "INVALID_CATALOG_DOCUMENT", "DOCX must contain a catalog table")
    if mime_type == "application/pdf":
        reader = PdfReader(stream)
        text = "\n".join(page.extract_text() or "" for page in reader.pages).strip()
        if not text:
            raise APIError(422, "EMPTY_EXTRACTION", "PDF contains no extractable text")
        raise APIError(422, "MANUAL_MAPPING_REQUIRED", "PDF text requires reviewed field mapping before publication")
    raise APIError(422, "EXTRACTION_UNAVAILABLE", "Document extraction is unavailable")


@router.post("/documents/upload-init", status_code=201)
def upload_init(payload: UploadInit, request: Request, user: User = Depends(require_roles(*MANAGERS)), db: Session = Depends(get_db)):
    suffix = Path(payload.filename).suffix.lower()
    if ALLOWED.get(suffix) != payload.declared_mime_type or payload.size_bytes > settings.maximum_document_bytes:
        raise APIError(422, "UNSAFE_DOCUMENT", "Document type or size is not allowed")
    project = db.scalar(select(Project).where(Project.id == payload.project_id, Project.developer_id == user.developer_id))
    if project is None:
        raise APIError(404, "PROJECT_NOT_FOUND", "Project was not found")
    item = Document(developer_id=user.developer_id, project_id=project.id, owner_user_id=user.id,
                    filename=payload.filename, declared_mime_type=payload.declared_mime_type)
    db.add(item)
    db.flush()
    db.add(AuditEvent(developer_id=user.developer_id, actor_user_id=user.id, action="DOCUMENT_UPLOAD_INITIATED",
                      subject_type="DOCUMENT", subject_id=str(item.id), request_id=request.state.request_id))
    db.commit()
    return {"data": {"id": str(item.id), "status": item.status}, "requestId": request.state.request_id}


@router.put("/documents/{document_id}/content")
async def upload_content_async(document_id: uuid.UUID, request: Request, user: User = Depends(require_roles(*MANAGERS)), db: Session = Depends(get_db)):
    item = _document(db, user, document_id)
    content = await request.body()
    detected = _detect(item.filename, content)
    if detected is None or detected != item.declared_mime_type or len(content) > settings.maximum_document_bytes:
        raise APIError(422, "UNSAFE_DOCUMENT", "Document signature, extension, or size is not allowed")
    checksum = hashlib.sha256(content).hexdigest()
    if db.scalar(select(DocumentVersion.id).where(DocumentVersion.developer_id == user.developer_id,
                                                  DocumentVersion.checksum_sha256 == checksum)):
        raise APIError(409, "DUPLICATE_DOCUMENT", "This document content already exists")
    text, fields = _extract_structured(content, detected)
    version_number = item.current_version + 1
    key = f"{user.developer_id}/{item.id}/v{version_number}-{checksum[:16]}"
    storage.put(key, content)
    version = DocumentVersion(developer_id=user.developer_id, document_id=item.id, version=version_number,
                              object_key=key, checksum_sha256=checksum, detected_mime_type=detected,
                              size_bytes=len(content), extracted_text=text)
    db.add(version)
    db.flush()
    for name, value, source in fields:
        db.add(ExtractedField(document_version_id=version.id, name=name, candidate_value={"value": value}, source_reference=source))
    item.current_version = version_number
    item.status = "STAGED"
    db.commit()
    return {"data": {"id": str(item.id), "version": version_number, "status": item.status, "checksum": checksum},
            "requestId": request.state.request_id}


@router.get("/documents/{document_id}/extraction")
def extraction(document_id: uuid.UUID, request: Request, user: User = Depends(require_roles(*MANAGERS)), db: Session = Depends(get_db)):
    item = _document(db, user, document_id)
    version = db.scalar(select(DocumentVersion).where(DocumentVersion.document_id == item.id,
                                                       DocumentVersion.version == item.current_version))
    if version is None:
        raise APIError(409, "UPLOAD_INCOMPLETE", "Document content has not been uploaded")
    fields = db.scalars(select(ExtractedField).where(ExtractedField.document_version_id == version.id).order_by(ExtractedField.name)).all()
    return {"data": {"documentId": str(item.id), "version": version.version,
                     "fields": [{"name": f.name, "candidateValue": f.candidate_value["value"],
                                 "sourceReference": f.source_reference, "hasConflict": f.has_conflict} for f in fields]},
            "requestId": request.state.request_id}


@router.get("/documents")
def list_documents(request: Request, page: int = Query(default=1, ge=1),
                   page_size: int = Query(default=20, alias="pageSize", ge=1, le=100),
                   user: User = Depends(require_roles(*MANAGERS)), db: Session = Depends(get_db)):
    items = db.scalars(select(Document).where(Document.developer_id == user.developer_id)
                       .order_by(Document.created_at.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return {"data": [{"id": str(i.id), "projectId": str(i.project_id), "filename": i.filename,
                      "status": i.status, "currentVersion": i.current_version, "createdAt": i.created_at.isoformat()} for i in items],
            "requestId": request.state.request_id}


@router.get("/documents/{document_id}/versions")
def list_versions(document_id: uuid.UUID, request: Request, user: User = Depends(require_roles(*MANAGERS)), db: Session = Depends(get_db)):
    item = _document(db, user, document_id)
    versions = db.scalars(select(DocumentVersion).where(DocumentVersion.document_id == item.id).order_by(DocumentVersion.version.desc())).all()
    return {"data": [{"version": v.version, "checksum": v.checksum_sha256, "mimeType": v.detected_mime_type,
                      "sizeBytes": v.size_bytes, "createdAt": v.created_at.isoformat()} for v in versions],
            "requestId": request.state.request_id}


@router.post("/documents/{document_id}/review")
def review(document_id: uuid.UUID, payload: ReviewInput, request: Request,
           user: User = Depends(require_roles(*MANAGERS)), db: Session = Depends(get_db)):
    item = _document(db, user, document_id)
    if item.current_version != payload.expected_version:
        raise APIError(409, "STALE_DOCUMENT_VERSION", "Document version changed; refresh before reviewing")
    version = db.scalar(select(DocumentVersion).where(DocumentVersion.document_id == item.id,
                                                       DocumentVersion.version == item.current_version))
    existing = {f.name: f for f in db.scalars(select(ExtractedField).where(ExtractedField.document_version_id == version.id)).all()}
    for proposed in payload.fields:
        field = existing.get(proposed.name)
        if field is None:
            raise APIError(422, "UNKNOWN_EXTRACTED_FIELD", "Review contains an unknown field")
        value = proposed.value
        if proposed.name in {"price_min_inr", "carpet_area_sqft"}:
            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                raise APIError(422, "INVALID_FIELD_VALUE", f"{proposed.name} must be a positive integer")
        elif not isinstance(value, str) or not value.strip():
            raise APIError(422, "INVALID_FIELD_VALUE", f"{proposed.name} must be non-empty text")
        field.candidate_value = {"value": value}
        field.reviewed_by_user_id = user.id
        field.has_conflict = False
    item.status = "REVIEWED"
    db.add(AuditEvent(developer_id=user.developer_id, actor_user_id=user.id, action="DOCUMENT_REVIEWED",
                      subject_type="DOCUMENT", subject_id=str(item.id), request_id=request.state.request_id))
    db.commit()
    return {"data": {"id": str(item.id), "version": item.current_version, "status": item.status},
            "requestId": request.state.request_id}


def _snapshot(offering: PropertyOffering) -> dict:
    return {"configuration": offering.configuration, "price_min_inr": offering.price_min_inr,
            "carpet_area_sqft": offering.carpet_area_sqft, "possession": offering.possession,
            "source_label": offering.source_label}


def _apply(offering: PropertyOffering, snapshot: dict) -> None:
    offering.configuration = snapshot["configuration"]
    offering.price_min_inr = snapshot["price_min_inr"]
    offering.carpet_area_sqft = snapshot["carpet_area_sqft"]
    offering.possession = snapshot["possession"]
    offering.source_label = snapshot["source_label"]


@router.post("/documents/{document_id}/publish")
def publish(document_id: uuid.UUID, payload: PublishInput, request: Request,
            user: User = Depends(require_roles(*APPROVERS)), db: Session = Depends(get_db)):
    item = _document(db, user, document_id)
    if item.current_version != payload.expected_version:
        raise APIError(409, "STALE_DOCUMENT_VERSION", "Document version changed; refresh before publishing")
    version = db.scalar(select(DocumentVersion).where(DocumentVersion.document_id == item.id,
                                                       DocumentVersion.version == item.current_version))
    fields = db.scalars(select(ExtractedField).where(ExtractedField.document_version_id == version.id)).all()
    if not fields or any(field.has_conflict for field in fields):
        raise APIError(409, "UNRESOLVED_EXTRACTION", "All extracted fields must be conflict-free")
    values = {field.name: field.candidate_value["value"] for field in fields}
    offering = db.scalar(select(PropertyOffering).where(PropertyOffering.project_id == item.project_id,
                                                         PropertyOffering.configuration == values["configuration"]))
    if offering is None:
        raise APIError(409, "CATALOG_TARGET_MISSING", "Matching catalog offering was not found")
    before = _snapshot(offering)
    after = {**before, **values, "source_label": f"Approved {item.filename} v{version.version}"}
    _apply(offering, after)
    publication = CatalogPublication(developer_id=user.developer_id, project_id=item.project_id,
                                     document_version_id=version.id, actor_user_id=user.id, event_type="PUBLISH",
                                     snapshot_before=before, snapshot_after=after, effective_at=payload.effective_at)
    db.add(publication)
    db.flush()
    db.execute(update(DocumentChunk).where(DocumentChunk.developer_id == user.developer_id,
                                           DocumentChunk.project_id == item.project_id,
                                           DocumentChunk.is_approved.is_(True))
               .values(is_approved=False))
    db.add(DocumentChunk(developer_id=user.developer_id, project_id=item.project_id,
                         document_version_id=version.id, text=version.extracted_text,
                         content_hash=hashlib.sha256(version.extracted_text.encode()).hexdigest(),
                         is_approved=True, source_reference=f"{item.filename} v{version.version}",
                         embedding=_embedding(version.extracted_text)))
    item.status = "PUBLISHED"
    db.add(AuditEvent(developer_id=user.developer_id, actor_user_id=user.id, action="DOCUMENT_PUBLISHED",
                      subject_type="DOCUMENT", subject_id=str(item.id), request_id=request.state.request_id))
    db.commit()
    return {"data": {"publicationId": str(publication.id), "eventType": publication.event_type}, "requestId": request.state.request_id}


@router.post("/documents/{document_id}/rollback")
def rollback(document_id: uuid.UUID, payload: RollbackInput, request: Request,
             user: User = Depends(require_roles(*APPROVERS)), db: Session = Depends(get_db)):
    item = _document(db, user, document_id)
    target = db.scalar(select(CatalogPublication).where(CatalogPublication.id == payload.publication_id,
                                                         CatalogPublication.developer_id == user.developer_id,
                                                         CatalogPublication.project_id == item.project_id))
    if target is None:
        raise APIError(404, "PUBLICATION_NOT_FOUND", "Publication was not found")
    offering = db.scalar(select(PropertyOffering).where(PropertyOffering.project_id == item.project_id,
                                                         PropertyOffering.configuration == target.snapshot_after["configuration"]))
    before = _snapshot(offering)
    _apply(offering, target.snapshot_before)
    event = CatalogPublication(developer_id=user.developer_id, project_id=item.project_id,
                               document_version_id=target.document_version_id, actor_user_id=user.id,
                               event_type="ROLLBACK", snapshot_before=before, snapshot_after=target.snapshot_before,
                               effective_at=utc_now())
    db.add(event)
    db.execute(update(DocumentChunk).where(DocumentChunk.developer_id == user.developer_id,
                                           DocumentChunk.document_version_id == target.document_version_id,
                                           DocumentChunk.is_approved.is_(True))
               .values(is_approved=False))
    db.commit()
    return {"data": {"publicationId": str(event.id), "eventType": "ROLLBACK"}, "requestId": request.state.request_id}


@router.get("/knowledge/search")
def knowledge_search(request: Request, q: str = Query(min_length=2, max_length=120),
                     user: User = Depends(current_user), db: Session = Depends(get_db)):
    query = select(DocumentChunk).where(DocumentChunk.developer_id == user.developer_id,
                                         DocumentChunk.is_approved.is_(True))
    if db.bind.dialect.name == "postgresql":
        query = query.order_by(DocumentChunk.embedding.cosine_distance(_embedding(q)))
    else:
        query = query.where(DocumentChunk.text.ilike(f"%{q}%"))
    chunks = db.scalars(query.limit(10)).all()
    data = []
    for chunk in chunks:
        version = db.get(DocumentVersion, chunk.document_version_id)
        data.append({"documentId": str(version.document_id), "text": chunk.text,
                     "sourceReference": chunk.source_reference})
    return {"data": data, "requestId": request.state.request_id}


@router.post("/media", status_code=201)
async def create_media(request: Request, project_id: uuid.UUID = Query(alias="projectId"),
                       filename: str = Query(pattern=r"^[A-Za-z0-9][A-Za-z0-9._ -]{0,239}$"),
                       user: User = Depends(require_roles(*MANAGERS)), db: Session = Depends(get_db)):
    project = db.scalar(select(Project).where(Project.id == project_id, Project.developer_id == user.developer_id))
    if project is None:
        raise APIError(404, "PROJECT_NOT_FOUND", "Project was not found")
    mime = MEDIA_ALLOWED.get(Path(filename).suffix.lower())
    content = await request.body()
    if mime is None or not content or len(content) > settings.maximum_document_bytes:
        raise APIError(422, "UNSAFE_MEDIA", "Media type or size is not allowed")
    try:
        image = Image.open(io.BytesIO(content))
        image.verify()
        detected_format = image.format
    except Exception as exc:
        raise APIError(422, "UNSAFE_MEDIA", "Media signature is invalid") from exc
    expected_format = {"image/png": "PNG", "image/jpeg": "JPEG", "image/webp": "WEBP"}[mime]
    if detected_format != expected_format:
        raise APIError(422, "UNSAFE_MEDIA", "Media signature does not match its extension")
    checksum = hashlib.sha256(content).hexdigest()
    media_id = uuid.uuid4()
    key = f"{user.developer_id}/media/{media_id}-{checksum[:16]}"
    storage.put(key, content)
    media = PropertyMedia(id=media_id, developer_id=user.developer_id, project_id=project.id,
                          owner_user_id=user.id, filename=filename, mime_type=mime, object_key=key,
                          checksum_sha256=checksum, size_bytes=len(content))
    db.add(media)
    db.commit()
    return {"data": {"id": str(media.id), "filename": filename, "mimeType": mime}, "requestId": request.state.request_id}


@router.get("/media/{media_id}/content", response_class=Response)
def media_content(media_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    media = db.scalar(select(PropertyMedia).where(PropertyMedia.id == media_id,
                                                   PropertyMedia.developer_id == user.developer_id,
                                                   PropertyMedia.status == "ACTIVE"))
    if media is None:
        raise APIError(404, "MEDIA_NOT_FOUND", "Media was not found")
    return Response(storage.read(media.object_key), media_type=media.mime_type,
                    headers={"Content-Disposition": f'inline; filename="{media.filename}"'})


@router.get("/media")
def list_media(request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    items = db.scalars(
        select(PropertyMedia)
        .where(PropertyMedia.developer_id == user.developer_id)
        .order_by(PropertyMedia.created_at.desc())
        .limit(100)
    ).all()
    return {
        "data": [
            {
                "id": str(item.id),
                "projectId": str(item.project_id),
                "filename": item.filename,
                "mimeType": item.mime_type,
                "status": item.status,
                "sizeBytes": item.size_bytes,
                "contentUrl": f"/api/v1/media/{item.id}/content",
            }
            for item in items
        ],
        "requestId": request.state.request_id,
    }
