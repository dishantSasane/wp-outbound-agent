# V1 local implementation plan

Keep FastAPI, Python, SQLAlchemy, PostgreSQL and the existing dashboard.
Synthetic fixtures and mocked providers are the acceptance environment.

## Pass 1: durable messaging
- Preserve global STOP and pending/active handoff suppression.
- Persist validated webhook receipts before acknowledging; deduplicate by tenant and provider ID.
- Process receipts independently, serialize each customer's processing, and retain failed work.
- Atomically claim outbound work before external I/O. A committed uncertain state is never automatically retried.
- Check current consent/ownership immediately before submission. Provider acceptance is not delivery.
- Acceptance: PostgreSQL duplicate receipt/reply, queued STOP/takeover, uncertain-send replay tests.

## Pass 2: bounded AI and advisor workflow
- Replaceable structured model interface, one configurable model adapter, mocks in tests.
- Python validates preference patches and chooses exact-BHK approved catalog facts.
- Compose only from approved reply fragments/FAQs; model text cannot introduce prices or perform writes.
- Explicit advisor handoff and pending visit requests; only an authenticated advisor confirms a visit.
- Show requests and handoff state in the dashboard.
- Acceptance: complete enquiry, changed budget, wrong-BHK price suppression, provider failure,
  visit authorization and dashboard syntax/API checks.

## Operational boundaries
No exactly-once external delivery claim. Uncertain submissions require operator reconciliation.
Already submitted sends cannot be recalled; the policy-check/submission boundary can race.
No production deployment, credentials, messages, or model calls during implementation.

## Local implementation notes
Webhook POST now commits receipts; run `python -m app.worker` regularly to process
receipts and dispatch pending outbox work. Receipts stop after three processing
failures. `UNKNOWN` outbound rows require operator reconciliation and are never
selected for automatic dispatch. `PROVIDER_ACCEPTED` does not mean delivered.
Transport failures are conservatively uncertain; automatic provider retries and
delivery-status callback reconciliation remain future work.

Set `APP_AI_ENABLED=true`, `APP_AI_MODEL`, and `APP_AI_API_KEY` only when deliberately
enabling the model. Default is disabled. The adapter uses OpenAI Chat Completions
(JSON output); reference: https://developers.openai.com/api/reference/resources/chat.
Tests inject providers and never use a real key. Composition selects approved
fragment IDs: arbitrary generated prices or claims cannot enter the reply.
FAQs are version-controlled in app/ai.py and need customer approval before launch.
The initial model choice is gpt-4.1-mini; model quality/cost and multilingual
coverage require a separately authorized evaluation.

Visit requests appear in Site Visits. Claim the conversation in WhatsApp Inbox,
then sign in as a sales advisor to confirm a future timezone-aware appointment.
No confirmation message is sent by that action. The supplied design PDF's light
studio palette and typography are applied; the supplied BP image/font assets are
not present, so the interface uses a text BP placeholder and font fallbacks.

Remaining pilot decisions: approved FAQ content; model and budget; advisor coverage
and handoff SLA; receipt retention; operator reconciliation of uncertain sends.

## Verification recorded
49 selected tests passed on PostgreSQL 17 with pgvector, synthetic seed data, mocked
Meta/model calls, dotenv disabled and Python external socket connections blocked.
This included concurrent duplicate receipts and senders, STOP/handoff suppression,
unknown-send non-retry, complete enquiry/budget/BHK cases and advisor authorization.
Migrations passed clean upgrade plus downgrade/re-upgrade through receipt and visit
schemas. JavaScript syntax and git whitespace checks passed. Existing FastAPI test
client emitted an httpx deprecation warning.

Reproduce with a disposable pgvector/pgvector:pg17 container, database `phase1`,
user postgres/password disposable, bound only to 127.0.0.1:55439. Enable the vector
extension, then run `.venv/bin/python -B scripts/test_v1_local.py` followed by the
selected test paths. The test fixture destroys and recreates this disposable schema.
Do not point this runner at an existing database.
