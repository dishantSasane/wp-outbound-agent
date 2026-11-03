# Production readiness

A single status view: what's been verified solid, what was found broken and fixed, and what's still an open decision before a real client goes live. Everything here is backed by a specific commit, test, or runbook section — this file is a summary and index, not the source of truth for any individual item.

For how the code works, start at [`architecture/README.md`](architecture/README.md). For how to operate it, start at [`runbooks/README.md`](runbooks/README.md).

## Verified solid (no action needed)

| Area | Status | Where it's proven |
|---|---|---|
| Tenant isolation | One database per developer, every query scoped to `settings.tenant_slug` | `architecture/OVERVIEW.md` § Tenant selection, `tests/test_auth_rbac.py::test_valid_token_from_another_tenant_is_rejected` |
| Webhook authenticity | HMAC-verified, fails closed if unconfigured | `architecture/MODULE_GUIDE.md` § connectors.py, `tests/test_connectors.py` |
| Idempotency | Inbound events, outbox sends, lead ingestion all keyed and replay-safe | `architecture/MESSAGE_PIPELINE.md` § 1 |
| Conversation safety | `choose_reply()`/`validate_outgoing()` split — nothing unapproved reaches a customer | `architecture/MESSAGE_PIPELINE.md`, `tests/test_simulator.py` |
| Document publish safety | Nothing reaches the live catalog without an `AUTHORIZED_APPROVER`'s explicit `publish()` call | `runbooks/DOCUMENT_APPROVAL.md`, `tests/test_documents.py` |
| Authentication | Google OAuth: PKCE, server-verified ID tokens, no self-registration, revocable sessions | `architecture/MODULE_GUIDE.md` § oauth.py, `tests/test_oauth.py` |
| Dependency hygiene | `pip-audit` clean, runs in CI on every push | `.github/workflows/ci.yml` |
| Migration reversibility | Every migration round-trips (upgrade → check → downgrade → upgrade), enforced in CI | `.github/workflows/ci.yml` |

## Found broken, now fixed (this session)

| Finding | Fix | Verification |
|---|---|---|
| Outbound WhatsApp messages were recorded as sent but never actually dispatched — the real Meta client existed and nothing called it | `app/outbox.py` + `app/outbox_cli.py` | `tests/test_outbox.py`, manual trace confirming `send_text()` is now reachable |
| `Conversation.channel` was never set to the real transport, which would have hidden advisor replies from the new delivery worker | `get_or_create_conversation(channel=...)` | Same test suite above |
| Document extraction only read the first CSV/XLSX row or first DOCX table — a multi-configuration catalog silently lost all but one | Multi-row extraction (`row_index`) | `tests/test_documents.py::test_multi_row_csv_extracts_and_publishes_each_configuration_independently` |
| PDF uploads threw a fatal error and could never complete, contradicting the documented manual-entry path | PDF uploads now succeed; manual entry via `review()` | `tests/test_documents.py::test_pdf_upload_succeeds_and_requires_manual_field_entry` |
| Long published documents were embedded as one undifferentiated blob | Paragraph-boundary chunking (`_chunk_text`) | `tests/test_documents.py::test_long_published_text_is_split_into_multiple_searchable_chunks` |
| DB connection pool left at SQLAlchemy's low default (5/10) | Explicit `APP_DB_POOL_SIZE`/`APP_DB_MAX_OVERFLOW` (default 10/20) | `app/database.py` |
| `pypdf` had 7 known CVEs at the previously-pinned version | Bumped to patched range | `pip-audit` clean |
| Session cookie security tied to the same flag that gates dev-login (would've shipped insecure on a real HTTPS deploy using `environment=local`) | Decoupled via `APP_LOCAL_INSECURE_COOKIE` | `tests/test_auth_rbac.py` |
| No production login existed at all — `development-login` is local/test only | Google OAuth (`app/oauth.py`) | `tests/test_oauth.py` |
| Stale/misleading UI copy (inbox showed a fabricated demo script over real messages; upload modal claimed "browser preview only" for a flow that was always real) | Copy now conditional on `runtimeMode`/`service.mode` | Verified live in browser (Playwright) |

## Open decisions (not bugs — deliberate scope calls that need a yes/no before relying on them)

| Decision | Current state | What's needed to close it |
|---|---|---|
| Document field extraction accuracy | Deterministic parsing (exact for CSV/XLSX/DOCX) + mandatory human review before publish; no AI layer | Optional: add an AI pre-fill suggestion on the exception path (PDF, unrecognized spreadsheets) only — cost estimated at cents to ~$2/document with Claude Haiku + Batch API. The human-review gate stays either way. See conversation history for the full cost breakdown. |
| Semantic search quality | `_embedding()` is a deterministic hash-based stub, not a real neural embedding | Replace with a real embedding provider if search relevance is ever reported as a problem — schema already supports it |
| Horizontal scaling | Single instance per tenant; "redeploy the container" is the whole scaling story | Fine at current scale; revisit if/when real throughput data says otherwise |
| Production monitoring dashboards | Diagnostics exist as `OperationalAlert` rows only, no dashboard | Tracked as future work in `architecture/OPEN_QUESTIONS.md` |
| PDF parsing sandboxing | Runs in-process, unsandboxed; acceptable given upload access is role-restricted | Revisit if upload access is ever opened more broadly |

## Before any real client's first go-live, specifically

This is the actual go/no-go list — everything above is context, this is the checklist:

1. [ ] Google OAuth client created for *this* client specifically (never reuse the demo's) — `runbooks/PROVIDER_SETUP.md`.
2. [ ] First `DEVELOPER_ADMIN` user inserted with their real email, no static token — `runbooks/DEPLOYMENT.md` step 6.
3. [ ] `app/outbox_cli.py` scheduled (cron/systemd timer) — without this, nothing sends. This is the single easiest thing to forget.
4. [ ] `app/alerts_cli.py` and `app/retention_cli.py` scheduled.
5. [ ] Restore drill run at least once (`runbooks/BACKUP_AND_RESTORE.md`).
6. [ ] `runbooks/SECURITY_OPERATIONS.md`'s threat review checklist run fresh for this deployment.
7. [ ] At least one real catalog document uploaded, reviewed, and published, confirming the simulator returns it before connecting any real customer channel.
8. [ ] Dedicated database, storage, and secrets confirmed isolated from every other client (`runbooks/DEPLOYMENT.md`).
