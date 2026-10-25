# M3 milestone report

Date: 2026-10-25  
Status: deterministic simulator/load exit gate complete

## Delivered

- Concurrent HTTP load harness with ordered turns per customer and overlapping customer workers.
- p50/p95/p99 latency, throughput, success, error, missed-reply, duplicate-reply and isolation measurements.
- Idempotent replay checks after every benchmark.
- Unique run identifiers so repeated benchmarks cannot accidentally reuse earlier events.
- Local/test-only `before_reply` failure injection after persistence begins.
- Transaction rollback and successful same-event recovery test.
- Machine-readable benchmark artifact in `M3-LOAD-RESULT.json`.

## Thresholds declared before measurement

- 200 distinct simulated customers with at least two turns each.
- 400 unique accepted events.
- At least 99% successful events.
- p95 HTTP acceptance latency below 1 second.
- Zero duplicate business replies, missed replies and cross-conversation leaks.
- Successful idempotent replay checks.

## Measured environment

- Local PostgreSQL 17 Alpine through Docker Compose.
- FastAPI/Uvicorn, one server process on `127.0.0.1:8000`.
- 25 client workers.
- Deterministic workflow and simulator transport; no LLM or external provider network calls.
- Run ID: `e24d8181ed09`.

## Results

| Metric | Result | Gate |
|---|---:|---:|
| Customers | 200 | 200 |
| Offered/successful events | 400 / 400 | >=99% |
| Success rate | 100% | >=99% |
| Throughput | 96.764 events/s | Reported baseline |
| p50 latency | 257.485 ms | Reported baseline |
| p95 latency | 324.422 ms | <1000 ms |
| p99 latency | 362.545 ms | Reported baseline |
| Unique conversations | 200 | 200 |
| Missed replies | 0 | 0 |
| Duplicate business replies | 0 | 0 |
| Cross-conversation leaks | 0 | 0 |
| Replay failures | 0 / 5 | 0 |

PostgreSQL verification for the run ID independently returned:

```text
inbound_events=400 outbox_messages=400 usage_events=400 messages=800
```

## Automated evidence

```text
.venv/bin/pytest
32 passed, 1 upstream deprecation warning
```

Failure recovery is tested by injecting a fault after event/customer persistence begins, asserting HTTP 503, then resubmitting the identical event and receiving a new HTTP 202 acceptance after rollback.

## Limitations

- This proves local deterministic simulator capacity, not live WhatsApp, provider quota, external network, AI latency or token throughput.
- The harness measures request completion because the local simulator accepts the outbox synchronously. Queue-lag and asynchronous delivery-worker metrics will become distinct when the external transport worker is introduced.
- The single-process local benchmark is a development baseline, not a production capacity forecast.
- Process-crash/dead-letter replay and administrator alert delivery remain future operational work.
- The FastAPI/Starlette TestClient warning remains upstream and does not affect benchmark HTTP traffic, which uses `httpx` directly.

## Next milestone

M4: private object-storage abstraction, validated document ingestion, extraction staging, approval-only publication, rollback, approved-chunk retrieval and authorized media access.

