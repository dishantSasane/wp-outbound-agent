# What this system actually does

**Breakpoint Property Desk** is a backend (FastAPI + PostgreSQL + pgvector) that runs a semi-automated WhatsApp sales agent for a real-estate developer. A prospective buyer messages a WhatsApp number, a deterministic (not LLM-based) conversation engine asks qualifying questions — location, configuration (e.g. "2 BHK"), budget — and if it finds a *published, approved* property that matches, it replies with the price and possession date pulled from a developer-approved catalog. If the conversation gets risky (someone asks for a discount, tries to override instructions, or the bot can't find an approved match), it hands off to a human sales advisor through the inbox.

Separately, there's an admin dashboard (served from `dist/`) where the developer's team uploads property documents (CSV/XLSX/DOCX catalogs, PDFs, photos), extracts structured fields, reviews them, and *publishes* them — only published, approved data can ever be quoted to a customer.

Team members sign in either with Google OAuth (production, `app/oauth.py`) or a local dev token (`local`/`test` environments only, `app/main.py:development_login`).

The whole system is single-tenant per deployment: every table carries a `developer_id`, and one running backend instance serves exactly one developer (`DEPLOYMENT.md`) — see §"Tenant selection" below for what that actually means in code.

**Why this matters for reading the code:** almost every "surprising" design choice in this codebase — no LLM in the hot path, server-owned authorization, idempotency keys everywhere, an approval-gated publish pipeline — exists because the one thing this product cannot do is *let the bot say something false or unapproved to a real customer*. Keep that constraint in your head; it explains most of the code.

## The files/tables that matter most (by how much depends on them)

| Rank | Node | Why it's central |
|---|---|---|
| 1 | `User` | Every authenticated endpoint depends on it via `current_user()`/`require_roles()`; also the FK target for audit trails, document ownership, appointment assignment. |
| 2 | `APIError` | The single exception class used for every HTTP error across every router — caught once in `main.py`'s `api_error_handler`. Carries `status_code`, `code`, `message`, optional `details`. |
| 3 | `Base` | SQLAlchemy's `DeclarativeBase` — every one of the models inherits from it. Touching this touches the whole schema. |
| 4 | `utc_now()` | One-liner (`datetime.now(timezone.utc)`) used as the default for nearly every timestamp column — exists so tests can monkeypatch "now" in one place. |
| 5 | `Project` | Parent of offerings, documents, media, appointments — the "which building are we talking about" anchor. |
| 6 | `publish()` | In `app/documents.py` — flips a document version from reviewed draft to live catalog data. High fan-in because it touches `Document`, `DocumentVersion`, `ExtractedField`, `PropertyOffering`, and `CatalogPublication` in one transaction. |
| 7 | `process_simulator_message()` | Described fully in `MESSAGE_PIPELINE.md` — the conversation funnel every inbound message passes through. |
| 8 | `DeveloperConfig` | Tenant root — nearly every table's FK chain terminates here. |

**Practical takeaway:** if you're reviewing a PR, check whether it touches `User`, `APIError`, or `Base` — a bug there doesn't stay local.

## Security & trust boundaries

These are the decisions that matter most if you're extending this system or reviewing it for risk.

### Tenant selection happens server-side, not per-request

`current_user()` in `app/auth.py` filters by `DeveloperConfig.slug == settings.tenant_slug` — a value read from environment config at startup, not from the request. In other words: **one running backend instance serves exactly one tenant**, even though the schema is fully multi-tenant-shaped. Isolation is achieved by *deploying one instance per developer* (`docs/implementation/DECISIONS.md`), not by multiplexing tenants inside one instance. If someone later tries to add multi-tenant routing (e.g. picking the tenant from a subdomain or header), every query that implicitly trusts `settings.tenant_slug` needs re-auditing — that's a wide, not narrow, change.

### Credentials are hashed, never stored or logged raw

`hash_token()` is just `sha256(token)` — no salt, no bcrypt/argon2. That's a deliberate (if slightly unusual) choice for *bearer API tokens* (high-entropy random strings, not user-chosen passwords where salting-against-rainbow-tables matters) — comparison is done with `hmac.compare_digest` to avoid timing attacks on the hash comparison itself. This would be a real weakness if these were user passwords; it's a reasonable shortcut for machine-generated bearer tokens. OAuth-issued session tokens (`app/oauth.py`) use the same `hash_token()`/`UserSession.token_hash` pattern — see `DATA_MODEL.md`.

### Webhook signatures are the only thing that makes an inbound HTTP request trustworthy

Both the website connector and the Meta WhatsApp connector verify an HMAC signature over the *raw* request body before parsing anything, using `hmac.compare_digest`. If the relevant secret (`website_webhook_secret`, `meta_app_secret`) isn't configured, the connector returns `503 CONNECTOR_NOT_CONFIGURED` rather than accepting unsigned input — fail closed, not fail open.

### Every multi-step write uses optimistic concurrency, not locks

`Conversation.version`, `Appointment.version`, and the document publish/review flow all follow the same shape: client sends `expectedVersion`, server compares to the current DB value, `409` on mismatch, increments on success. No `SELECT ... FOR UPDATE` anywhere in the reviewed code — this trades a small amount of client-retry complexity for avoiding long-held row locks under concurrent webhook traffic.

### The outgoing-message validator doesn't trust the function that generated the message

Covered in full in `MESSAGE_PIPELINE.md` §"the safety net" — repeating here because it's the single most important security-adjacent pattern in the whole codebase: **never let the function that decides what to say be the only thing that checks whether it's safe to say it.**

### Production login (added after the initial build)

`app/oauth.py` implements Google OAuth for production use, replacing reliance on the local-only dev token outside `local`/`test`. It inherits the same tenant-scoping rule above: a Google account only ever authenticates within the one tenant this deployment's `settings.tenant_slug` points to — there's no cross-tenant query path for it to reach, by the same architecture as everything else. See `MODULE_GUIDE.md`'s `app/oauth.py` section for the mechanics (PKCE, state-nonce CSRF protection, ID-token verification, subject pinning, revocable sessions).
