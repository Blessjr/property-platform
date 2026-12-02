#!/usr/bin/env bash
# Safe online backup of the SQLite database + media into ./backups/<timestamp>/
set -euo pipefail
cd "$(dirname "$0")/.."
DB="${DATABASE_PATH:-db.sqlite3}"
STAMP="$(date +%Y%m%d-%H%M%S)"
DEST="backups/$STAMP"
mkdir -p "$DEST"
sqlite3 "$DB" ".backup '$DEST/db.sqlite3'"
[ -d media ] && tar -czf "$DEST/media.tar.gz" media
echo "Backup written to $DEST"
