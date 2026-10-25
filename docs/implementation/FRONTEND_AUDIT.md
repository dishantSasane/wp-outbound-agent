# Frontend audit (M0)

Audit date: 2026-10-25  
Audited export: `breakpoint-property-desk` Phase 1 starter

## Executive summary

The export is a coherent, responsive, buildless ES-module dashboard with 12 navigable screens. It is suitable as the UI contract for Phase 1 and should not be redesigned. All business records originate from `dist/data.js`; mutable state is held by `dist/service.js` and persisted under the browser key `breakpoint-property-desk-v1`. There are no HTTP API calls, production authentication, backend authorization, durable jobs, provider integrations, or server-side policy checks.

The demo labels its limitations accurately. Actions such as sending a message, publishing a document, confirming a visit, inviting a user, changing a role, scheduling a follow-up, or uploading a file only mutate browser state. Production mode must never silently fall back to this service.

## Evidence and commands

- `python3 -m http.server 8080 --directory dist`
- `curl -fsSI http://127.0.0.1:8080/` returned HTTP 200.
- Headless Chrome loaded Home, Leads, Inbox, Site Visits, Properties, Documents, Document Review, Media Library, WhatsApp Assistant, and Team & Settings at 1440x1000 without reported page errors.
- Baseline screenshots were captured for Home, Leads, Inbox, Document Review, Site Visits, and Settings. They remain local test artifacts under `/tmp/breakpoint-*.png` and are not product assets.
- Static inspection covered `README.md`, `CODEX-HANDOFF.md`, `package.json`, every text source in `dist`, and image metadata for all three JPEGs.

Browser automation through the Chrome DevTools MCP is not configured in this environment. Headless Chrome was therefore used for route rendering and visual baselines; interactive browser E2E remains an M0 residual item and an M5 gate.

## Export inventory

| File | Responsibility | Audit result |
|---|---|---|
| `dist/index.html` | App shell, modal and toast roots | Static, accessible language/viewport metadata; loads `app.js` |
| `dist/app.js` | Router, rendering, delegated handlers, dialogs/drawers, demo mutations | All mutations are client-side; no `fetch`, XHR or WebSocket |
| `dist/pages.js` | 12 screen render functions | Reads shared demo state and emits `data-action` controls |
| `dist/ui.js` | Escaping and reusable HTML/icon helpers | `esc` is used broadly for user-entered display values |
| `dist/data.js` | Synthetic fixture records | Contains leads, properties, documents, visits, follow-ups, team, media, review and reports |
| `dist/service.js` | Demo persistence and chat ownership methods | Uses localStorage; only send/takeover/release have service methods |
| `dist/contracts.d.ts` | Preliminary client contracts | Numeric lead/conversation IDs and incomplete endpoint coverage |
| `dist/styles.css` | Complete responsive visual system | Desktop/tablet/mobile layouts and reduced-motion rule |
| `dist/property-*.jpg` | Illustrative photos | 1200x800, 1000x680 and 1000x667 JPEGs |

## Current runtime behavior

### Navigation and UI infrastructure

- Hash routing supports `home`, `leads`, `inbox`, `visits`, `properties`, `documents`, `review`, `media`, `assistant`, `followups`, `reports`, and `workspace`.
- Dialogs, drawers, toasts, global search, notifications, keyboard search (`Ctrl/Cmd+K`), Escape handling, drawer focus trapping, mobile navigation, filtering, grid/list toggles, and CSV downloads are implemented.
- Rendering replaces the app subtree and attempts to restore input focus/selection.
- Errors from delegated actions and form submissions are surfaced via toast.

### Demo persistence and mutations

