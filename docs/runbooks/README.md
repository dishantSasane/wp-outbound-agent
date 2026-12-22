# Runbooks index

Each document below covers one narrow concern. Read them in the order listed for your scenario — don't read all of them front to back for a quick task.

This index covers how to **operate** the system. For how the code itself works — architecture, data model, the message pipeline, a module-by-module tour — start at [`../architecture/README.md`](../architecture/README.md) instead. Before a real client's first go-live, see [`../PRODUCTION_READINESS.md`](../PRODUCTION_READINESS.md) for the consolidated status/checklist.

## What each document is for

| Document | Answers |
|---|---|
| `LOCAL_SETUP.md` | How do I run this on my own machine for development? |
| `DEPLOYMENT.md` | How do I stand up a new, isolated deployment (database + backend + storage) for one developer/client? |
| `CLIENT_ONBOARDING.md` | Once deployed, what's the checklist to get a real client's team actually using it? |
| `PROVIDER_SETUP.md` | How do I connect a client's real WhatsApp/Meta/Google/email accounts? |
| `SECRETS_INVENTORY.md` | What environment variables exist, what do they do, which are required where? |
| `ROLE_ACCESS_MATRIX.md` | Who (which role) can do what in the app? |
| `DOCUMENT_APPROVAL.md` | How does the upload → review → publish workflow for property documents work, and how do I troubleshoot it? |
| `BACKUP_AND_RESTORE.md` | How do I back up and restore a client's data safely? |
| `RETRY_AND_RECOVERY.md` | A customer says a message was duplicated/lost — what do I check? |
| `SECURITY_OPERATIONS.md` | What should I check routinely, and what do I do if something goes wrong security-wise? |
| `CLIENT_SETUP_AND_RENDER_DEPLOY.pdf` | A concrete, copy-pasteable walkthrough combining `DEPLOYMENT.md` + `PROVIDER_SETUP.md` + a disposable Render demo path, with exact commands. |

The numbered `codex-guide/0X-*.md` files (outside this folder) are the original product/architecture spec the app was built against — read those only if you need to understand *why* something was built a certain way, not to operate it day to day.

## Scenario: running it locally to develop/test

1. `LOCAL_SETUP.md` — the only document you need.

## Scenario: spinning up a quick demo (sales call, no real client data)

1. `CLIENT_SETUP_AND_RENDER_DEPLOY.pdf`, Section 3 — Render deploy path.
2. Read Section 5 (limitations) before promising this to anyone as production.

## Scenario: onboarding a real, paying client

Read in this order — each step depends on the one before it:

1. **`DEPLOYMENT.md`** — provision the isolated infrastructure (database, storage, secrets) and get the backend running in `production` mode.
2. **`SECRETS_INVENTORY.md`** — as you provision, use this as the full reference for every environment variable you need to set, and which are mandatory vs. feature-gated.
3. **`DEPLOYMENT.md` step 6 + `CLIENT_SETUP_AND_RENDER_DEPLOY.pdf` Section 2.4** — insert the client's first `DEVELOPER_ADMIN` user directly into their database (exact Python snippet is in the PDF). Hand them the bearer token out-of-band, never in plaintext chat/email.
4. **`CLIENT_ONBOARDING.md`** — the client's admin logs in, invites their team, uploads their first documents. Reference `ROLE_ACCESS_MATRIX.md` while assigning roles, and `DOCUMENT_APPROVAL.md` while they review/publish their first property.
5. **`PROVIDER_SETUP.md`** — once the client has real Meta/Google/email credentials, connect each provider one at a time. Do this last — never before the catalog is published and reviewed.
6. **`BACKUP_AND_RESTORE.md`** — run the restore drill once, before go-live.
7. **`SECURITY_OPERATIONS.md`** — run the "threat review checklist" once, before go-live, and keep the "routine checks" table as an ongoing reference.
8. **`RETRY_AND_RECOVERY.md`** — keep this open during go-live week; it's your first stop for "a customer says X went wrong."

## What's genuinely missing (not yet written)

- **Production identity/login is now built.** As of the Google OAuth login (`app/oauth.py`), real client deployments can run with `APP_ENVIRONMENT=production` and real people sign in with their own Google account — see `DEPLOYMENT.md` step 6 and `SECRETS_INVENTORY.md` for the three new `APP_GOOGLE_OAUTH_*`/`APP_APP_BASE_URL` variables. The `development-login` bearer-token flow still exists but only runs in `local`/`test`, exactly as before.
- **Monitoring/dashboards.** `SECURITY_OPERATIONS.md` names the diagnostics that should be visible (queue lag, webhook failures, etc.) but says plainly these aren't built as dashboards yet. No runbook can cover operating something that doesn't exist yet — this is tracked as future M8+ work, not a missing doc.

Everything else needed to understand and operate the current codebase is covered above.

### STOP and handoff delivery boundary

STOP, unsubscribe, and opt out take precedence over normal conversation, including
while an advisor owns the chat. They close the conversation, clear ownership, and
record revoked WhatsApp consent. The one-time opt-out acknowledgement is explicitly
marked `OPT_OUT`; replayed inbound events do not enqueue another acknowledgement.
Already closed chats remain silent. Both pending and active human handoff pause
normal bot response generation.

Immediately before dispatch, the worker refreshes ownership and reads current
consent. Normal sends require active consent and an open conversation; bot sends
also require `BOT_ACTIVE`. Suppressed rows and messages receive `BLOCKED_OPT_OUT`
or `BLOCKED_HUMAN_OWNED` and are not automatically revived on release. Advisor
messages are explicitly marked `ADVISOR`. Legacy outbox rows default to `BOT`, so
legacy advisor replies may be suppressed after migration and require operator review.
The opt-out acknowledgement is the sole consent/ownership exception. A handoff
acknowledgement queued as a bot reply is also suppressed while handoff is pending.

This is a last-moment policy check, not an atomic transaction with Meta. A STOP or
claim committed after that check can race with dispatch. Once a send has been
submitted to Meta, it cannot be recalled; it may arrive after STOP or takeover.
Worker claiming, uncertain-send reconciliation, and concurrent inbound serialization
remain separate work. No exactly-once delivery guarantee is implied.
