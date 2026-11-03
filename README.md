# Breakpoint Property Desk

A developer-specific WhatsApp property enquiry platform with a FastAPI/PostgreSQL backend and the preserved 12-screen Breakpoint dashboard. It includes guarded qualification, human takeover, document approval/RAG, lead-source contracts, site visits, follow-ups, alerts and simulator/load tooling.

## Screens
Home, Leads, WhatsApp Inbox, Site Visits, Properties, Documents, Document Review, Media Library, WhatsApp Assistant, Follow-ups, Reports, Team & Settings. The last screen groups team, connections and business settings. Lead and property details are accessible drawers; scheduling and uploading are guided dialogs.

## Running
Follow [`docs/runbooks/LOCAL_SETUP.md`](docs/runbooks/LOCAL_SETUP.md) for local dev. For deploying a new client or a demo, start at [`docs/runbooks/README.md`](docs/runbooks/README.md), which maps every runbook to the scenario it covers. For how the code itself works, start at [`docs/architecture/README.md`](docs/architecture/README.md). Before any real client's first go-live, check [`docs/PRODUCTION_READINESS.md`](docs/PRODUCTION_READINESS.md) — what's verified, what's been fixed, and the actual go/no-go checklist. FastAPI serves both `/api/v1/*` and the buildless `dist/` dashboard. The default dashboard mode is connected and requires signing in (Google OAuth in production, or the local/test login exchange); append `?demo=1` only for the explicit offline design preview.

## Data boundary
Connected mode hydrates tenant-scoped teams, projects, documents, conversations/messages, visits, media and follow-ups from authenticated APIs and does not persist business data in browser storage. `dist/data.js` and localStorage are used only in explicit `?demo=1` mode. Connected-mode controls without an implemented server workflow fail visibly and never report fabricated success.

Sessions use an HttpOnly SameSite cookie. Local/test uses a fixture bearer token; production uses Google OAuth (`app/oauth.py`) and rejects development tokens entirely. Property photography remains illustrative. Live Meta, Google, calendar and SMTP behavior is not claimed without the credentials and sandbox evidence listed in [`PROVIDER_SETUP.md`](docs/runbooks/PROVIDER_SETUP.md).

Milestone evidence lives in `docs/implementation/M0-REPORT.md` through `M8-REPORT.md`. The M3/M8 harness exercises overlapping deterministic conversations through the real HTTP API: `.venv/bin/python -m app.load_test --token "$APP_DEVELOPMENT_AUTH_TOKEN" --customers 200 --turns 2 --workers 25`. Those figures are simulator/PostgreSQL measurements only and do not represent live Meta or LLM throughput.

## Production integration requirements
- Developer-specific deployment, backend, PostgreSQL database and document storage.
- Server authentication and role-based authorization for every read and write.
- Atomic conversation ownership with version checks; idempotent sends and backend acceptance before success.
- Live WhatsApp consent, opt-out, messaging-window and approved-template validation.
- Document storage and extraction with versioned field sources. Server-enforced approvals, conflict checks and audit history before publishing.
- Manual visit confirmation unless calendar provider availability has actually returned. Server checks for time conflicts.
- Provider credentials, app review/sandbox validation, production identity and scheduled operations are deployment gates documented in the runbooks.
- Durable audit and retention settings; the demo never deletes customer history.

## Assets
Illustrative property photographs from Unsplash. All interface icons and architectural / floor-plan SVGs are authored in source. No CRM integrations, payment gateways, calling agent, negotiations or booking payments are included.

# wp-outbound-agent