- Seed loading and reset: localStorage or a structured clone of `seed`.
- Leads: create, filter, export, assign representative and change status.
- Inbox: claim/release a conversation and append locally timestamped replies after claim.
- Visits: request, reschedule, manually confirm, complete and cancel.
- Properties: create a draft and navigate to document upload for updates.
- Documents/review: retain upload metadata only, edit extracted sample fields, request clarification, compare a hard-coded version, and publish sample values into the first property.
- Media: preview a local image as a data URL, rename, and archive.
- Assistant: pause/activate, edit/publish greeting, and run a scripted visual preview.
- Follow-ups: create, pause/resume, inspect and block an opted-out fixture.
- Team/settings: draft invitations, modify roles/access, show integration setup guidance, save notification preferences/settings, and reset demo data.
- Reports: render fixture aggregates and export derived fixture CSV values.

## Controls and production mapping

| Screen / visible action | Current implementation | Required endpoint / service | Minimum role | Production validation and audit effect |
|---|---|---|---|---|
| Home summary, attention lists, integration state | Fixture aggregation | `GET /api/v1/summary`, scoped `GET /api/v1/health`, `GET /api/v1/notifications` | authenticated team member | Tenant scope; date range; record dashboard access only where policy requires |
| Leads list/filter/export | Client filtering and Blob CSV | `GET /leads` with pagination/filtering; server export job/response | sales advisor+ | Tenant scope, export permission, PII-safe audit for exports |
| Add lead | Pushes into array | `POST /leads` with idempotency/source/consent metadata | sales advisor+ | Normalize phone, dedupe, validate consent evidence; audit creation |
| Lead detail/update/assign | Direct object mutation | `GET/PATCH /leads/{id}`, `POST /leads/{id}/assign`, `GET /leads/{id}/activity` | assigned advisor or manager per action | UUID mapping, optimistic version, allowed transitions, assignee scope; audit diffs |
| Inbox list/messages | Fixtures and local appended messages | `GET /conversations`, `GET /conversations/{id}/messages` | assigned advisor/manager | Tenant/assignment scope, retention redaction, server pagination |
| Take over / return | Boolean in `handled` | `POST /conversations/{id}/claim|release` | advisor/manager | Required `expected_version`, atomic ownership, queue fencing; audit owner transition |
| Send reply | Appends local object | `POST /conversations/{id}/messages` | active human owner | Idempotency key, consent/window/template policy, final ownership check; record accepted—not delivered—and audit request ID |
| Visit list/request | Fixture list / pushes array | `GET/POST /visits`, `GET /visits/availability` | advisor+ | Customer/project scope, timezone, overlap guard, idempotency; audit request |
| Confirm/reschedule/cancel/complete visit | Direct status mutation | `POST /visits/{id}/confirm|reschedule|cancel|complete` | assigned advisor/manager | Version and conflict checks; calendar result or manual pending state; audit transition |
| Property list/details | Fixtures | `GET /projects`, `GET /projects/{id}`, versioned catalog/media reads | team member | Only authorized current catalog; source/freshness metadata |
| Add draft property | Pushes placeholder | `POST /projects` | data manager/admin | Draft only, normalized location/config; audit creation |
| Propose update | Opens upload prompt | document pipeline | data manager | Never mutate published catalog directly |
| Documents list/details/versions | Fixture records/hard-coded comparison | `GET /documents`, `GET /documents/{id}`, versions/extraction endpoints | data manager/approver | Tenant/project access, immutable versions and provenance |
| Upload documents/drop files | Metadata only; size check | `POST /documents/upload-init`, signed upload, completion | data manager | Signature-derived MIME, extension, size, checksum, malware policy; audit upload |
| Edit review fields | Edits shared object | `POST /documents/{id}/review` | data manager/approver | Typed normalization, evidence references, conflict flags, expected version; audit corrections |
| Request clarification | Changes fixture status | review endpoint/action | reviewer | Required note, recipient/workflow state; audit request |
| Publish review | Copies values into fixture property | `POST /documents/{id}/publish` | authorized approver | Complete approved change set, expected version, stale/conflict checks and signer; atomic snapshot and audit |
| Media list/preview | Fixture/data URL | authorized metadata and signed preview endpoints | team member | Tenant/project/approval checks; short-lived URL access |
| Upload/rename/archive media | Session data URL/direct mutation | signed upload + metadata PATCH/archive endpoints | data manager | File/MIME/checksum/size scan, object ownership, approval; audit changes |
| Assistant status/config | Direct settings mutation | `GET/PATCH /assistant/config`, preview and publish | admin/authorized publisher | Versioned drafts, server validation and publish permission; audit publication |
| Assistant customer preview | Scripted DOM response | `POST /assistant/simulator/*` (dev only) | authorized dev/admin | Must invoke production orchestrator with simulator transport; log validator decision |
| Follow-up list/create/pause | Fixture mutations | follow-up rules/history and enable/disable routes | sales manager/admin | Consent, opt-out, template/window, caps, duplicate and quiet-hours checks; audit schedule/blocked reason |
| Reports/filter/export | Fixture arithmetic | `GET /reports/leads|conversions|usage` | manager/admin | Server date filters, real aggregates, export permission; audit PII-bearing export |
| Team list/invite | Pushes draft member | `GET/POST /team`, invitation endpoint | developer admin | Email uniqueness, expiring invite, no success before delivery acceptance; audit invite |
| Role/access changes | Direct array mutation | `PATCH /team/{id}`, role grant/revoke | developer admin | Prevent owner/self lockout, verified role vocabulary, last-admin guard; audit before/after |
| Integration setup/status | Static modal | integration status/connect/callback/disconnect routes | developer admin | OAuth/webhook verification, encrypted token reference; audit connection lifecycle |
| Business/notification/retention settings | localStorage only | developer configuration/settings endpoints | developer admin | Validate timezone/email/retention policy; schedule retention work; audit changes |
| Reset demo data | Replaces local seed | development-only fixture reset | developer/test only | Must be unavailable in production |

