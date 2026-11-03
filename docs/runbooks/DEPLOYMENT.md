# Deployment

Standard model: one dedicated backend + PostgreSQL + object storage + secrets per developer (ADR-003). No shared database across developers.

## Per-developer provisioning checklist

1. Provision an isolated PostgreSQL instance/database and object-storage bucket (or `APP_STORAGE_ROOT` volume) for this developer only.
2. Create the secret set from `SECRETS_INVENTORY.md` in the hosting platform's secret manager. Do not reuse `APP_TENANT_SLUG`, webhook secrets or database credentials across developers.
3. Set `APP_ENVIRONMENT=production`. Confirm `APP_DEVELOPMENT_AUTH_TOKEN`/`APP_DEVELOPMENT_ADVISOR_TOKEN` are unset — the app refuses to start otherwise (`app/config.py`).
4. Set `APP_ALLOWED_HOSTS` to the exact production hostname(s).
5. Run migrations: `alembic upgrade head`.
6. Create the first `DEVELOPER_ADMIN` user directly in the database with their real email set and `token_hash=NULL` (no self-registration exists — see `CLIENT_SETUP_AND_RENDER_DEPLOY.pdf` Section 2.4 for the exact snippet). Set `APP_GOOGLE_OAUTH_CLIENT_ID`/`APP_GOOGLE_OAUTH_CLIENT_SECRET`/`APP_APP_BASE_URL` so they can sign in with Google on first login — the account only authenticates, it does not self-provision; a `User` row with their email must already exist.
7. Serve `dist/` (static) and the FastAPI app behind TLS. The dashboard's `api()` helper assumes same-origin `/api/v1/*` — put both behind one HTTPS host/reverse proxy.
8. Point webhook URLs (website signing endpoint, Meta once credentials exist) at this developer's dedicated host — never a shared gateway.
9. **Schedule the background jobs — the app does not run them itself.** `app/outbox_cli.py` must run roughly every minute or outbound WhatsApp replies are accepted into the database and never actually sent (see `app/outbox.py`'s docstring). `app/alerts_cli.py` and `app/retention_cli.py` should run on a schedule too (every few minutes, and daily, respectively). This repo provides the jobs, not the scheduler — wire each as a cron/systemd timer/managed scheduled job per developer.

## Rollback

- Application: redeploy the previous container image/release tag. The API is stateless; no in-place code migration is required to roll back.
- Database: `alembic downgrade <previous revision>` only after confirming no M4 publication or M2/M7 workflow rows depend on the newer schema (check the migration's downgrade body first — some are additive-only and safe, others are not).
- Never roll back a database migration in production without a fresh backup taken immediately before (`BACKUP_AND_RESTORE.md`).

## Portability

GCP is the preferred target; the settings model (`app/config.py`) and storage abstraction (`app/storage.py`) have no GCP-specific imports, so a developer-specific alternate host/provider is a configuration change, not a code change, as long as it can run a Python/ASGI process, PostgreSQL and private object storage.
