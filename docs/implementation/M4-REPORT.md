# M4 Knowledge report

## Outcome

M4 adds a tenant-scoped, approval-gated knowledge pipeline. Uploads are authenticated, size limited, extension/signature checked, checksum deduplicated, and written under a private path-confined object store. CSV, XLSX, and DOCX catalog tables produce typed staged fields with provenance. PDFs are safely parsed for extractability but require manual field mapping rather than silently publishing guessed values.

Review corrections use an expected immutable version. Only an authorized approver (or developer administrator) can transactionally publish a conflict-free version. Publication updates the canonical offering, records before/after snapshots and signer, retires older project chunks, and creates the newly approved searchable chunk. Rollback creates another publication event, revokes the rolled-back chunk, and preserves history. Retrieval filters by tenant and approved status.

Property images are signature-validated, kept in private storage, and returned only through an authenticated tenant-scoped API. Approved text chunks carry deterministic 32-dimensional embeddings in PostgreSQL `pgvector`; tenant/approval filters are applied before cosine ordering, with a SQLite keyword fallback only for the fast test profile. OCR and malware scanning require deployment capabilities and are not falsely reported as active.

## Verification

- `.venv/bin/pytest -q` — 36 tests passed (one upstream TestClient deprecation warning).
- `.venv/bin/python -m compileall -q app migrations tests` — passed.
- Tests cover upload RBAC, signature mismatch, stale publication, canonical price update, audited rollback with retrieval revocation, approval-only retrieval, and authenticated media bytes.

## Residual deployment requirements

- Configure a production object-storage adapter and malware scanner before accepting public uploads.
- Configure an OCR worker if scanned-image/PDF extraction is required.
- Provider-quality semantic embeddings may replace the deterministic local embeddings without changing the approval boundary.

## Next

M5 connects approved dashboard screens to these APIs while preserving the exported visual design and keeping demo state behind an explicit local-only mode.
