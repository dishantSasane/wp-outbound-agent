# Frontend audit and integration map

## Known exported ZIP facts (verify, don't assume behavior)
- Root directory: `breakpoint-property-desk/`.
- Buildless ES modules served from `dist/`; `package.json` declares `type: module`; no frontend build dependency.
- `dist/index.html`, `styles.css`, `app.js`, `pages.js`, `ui.js`, `service.js`, `data.js`, `contracts.d.ts`, and three illustrative property JPG files.
- Existing `README.md` and `CODEX-HANDOFF.md` describe preview status and limitations.
- 12 screens: Home; Leads; WhatsApp Inbox; Site Visits; Properties; Documents; Document Review; Media Library; WhatsApp Assistant; Follow-ups; Reports; Team & Settings (connections/settings grouped). Details may be drawers/dialogs.
- Existing state is local demo/browser storage; there is no proved production backend or auth. `contracts.d.ts` is preliminary, not complete.

## M0 audit instructions
1. Run `python3 -m http.server 8080 --directory dist` in exported folder; verify all pages, navigation, dialogs and errors.
2. For every control, identify selector/event handler, current data source and mutation behavior. Do not invent features from screen names.
3. Map each user-visible action to REST endpoint, role, validation, loading/error/success state and audit effect. Record unresolved UI requirements.
4. Extract a typed transport-agnostic service interface. Replace `localStorage` business persistence incrementally; keep development fixtures isolated.
5. Capture before/after visual baselines for Home, Leads, Inbox, Document Review, Site Visits and Settings if browser testing is available.
6. Confirm `contracts.d.ts` types (original `Lead.id` is numeric); choose migration/mapping strategy to backend UUIDs without breaking interactions. Preserve source UI behavior, revise contracts deliberately.

## Required mapping checklist
| UI area | Backend responsibility |
|---|---|
| Home | lead/visit/conversation aggregate counts, integration health |
| Leads & detail | filter, pagination, CRUD, assignments, lead status, activity and deduplication |
| WhatsApp Inbox | list messages, send, delivery status, claim/release handoff, role permissions |
| Site Visits | availability, request, confirm, reschedule, cancel, calendar sync |
| Properties | draft/published catalog, price sources, provenance, inventory, media |
| Documents | upload, processing jobs/status, OCR/text extraction, versions, failure states |
| Review | field-by-field evidence, conflict detection, approval, publication, rollback |
| Media Library | file metadata, upload/preview/delete/archive, authorization |
| Assistant | scripted question configuration, preview, publish configuration |
| Follow-ups | templates, schedule, consent and opt-out validation, execution log |
| Reports | real aggregates with filtering; no fabricated stats |
| Team & Settings | auth, role grants, users, integrations, retention, notification preferences |

## Backend adapter
Create one client-side API adapter that applies auth, request IDs, idempotency headers where needed, error mapping, retry policy and typed response models. UI must use it instead of mutating local production state. Provide explicit `DEMO_MODE` to preserve offline preview. Never silently fall back to demo data if production API fails.
