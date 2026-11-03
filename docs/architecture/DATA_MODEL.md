# The data model — your nouns

All tables live in `app/models.py`, built on SQLAlchemy 2.0's typed `Mapped[...]` style. Every table (except pure lookup tables) carries `developer_id → developer_config.id` for tenant isolation.

## Identity & access

| Model | Purpose | Notable columns |
|---|---|---|
| `DeveloperConfig` | One row per tenant ("the developer org") | `slug` — unique, used everywhere to scope queries |
| `User` | A staff member (admin, data manager, sales advisor…) | `token_hash` — SHA-256 of a static bearer token; nullable (OAuth-only users have none). `google_subject` — nullable, unique; pinned to a specific Google account on first successful OAuth login (see "Sessions" below) |
| `UserSession` | A revocable, expiring OAuth-issued browser session — added for production Google login (`app/oauth.py`) | `token_hash` — SHA-256 of a random per-login session token, unique. `expires_at`, `revoked_at` — unlike the static `User.token_hash`, these are individually invalidated by logout without touching the user's other credentials |
| `Role` / `user_roles` | Many-to-many RBAC | Role names like `DEVELOPER_ADMIN`, `DATA_MANAGER`, `AUTHORIZED_APPROVER` are checked as plain strings, not an enum — simple but means a typo in a role name fails silently (403, not 500) |

**How login actually resolves to a `User` now** (`app/auth.py:current_user`): the cookie/bearer token is first checked against `UserSession` (OAuth sessions — expiring, revocable); if no match, it falls back to the static `User.token_hash` check (dev-login tokens, or any future static API tokens for scripts/automation). Both paths land on the same `User`/`Role` model, so `require_roles()` and the rest of the authorization logic don't care which login method was used.

## Sales funnel

| Model | Purpose |
|---|---|
| `Customer` | One per `(developer_id, sender_id/phone)` — the WhatsApp identity |
| `Lead` | One per customer; carries the accumulating `preferences` JSON and a `status` (`BEING_QUALIFIED → QUALIFIED`) |
| `Conversation` | The stateful object: `workflow_state` (WELCOME/LOCATION/CONFIGURATION/BUDGET/MATCH), `ownership_state` (BOT_ACTIVE/HUMAN_PENDING/HUMAN_ACTIVE/CLOSED), and an optimistic-concurrency `version` int |
| `Message` | Every inbound/outbound text, with a `retention_expires_at` (30 days) — purged by `app/retention_cli.py` |
| `Appointment` / `ScheduledFollowup` | Advisor-created, also version-stamped for optimistic concurrency |

## Catalog & documents (the RAG side)

| Model | Purpose |
|---|---|
| `Project` / `PropertyOffering` | The actual sellable inventory — only offerings under a `Project` with `publish_status == PUBLISHED` and `is_displayed` can be quoted |
| `Document` / `DocumentVersion` | Uploaded source files; every edit creates a new immutable version (checksum-deduplicated via `UniqueConstraint(developer_id, checksum_sha256)`) |
| `ExtractedField` | Structured values pulled from a document version, flagged `has_conflict` if extraction disagrees with existing catalog data — requires human review. `row_index` groups fields into one record per catalog row/table (a multi-configuration document produces multiple `row_index` groups, each reviewed/published independently) |
| `DocumentChunk` | Text chunks with a 32-dim `pgvector` embedding and an HNSW index (`ix_document_chunks_embedding_hnsw`) for semantic search; gated by `is_approved` — unapproved chunks never surface in `knowledge_search` |
| `CatalogPublication` | An audit-trail snapshot (`snapshot_before`/`snapshot_after` JSON) every time a document is published or rolled back |

## Inbound/outbound plumbing

| Model | Purpose |
|---|---|
| `InboundEvent` | One row per webhook delivery attempt — the idempotency ledger described in `MESSAGE_PIPELINE.md` |
| `OutboxMessage` | Transport-agnostic send queue, keyed by `idempotency_key`. `status` moves `ACCEPTED → DELIVERED`/`FAILED` once `app/outbox.py`'s worker actually dispatches it; `provider_message_id` stores the transport's own message ID once sent |
| `LeadSourceEvent` | Same idempotency pattern but for inbound *leads* (website forms, Google Sheets fixtures, Meta Lead Ads) via `app/connectors.py` |
| `OperationalAlert` | Ops-facing alerts (e.g. "follow-up blocked by missing consent"), with `delivered_at` tracked separately from `created_at` so email delivery can be retried/no-op independently of the business event |

## Migration history note

The `User.token_hash` column was `NOT NULL` until migration `20261103_0009_oauth_sessions.py`, which made it nullable (OAuth-only users have no static token) and added `google_subject` + the `user_sessions` table. That migration's `downgrade()` will fail if any `User` row has a `NULL` token_hash at the time — expected and documented in the migration itself, matching this project's existing convention of flagging non-trivially-reversible migrations rather than pretending every downgrade is free.
