# Document approval workflow

Covers `app/documents.py`. Publication is approval-gated and auditable end to end (ADR per M4 report); nothing publishes without an explicit approver action.

## Flow

1. **Upload** (`DATA_MANAGER`/`AUTHORIZED_APPROVER`/`DEVELOPER_ADMIN`) — `upload_init` checks extension/signature, size against `APP_MAXIMUM_DOCUMENT_BYTES`, dedupes by checksum, writes to the private store under `APP_STORAGE_ROOT`.
2. **Extraction** — CSV/XLSX/DOCX produce typed staged fields with provenance (`_extract_structured`/`_extract_csv`). PDFs are checked for extractability but require manual field mapping; nothing is silently guessed from a PDF.
3. **Review** (`review`) — a manager corrects staged fields. Each correction requires the document's current version; a stale version is rejected rather than silently overwritten.
4. **Publish** (`publish`, `APPROVERS` only: `AUTHORIZED_APPROVER` or `DEVELOPER_ADMIN`) — transactional, conflict-checked against the expected version. Records a before/after snapshot (`_snapshot`/`_apply`) and the signing user, updates the canonical `PropertyOffering`, and creates approved searchable chunks.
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
| PDF fields never auto-populate | Expected — PDFs require manual mapping | Enter fields manually in review, or supply a CSV/XLSX/DOCX source instead |
