# PostgreSQL data model and migrations

Implement normalized schema with UUID primary keys (or justified alternatives), UTC timestamps, audit/version metadata and indexes for actual UI queries. Dates/timezones must be explicit; India users and developer projects may differ. Generate Alembic migrations; use foreign keys and constraints. Suggested entities below are a starting point, not an excuse to create unused fields.

## Identity and tenant
- `developer_config`, `users`, `roles`, `user_roles`, `integration_connections` (encrypted secret reference, not secret), `business_hours`.
- Separate DB per developer; also tenant-aware access checks in services. Scoped support access, audit every privileged action.

## Property and content
- `projects` (identity, location, status, descriptive fields, effective timestamps).
- `unit_types` / `property_offerings` (BHK, carpet area, possession, structured pricing ranges, display flags).
- `inventory` or `availability_snapshots` with source, as-of date, TTL/freshness, publication state; avoid pretending real-time availability.
- `amenities`, `property_media` (object path, MIME, checksums, purpose, visibility and approval).
- `documents` (original object URI/key, type, project association, owner, status).
- `document_versions`, `extraction_jobs`, `extracted_fields` (value, raw text, confidence if available, page/cell source references, conflict flags), `approvals`, `published_catalog_versions`, `change_audit`.
- `document_chunks` (document version FK, approved status, source offsets/page, text, embedding pgvector, content hashes).

## Lead and messaging
- `customers` (normalized E.164 phone, WhatsApp sender ID, preferences, deletion state), `lead_sources`, `leads` (status, project preferences, advisor, source attribution).
- `consent_records` (channel/business/purpose, opt-in language/version, source, timestamp, revocation); `opt_out_events`.
- `conversations` (customer, active channel, workflow state, `BOT_ACTIVE`/`HUMAN_PENDING`/`HUMAN_ACTIVE`/`CLOSED`, owner user, optimistic version).
- `messages` (direction, provider message ID, source, content/media reference, channel, timestamps, delivery state, retention expiry, request/correlation IDs).
- `inbound_events`, `outbox_messages`, `delivery_attempts`, `dead_letter_events` with unique provider/idempotency constraints.
- `workflow_definitions`, `workflow_versions`, `workflow_sessions` and structured captured answers.

## Sales and operations
- `appointments` (customer/lead, project, representative, timezone, start/end, status, external calendar reference, provider sync state, idempotency key).
- `followup_rules`, `scheduled_messages`, `template_registry`, `notifications`, `usage_events` (model, token counts, estimated costs, developer/customer labels only as privacy permits).
- `audit_events` (actor, action, subject, diff hash/reference, request ID, time) with redaction.

## Rules / constraints
- Unique source message IDs and idempotency keys scoped appropriately.
- No published pricing without review provenance and authorization.
- No cross-developer resource references or cross-role reading; do not trust submitted IDs.
- Hard delete/deidentify or archive by policy; remove expired message bodies and embeddings where necessary. Keep necessary billing aggregates without unnecessary PII.
- Index common: phone/sender ID, status+created_at, project+publish_status, conversation+sent_at, delivery status, doc version/source, appointments by rep/time.

## Fixtures
Demo developer + synthetic projects + approved versioned catalog + synthetic customers/visits + sample malicious prompts. No real private customer data in test fixtures.
