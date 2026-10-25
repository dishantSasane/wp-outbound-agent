# Breakpoint Property Desk

A responsive, 12-screen, interactive frontend design preview for a developer-specific WhatsApp property enquiry service. Inspired by the actual Breakpoint brand palette: midnight #04070d, ice blue #a6daff and slate #8595ab; adapted to readable light work surfaces.

## Screens
Home, Leads, WhatsApp Inbox, Site Visits, Properties, Documents, Document Review, Media Library, WhatsApp Assistant, Follow-ups, Reports, Team & Settings. The last screen groups team, connections and business settings. Lead and property details are accessible drawers; scheduling and uploading are guided dialogs.

## Running
Buildless ES modules: serve `dist` with any HTTP static server. No dependency installation or build is required.

For the Phase 1 backend foundation, PostgreSQL migrations, seed command and API server, follow [`docs/runbooks/LOCAL_SETUP.md`](docs/runbooks/LOCAL_SETUP.md). The frontend remains explicitly in demo mode until the M5 API adapter integration; starting the backend does not silently convert browser demo actions into production actions.

## Data boundary
This is a frontend preview, not a live WhatsApp service. Every screen labels demo data. The service adapter in `dist/service.js` owns local state and chat operations. Replace it with an authenticated backend implementation; `dist/contracts.d.ts` specifies representative typed contracts. `dist/data.js` contains all initial sample business records. Data persists locally where browser storage is available. Reset is available in business settings.

No WhatsApp messages, invitation emails, document extraction, calendar connections, production authentication or backend authorization are implemented or claimed. Uploaded documents retain metadata only and show Awaiting extraction. Media uploads are browser previews. Large images may exceed localStorage capacity; durable file handling requires backend object storage. All property images and document content are illustrative.

The M1 backend now provides PostgreSQL/Alembic foundations, tenant-scoped identity/RBAC scaffolding, liveness/readiness, request IDs, consistent errors and synthetic local fixtures. Its bearer-token bootstrap is restricted to local/test profiles and is not production authentication. Messaging, document processing, dashboard API integration and external providers remain later milestones.

The M2 backend adds a development-only WhatsApp simulator endpoint backed by the persisted production conversation pipeline: deterministic qualification, approved-catalog matching, inbound idempotency, transactional outbox records, opt-out suppression, outgoing commercial-policy validation, usage evidence and optimistic human takeover. It does not send live WhatsApp messages or call an LLM.

The M3 harness can exercise overlapping deterministic conversations through the real HTTP API: `.venv/bin/python -m app.load_test --token "$APP_DEVELOPMENT_AUTH_TOKEN" --customers 200 --turns 2 --workers 25`. Results are simulator/PostgreSQL measurements only and do not represent live Meta or LLM throughput.

## Production integration requirements
- Developer-specific deployment, backend, PostgreSQL database and document storage.
- Server authentication and role-based authorization for every read and write.
- Atomic conversation ownership with version checks; idempotent sends and backend acceptance before success.
- Live WhatsApp consent, opt-out, messaging-window and approved-template validation.
- Document storage and extraction with versioned field sources. Server-enforced approvals, conflict checks and audit history before publishing.
- Manual visit confirmation unless calendar provider availability has actually returned. Server checks for time conflicts.
- Invite delivery, verified role changes, provider connections and failure-alert delivery.
- Durable audit and retention settings; the demo never deletes customer history.

## Assets
Illustrative property photographs from Unsplash. All interface icons and architectural / floor-plan SVGs are authored in source. No CRM integrations, payment gateways, calling agent, negotiations or booking payments are included.

# wp-outbound-agent
