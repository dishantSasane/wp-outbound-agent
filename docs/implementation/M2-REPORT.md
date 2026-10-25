# M2 milestone report

Date: 2026-10-25  
Status: deterministic core-agent exit gate complete

## Delivered

- Normalized tenant-scoped customer, lead, consent, conversation, message, inbound-event, outbox and usage records.
- Reversible Alembic migration for the conversation pipeline.
- Development/test-only authenticated simulator transport at `POST /api/v1/assistant/simulator/messages`.
- Deterministic workflow states for location, configuration, budget, matching, handoff and closure.
- Structured extraction for supported locations, BHK configuration and INR crore/lakh budgets without an LLM call.
- Recommendations restricted to current `PUBLISHED`, displayed structured offerings within the captured location/configuration/budget.
- Server-side outgoing validator that blocks unapproved currency/percentage claims, discount language, negotiation and guarantees.
- Scripted off-topic redirection and fail-closed unsafe-commercial escalation.
- Atomic inbound event claim through a tenant/transport/provider-event unique constraint; payload fingerprints reject key reuse with changed content.
- Indexed per-sender simulator throttling with a configurable bounded requests-per-minute policy.
- Persist-before-response inbound record, outbound message and transactional outbox intent. Simulator transport marks acceptance separately from delivery.
- 30-day raw-message retention timestamps.
- Usage evidence per response: deterministic/model route, validator decision and request ID.
- Atomic claim/release compare-and-swap with optimistic versions, tenant scoping and audit events.
- Final outbound fencing while `HUMAN_ACTIVE`; queued bot behavior cannot emit a simulator reply after takeover.
- Durable opt-out provenance and suppression of all subsequent automated replies.

## API contract

### Simulator message

`POST /api/v1/assistant/simulator/messages`

- Local/test environments only; production/provider sandbox returns 404.
- Requires developer-admin authentication.
- Requires `Idempotency-Key` equal to the validated `eventId`.
- Returns HTTP 202 for newly accepted events and HTTP 200 for completed replay.
- Returns an internal message ID and `ACCEPTED`, never a false delivered state.

### Human ownership

- `POST /api/v1/conversations/{id}/claim`
- `POST /api/v1/conversations/{id}/release`

Both require `expectedVersion`. Stale or conflicting updates return HTTP 409 with the current version and ownership state.

## Test evidence

```text
.venv/bin/pytest
.............................                                            [100%]
29 passed, 1 warning in 0.85s
```

Covered behaviors include:

- approved structured-catalog match and source evidence;
- prompt-injection/discount block and escalation;
- off-topic scripted redirection without general-knowledge answer;
- stale user-supplied price cannot override current catalog price;
- duplicate event replay produces no duplicate message/outbox/usage records;
- idempotency key reused with a different payload fails;
- incomplete duplicate requests return an explicit in-progress conflict;
- per-sender abuse throttling returns HTTP 429;
- simulator authentication and boundary validation;
- optimistic claim/release, stale conflict and audit evidence;
- human ownership fences bot output;
- opt-out provenance and subsequent-send suppression;
- standalone outgoing validator commercial-claim checks.

### PostgreSQL evidence

```text
alembic upgrade head
alembic downgrade 20261025_0001
alembic upgrade head
alembic check
# No new upgrade operations detected.
```

Real PostgreSQL simulator smoke result:

```text
202 MATCH ALLOW_APPROVED_CATALOG ACCEPTED
```

## Environment variables

No new secrets or provider credentials are required. The simulator remains restricted to the existing local/test profile and local development credentials. `APP_SIMULATOR_MESSAGES_PER_MINUTE` defaults to 30 and accepts a bounded value from 1–300.

## Limitations

- Intent extraction is deterministic. No LLM adapter or real-model evaluation is claimed.
- The simulator transport records immediate local acceptance; real Meta accepted/delivered/failed states remain M6.
- The outbox is durable, but retry workers, dead-letter replay and failure injection are expanded in M3.
- Qualification currently supports the seeded location/configuration/budget vocabulary. Ambiguous free text asks a deterministic next question.
- No proactive messages are implemented. Consent enforcement for such sends will be added with follow-ups/connectors.
- SQLite provides the fast isolated suite; PostgreSQL migration and end-to-end smoke evidence are separate.
- The upstream FastAPI/Starlette `TestClient` deprecation warning remains recorded and does not affect test outcomes.

## Next milestone

M3: add multi-conversation simulator tooling, deterministic scripted runs, failure/replay injection, worker recovery, metrics and a documented 200-active-conversation benchmark with thresholds fixed before claiming a pass.

