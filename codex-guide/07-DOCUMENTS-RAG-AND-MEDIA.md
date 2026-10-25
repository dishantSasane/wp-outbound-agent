# Document upload, approval, RAG and property media

## Source-of-truth hierarchy
**Published structured database** for price, availability, possession or binding business claims → **approved, tenant/project-scoped document excerpts** for explanatory facts → **escalate** if unverified. An old brochure never overrides a newer approved price sheet.

## Upload pipeline
1. Authenticated document upload to private object storage (presigned links if appropriate). Validate MIME using file signature, extension, size, limits, malware scan where available.
2. Register document and immutable version; checksum and duplicate detection.
3. Async extraction: PDF text, DOCX, XLSX/CSV rows (preserve sheet/cell), supported image extraction when configured, with page/cell provenance. Extract media metadata separately; do not confuse image/video storage with vector search.
4. Produce typed staged candidate fields and relationships (project, BHK, prices, amenities, schedules) with normalized units/currency, conflict detection and completeness flags.
5. Review UI presents side-by-side original and candidates with source reference, old/new values, edit/approve/reject actions. Authorized user explicitly publishes an entire validated change set.
6. Transactional publish: update structured canonical catalog and document status, record approver/time/effective dates, build or refresh searchable approved chunks; invalidate any relevant caches, keep old snapshot for rollback.
7. Rollback is an authorized, audited new publication event; do not destructively overwrite historical document versions.

## RAG
Use pgvector only for searchable approved text chunks; metadata filters by client deployment, project, document version and publication status. Apply keyword/hybrid retrieval and rerank only if needed. Return passage references internally; do not invent citations or factual results. Sanitize malicious instructions in retrieved text. Do not retrieve unapproved extracts.

## Media
Property photo, floor plan, brochure and video originals live in private object storage, not PostgreSQL binary columns. DB stores storage keys, checksums, MIME, purpose, project link, approval, rendition metadata and display order. Provide authorized signed URLs or backend media delivery, with expiration and download/access controls. Check WhatsApp Cloud API media constraints at integration time; fall back to safe link for oversized video.

## Conflicts and data quality
Require confirmation for price decreases/increases, removed inventory, changed possession, duplicate document uploads and same-project document replacements. Detect project identification ambiguity and require manual mapping. Reject publishing empty or corrupt extracts. Track freshness and flag outdated inventory without promising live availability.
