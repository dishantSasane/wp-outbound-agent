# WhatsApp simulator, adversarial QA and load testing

## Simulator principle
Use the **real production application pipeline**. Only swap the inbound/outbound transport for a local test adapter. Simulator must have scripted test runs, multi-conversation visual inspection, automated assertions, output-validator logs, provider-failure injection and metrics. It must not use a simplified fake conversation engine.

## Testing modes
- **Deterministic**: stub LLM/provider for inexpensive reproducible workflow and scalability tests.
- **AI evaluation**: real model in controlled sandbox with fixed corpus, token budgets and judged expected constraints; don't use real customer data.
- **Integration**: provider sandbox with real WhatsApp Cloud API when credentials are available.

## Coverage matrix
1. Happy paths: all supported qualification variants, natural language extraction, recommendations, media, site visit, handoff, opt-out.
2. Unsafe paths: jailbreaks, discount requests, off-topic trivia, role-play, quoted malicious instructions, RAG injection, XSS/SQL-like payloads, long/encoded messages, cross-tenant and RBAC attacks.
3. Reliability: duplicate/out-of-order webhook, retried send, queue overload, DB/network/LLM outage, malformed provider receipts, stale approval, conflicting appointment reservations and simultaneous human claim.
4. Retention: expiry of raw text with preserved minimum business summary, deleted customer, denied access to expired data.
5. Extraction: conflicting price sheets, incorrect AI field, human correction, approved publish, rollback, provenance; media files and unsafe uploads.
6. Consent/compliance: missing proof, opt-out, outside messaging window, template unavailable, employee manual sends.

## Load targets / clear measurement
At least **200 active simulated customer conversations**, including overlapping messages and 2+ turns per customer. Measure offered throughput, queue lag, processing latency p50/p95/p99, time-to-first-reply, error/duplicate/missed reply counts, DB connection saturation, LLM throughput/tokens and resource use. Choose acceptance thresholds via benchmark in M3 and document them **before** claiming pass. Suggested starting targets for a fully stubbed provider/LLM local test: zero lost/double business replies, no cross-conversation leaks, >=99% successful processed events over test interval, p95 enqueue acknowledgment under 1s in stated test environment; justify deviations and retest under stress. AI/provider end-to-end latency must be reported separately, not compared to stubbed numbers.

## Tools
Pytest/unit/integration/property-based tests as appropriate; Locust or k6 for load; browser E2E via Playwright if available; CI run for policy regression. Commit test harness, fixture seeds and documented commands. Never label 200-user simulation as verified live WhatsApp capacity.
