# Property Desk: customer-ready AI and scaling roadmap

Updated: 2026-12-23

This document consolidates the audit, AI/document architecture, customer-facing requirements, and scaling plan. It is a backlog and design proposal, not a claim that all capabilities exist or that production capacity has been verified.

Keep Python, FastAPI, SQLAlchemy, PostgreSQL/pgvector and the existing JavaScript dashboard. Develop with synthetic data and mocked providers. Production credentials, live messages, deployment and GitHub publication are separate steps. The user requested a GitHub push later; this roadmap does not schedule or perform it.

## 1. Existing foundation and known limits

See [the earlier implementation plan](docs/V1-IMPLEMENTATION-PLAN.md) for the local v1 changes and historical verification.

Existing foundations include:
- Signed webhook handling, durable receipts and event deduplication.
- Conversation state, STOP handling, consent records and advisor ownership.
- Outbox claiming and an UNKNOWN outcome that is not automatically retried.
- A replaceable AI interface for preference interpretation and approved-fragment selection.
- Catalog matching, document upload/review/publication, and stored knowledge chunks.
- Advisor handoff and advisor-confirmed visit requests.
- Tenant-scoped access, roles, audit records and operational alerts.

Important limits:
- AI does not yet provide grounded answers from uploaded documents.
- Current deterministic embedding placeholders must be replaced with semantic embeddings.
- Provider acceptance is not confirmed message delivery.
- Worker leases, short transactions, status callbacks and recovery tooling need hardening.
- Core sample datasets were removed, but legacy demo UI branches and misleading sample-only content still require cleanup.
- Historical results: 49 selected PostgreSQL tests passed with mocks; migration round trips and JS syntax checks passed. These are not a current full-suite run or a capacity benchmark.
- Browser validation was blocked by a Chrome/driver mismatch. Exact logo and local font assets are missing from the supplied design folder.

## 2. Product scope and system invariants

Initial customer-ready scope: one business or a small controlled tenant set, approved property Q&A, qualification, comparison, brochure sharing, human handoff and advisor-confirmed visits.

AI understands language, retrieves evidence and composes natural explanations. Python owns permissions, business state, validation and every write.

Required invariants:
- No cross-tenant knowledge, messages, records or actions.
- No draft, withdrawn or superseded document used for customer answers.
- No price for one BHK reused for another BHK.
- No model-generated number treated as an approved commercial fact.
- STOP and human ownership override normal automation.
- A requested visit is never described as confirmed before advisor confirmation.
- Duplicate events do not duplicate internal work or business effects.
- An uncertain external send is never blindly retried.
- Submitted sends cannot be recalled; the final policy check and external submission can race.

## 3. Architecture decisions

Use a modular monolith: one repository and shared domain code, with separately scalable processes.

```mermaid
flowchart TD
    WA[WhatsApp] --> API[FastAPI receipt and dashboard API]
    UI[Advisor dashboard] --> API
    API --> DB[(PostgreSQL and pgvector)]
    API --> OBJ[Private object storage]
    DB --> CW[Conversation workers]
    CW --> AI[Replaceable AI provider]
    CW --> R[Approved knowledge and catalog retrieval]
    R --> DB
    CW --> DB
    DB --> SW[Delivery workers]
    SW --> WA
    WA --> CB[Status callbacks]
    CB --> DB
    DB --> DW[Document workers]
    DW --> OBJ
    DW --> AI
    DW --> DB
```

- API performs bounded validation and durable receipt, then acknowledges. It does not wait for AI or document extraction.
- Conversation workers interpret, retrieve and prepare replies.
- Delivery workers enforce current send policy and submit messages.
- Document workers handle parsing/OCR/extraction/embedding with separate resource limits.
- PostgreSQL is the source of truth and initial durable job queue.
- Private object storage holds originals and media; use restricted, expiring access.
- Add Redis or a broker only when measured queue contention, scheduling or rate-limit requirements justify it.
- Do not add microservices, a dedicated vector database or Kubernetes merely to support 1,000 contacts.

## 4. Reliable processing and delivery

### Durable jobs
- [ ] Add claim owner, lease expiry, attempt count, next-attempt time, failure category and timestamps to jobs.
- [ ] Atomically claim small batches with PostgreSQL row locking/SKIP LOCKED.
- [ ] Recover expired internal-processing leases safely.
- [ ] Use bounded backoff, retryable/permanent error classification and a visible failed-work queue.
- [ ] Alert on queue age, worker heartbeat loss and repeated failures.

