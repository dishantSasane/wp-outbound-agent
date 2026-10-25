# M1 milestone report

Date: 2026-10-25  
Status: complete for the foundation exit gate

## Delivered

- FastAPI application with versioned `/api/v1` routes and generated OpenAPI.
- Typed settings with environment profiles, validated tenant slug, trusted hosts and a fail-closed ban on development tokens in production.
- SQLAlchemy 2 models for developer identity, users, roles/grants, minimal approved catalog fixtures and audit-event scaffolding.
- Alembic foundation migration with reversible PostgreSQL DDL and schema/model drift checking.
- Tenant-scoped bearer-token authentication bootstrap for local/test only; tokens are stored as SHA-256 digests and compared safely.
- Server-side RBAC for protected readiness and team access.
- `GET /api/v1/health`, protected `GET /api/v1/health/readiness`, `GET /api/v1/me`, and paginated admin-only `GET /api/v1/team`.
- Stable success/error envelopes, sanitized request IDs and baseline response security headers.
- Docker Compose PostgreSQL 17 service on host port 55432 to avoid collision with an existing local PostgreSQL service.
- Synthetic developer, admin, advisor and approved Aster Heights 2 BHK fixture; no real customer data.
- `.env.example`, secret ignores, seed CLI and local setup runbook.

## Test evidence

### Fast isolated suite

```text
.venv/bin/pytest
............                                                             [100%]
12 passed, 1 warning in 0.20s
```

The warning is an upstream FastAPI/Starlette notice that `TestClient` will migrate from `httpx` to the newer `httpx2` package. It does not affect current behavior and is recorded rather than hidden.

Tests cover public liveness/security headers, protected readiness, missing/invalid authentication, tenant-scoped identity including cross-tenant rejection, insufficient role rejection, admin team pagination, request-ID echo/sanitization and approved catalog seeding.

### Real PostgreSQL migration verification

```text
docker compose up -d db
# PostgreSQL 17 container healthy on localhost:55432

.venv/bin/alembic upgrade head
.venv/bin/python -m app.seed_cli
.venv/bin/alembic downgrade base
.venv/bin/alembic upgrade head
.venv/bin/alembic check
# No new upgrade operations detected.
```

The first drift check found a slug uniqueness representation mismatch; the migration was corrected and the full downgrade/upgrade/check cycle was repeated successfully.

### Runtime smoke test against PostgreSQL

```text
GET /api/v1/health -> 200 {"data":{"status":"ok"},...}
GET /api/v1/me with seeded local bearer -> 200, tenantSlug=aster-living
GET /api/v1/me without bearer -> 401 AUTHENTICATION_REQUIRED
```

Responses included `X-Request-ID`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, and `Cache-Control: no-store`.

## Environment variables

- `APP_ENVIRONMENT`: `local`, `test`, `provider_sandbox`, or `production`.
- `APP_DATABASE_URL`: SQLAlchemy PostgreSQL URL (local default uses port 55432).
- `APP_TENANT_SLUG`: deployment trace tenant.
- `APP_DEVELOPMENT_AUTH_TOKEN` and `APP_DEVELOPMENT_ADVISOR_TOKEN`: required only to seed local/test fixtures; forbidden in production.
- `APP_ALLOWED_HOSTS`: JSON list of accepted Host headers.

No provider keys are present or required.

## Limitations and residual risks

- The local/test bearer-token bootstrap is deliberately not a production login/session flow. Production identity, secure HTTP-only sessions/CSRF and shared rate limiting remain required before deployment.
- Audit storage exists but domain mutation audit writes begin when those mutations are introduced.
- The fast test suite uses SQLite; PostgreSQL is covered through migration/runtime smoke evidence, not full API tests yet.
- M1 includes only identity and the minimum trusted catalog fixture. The normalized lead, conversation, message, consent, queue, appointment and document tables arrive with their owning milestones.
- No WhatsApp, LLM, email, object-storage, extraction, calendar, invitation or connector operation is implemented or claimed.
- The directory is not a Git repository, so an atomic milestone commit could not be produced.

## Next milestone

M2: add normalized customer/lead/conversation/message/consent/outbox models and migrations, a transport-independent deterministic workflow, atomic human ownership, usage accounting, server-side outgoing validation, simulator transport, and adversarial pricing/discount/injection tests.

