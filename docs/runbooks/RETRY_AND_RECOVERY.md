# Retry and recovery

Covers the durable inbound/outbound path (`app/models.py:InboundEvent`/`OutboxMessage`, `app/conversation.py`).

## Inbound replay safety

Every inbound event carries a `request_fingerprint` (sender + text hash). Resubmitting the identical event after a failure (network retry, provider redelivery) returns the same accepted result instead of double-processing — proven by the M3 failure-recovery test (inject a fault after persistence begins, assert `503`, resubmit, get a fresh `202`).

**If a customer reports a message was "sent twice" or "lost":**
1. Look up the conversation's `InboundEvent`/`OutboxMessage` rows by `sender_id` and timestamp window.
2. If two inbound rows share a fingerprint, the second was deduped correctly — nothing to fix, check why the client retried.
3. If an inbound row exists with no corresponding outbound reply, check for a `503`/5xx around that timestamp — that's a recoverable failure; resubmitting the same inbound payload (same text) is safe and will produce the missing reply.

## Outbox / delivery

The outbox is durable: once a reply is queued, it survives a process restart. In the local/simulator transport, acceptance is synchronous. For a real provider transport (M6+), delivery status (`accepted`/`delivered`/`failed`) is tracked per message — failed sends must be visible in the outbox table, not silently dropped.

**Dead-letter / stuck messages:**
- Query `OutboxMessage` rows with no terminal status older than the provider's expected delivery window.
- Confirm the cause is not an expired/missing WhatsApp consent (`6-CONVERSATION-ENGINE-AND-GUARDRAILS.md`/`app/conversation.py:validate_outgoing`) before replaying — consent-blocked sends must stay blocked, not be force-retried.
- Replay by re-enqueueing with the same idempotency key; never mint a new key for the same logical send, or duplicates become possible.

## Advisor handoff concurrency

Ownership claims are optimistic-locked on conversation version (M7). A "took over but bot still replying" report means two claims raced — check `Conversation.version`/ownership audit rows for the two competing requests; the loser's request is rejected by design, so if both appear to have succeeded, that is a bug to escalate, not a retry situation.

## When to escalate vs. self-heal

| Situation | Action |
|---|---|
| Single `503` with successful resubmission | Self-heal; no escalation needed |
| Repeated `503`s from the same cause | Check database/object-storage availability first (`SECURITY_OPERATIONS.md` diagnostics) |
| Duplicate outbound sends to a customer | Escalate immediately — idempotency guarantee has been violated |
| Message sent despite `BLOCKED_OPT_OUT`/no consent | Escalate immediately — this is a compliance incident |