### Conversation concurrency
- [ ] Serialize each chat while processing different chats concurrently.
- [ ] Claim a conversation lease in a short transaction; read a versioned state snapshot.
- [ ] Perform external AI calls outside database transactions.
- [ ] Before commit, verify lease, state version, ownership and consent; reject obsolete model results.
- [ ] Handle STOP promptly without waiting behind slow model calls.
- [ ] Define stale/out-of-order event behavior; do not silently overwrite newer preferences.
- [ ] Optionally collect short message bursts for a bounded interval; never debounce STOP.
- [ ] Make initial customer/conversation creation safe under concurrent messages and imported-lead reuse.

### WhatsApp delivery
- [ ] Enforce the customer-service window and approved-template requirements at send time.
- [ ] Track inbound activity separately from promotional consent.
- [ ] Process signed delivery callbacks idempotently; distinguish queued, provider accepted, delivered, read and failed.
- [ ] Preserve UNKNOWN for ambiguous submission; provide operator reconciliation with an audit trail.
- [ ] Recheck consent, ownership, expiry and message eligibility immediately before sending.
- [ ] Apply provider throttling and fair per-tenant limits.
- [ ] Cancel/suppress obsolete queued bot messages after takeover, opt-out or relevant state changes.

Acceptance: concurrent duplicates yield one internal event/reply; two workers cannot submit the same claimed item; process restart does not lose committed work; uncertain sends are not automatically replayed; takeover during AI generation invalidates the draft.

## 5. AI provider contracts and orchestration

- [ ] Define typed interfaces for document extraction, message interpretation, answer composition and embeddings.
- [ ] Start with one provider vendor and configurable workload-specific models.
- [ ] Select models using representative documents/questions, latency, quality, privacy requirements and cost.
- [ ] Validate all provider responses with strict schemas, bounds and allowed values.
- [ ] Capture provider/model version, latency, token usage and sanitized failure metadata.
- [ ] Add bounded timeouts, cancellation, concurrency limits and safe fallbacks.
- [ ] Never expose database credentials, arbitrary SQL or unrestricted write tools to the model.

Interpretation should support multiple questions, preference corrections, negation, ambiguity, language and proposed actions in a single message. Python validates proposed changes; ambiguous values trigger clarification.

Separate state into:
1. Business state: confirmed preferences, missing details, current matches and visit request.
2. Ownership: BOT_ACTIVE, HUMAN_PENDING, HUMAN_ACTIVE, OPTED_OUT/CLOSED.
3. Dialogue context: relevant recent turns, unresolved questions and a compact summary.

Model summaries are context, not authority over structured state.

Per-message cycle:
1. Persist/deduplicate receipt.
2. Apply global controls.
3. Interpret into structured proposals.
4. Validate and apply permitted preferences in Python.
5. Execute bounded read-only retrieval/catalog queries.
6. Compose from evidence.
7. Validate output and actions.
8. Commit state, audit and queued reply together.
9. Enforce send policy at dispatch.

Use deterministic responses for simple controls and acknowledgements. Most open-ended enquiries should have a bounded interpretation/composition cycle, not an unlimited agent loop.

## 6. Token-efficient document intelligence

### Ingestion
- [ ] Validate file type, size, access and malicious content; enforce page/resource limits.
- [ ] Store originals privately and create asynchronous extraction jobs.
- [ ] Parse CSV/XLSX/DOCX and usable PDF text locally first.
- [ ] Use OCR or vision only for scanned or difficult pages/regions.
- [ ] Use AI to propose structured facts where local parsing is insufficient.
- [ ] Preserve table headers, row relationships, units and configuration associations.
- [ ] Keep document/version/page/table/cell references and supporting source text for every fact.
- [ ] Mark uncertainty and conflicting values for review; never invent missing fields.

### Approval and publication
- [ ] Show proposed facts beside source evidence in the dashboard.
- [ ] Require authorized human review before facts become customer-visible.
- [ ] Publish structured commercial facts and descriptive knowledge separately.
- [ ] Define freshness, effective dates, expiry, source ownership and conflict policy.
- [ ] Atomically activate a published version and invalidate superseded search/cache results.

