# Messaging, lead sources, calendar and human takeover

## Transport adapters
Define `InboundTransport` and `OutboundTransport` so simulator and official Meta Cloud API use identical orchestration, data lookups, policy validation, queues and delivery-state code. Only transport adapter behavior differs. Verify provider tokens/signatures, webhook retries, outbound rate limiting, provider error modes and approved templates. Do not equate simulator success with production throughput.

## Lead intake connectors
- WhatsApp inbound with verified sender identity.
- Google Forms through authorized Google Sheets events/polling or agreed push integration.
- Website forms using signed/authenticated endpoints, bot/spam controls and input validation.
- Meta Lead Ads using approved Meta APIs, scopes, subscribed events and lead access permissions.
Normalize into one lead/attribution model, deduplicate within developer by reliable phone/source ID, record consent evidence. No auto-outreach absent valid WhatsApp opt-in and permitted approved template; maintain opt-out suppression.

## Human takeover workflow
`BOT_ACTIVE` -> `HUMAN_PENDING` (assignment/offer) -> `HUMAN_ACTIVE` (advisor claim) -> `BOT_ACTIVE` (authorized release) or `CLOSED`.
- Strict optimistic locking & worker fencing for state changes and queued sends.
- Dashboard inbox shows assigned advisor, state, recent relevant context, pending messages and delivery state.
- Bot stops when human owner active. Advisor reply via same server-controlled outbound adapter; no bypass around template/window requirements.
- Assignment round robin or least-active with business hours; notification and escalation if unclaimed. Customer's human-support request must not silently be routed back to bot by timeout.

## Site visits
- Internal appointment record with `requested/pending_confirmation/confirmed/rescheduled/cancelled/completed/no_show` states.
- Manual confirmation works without calendar connection.
- Google/Outlook provider adapters behind interface; OAuth securely scoped and refresh tokens encrypted. Check slot availability, re-check on commit, handle provider conflict/errors, store provider event ID and sync state.
- Send confirmations/reminders through policy-compliant approved templates when required; no imaginary free slots.

## Follow-ups and alerts
- Scheduled follow-ups only with valid consent + content/template policy, per-customer caps and quiet-hour/business rules. Suppress on unsubscribe, closure or active human ownership when configured.
- Transactional email alerts: worker/queue failure, webhooks failing, disconnected WhatsApp, document extraction failures and critical delivery failures. Avoid exposing PII in email.
- No external CRM integration and **no payment integration**, not even as a stub advertised to clients.