All endpoints above are under `/api/v1`. Every request needs a request ID; mutations requiring safe replay need an idempotency key; mutable resources need explicit versions/ETags where concurrent writes matter. UI success must follow backend acceptance. Loading, validation, conflict, authorization, offline, retryable and terminal error states are not currently represented consistently and must be added during integration.

## Contract and identity gap

`dist/contracts.d.ts` defines only eight methods and uses numeric `Lead.id` values. The backend will use UUID strings. The least disruptive migration is:

1. Treat IDs as opaque strings in the production service and UI.
2. Keep numeric fixture IDs exclusively inside `DemoService`.
3. Normalize both through a documented `EntityId = string | number` compatibility type while M5 migrates rendering code.
4. Generate production response types from FastAPI OpenAPI and keep hand-written service interfaces limited to UI-facing methods.

## Security and correctness gaps

- No authentication, CSRF defense, RBAC, tenant isolation or server enforcement.
- No consent provenance; a Boolean fixture is insufficient.
- No idempotency, optimistic concurrency, durable queue, transactional outbox or delivery receipts.
- No message-window/template enforcement or server-side outgoing validator.
- No durable upload, MIME sniffing, scanning, extraction, object storage, approval signature or rollback.
- No source freshness/effective dates behind displayed price and availability.
- No calendar availability or conflict check; demo wording correctly requires manual confirmation.
- No durable audit events, retention execution, deletion/export path, usage metering or failure alerts.
- Report metrics and notification counts are illustrative and must not appear as production data.

## Accessibility and visual notes

- Strengths: landmarks, labeled navigation, labeled icon buttons, modal title association, reduced-motion support, responsive breakpoints, escaped dynamic text and visible demo labeling.
- Follow-up checks: modal focus containment/restoration, complete keyboard traversal, contrast measurements, table behavior on narrow screens, live-region behavior for toasts, form error association, and accessible status changes.
- No visual redesign is required. M5 should introduce loading/error/empty states using existing panels, banners, badges, dialogs and toasts.

## M0 residual items

- Interactive E2E enumeration awaits a configured DevTools/Playwright harness; static handler inventory and headless rendering cover the current audit.
- API contracts are proposed and recorded, but formal agreement is represented by the locked guide because no separate product reviewer is available in this environment.
- Screenshots are ephemeral. A checked-in visual regression harness belongs in M5 rather than adding binary baselines before the test stack exists.

