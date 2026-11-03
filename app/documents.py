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
    row_index: int = Field(alias="rowIndex", ge=0, default=0)
    effective_at: datetime = Field(alias="effectiveAt")


class RollbackInput(BaseModel):
    publication_id: uuid.UUID = Field(alias="publicationId")


class ReviewField(BaseModel):
    name: str = Field(pattern="^(configuration|price_min_inr|carpet_area_sqft|possession)$")
    value: str | int


class ReviewInput(BaseModel):
    expected_version: int = Field(alias="expectedVersion", ge=1)
    row_index: int = Field(alias="rowIndex", ge=0, default=0)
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


REQUIRED_FIELDS = {"configuration", "price_min_inr", "carpet_area_sqft", "possession"}


def _validate_row(row: dict, row_label: str) -> list[tuple[str, object, str]]:
    if not REQUIRED_FIELDS.issubset(row) or row.get("configuration") in (None, ""):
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
    return [(name, value, f"{row_label}, column {name}") for name, value in values.items()]


def _extract_csv(content: bytes) -> tuple[str, list[list[tuple[str, object, str]]]]:
    """Returns the raw text plus one record (list of fields) per data row — a catalog
    with several unit configurations in one file produces several records, not one."""
    text = content.decode("utf-8")
    rows = list(csv.DictReader(io.StringIO(text)))
    if not rows:
        raise APIError(422, "EMPTY_EXTRACTION", "Document contains no extractable rows")
    records = [_validate_row(row, f"CSV row {index + 2}") for index, row in enumerate(rows)]
    return text, records


def _extract_tables(tables, text: str) -> list[list[tuple[str, object, str]]]:
    records: list[list[tuple[str, object, str]]] = []
    for table_index, table in enumerate(tables):
        rows = [[cell.text for cell in row.cells] for row in table.rows]
        if len(rows) < 2:
            continue
        output = io.StringIO()
        csv.writer(output).writerows(rows)
        try:
            _, table_records = _extract_csv(output.getvalue().encode())
        except APIError:
            continue  # not every table in a DOCX is a catalog table; skip ones that don't parse as one
        for record in table_records:
            records.append([(name, value, f"DOCX table {table_index + 1}, {source}") for name, value, source in record])
    if not records:
        raise APIError(422, "INVALID_CATALOG_DOCUMENT", "DOCX must contain at least one catalog table")
    return records


def _extract_structured(content: bytes, mime_type: str) -> tuple[str, list[list[tuple[str, object, str]]]]:
    """Returns (raw_text, records). `records` is empty for PDFs — free text from a PDF is
    never trusted enough to auto-populate a price; an approver enters fields manually in
    review() instead (see MANUAL_MAPPING_REQUIRED-era behavior, now a non-fatal path)."""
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
        if not doc.tables:
            raise APIError(422, "INVALID_CATALOG_DOCUMENT", "DOCX must contain a catalog table")
        records = _extract_tables(doc.tables, text)
        return text or "", records
    if mime_type == "application/pdf":
        reader = PdfReader(stream)
        text = "\n".join(page.extract_text() or "" for page in reader.pages).strip()
        if not text:
            raise APIError(422, "EMPTY_EXTRACTION", "PDF contains no extractable text")
        return text, []
    raise APIError(422, "EXTRACTION_UNAVAILABLE", "Document extraction is unavailable")


