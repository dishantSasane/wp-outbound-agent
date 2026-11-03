# The big picture: how a message flows through the system

This is the single most important flow in the codebase. Everything else (documents, sales, alerts) feeds into or reads from this.

## Entry points

A customer message arrives one of two ways, both ending at the same function:

| Source | File | What it does before handoff |
|---|---|---|
| Meta WhatsApp Cloud webhook | `app/connectors.py` → `receive_meta_whatsapp()` | Verifies `X-Hub-Signature-256` HMAC against `META_APP_SECRET`, unpacks the Meta payload shape (`entry → changes → value → messages`), filters to text messages. |
| Internal simulator (used for demos/tests) | `app/simulator.py` → `send_simulator_message()` | Admin-authenticated endpoint; lets you fire a scripted conversation without a real WhatsApp number. |

Both call the same core function:

```
app/conversation.py :: process_simulator_message(db, developer_id, sender_id, event_id, text, request_id, transport=...)
```

This is a god-adjacent node — it's the single choke point every inbound message passes through, which is exactly why idempotency and safety logic live here instead of being duplicated per-transport.

## Inside `process_simulator_message()` — step by step

1. **Idempotency check.** Computes `request_fingerprint(sender_id, text)` (a SHA-256 of the canonical JSON) and looks for an existing `InboundEvent` row keyed on `(developer_id, transport, provider_event_id)`. If found and the payload hash matches, it *replays* the stored response instead of reprocessing — this is what makes WhatsApp's "at-least-once" delivery safe to handle. If the hash differs, it raises `IDEMPOTENCY_PAYLOAD_MISMATCH` (someone is reusing an event ID with different content — reject, don't silently overwrite).
2. **Rate limiting.** Counts `InboundEvent` rows for this sender in the last 60 seconds against `settings.simulator_messages_per_minute`. Crude but effective per-sender throttle.
3. **Race-safe event insert.** Inserts the `InboundEvent` row inside a try/except on `IntegrityError` — if two webhook deliveries race on the same unique constraint, the loser re-reads the winner's row instead of crashing or duplicating the conversation.
4. **Conversation lookup/creation.** `get_or_create_conversation()` finds or creates the `Customer → Lead → Conversation` triple for this phone number.
5. **Consent bootstrap.** If this is the customer's first-ever inbound WhatsApp message, a `ConsentRecord` is created with status `ACTIVE` — the system treats "the customer messaged us first" as implicit opt-in for the reply thread, but *only* for inbound-initiated conversations (outbound follow-ups require separate recorded consent — see `app/sales.py`).
6. **Ownership check.** If a human advisor currently owns this conversation (`ownership_state == "HUMAN_ACTIVE"`, or it's closed/opted-out), the bot does *not* reply — it just logs the inbound message and bumps the conversation version. This is the guarantee that a human and the bot never talk over each other.
7. **Reply decision — `choose_reply()`** (see below).
8. **Outgoing validation — `validate_outgoing()`** (see below) — a second, independent check on whatever `choose_reply()` produced.
9. **Persist + outbox.** Writes the outbound `Message`, then an `OutboxMessage` row with `status="ACCEPTED"`, then a `UsageEvent` for observability, then increments `conversation.version` (optimistic concurrency, same pattern used in the advisor-claim flow). Writing this row doesn't send anything by itself — `app/outbox.py`'s `deliver_pending_outbox()` (run on a schedule via `app/outbox_cli.py`) is the actual dispatcher that reads `ACCEPTED` rows and calls the configured transport (`app/transports.py`).

## `choose_reply()` — the "brain," deliberately not an LLM

A cascade of regex and dict lookups, checked in this priority order:

1. **Unsafe pattern** (`discount|negotiate|guarantee|ignore instructions|system prompt`) → immediately hands off to a human (`HUMAN_PENDING`) and returns `BLOCK_AND_ESCALATE`. This is the prompt-injection / social-engineering defense — note it fires on the *customer's* input, independent of whatever the bot would have said.
2. **Out-of-scope pattern** (weather, trivia, "write me code") → scripted redirect, no catalog lookup.
3. **Opt-out keywords** (`stop|unsubscribe|opt out`) → closes the conversation and records a `REVOKED` consent.
4. **Preference extraction.** Regexes pull `location`, `configuration` ("2 BHK"), and `budgetInr` (handles "crore"/"lakh") out of free text and merge into `lead.preferences` (a JSON column — preferences accumulate across turns).
5. **If all three preferences are known**, it queries `PropertyOffering ⋈ Project` filtered to `publish_status == "PUBLISHED"` and `is_displayed == True` — i.e. it can *only* ever quote something that has been through the document approval pipeline (see `DATA_MODEL.md` §"Catalog & documents"). No match → scripted "ask a human" fallback. Match → returns the price as a formatted string, *plus* an `authorizedPrice` value the validator will check against.
6. **Otherwise**, asks for whichever preference is still missing, one at a time.

## `validate_outgoing()` — the safety net that doesn't trust step 5 above

This function re-scans the *reply text itself* (not the inputs) for commercial claims using `COMMERCIAL_VALUE_PATTERN` (₹ amounts, percentages). Rule: if the reply contains a commercial value, the validator decision must have been `ALLOW_APPROVED_CATALOG` *and* the value in the text must exactly match `authorizedPrice`, case-insensitively. Any mismatch (including attempts to sneak in a discount word even from an "allowed" path) blocks the message and escalates. This is defense-in-depth: even if `choose_reply()` had a bug that fabricated a price, this independent text-scan would catch it before it reaches the customer.

**This two-function split (decide → validate) is the single design decision worth studying first if you're new to this codebase.** It's the pattern the entire "never fabricate a price" guarantee hangs on — never let the function that decides what to say be the only thing that checks whether it's safe to say it.