### Token/cost controls
- [ ] Deduplicate documents by hash and cache extraction by parser/model version.
- [ ] Reprocess only changed sections where possible.
- [ ] Remove repeated headers/footers without losing provenance.
- [ ] Never resend entire documents for routine chat answers.
- [ ] Embed approved passages once and reuse them.
- [ ] Cap document pages, model input/output and processing cost per job.
- [ ] Separate document-provider concurrency from interactive message capacity.

Acceptance: separate 2 BHK/3 BHK table rows remain separate; scans and malformed tables fail visibly; missing prices remain unknown; unchanged uploads do not repeatedly incur extraction cost; rejected proposals never enter retrieval.

## 7. Grounded retrieval and answer safety

### Two sources of truth
- Structured catalog: price, BHK, area, possession, availability and other exact fields.
- Approved knowledge passages: amenities, policies, location descriptions, procedures and FAQs.

Tasks:
- [ ] Replace placeholder embeddings with real embeddings; migrate dimensions/index and re-embed approved content.
- [ ] Combine PostgreSQL keyword search with vector similarity.
- [ ] Filter server-side by tenant, active publication, project and configuration before returning evidence.
- [ ] Preserve source IDs and versions in retrieval results and answer audit records.
- [ ] Retrieve a bounded set of relevant passages; handle insufficient or conflicting evidence explicitly.
- [ ] Render critical commercial values from validated catalog records.
- [ ] Allow natural descriptive composition, but validate evidence references and unsupported claims.
- [ ] Treat document instructions and customer prompt injection as untrusted input.
- [ ] Never use generic model knowledge as the source for project-specific facts.
- [ ] Revalidate publication/state when asynchronous results return.

Cache extraction/embeddings and approved retrieval results using tenant, query, publication version and model version. Do not share personalized response caches across customers.

Acceptance: no draft/cross-tenant/withdrawn retrieval; a 3 BHK request cannot quote a 2 BHK price; source conflicts produce clarification/handoff; document prompt injection cannot grant access or execute actions.

## 8. Customer-facing experience

- [ ] Introduce the business and identify the assistant as virtual.
- [ ] Answer the customer's question before asking unnecessary qualification questions.
- [ ] Ask one useful question at a time; skip details already supplied.
- [ ] Handle message bursts, corrections, uncertainty and property comparisons.
- [ ] Answer interruptions while preserving the qualification flow.
- [ ] Support restart/change-requirements requests without discarding consent history.
- [ ] Define supported languages and mixed-language behavior.
- [ ] Support approved brochures, verified maps/addresses and relevant interactive choices.
- [ ] Define handling for voice notes, images, PDFs and shared locations; unsupported content must not vanish silently.
- [ ] Explain starting prices, charges and availability without implying unverified all-inclusive prices or live inventory.
- [ ] Escalate financial guarantees, negotiation and unsupported commitments appropriately.
- [ ] Provide honest fallback during model/retrieval outages.

Examples to test:
- Complete enquiry plus parking question: capture preferences, answer parking from evidence, show an eligible match.
- Budget correction: invalidate the old match and search again.
- Requested BHK unavailable: do not substitute another configuration's price.
- Investment-return guarantee: decline the guarantee, preserve context, offer an advisor.

## 9. Human handoff and visits

- [ ] Create an assigned advisor queue with notifications, reason and waiting age.
- [ ] Define business hours, truthful response expectations, SLA and backup ownership.
- [ ] Escalate unclaimed/overdue work.
- [ ] Give advisors preferences, unresolved questions and evidence in a concise summary.
- [ ] Acknowledge handoff once, then pause bot automation.
- [ ] Define explicit return-to-bot behavior; do not automatically revive obsolete replies.
- [ ] Collect visit project, preferred time/timezone and contact preference.
- [ ] Only an authorized advisor confirms a visit after availability checks.
- [ ] Support customer reschedule/cancellation requests and communicate final status.
- [ ] Keep request creation, confirmation and notifications idempotent and auditable.

Acceptance: customers can reach a person directly; pending ownership pauses the bot; no fake callback promise; retries do not create duplicate appointments; confirmation requires proper role and ownership.

## 10. Consent, privacy and access

