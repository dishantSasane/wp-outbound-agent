# Operations, privacy, security and handover

## Security baseline
Authn/Authz on server, least-privilege roles, secure sessions/CSRF as appropriate, secrets out of source, OAuth token encryption, webhooks signed, per-client storage and database separation, HTTPS and encrypted backups, upload validation/malware controls, request throttling, secure media access, outbound SSRF/URL restrictions, SQL parameterization, safe HTML rendering, dependency checks, audit trails and tested restore.

## Data minimization
- Do **not** store every raw chat indefinitely by default. Suggested configurable default: 30-day raw message retention and shorter operational cache; retain structured lead and appointment fields only as needed for documented purpose and legal/contract requirements.
- Keep auditing/usage aggregates at minimal granularity; redact tokens, private messages and phone numbers from routine logs.
- Support export/deletion and consent revocation flows; don't let archived vectors/media retain deleted data silently.
- These are product defaults, not universal legal advice; apply local law, privacy notices and client agreements.

## Owner and client responsibilities
Owner operates app infrastructure, updates, alerts, bug fixes and support access; client users upload/approve property facts, manage leads, sales inbox, appointments and operating policies. No requirement for owner to do daily manual catalog entry.

## Diagnostics and alerts
Dashboards/structured logs should show queue lag, webhook failures, token/AI errors, blocked validator messages, storage/database availability, OAuth disconnects, document extraction failures, delivery/retries, expired consent, provider quota/rate issues and last successful import. Email alerts for failures with PII-minimized context. Operational console across clients is deferred; per-client metrics and alerts first.

## Deployment model and portability
Standard: vendor-hosted dedicated backend, PostgreSQL and object storage per developer, with client-funded WhatsApp and LLM API usage. Alternative client-owned database or full private hosting documented as later/contract-specific migration path. Database placement alone does not ensure privacy if vendor backend processes records.

## Runbooks required
`LOCAL_SETUP.md`, `DEPLOYMENT.md`, `CLIENT_ONBOARDING.md`, `DOCUMENT_APPROVAL.md`, `RETRY_AND_RECOVERY.md`, `BACKUP_AND_RESTORE.md`, `SECURITY_OPERATIONS.md`, `PROVIDER_SETUP.md`, plus `.env.example` and a secrets inventory (names only). Include CI workflows, seed/reset commands, rollback plan and role access matrix.
