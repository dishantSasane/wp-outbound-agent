# Backup and restore

Scope: one PostgreSQL database + one object-storage root per developer (ADR-003). Backups are per-tenant; never back up or restore across developers in one operation.

## What to back up

1. **PostgreSQL** (`APP_DATABASE_URL`) — all domain data: leads, conversations, messages, consent, documents, publications, appointments, usage/audit records.
2. **Object storage** (`APP_STORAGE_ROOT` or provider bucket) — uploaded source documents and property media referenced by `Document`/`Media` rows.

The two must stay consistent: a document row references a storage object by path/checksum, so restoring the database to a point before an upload (or storage to a point after a row was deleted) produces dangling references. Back up and restore both together, same point in time, same developer.

## Backup

- PostgreSQL: scheduled `pg_dump`/managed-provider snapshot (e.g. the hosting platform's automated PostgreSQL backups) at a frequency matching the client's data-loss tolerance — daily minimum, more often once in production with real customer conversations.
- Object storage: provider-side versioning/replication if available, otherwise periodic sync to a separate backup location.
- Encrypt backups at rest and in transit (`11-OPERATIONS-AND-SECURITY.md` security baseline).
- Verify each backup is restorable on a schedule — an untested backup is not a backup.

## Restore drill (run before go-live and periodically after)

1. Provision a scratch database/storage root, separate from the live one.
2. Restore the most recent PostgreSQL backup into it: `pg_restore` (or managed-provider restore flow).
3. Restore the matching object-storage snapshot/version into the scratch root.
4. Point a throwaway app instance at the scratch database/storage (`APP_DATABASE_URL`, `APP_STORAGE_ROOT`) and confirm:
   - `alembic current` matches the expected revision (apply pending migrations if the backup predates a migration).
   - `/api/v1/health` and `/api/v1/health/readiness` return `ok`.
   - A known document's media is retrievable via `media_content`.
5. Record the drill date, duration and outcome. Discard the scratch environment afterward.

## Point-in-time recovery

If the hosting PostgreSQL supports WAL-based PITR, prefer restoring to the exact timestamp just before the incident over the last full snapshot — this minimizes data loss for an in-progress conversation or publication. Still re-sync object storage to the same timestamp; a PITR'd database with newer-than-restore storage objects produces the same dangling-reference problem as above.

## Retention interaction

Backups inherit the message-retention policy (`11-OPERATIONS-AND-SECURITY.md`, 30-day raw message default) — a restore from a backup older than the retention window may reintroduce data that should already have been purged. Re-apply retention cleanup after any restore that crosses that window.