def _chunk_text(text: str, max_chars: int = 1500) -> list[str]:
    """Splits long text on paragraph boundaries into bounded windows, so a 500-page PDF
    produces many independently-searchable chunks instead of one undifferentiated blob
    whose embedding would dilute to meaninglessness."""
    paragraphs = [p for p in text.split("\n") if p.strip()]
    if not paragraphs:
        return [text] if text.strip() else []
    chunks: list[str] = []
    current = ""
    for paragraph in paragraphs:
        candidate = f"{current}\n{paragraph}" if current else paragraph
        if current and len(candidate) > max_chars:
            chunks.append(current)
            current = paragraph
        else:
            current = candidate
    if current:
        chunks.append(current)
    return chunks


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
    text, records = _extract_structured(content, detected)
    version_number = item.current_version + 1
    key = f"{user.developer_id}/{item.id}/v{version_number}-{checksum[:16]}"
    storage.put(key, content)
    version = DocumentVersion(developer_id=user.developer_id, document_id=item.id, version=version_number,
                              object_key=key, checksum_sha256=checksum, detected_mime_type=detected,
                              size_bytes=len(content), extracted_text=text)
    db.add(version)
    db.flush()
    for row_index, record in enumerate(records):
        for name, value, source in record:
            db.add(ExtractedField(document_version_id=version.id, row_index=row_index, name=name,
                                  candidate_value={"value": value}, source_reference=source))
    item.current_version = version_number
    item.status = "STAGED"
    db.commit()
    return {"data": {"id": str(item.id), "version": version_number, "status": item.status, "checksum": checksum,
                     "rowCount": len(records),
                     "requiresManualEntry": not records},
            "requestId": request.state.request_id}


@router.get("/documents/{document_id}/extraction")
def extraction(document_id: uuid.UUID, request: Request, user: User = Depends(require_roles(*MANAGERS)), db: Session = Depends(get_db)):
    item = _document(db, user, document_id)
    version = db.scalar(select(DocumentVersion).where(DocumentVersion.document_id == item.id,
                                                       DocumentVersion.version == item.current_version))
    if version is None:
        raise APIError(409, "UPLOAD_INCOMPLETE", "Document content has not been uploaded")
    fields = db.scalars(select(ExtractedField).where(ExtractedField.document_version_id == version.id)
                        .order_by(ExtractedField.row_index, ExtractedField.name)).all()
    rows: dict[int, list] = {}
    for f in fields:
        rows.setdefault(f.row_index, []).append(
            {"name": f.name, "candidateValue": f.candidate_value["value"],
             "sourceReference": f.source_reference, "hasConflict": f.has_conflict}
        )
    return {"data": {"documentId": str(item.id), "version": version.version,
                     "requiresManualEntry": not fields,
                     "rows": [{"rowIndex": index, "fields": rows[index]} for index in sorted(rows)]},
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
    existing = {f.name: f for f in db.scalars(select(ExtractedField)
                .where(ExtractedField.document_version_id == version.id,
                       ExtractedField.row_index == payload.row_index)).all()}
    for proposed in payload.fields:
        value = proposed.value
        if proposed.name in {"price_min_inr", "carpet_area_sqft"}:
            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                raise APIError(422, "INVALID_FIELD_VALUE", f"{proposed.name} must be a positive integer")
        elif not isinstance(value, str) or not value.strip():
            raise APIError(422, "INVALID_FIELD_VALUE", f"{proposed.name} must be non-empty text")
        field = existing.get(proposed.name)
        if field is None:
            # No pre-existing candidate for this name at this row — the manual-entry path
            # (e.g. a PDF, where nothing was auto-extracted). An approver types it in instead.
            field = ExtractedField(document_version_id=version.id, row_index=payload.row_index,
                                   name=proposed.name, source_reference="Manually entered during review")
            db.add(field)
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
    fields = db.scalars(select(ExtractedField).where(ExtractedField.document_version_id == version.id,
                                                      ExtractedField.row_index == payload.row_index)).all()
    values = {field.name: field.candidate_value["value"] for field in fields}
    if not REQUIRED_FIELDS.issubset(values) or any(field.has_conflict for field in fields):
        raise APIError(409, "UNRESOLVED_EXTRACTION", "All extracted fields must be conflict-free")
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
    chunks = _chunk_text(version.extracted_text) or [version.extracted_text]
    for chunk_index, chunk_text in enumerate(chunks):
        source = f"{item.filename} v{version.version}"
        if len(chunks) > 1:
            source += f" (part {chunk_index + 1}/{len(chunks)})"
        db.add(DocumentChunk(developer_id=user.developer_id, project_id=item.project_id,
                             document_version_id=version.id, text=chunk_text,
                             content_hash=hashlib.sha256(chunk_text.encode()).hexdigest(),
                             is_approved=True, source_reference=source,
                             embedding=_embedding(chunk_text)))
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