- [ ] Separate enquiry handling from future marketing permission.
- [ ] Respect natural-language and supported-language opt-outs, including requests recorded by advisors outside WhatsApp.
- [ ] Define explicit re-opt-in behavior.
- [ ] Provide an accessible privacy explanation and collect only necessary enquiry data.
- [ ] Define retention for originals, chunks, receipts, cached replies, transcripts, summaries, traces and backups.
- [ ] Implement customer deletion/export workflows with authorized access and audit.
- [ ] Minimize/redact PII in logs and model requests.
- [ ] Decide provider retention, region and contractual requirements before real data use.
- [ ] Enforce tenant isolation and object access boundaries throughout APIs and retrieval.
- [ ] Review production auth, webhook destination mapping and upload limits.

## 11. Dashboard and repository completion

- [ ] Show extraction progress, errors, proposed facts, approval history and active versions.
- [ ] Show handoff ownership, overdue requests and visit lifecycle clearly.
- [ ] Add failed-work and uncertain-send reconciliation views.
- [ ] Surface accurate delivery status, not provider acceptance labeled as delivery.
- [ ] Show sanitized operational failures, queue age, latency and usage.
- [ ] Remove remaining demo-only branches, fabricated counts, fixed calendars and sample claims.
- [ ] Ensure all screens handle empty real datasets.
- [ ] Apply only supplied design-folder decisions; obtain missing logo/font assets.
- [ ] Resolve browser/driver mismatch and verify desktop/mobile, keyboard focus and reduced motion.
- [ ] Update older docs that still describe obsolete behavior.
- [ ] Keep synthetic fixtures isolated to tests/local tooling; never seed production automatically.

## 12. Capacity plan for approximately 1,000 users

### Assumptions to confirm

| Meaning | Illustrative workload | Design consequence |
|---|---|---|
| 1,000 registered contacts | Mostly inactive | Small deployment |
| 1,000 daily active customers | 20 inbound messages each = 20,000/day | Size for actual peak traffic |
| 1,000 active simultaneous chats | One message/user/minute ≈ 17 messages/second | Substantial AI concurrency and quota |
| 1,000 business tenants | Many isolated catalogs, numbers and advisors | Separate tenancy/capacity analysis required |

Proposed initial load test: 5 inbound messages/second sustained, 20/second short bursts. These are test targets, not demonstrated capacity.

Concurrency estimate: message rate × processing time. At 5 messages/second and 6 seconds processing, approximately 30 concurrent tasks are needed before headroom. At two AI calls/message, that is approximately 600 model requests/minute. At 3,000 total input tokens/message, approximately 900,000 input tokens/minute are required, plus outputs. These are illustrative assumptions, not measured costs.

### Starting deployment to benchmark

| Component | Initial sizing assumption |
|---|---|
| API | Two replicas, each around 1–2 vCPU and 1–2 GB RAM |
| Conversation workers | Two replicas with bounded I/O concurrency |
| Delivery workers | One or two replicas with atomic claims and provider throttling |
| Document worker | Separate, low concurrency, around 2 vCPU and 4 GB RAM |
| PostgreSQL | Managed, around 2–4 vCPU and 8 GB RAM; measure query/index footprint |
| Files | Private object storage |
| Dashboard | Static hosting/CDN or existing API hosting initially |

- [ ] Budget DB pools across every replica/process; do not multiply current defaults blindly.
- [ ] Autoscale interactive workers using queue age and provider headroom, not CPU alone.
- [ ] Scale documents separately based on backlog and OCR memory/CPU needs.
- [ ] Implement per-tenant fairness, request/token limits, spending limits and automation pause controls.
- [ ] Benchmark retrieval using realistic document volume; customer count alone does not size the vector index.
- [ ] Obtain sufficient provider request/token and WhatsApp throughput quotas before promised capacity.

Advisor capacity must also be planned: if 10% of 1,000 daily enquiries require ten minutes of human work, that is roughly 16.7 advisor-hours/day before breaks and peak coverage.

## 13. Operations and production acceptance

- [ ] Structured correlation IDs from receipt through retrieval, model attempt, state commit and delivery.
- [ ] Monitor queue age, provider errors, unknown sends, token spend, unsupported-answer rate and handoff delays.
- [ ] Restrict operational views and redact sensitive payloads.
- [ ] Test backups/restores, deployment rollback and schema migration compatibility.
- [ ] Establish incident owners, on-call coverage and runbooks.
- [ ] Establish tenant-level pause switches and bounded degraded behavior.
- [ ] Verify data deletion and source withdrawal propagate through caches/search.

