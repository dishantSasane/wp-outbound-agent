# START HERE — Codex execution contract

## Mission
Turn the **existing, user-approved Breakpoint Property Desk** frontend into a fully operational, tested Phase 1 **AI-Powered Real Estate Lead Qualification & Site Visit Automation Platform**. Work on the repository containing the extracted `breakpoint-property-desk/` export. **Preserve visual design and navigation.** Do not reimplement it in React/Next.js without an explicitly documented blocker and user approval.

## Mandatory reading order
1. This file and `01-PRODUCT-PRD.md`
2. `02-REPOSITORY-AUDIT-AND-UI-MAPPING.md`
3. `03-ARCHITECTURE-AND-DEPLOYMENT.md`
4. `04-DATA-MODEL.md`
5. `05-API-CONTRACTS.md`
6. `06-CONVERSATION-ENGINE-AND-GUARDRAILS.md`
7. `07-DOCUMENTS-RAG-AND-MEDIA.md`
8. `08-INTEGRATIONS-AND-HANDOFF.md`
9. `09-SIMULATOR-AND-TESTS.md`
10. `10-MILESTONES-AND-ACCEPTANCE.md`
11. `11-OPERATIONS-AND-SECURITY.md`

## Immediate first action (do not skip)
Inspect all real repository files, `README.md`, `CODEX-HANDOFF.md`, `dist/app.js`, `dist/pages.js`, `dist/ui.js`, `dist/data.js`, `dist/service.js`, `dist/contracts.d.ts`, and `dist/styles.css`. Inventory current event handlers, sample data, storage writes and placeholders. Confirm exact behavior by running the frontend locally before editing. Record findings in `docs/implementation/FRONTEND_AUDIT.md` and produce a screen-to-endpoint matrix.

## Execution rules
- Work **one milestone at a time**, M0 → M8. Run tests after each, report results, unresolved blockers and next step. Do not claim completion without evidence.
- Create maintainable working code; no static mock responses masquerading as live behavior. Development mocks are allowed only under clearly labeled `DEMO_MODE`/test settings.
- Follow existing UX: no restyling, reorganizing navigation, swapping visual library or redesigning screens.
- Build a reusable **single codebase with separate per-developer backend deployment, PostgreSQL database, object storage and secrets**. Standard deployment is vendor-hosted. Client-owned database/private hosting are future-supported deployment patterns, not mandatory to implement in the first working demo.
- All AI-produced text and all template outputs must be controlled by server-side policy where relevant. The LLM never has authorization to negotiate/approve discounts, prices, availability, inventory reservations or contracts.
- No external CRM integration; no payments; no calling agent; no property transaction processing.
- Build a usable local development environment with seed property fixtures; keep real secrets out of source.
- When external provider credentials are unavailable, implement adapters/contracts and provider-mocked integration tests; clearly label provider acceptance as pending. Never falsely claim a live integration passed.
- Document assumptions and decisions in `docs/implementation/DECISIONS.md`; do not silently broaden scope.

## Deliverables per milestone
Code + automated tests + migrations (where applicable) + concise setup instructions + a milestone report containing: functions implemented, tests run, pass/fail evidence, environment variables needed, limitations, and next milestone.

## Definition of success
A developer can upload/approve/update documents and property data, manage leads and conversations, handle advisor takeover, request/confirm site visits, and use supported lead sources; a customer can follow an accurate, guarded WhatsApp workflow using simulator and then real Cloud API when configured; failure alerts and recovery work; 200 simultaneous **active simulated customer conversations** meet documented latency/error targets, with a separate real-provider validation gate.
