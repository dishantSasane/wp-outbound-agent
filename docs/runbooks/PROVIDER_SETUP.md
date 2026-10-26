# Provider setup

Each provider is an adapter behind a contract (`app/connectors.py`), implemented and test-covered against fixtures per `M6-REPORT.md`. None is claimed live until the credential blockers below are resolved and sandbox evidence exists — adapters are not falsely represented as verified.

## WhatsApp Cloud API (Meta)

Blocked on: Meta app secret, verify token, system-user/access token, WABA ID, phone number ID, app review, webhook subscription, approved message templates, sender assets.

1. Create/verify the Meta Business + WhatsApp Business Account for this developer.
2. Register the phone number, obtain the system-user access token and WABA/phone IDs.
3. Set `APP_META_APP_SECRET`, `APP_META_VERIFY_TOKEN` for this developer's deployment.
4. Subscribe the webhook to this developer's dedicated host (`DEPLOYMENT.md` step 8) — never a shared endpoint across developers.
5. Get message templates approved before any proactive/follow-up send; the server only sends what policy allows (`00-START-HERE.md`).
6. Validate in Meta's sandbox before flipping the developer to live traffic; record the sandbox evidence in that milestone's report, matching the M6 pattern of distinguishing "implemented and test-covered" from "live-verified."

## Meta Lead Ads

Blocked on: Lead Ads form/page permissions, app review for the leads-retrieval permission.

1. Request the `leads_retrieval`/page permission during Meta app review.
2. Map the developer's ad account/page/form IDs to their tenant.
3. Verify signature/replay handling against `app/connectors.py` tests before enabling for a developer.

## Google Sheets / Forms

Blocked on: Google OAuth client, authorized spreadsheet selection, user consent grant. Google production access is intentionally not connected yet (`M6-REPORT.md`) — the eventual adapter must request the **narrowest** suitable scope (per-file access, not full Drive) rather than a broad default.

1. Create an OAuth client in Google Cloud Console scoped to this use case.
2. Have the developer's admin grant per-file (not account-wide) access to the specific sheet/form.
3. Store the refresh token encrypted; never log the raw token.

## Calendars (Google Calendar / Outlook)

Not yet connected. Appointment confirmation correctly reports `NOT_CONNECTED` and uses the manual-confirm path (M7) rather than inventing availability. When connecting:

1. OAuth client per provider, developer grants calendar read/write scope only (not full account access).
2. Verify overlap-check behavior against real calendar data before trusting it over the manual path.

## Email alerts

Not yet connected — operational alerts are persisted (M7) but not delivered. Pick a transactional provider (SMTP/SES/SendGrid), store its API key per `SECRETS_INVENTORY.md`, and wire delivery without weakening the PII-minimization rule in `11-OPERATIONS-AND-SECURITY.md` (redact phone numbers/message content from alert bodies).

## Website lead events

Already functional, not blocked — just requires per-developer setup: generate a unique `APP_WEBSITE_WEBHOOK_SECRET` per developer, configure the client's website to sign requests with it, confirm a signed test event is accepted and an unsigned/mis-signed one is rejected (`app/connectors.py` tests cover this).
