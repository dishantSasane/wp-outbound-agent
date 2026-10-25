# Implementation decisions

## ADR-001 — Preserve the exported frontend

- Status: accepted
- Decision: retain buildless HTML/CSS/JavaScript ES modules and all 12 screens as the UI contract.
- Reason: the frontend is user-approved, responsive and functional. A framework migration adds risk without Phase 1 value.

## ADR-002 — Explicit demo and API services

- Status: accepted
- Decision: preserve browser fixtures only behind explicit `DEMO_MODE`; production configuration selects an authenticated `ApiService` and fails visibly when unavailable. It never falls back to demo records.
- Reason: offline design preview remains useful without allowing fabricated production success.

## ADR-003 — Dedicated client runtime with defense-in-depth tenant IDs

- Status: accepted
- Decision: one versioned codebase, independently deployed FastAPI/PostgreSQL/object-storage/secrets per developer; all persisted domain records still carry tenant identity and service checks.
- Reason: matches the locked architecture and reduces both operational and accidental cross-client exposure.

## ADR-004 — Opaque production UUIDs with temporary fixture compatibility

- Status: accepted
- Decision: backend IDs are UUID strings. UI service contracts temporarily accept opaque `string | number` IDs so current numeric fixtures remain functional until M5.
- Reason: avoids breaking the approved demo while removing numeric identity assumptions from production APIs.

## ADR-005 — M1 persistence and test profile

- Status: accepted
- Decision: PostgreSQL is authoritative in local/production profiles. Tests may use SQLite only for fast isolated API/RBAC tests, with PostgreSQL migration tests added to the Docker-backed suite.
- Reason: fast TDD feedback is useful, but SQLite passing will never be represented as PostgreSQL compatibility evidence.

## ADR-006 — Server-owned authorization and policy

- Status: accepted
- Decision: the browser never decides authorization, consent eligibility, message-window rules, publication rights, ownership, price/availability authority or delivery success.
- Reason: these are security/business invariants and must be atomic and auditable at the source of truth.

## Open decisions by milestone

- M2/M3: choose the durable managed-queue local substitute after measuring required ordering/replay semantics; Redis will not be introduced by default.
- M4: choose object-storage implementation and extraction libraries after fixture and security validation.
- M6: provider credentials and exact Cloud API versions are environment decisions; adapters remain unverified until sandbox evidence exists.
- M8: production cloud/IaC target remains GCP-preferred but portability interfaces are required.

