# M6 External sources report

## Outcome

The normalized lead-ingestion boundary supports signed website events plus authenticated local/provider-sandbox fixtures for Google Sheets and Meta Lead Ads. The Meta WhatsApp Cloud contract now includes verify-token challenge handling, `X-Hub-Signature-256` validation, provider-message replay protection, inbound normalization through the same conversation pipeline, and a fail-closed Graph API outbound adapter with bounded timeouts and response validation. All lead sources validate E.164 sender IDs, use source event IDs and canonical request hashes, deduplicate customers/leads per developer, and persist explicit WhatsApp consent evidence.

The website and Meta endpoints fail closed when secrets are absent and verify raw-request HMACs before parsing. Google production access is intentionally not connected: the eventual adapter must use the narrowest suitable read-only/per-file OAuth scope. Meta credentials, app review, webhook subscriptions, approved templates, sender assets and provider sandbox were not supplied, so live provider behavior remains unverified rather than simulated.

## Verification

- Connector/transport tests cover website and Meta signature rejection, verification challenge, exact replay, customer/lead deduplication, consent evidence, no-opt-in suppression, fail-closed configuration and provider response validation.
- Full-suite evidence is recorded in the M8 report.

## Credential blockers

- Meta app secret, verify token, system-user/access token, WABA/phone IDs, Lead Ads form/page permissions and approved templates.
- Google OAuth client, authorized spreadsheet selection and consent grant.
- A deployment-specific website signing secret.
