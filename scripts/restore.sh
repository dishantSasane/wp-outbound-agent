#!/usr/bin/env bash
# Restore a backup produced by scripts/backup.sh into a TARGET database/storage root.
# Always restore into a scratch target first and verify (docs/runbooks/BACKUP_AND_RESTORE.md).
set -euo pipefail

backup_dir="${1:?usage: restore.sh <backup_dir> <target_database_url> <target_storage_root>}"
target_database_url="${2:?target database url required}"
target_storage_root="${3:?target storage root required}"

pg_restore --dbname "$target_database_url" --clean --if-exists "$backup_dir/database.dump"
mkdir -p "$(dirname "$target_storage_root")"
tar -xzf "$backup_dir/storage.tar.gz" -C "$(dirname "$target_storage_root")"

echo "Restored from $backup_dir into $target_database_url / $target_storage_root"
