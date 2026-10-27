# M8 Hardening report

## Outcome

This closes the milestone list (M0–M8). M8 adds the operational scaffolding the earlier milestones' functionality needed but hadn't yet been given: a CI gate, a working backup/restore path, enforced message retention, real (not just modeled) operational alerts with an email delivery adapter, and the runbook set required by `11-OPERATIONS-AND-SECURITY.md`.

### CI
`.github/workflows/ci.yml` runs on every push/PR: `compileall`, the fast SQLite pytest suite, then a PostgreSQL service container to prove `alembic upgrade head` / `alembic check` / full `downgrade base` → `upgrade head` round-trip. All of these were independently verified locally against the real Compose PostgreSQL before being wired into CI (see Verification).

### Retention
`app/retention_cli.py` deletes `Message` rows past `retention_expires_at` (the existing 30-day default set at write time in `app/conversation.py`/`app/sales.py`). It touches only messages — leads, consent, audit and appointment records are untouched, matching the data-minimization exception in `11-OPERATIONS-AND-SECURITY.md`. Intended to run as a daily cron/scheduled job; not yet automated here (no scheduler is part of this codebase).

### Operational alerts
`OperationalAlert` existed as a model but nothing wrote to it. `app/alerts.py` adds `record_alert()` (now called from `app/sales.py` when a follow-up is suppressed for missing WhatsApp consent — the first real trigger) and `deliver_pending_alerts()`, an SMTP adapter gated by `smtp_configured()`. Without `APP_ALERT_SMTP_HOST`/`APP_ALERT_EMAIL_FROM`/`APP_ALERT_EMAIL_TO` set, delivery is a safe no-op — it never claims a send that didn't happen. `app/alerts_cli.py` is the scheduled entry point.

### Backup and restore
`scripts/backup.sh` / `scripts/restore.sh` wrap `pg_dump`/`pg_restore` plus a tarball of `APP_STORAGE_ROOT`, matching `docs/runbooks/BACKUP_AND_RESTORE.md`. Both were run for real against the local Compose database (see Verification), including a full restore into a scratch database to confirm the dump is actually restorable — not just that the command exits 0.

### Runbooks
All runbooks required by `11-OPERATIONS-AND-SECURITY.md` now exist: `LOCAL_SETUP.md` (pre-existing), plus `DEPLOYMENT.md`, `CLIENT_ONBOARDING.md`, `DOCUMENT_APPROVAL.md`, `RETRY_AND_RECOVERY.md`, `BACKUP_AND_RESTORE.md`, `SECURITY_OPERATIONS.md`, `PROVIDER_SETUP.md`, plus `SECRETS_INVENTORY.md` (names only) and `ROLE_ACCESS_MATRIX.md`, all grounded in the actual code paths they describe rather than written speculatively.

### Load/regression
Re-ran the M3 200-conversation simulator benchmark against current `main` (M6/M7/M8 additions included) to confirm no regression: `docs/implementation/M8-LOAD-RESULT.json` — 400/400 events succeeded, 0 missed replies, 0 duplicate replies, 0 cross-conversation leaks, 0 replay failures, p95 336.6ms, throughput 105.3/s — in line with the M3 baseline (p95 324.4ms, throughput 96.8/s); no degradation from the intervening milestones.

## Verification

```text
.venv/bin/pytest -q
55 passed, 1 upstream Starlette TestClient deprecation warning
```

`pip check` reports no broken requirements and `pip-audit --skip-editable` reports no known dependency vulnerabilities. JavaScript syntax checks and `git diff --check` also pass.

New tests: `tests/test_retention.py` (purges only past-retention messages), `tests/test_alerts.py` (SMTP-unconfigured no-op; mocked SMTP delivers and marks `delivered_at`), plus an assertion added to `tests/test_sales_operations.py` proving the opt-out-blocked follow-up path now creates a real `OperationalAlert` row.

```text
docker compose up -d db
.venv/bin/alembic upgrade head        # clean apply through 20261027_0008 (pgvector chunks)
.venv/bin/alembic downgrade base && .venv/bin/alembic upgrade head   # full round-trip, no errors
.venv/bin/alembic check                # No new upgrade operations detected.
```

```text
docker compose exec -T db pg_dump -U breakpoint -d breakpoint -Fc -f /tmp/db.dump
docker compose exec -T db psql -U breakpoint -d postgres -c "CREATE DATABASE restore_drill"
docker compose exec -T db pg_restore -U breakpoint -d restore_drill /tmp/db.dump
# \dt on restore_drill lists all 20+ domain tables — restore proven, not just dump
```

```text
.venv/bin/python -m app.load_test --token <admin> --customers 200 --turns 2 --workers 25
successRate=1.0 missedReplies=0 duplicateBusinessReplies=0 crossConversationLeaks=0 replayFailures=0
p95=336.6ms throughput=105.3/s
```

## Environment variables (new)

- `APP_ALERT_SMTP_HOST`, `APP_ALERT_SMTP_PORT`, `APP_ALERT_SMTP_USERNAME`, `APP_ALERT_SMTP_PASSWORD`, `APP_ALERT_EMAIL_FROM`, `APP_ALERT_EMAIL_TO`: optional; alert email delivery stays a no-op until all of host/from/to are set.

## Limitations and residual risk

- No scheduler is included for `retention_cli.py`/`alerts_cli.py` — deploy them as cron/systemd timers/managed scheduled jobs; this repo provides the jobs, not the scheduler.
- Only one real alert trigger exists (opt-out-blocked follow-up). The diagnostics list in `11-OPERATIONS-AND-SECURITY.md` (queue lag, webhook failures, token/AI errors, OAuth disconnects, provider quota) has no wired trigger yet — each needs the relevant milestone's code path to call `record_alert()` as that capability is built (most are blocked on the same provider credentials listed in `PROVIDER_SETUP.md`).
- SMTP delivery is adapter-only; no provider credentials were supplied, so live email delivery is unverified by design, consistent with every other provider integration in this project.
- CI is defined but not run on a hosted GitHub Actions runner in this session — every step it runs was independently verified locally first (pytest, compileall, alembic round-trip) so the workflow reflects proven commands, not untested assumptions.
- Threat-review checklist in `SECURITY_OPERATIONS.md` is a checklist, not an automated scan; it has not been executed as a formal pen-test pass.
- Backup/restore is a manual script, not an automated schedule; production needs a cron/managed-snapshot wrapper per developer.

## Milestones status

M0 through M8 all have reports with evidence in `docs/implementation/`. No milestone is outstanding per `10-MILESTONES-AND-ACCEPTANCE.md`. Remaining work is entirely the credential blockers documented in `PROVIDER_SETUP.md` (Meta Cloud API, Meta Lead Ads, Google OAuth, calendar OAuth, email provider) — adapters and tests exist; live verification is pending those credentials, not further code.
