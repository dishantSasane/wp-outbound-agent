# Secrets inventory

Names only — no values are recorded here or anywhere in source control. Set real values in each deployment's secret manager / `.env` (never committed).

| Variable | Purpose | Required in |
|---|---|---|
| `APP_DATABASE_URL` | PostgreSQL connection string, this developer's dedicated database | all environments |
| `APP_TENANT_SLUG` | Deployment-trace tenant identifier | all environments |
| `APP_DEVELOPMENT_AUTH_TOKEN` | Local/test fixture admin bearer token | local, test only — forbidden in production (`app/config.py` rejects it) |
| `APP_DEVELOPMENT_ADVISOR_TOKEN` | Local/test fixture advisor bearer token | local, test only — forbidden in production |
| `APP_ALLOWED_HOSTS` | JSON list of accepted `Host` headers | all environments |
| `APP_SIMULATOR_MESSAGES_PER_MINUTE` | Simulator throughput cap (1–300) | local, test, provider_sandbox |
| `APP_STORAGE_ROOT` | Private object-storage root path/bucket | all environments |
| `APP_MAXIMUM_DOCUMENT_BYTES` | Upload size ceiling | all environments |
| `APP_WEBSITE_WEBHOOK_SECRET` | HMAC signing secret for inbound website lead events | wherever the website connector is enabled |
| `APP_META_APP_SECRET` | Meta app secret (webhook signature verification, Cloud API) | wherever Meta WhatsApp/Lead Ads is enabled |
| `APP_META_VERIFY_TOKEN` | Meta webhook subscription verify token | wherever Meta is enabled |
| `APP_META_ACCESS_TOKEN` | Meta Cloud API bearer credential | wherever outbound WhatsApp is enabled |
| `APP_META_PHONE_NUMBER_ID` | Meta WhatsApp sender resource ID | wherever outbound WhatsApp is enabled |
| `APP_META_GRAPH_API_VERSION` | Explicit Graph API version used by the adapter | wherever Meta is enabled |
| `APP_ALERT_SMTP_HOST` / `APP_ALERT_SMTP_PORT` | Transactional alert SMTP endpoint | wherever email alerts are enabled |
| `APP_ALERT_SMTP_USERNAME` / `APP_ALERT_SMTP_PASSWORD` | Optional SMTP authentication | wherever required by the SMTP provider |
| `APP_ALERT_EMAIL_FROM` / `APP_ALERT_EMAIL_TO` | PII-minimized alert routing | wherever email alerts are enabled |
| `APP_GOOGLE_OAUTH_CLIENT_ID` / `APP_GOOGLE_OAUTH_CLIENT_SECRET` | Production login (Google OAuth) credentials for this developer | required in production; `/login.html`'s "Sign in with Google" returns `503 OAUTH_NOT_CONFIGURED` until set |
| `APP_APP_BASE_URL` | This deployment's own public HTTPS origin (e.g. `https://client.example.com`), used to build the OAuth redirect URI | required in production alongside the OAuth client credentials |
| `APP_OAUTH_SESSION_HOURS` | How long an OAuth-issued session lasts before re-login is required (1–24) | optional, defaults to 8 |
| `APP_DB_POOL_SIZE` / `APP_DB_MAX_OVERFLOW` | PostgreSQL connection pool sizing (`app/database.py`) | optional, defaults to 10/20; raise for higher webhook throughput |

## Pending — not yet modeled as settings, required before enabling the feature

| Secret | Needed for |
|---|---|
| Meta WABA ID and approved template identifiers | Provider onboarding/template sends (M6 blocker, see `M6-REPORT.md`) |
| Meta Lead Ads app review grant | Live Lead Ads connector |
| Google OAuth client ID/secret + authorized spreadsheet ID | Google Sheets/Forms connector, Google Calendar sync |
| Outlook/Microsoft OAuth client ID/secret | Outlook Calendar sync |
| Transactional email provider credentials | Live operational alert delivery (adapter implemented; credentials unavailable) |
| Object-storage provider credentials (if not local filesystem) | Production object storage |
| Malware-scanning service credentials | Production upload scanning (`11-OPERATIONS-AND-SECURITY.md`) |

## Rotation

- Bearer/session tokens are stored only as SHA-256 hashes (`app/auth.py:hash_token`); rotate by issuing a new token and updating the hash — never log or persist the raw value outside the initial secret manager entry.
- Rotating `APP_WEBSITE_WEBHOOK_SECRET` or `APP_META_APP_SECRET` invalidates in-flight unverified webhook retries from the old secret; coordinate with the external sender's retry window.