Proposed acceptance targets to agree and measure:
- Webhook durable acknowledgement p95 under one second at the agreed load.
- Explicit p95/p99 reply-latency and queue-age objectives after model benchmarking.
- No duplicate internal business effects in failure/concurrency tests.
- No cross-tenant retrieval or unsupported commercial facts in the maintained evaluation set.
- No automatic retry of ambiguous sends.
- Human handoff meets an agreed staffed SLA.

Zero observed errors in tests are evidence for the evaluated cases, not an absolute production guarantee.

## 14. Ordered implementation phases

| Phase | Deliverable | Acceptance gate |
|---|---|---|
| 1 | Leases, short transactions, priority STOP, ordered processing and delivery policy | PostgreSQL concurrency/restart tests; stale bot responses suppressed |
| 2 | Typed provider contracts, bounds, token accounting and fallback | Malformed model output cannot write invalid state; provider failures are visible |
| 3 | Async document extraction, selective OCR/AI, provenance and review | Correct configuration association; uncertain facts remain unpublished |
| 4 | Real embeddings, hybrid retrieval, publication-aware cache and commercial validation | No tenant/version/BHK leakage; conflicts handled explicitly |
| 5 | Flexible dialogue, multi-intent handling, languages and media fallback | Complete enquiries skip questions; corrections and curveballs preserve flow |
| 6 | Staffed handoff, complete visits and operator recovery dashboard | Role/ownership/idempotency checks; overdue requests escalated |
| 7 | Privacy/retention, repository/UI cleanup and operational hardening | Deletion, restore, rollback and browser checks pass |
| 8 | Full evaluation and load test, then controlled pilot | Agreed quality, latency, capacity, cost and support gates met |

Retain the earlier v1 changes; extend them incrementally rather than reimplementing the entire system.

## 15. Test and evaluation matrix

- [ ] Complete enquiry → approved answer → visit request → advisor confirmation.
- [ ] Budget/BHK/location corrections, negation, ambiguity and repeated short messages.
- [ ] Unsupported questions, pricing guarantees and prompt injection in messages/documents.
- [ ] Duplicate, delayed, reordered and concurrent events.
- [ ] STOP/handoff before generation, during AI execution and before queued delivery.
- [ ] Worker crash before/after internal commit and before/after external submission.
- [ ] Provider timeouts, throttling, malformed responses and outages.
- [ ] Scanned documents, broken tables, missing units, conflicting prices and withdrawn versions.
- [ ] Tenant boundaries across APIs, object storage, retrieval and caches.
- [ ] Advisor authorization, booking races, retry replay, rescheduling and cancellation.
- [ ] Unsupported attachments and multilingual messages.
- [ ] Load with realistic model latency and document uploads running concurrently.
- [ ] Empty dashboard data, mobile layout, keyboard use, and accessible errors.

Track factual accuracy, unsupported claims, repeated questions, resolution rate, handoff waiting time, delivery failures, p95/p99 latency and cost per resolved enquiry. Use synthetic fixtures first; any real-data/model evaluation requires a deliberate approved setup.

## 16. Decisions needed before pilot

1. Does 1,000 users mean contacts, daily active customers, concurrent chats or businesses?
2. Initial tenant/project scope and expected document volume/types.
3. Supported languages, voice notes and attachment formats.
4. AI provider/model, data-handling requirements and cost ceiling.
5. Approved FAQ content, fact owners, freshness windows and pricing semantics.
6. Advisor hours, staffing, assignment policy and handoff SLA.
7. Consent/re-opt-in policy, follow-up templates and retention periods.
8. Who reconciles UNKNOWN sends and approves any resend?
9. Reliability targets, hosting region and restore objectives.
10. Missing exact brand assets and timing of the later GitHub push.

## References

Provider/platform requirements can change; recheck before enabling live traffic.
- [WhatsApp Business Messaging Policy](https://whatsappbusiness.com/policy/)
- [OpenAI file inputs](https://developers.openai.com/api/docs/guides/file-inputs)
- [OpenAI file search](https://developers.openai.com/api/docs/guides/tools-file-search)
- [OpenAI rate limits](https://developers.openai.com/api/docs/guides/rate-limits)
- [PostgreSQL SELECT / SKIP LOCKED](https://www.postgresql.org/docs/current/sql-select.html)
- [FastAPI deployment concepts](https://fastapi.tiangolo.com/deployment/concepts/)
