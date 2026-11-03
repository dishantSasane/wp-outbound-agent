# Module guide — a tour of `app/*.py`

One section per file (or tight group of files), in the order you'd actually want to read them. Grouping follows how the code naturally clusters by feature, not alphabetical order.

## Foundations — read first

**`app/errors.py`** (17 lines). One class, `APIError(status_code, code, message, details=None)`. Every router raises this instead of a bare HTTP exception; `app/main.py`'s `api_error_handler` catches it once and turns it into the same `{"error": {...}}` JSON envelope everywhere.

**`app/database.py`** (35 lines). Defines `Base` (SQLAlchemy's `DeclarativeBase`, with an explicit naming convention so every index/constraint has a predictable name like `ix_users_email`), the `engine`, and `get_db()` — the FastAPI dependency every endpoint uses to get a `Session`. Also the one place SQLite-vs-Postgres branching happens (`StaticPool` for SQLite test runs).

**`app/config.py`** + **`app/auth.py`** — read together. `config.py` is a `pydantic-settings` `Settings` class; every `APP_*` environment variable in `SECRETS_INVENTORY.md` maps to a field here. `auth.py`'s `current_user()` is the single authentication entry point: it accepts either an `Authorization: Bearer` header or the `breakpoint_session` cookie, checks it first against `UserSession` (OAuth logins), then falls back to `User.token_hash` (dev-login/static tokens) — see `DATA_MODEL.md` for why there are two paths. `require_roles(*names)` is a dependency factory wrapping `current_user()` with an RBAC check — a very small, very reusable primitive used by every protected router.

## `app/main.py` — app entrypoint & middleware

The FastAPI app object, six routers mounted (`inbox`, `simulator`, `documents`, `connectors`, `sales`, `oauth`), one HTTP middleware (`secure_request_context`) that: redirects unauthenticated root requests to `/login.html`, validates/generates an `X-Request-ID` against a strict regex (never trusts a client-supplied ID blindly — it's validated against a pattern first), and stamps every response with `nosniff`/`DENY`/`no-referrer`/`no-store` headers. Two global exception handlers turn `APIError` and Pydantic's `RequestValidationError` into the same JSON envelope shape (`{data, error, requestId}`) used everywhere. Also defines `development_login` (the local/test-only login) and `logout` (now also revokes the matching `UserSession` server-side — see `app/oauth.py` below for why that matters).

## `app/models.py` — read top to bottom once

Covered in full in `DATA_MODEL.md`. It's the vocabulary for everything else in this directory — read it before any of the router files below, or their queries won't make sense.

## `app/conversation.py` — the core business logic

Covered in full in `MESSAGE_PIPELINE.md`. The file most likely to need changes if "what the bot says" ever changes. Contains `process_simulator_message()` (the funnel every inbound message passes through), `choose_reply()` (the deterministic "brain"), and `validate_outgoing()` (the independent safety check that doesn't trust `choose_reply()`'s output).

## `app/connectors.py` — lead intake & webhook verification

Ingests leads from website forms, Google Sheets fixtures, and Meta Lead Ads, plus the Meta WhatsApp Cloud webhook (which hands off into `conversation.py`). Every external ingestion path (`_ingest()`) follows the same shape: validate phone as E.164, idempotency-check on `(developer_id, source, external_event_id)`, upsert `Customer → Lead`, write a `ConsentRecord`. Webhook signatures are verified with `hmac.compare_digest` (timing-safe) against per-source secrets (`website_webhook_secret`, `meta_app_secret`) — notice this is the *same* HMAC-verify-then-process shape used three separate times (website, Meta webhook, Meta verify-challenge), a candidate for extraction if a fourth connector is ever added. Also has null-guards on the tenant lookup (returns `503 CONNECTOR_NOT_CONFIGURED` rather than crashing if the deployment's `DeveloperConfig` row is somehow missing) and a generous replay-age check on inbound Meta messages (defense-in-depth on top of the idempotency check above).

## `app/documents.py` — the upload → extract → review → publish → rollback lifecycle

The largest single file, and the core of the document-approval pipeline described in `docs/runbooks/DOCUMENT_APPROVAL.md`:

1. `upload_init()` registers the intended filename/mime/size; `upload_content_async()` actually receives bytes, computes a SHA-256, and re-detects the real MIME type from magic bytes (`_detect()`) rather than trusting the client's declared type — rejects on mismatch.
2. `_extract_structured()` dispatches by detected MIME and returns **one record per data row**, not just the first: CSV/XLSX via stdlib `csv`/`openpyxl` (`_extract_csv` loops every row), DOCX via `python-docx` (`_extract_tables` loops every table in the file, skipping ones that don't parse as a catalog table), PDF via `pypdf` returns zero records — free text from a PDF is never trusted enough to populate a price automatically, but the upload still succeeds and the extracted text is stored for search; an approver enters fields manually in `review()` instead of the system guessing. Each record is tagged with a `row_index`, so a catalog listing several unit configurations in one file becomes several independently-reviewable/publishable rows rather than silently discarding all but the first.
3. `review()` lets a `DATA_MANAGER`/`DEVELOPER_ADMIN`/`AUTHORIZED_APPROVER` correct or originate fields (max 4 at a time, from a fixed allow-list of column names) for one `row_index` — this is also the manual-entry path for a PDF's zero auto-extracted fields, and where `has_conflict` fields get resolved by a human.
4. `publish()` takes a `row_index` and requires `expected_version` (optimistic concurrency again) — only one of `AUTHORIZED_APPROVER`/`DEVELOPER_ADMIN` can call it. Each configuration in a multi-row document is published independently. Writes a `CatalogPublication` snapshot, flips the live `PropertyOffering` row, and splits the version's full extracted text into ~1500-character chunks on paragraph boundaries (`_chunk_text`) before embedding — a long document stays independently searchable section by section instead of one undifferentiated blob whose embedding would dilute to meaninglessness.
5. `rollback()` takes a `publication_id` and restores `snapshot_before` — full undo, which is why snapshots store the complete before/after state rather than a diff.

The `_embedding()` function is worth a second look: it's a **deliberately deterministic, dependency-free embedding** (hash each token, bucket into one of 32 dimensions, sign by a hash bit, L2-normalize) — not a real neural embedding. It exists so semantic search works offline/in tests without calling an embedding API. The 32-dim `pgvector` column and HNSW index are real infrastructure sitting underneath a placeholder algorithm — a classic "shape is production-ready, substance is a stub" pattern. Chunking (above) fixes the "one giant undifferentiated blob" problem; it does not fix embedding *quality* — if search relevance ever matters, `_embedding()` is still the function to replace with a real provider call, and the schema already supports it.

## `app/sales.py` — advisor-facing endpoints

List conversations/messages, post an advisor reply (`advisor_message()` — requires the advisor to currently *own* the conversation, checked the same way `choose_reply()` checks ownership), create/update appointments (`AppointmentCreate.valid_window` validator rejects an end time before the start time), create follow-ups. `create_followup()` is gated on active consent — this is the enforcement point referenced in `docs/runbooks/RETRY_AND_RECOVERY.md`: if a follow-up is attempted without active consent, it's blocked *and* an `OperationalAlert` is recorded via `app/alerts.py`.

## `app/inbox.py` — advisor claim/release (human handoff)

Implements the ownership transitions that move a conversation between bot and human: `claim_conversation()` checks `expected_version` against the DB row and raises a `409 Conflict` (`conflict_or_not_found()`) if stale — this is what `ownership_state` transitions through to move a conversation from bot to human and back.

## `app/oauth.py` — production login (Google OAuth)

Added after the initial build, to replace reliance on the local-only dev token in production. Full module docstring lives in the file itself; summary:

- `GET /api/v1/auth/oauth/google/start` generates a random `state` + PKCE `code_verifier`, stores both only in an `httponly` cookie (never a URL param an attacker could forge), redirects to Google.
- `GET /api/v1/auth/oauth/google/callback` checks the returned `state` against the cookie (CSRF protection), exchanges the code for an ID token, and verifies that token's signature/issuer/audience/expiry using Google's own `google-auth` library against Google's live public keys — never a hand-rolled check, never a trusted client-supplied claim.
- No self-registration: a Google account only authenticates if a `User` row with that email already exists for this tenant (an admin must create it first — see `docs/runbooks/DEPLOYMENT.md` step 6).
- First successful login pins `google_subject` to that `User` row, so a later token claiming the same email from a *different* Google account is rejected, not silently trusted.
- Issues a `UserSession` (random token, hashed, expiring) rather than reusing the static dev-login pattern — see `DATA_MODEL.md` for why that distinction matters for logout/revocation.

## `app/transports.py` + `app/outbox.py` + `app/outbox_cli.py` — outbound message transports & dispatch

`transports.py` defines a tiny `Protocol` (`OutboundTransport.send_text()`) with one real implementation, `MetaCloudTransport`, which fails closed (`is_configured` returns `False`, raises rather than silently no-op-sending) if credentials are absent. This is the seam where a second real channel (SMS, a different WhatsApp BSP) would plug in without touching `conversation.py`.

`outbox.py`'s `deliver_pending_outbox()` is the actual dispatcher — it reads `OutboxMessage` rows with `status="ACCEPTED"` per transport, calls `send_text()`, and marks each `DELIVERED`/`FAILED` (recording an `OperationalAlert` on failure via `app/alerts.py`). Writing an outbox row and actually sending the message used to be two unconnected halves of the same feature — nothing ever called `send_text()`. `outbox_cli.py` is the scheduled entry point (same pattern as `alerts_cli.py`/`retention_cli.py`) — **it must be scheduled in every deployment** (`docs/runbooks/DEPLOYMENT.md` step 9) or messages are accepted into the database and never actually leave.

## `app/alerts.py` + `app/alerts_cli.py` — operational alerts & delivery

`record_alert()` writes an `OperationalAlert`; `deliver_pending_alerts()` (run on a schedule via the CLI) emails every `OPEN` alert with no `delivered_at`. If SMTP isn't configured (`smtp_configured()` checks host/from/to are all set), delivery is a safe no-op rather than an error — alerts still get recorded in the DB even if no one's listening by email yet.

## Smaller, single-purpose files (worth knowing exist, not worth a deep dive)

| File | What |
|---|---|
| `app/simulator.py` | Admin-only endpoint, lets you drive `process_simulator_message()` without a real phone |
| `app/load_test.py` | Async load harness, computes p-percentiles, used for the M3/M8 performance baselines |
| `app/storage.py` | A private object-store wrapper (local filesystem today, swappable per `DEPLOYMENT.md`'s portability note) |
| `app/retention_cli.py` | Scheduled job that purges `Message` rows past `retention_expires_at` |
| `app/seed.py` / `app/seed_cli.py` | Local/test-only fixture data — refuses to run outside `local`/`test` |
| `migrations/versions/*.py` | 9 Alembic migration files, a clean linear chain, no branching/conflicts |
| `scripts/backup.sh` / `scripts/restore.sh` | Isolated single-purpose shell scripts — see `docs/runbooks/BACKUP_AND_RESTORE.md` |
| `tests/test_auth_rbac.py` | The test suite that pins down exactly what `OVERVIEW.md`'s security section describes in prose |

## Milestone reports & runbooks (not code, but worth knowing where they live)

`docs/implementation/M0..M8-REPORT.md` + `docs/runbooks/*.md` — the project's own build log and operations manual. These reference the milestone chain and a few shared concepts (RBAC, bearer tokens, idempotency) rather than being tightly coupled to each other. Worth reading `docs/runbooks/SECURITY_OPERATIONS.md` and `ROLE_ACCESS_MATRIX.md` directly when you need them — they're reference tables, not narrative.
