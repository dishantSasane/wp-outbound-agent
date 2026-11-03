# Security operations

Operational companion to `11-OPERATIONS-AND-SECURITY.md`'s security baseline — what to check and do, not just what's required.

## Routine checks

| Area | Check | Where |
|---|---|---|
| Authn/session | No request reaches a protected route without `current_user` resolving a token | `app/auth.py` — enforced at the dependency, not per-route |
| Production token hygiene | `APP_DEVELOPMENT_AUTH_TOKEN`/`APP_DEVELOPMENT_ADVISOR_TOKEN` unset | `app/config.py:reject_development_token_in_production` fails startup if violated |
| Session cookie | `breakpoint_session` is `httponly`, `samesite=strict`, `secure=True` by default; `APP_LOCAL_INSECURE_COOKIE` must be unset/false in production — it exists only to allow plain-HTTP localhost dev | `app/main.py:development_login`, `app/config.py` |
| Tenant isolation | Every query filters by `developer_id`/`tenant_slug` | spot-check new endpoints against `ROLE_ACCESS_MATRIX.md` and existing queries in `app/*.py` |
| Upload validation | Extension + content-signature check, size cap, checksum dedupe | `app/documents.py:_detect`, `upload_init` |
| Webhook signatures | Website HMAC verified on raw body before parsing; fails closed if secret absent | `app/connectors.py` |
| Secrets in logs | No bearer tokens, webhook secrets or raw phone numbers in application logs | grep logs for `Authorization`/token values after any incident |
| Dependency freshness | `pip list --outdated` / `pyproject.toml` reviewed for known CVEs | before each production deploy |

## Diagnostics to have visible (per `11-OPERATIONS-AND-SECURITY.md`)

Queue lag, webhook failures, token/AI errors, blocked validator messages (`app/conversation.py:validate_outgoing` rejections), storage/database availability, OAuth disconnects, document extraction failures, delivery/retries, expired consent, provider quota/rate issues, last successful import. None of these are implemented as dashboards yet beyond the persisted operational-alert rows added in M7 — this section is the target state for M8's monitoring work, not a claim that it exists.

## Incident response

1. **Suspected credential leak** (token, webhook secret) — rotate immediately per `SECRETS_INVENTORY.md`, invalidate the old hash, check audit rows for use of the leaked credential during the exposure window.
2. **Suspected cross-tenant data exposure** — stop the affected endpoint (feature-disable or redeploy a fix), identify every query in the code path and confirm each one filters by `developer_id`, check audit/access logs for which tenants' data the bug could have returned.
3. **Validator bypass / unauthorized commercial claim sent** — `app/conversation.py:validate_outgoing` blocks common unapproved claims server-side; if one got through, treat it as a logic bug in that function first, not a prompt-engineering problem — the LLM has no authorization to approve discounts/prices regardless of what it outputs (`00-START-HERE.md` execution rule).
4. **Consent violation** (message sent without active opt-in) — compliance incident, escalate per `RETRY_AND_RECOVERY.md`, audit how the send bypassed `validate_outgoing`'s consent check.

## Threat review checklist (run before each production go-live)

- SSRF: no outbound fetch of a user/customer-supplied URL without an allowlist (relevant to any future connector that follows a provided link).
- SQL injection: confirm no raw string-interpolated SQL exists outside parameterized SQLAlchemy queries.
- Stored XSS: dashboard renders user-supplied text (lead names, messages) — confirm `dist/*.js` escapes output (see `esc()` usage in `dist/pages.js`) before rendering.
- Rate limiting: `APP_SIMULATOR_MESSAGES_PER_MINUTE` bounds the simulator; confirm an equivalent bound exists on the real inbound webhook endpoint before go-live.
- Media access: confirm `media_content` requires `current_user` and filters by tenant — never a public URL.
