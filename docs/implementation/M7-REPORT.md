# M7 Sales operations report

## Outcome

M7 adds tenant-scoped conversation/message reads, optimistic human ownership (building on M2), owner-fenced advisor replies through the durable outbox, manual site-visit requests and confirmation states, representative overlap checks, consent-aware follow-up scheduling, and operational-alert persistence.

Advisor sends require an idempotency key, the current conversation version, and active ownership by the caller. The server blocks common unapproved commercial claims. Appointment transitions require the expected version; calendar sync reports `NOT_CONNECTED` and never invents availability. Follow-ups without the latest active WhatsApp consent are persisted as `BLOCKED_OPT_OUT`, not queued for delivery.

## Verification

- Advisor reply tests prove pre-claim rejection and exact idempotent replay.
- Appointment tests prove manual pending state, overlap rejection, confirmation, and stale-write rejection.
- Follow-up tests prove suppression without active consent.
- Existing M2 tests continue proving bot silence during human ownership and opt-out suppression.

## Credential blockers

Google/Outlook calendar OAuth and transactional email provider credentials were not supplied. Provider event sync and external alert delivery remain unverified; manual confirmation and persisted alerts are the safe operational paths.
