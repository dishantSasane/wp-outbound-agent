# M6 External sources report

## Outcome

The normalized lead-ingestion boundary now supports signed website events plus authenticated local/provider-sandbox fixtures for Google Sheets and Meta Lead Ads. All sources validate E.164 sender IDs, use source event IDs and canonical request hashes for replay safety, deduplicate customers/leads per developer, and persist explicit WhatsApp consent evidence. Missing opt-in creates an `ABSENT` record and never authorizes outreach.

The website endpoint fails closed when its signing secret is absent and verifies the raw request HMAC before parsing. Google production access is intentionally not connected: the eventual adapter must use the narrowest suitable read-only/per-file OAuth scope. Meta Cloud API and Lead Ads credentials, app review, webhook subscriptions, approved templates, sender assets and provider sandbox were not supplied, so live provider behavior remains unverified rather than simulated.

## Verification

- Connector tests cover signature rejection, exact replay, customer/lead deduplication, consent evidence, and no-opt-in suppression.
- Full-suite evidence is recorded in the M8 report.

## Credential blockers

- Meta app secret, verify token, system-user/access token, WABA/phone IDs, Lead Ads form/page permissions and approved templates.
- Google OAuth client, authorized spreadsheet selection and consent grant.
- A deployment-specific website signing secret.
