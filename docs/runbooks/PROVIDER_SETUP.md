# Provider setup

Each provider is an adapter behind a contract (`app/connectors.py`), implemented and test-covered against fixtures per `M6-REPORT.md`. None is claimed live until the credential blockers below are resolved and sandbox evidence exists — adapters are not falsely represented as verified.

## Google OAuth login (production identity)

This is separate from the Google Sheets/Calendar connectors below — it's what lets this developer's own team sign in to their dashboard. Implemented and test-covered (`app/oauth.py`, `tests/test_oauth.py`).

1. In Google Cloud Console, create an OAuth 2.0 Client ID (type: Web application) scoped to this developer's own project — never share one Google Cloud project/client across developers.
2. Add this exact authorized redirect URI: `<APP_APP_BASE_URL>/api/v1/auth/oauth/google/callback`.
3. Set `APP_GOOGLE_OAUTH_CLIENT_ID`, `APP_GOOGLE_OAUTH_CLIENT_SECRET`, and `APP_APP_BASE_URL` (this deployment's own HTTPS origin) in this developer's secret manager/environment.
4. For each real team member, create their `User` row first (`DEPLOYMENT.md` step 6) with their real email and no token — self-registration is intentionally not supported; signing in with Google only works for an email an admin already added.
5. Confirm `/login.html`'s "Sign in with Google" button completes a round trip and lands on the dashboard before handing the URL to the client.

## WhatsApp Cloud API (Meta)

Blocked on: Meta app secret, verify token, system-user/access token, WABA ID, phone number ID, app review, webhook subscription, approved message templates, sender assets.

1. Create/verify the Meta Business + WhatsApp Business Account for this developer.
2. Register the phone number, obtain the system-user access token and WABA/phone IDs.
3. Set `APP_META_APP_SECRET`, `APP_META_VERIFY_TOKEN`, `APP_META_ACCESS_TOKEN`, and `APP_META_PHONE_NUMBER_ID` for this developer's deployment.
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

The SMTP adapter and scheduled CLI exist, but live delivery is unverified without provider credentials. Configure the `APP_ALERT_*` variables from `SECRETS_INVENTORY.md` without weakening the PII-minimization rule in `11-OPERATIONS-AND-SECURITY.md`.

## Website lead events

Already functional, not blocked — just requires per-developer setup: generate a unique `APP_WEBSITE_WEBHOOK_SECRET` per developer, configure the client's website to sign requests with it, confirm a signed test event is accepted and an unsigned/mis-signed one is rejected (`app/connectors.py` tests cover this).
