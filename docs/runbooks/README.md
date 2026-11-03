# Runbooks index

Each document below covers one narrow concern. Read them in the order listed for your scenario — don't read all of them front to back for a quick task.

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

- **Production identity/login.** Every document above assumes the current `development-login` bearer-token flow, explicitly disabled in production. There is no production login mechanism built yet (planned: an OAuth-based identity provider). Until it exists, there is no way to actually run this for a real client in `APP_ENVIRONMENT=production` — only `local`/`test`, which is why `CLIENT_SETUP_AND_RENDER_DEPLOY.pdf` is scoped to demos only. This isn't a documentation gap; it's a feature that hasn't been built. Flag it before any real client commitment.
- **Monitoring/dashboards.** `SECURITY_OPERATIONS.md` names the diagnostics that should be visible (queue lag, webhook failures, etc.) but says plainly these aren't built as dashboards yet. No runbook can cover operating something that doesn't exist yet — this is tracked as future M8+ work, not a missing doc.

Everything else needed to understand and operate the current codebase is covered above.
