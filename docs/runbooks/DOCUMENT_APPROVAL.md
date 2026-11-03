# Document approval workflow

Covers `app/documents.py`. Publication is approval-gated and auditable end to end (ADR per M4 report); nothing publishes without an explicit approver action.

## Flow

1. **Upload** (`DATA_MANAGER`/`AUTHORIZED_APPROVER`/`DEVELOPER_ADMIN`) — `upload_init` checks extension/signature, size against `APP_MAXIMUM_DOCUMENT_BYTES`, dedupes by checksum, writes to the private store under `APP_STORAGE_ROOT`.
2. **Extraction** — CSV/XLSX/DOCX each produce one **record per data row/table row** (`_extract_structured`), not just the first — a catalog with several unit configurations in one file (2 BHK, 3 BHK, 4 BHK...) surfaces as several independently-reviewable rows, returned as `rowIndex` 0, 1, 2... in `GET .../extraction`. PDFs never auto-populate fields (free text from a PDF is never trusted enough to set a price) — the upload still succeeds and stores the extracted text for search, but `extraction`'s `requiresManualEntry` is `true` and there are zero pre-filled fields at `rowIndex` 0; an approver types them in during review instead.
3. **Review** (`review`) — a manager corrects (or, for a PDF, originates) staged fields for one `rowIndex` at a time. Each correction requires the document's current version; a stale version is rejected rather than silently overwritten.
4. **Publish** (`publish`, `APPROVERS` only: `AUTHORIZED_APPROVER` or `DEVELOPER_ADMIN`) — also takes a `rowIndex`; each configuration in a multi-row upload is published independently with its own `expectedVersion` check. Records a before/after snapshot (`_snapshot`/`_apply`) and the signing user, updates the canonical `PropertyOffering`, and creates approved searchable chunks — the published text is split into ~1500-character chunks on paragraph boundaries (`_chunk_text`) rather than embedded as one undifferentiated blob, so a long document (e.g. a multi-page brochure) stays independently searchable section by section instead of all diluting into a single embedding.
5. **Retrieval** (`knowledge_search`, `media_content`) — only approved, tenant-scoped records/media are ever returned to the simulator or dashboard.

## Rollback

`rollback` creates a **new** publication event restoring a prior snapshot — history is preserved, not deleted. Run it when a published correction turns out to be wrong:

- Identify the target version from `list_versions`.
- Call rollback with that version; confirm the canonical offering and dashboard reflect the restored values.
- The rollback itself is attributed to the acting approver like any other publication.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `409`/stale-version error on review or publish | Someone else edited the document since you loaded it | Re-fetch `list_versions`, redo the edit against the current version |
| Upload rejected at signature check | File extension doesn't match actual content (`_detect`) | Re-export from the original source format; do not rename a file to bypass the check |
| PDF fields never auto-populate | Expected — PDFs require manual mapping | Enter fields manually in review at `rowIndex: 0` (the PDF still uploads successfully and its text is searchable once published) |
| `409 UNRESOLVED_EXTRACTION` on publish | Not all four required fields (`configuration`, `price_min_inr`, `carpet_area_sqft`, `possession`) have been reviewed yet for that `rowIndex` | Review the missing field(s) at the same `rowIndex` before publishing it |
| A multi-configuration CSV/XLSX only shows one row | You're reading the old `fields` response shape | `GET .../extraction` now returns `rows: [{rowIndex, fields}]` — one entry per configuration in the file |
