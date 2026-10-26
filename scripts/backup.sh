#!/usr/bin/env bash
# Back up this developer's PostgreSQL database and object-storage root.
# See docs/runbooks/BACKUP_AND_RESTORE.md. One tenant per invocation.
# pg_dump/pg_restore must match the server's major version (run inside the
# db container, or a matching client image, if the host client differs).
set -euo pipefail

: "${APP_DATABASE_URL:?set APP_DATABASE_URL}"
: "${APP_STORAGE_ROOT:=.local/private-objects}"

timestamp="$(date -u +%Y%m%dT%H%M%SZ)"
out_dir="${1:-backups/$timestamp}"
mkdir -p "$out_dir"

pg_dump --dbname "$APP_DATABASE_URL" --format=custom --file "$out_dir/database.dump"
tar -czf "$out_dir/storage.tar.gz" -C "$(dirname "$APP_STORAGE_ROOT")" "$(basename "$APP_STORAGE_ROOT")"

echo "Backup written to $out_dir"
