# Architecture and deployment

## Standard single-client runtime
```
WhatsApp Cloud API / Lead Source Webhooks
                |
             FastAPI -- Auth/RBAC -> Dashboard (existing vanilla JS)
                |
        verification / consent / dedupe
                |
         Durable managed queue
                |
        Async workers + orchestration
          |       |       |
      SQL/PG   Workflow   Controlled AI + RAG
          \       |       /
           Server-side policy validator
                |
       Outbox, delivery worker, Cloud API

PostgreSQL (+ optional pgvector) = authoritative business records
Private object storage = brochures, images, videos, originals
Secret manager = Meta/LLM/integration keys
Email/monitoring = alerts, metrics, auditing
```

## Runtime decisions
- Python FastAPI API; Pydantic request/response schemas; SQLAlchemy + Alembic migrations (or justify equivalent); PostgreSQL as source of truth.
- Dedicated backend deployment + database + object-storage namespace/bucket + separate runtime secrets per developer; same versioned codebase. Use explicit tenant ID for traceability as defense in depth, even in dedicated runtime.
- Local development: Docker Compose for PostgreSQL and test substitutes; backend dev server and static frontend. `pgvector` optional until retrieval milestone.
- Suggested GCP path: Cloud Run API/workers, Cloud SQL PostgreSQL, Cloud Storage, Cloud Tasks/Pub/Sub as appropriate, Secret Manager, Cloud Logging and email service. Implement behind interfaces to remain portable.
- Avoid Redis in initial build. Introduce only if measured latency, distributed rate limiting or expensive repeat retrieval warrants it. Never equate Redis cache with durable delivery.
- Client-owned DB: document network, credential, encryption, backup and egress constraints; deployment strategy is future-capable, not a demo requirement. Client-owned DB alone does not guarantee data never passes through vendor processing.

## Messaging reliability
1. Verify Meta webhook signatures and source authenticity; reply promptly to requests.
2. Normalize inbound event and dedupe by provider message/event ID using unique indexes.
3. Persist event before acknowledging success (directly or through a durable inbound ingest boundary).
4. Enqueue; worker enforces per-customer order/locking, idempotent state advancement and retry with bounded exponential backoff.
5. Validate outgoing response; transactional outbox; send via transport adapter; record accepted/delivered/failed states separately.
6. Dead-letter queue, replay tooling, alerts and periodic reconciliation.
7. Protect against stale webhooks, out-of-order delivery receipts and race between bot and human.

## Configuration
Keep credentials in secret manager or environment injection. Provide `.env.example` with empty placeholders only. Profiles: local, test, provider sandbox and production. No real messages from test env unless explicitly and safely configured.

## Production deployment discipline
Infra-as-code with separate environment IDs, automated DB migrations, backups and recovery, least-privilege service identities, deployment smoke tests, versioned rollback, cost tags and per-developer operational metrics. Multi-developer automation after first verified single-developer deployment.
