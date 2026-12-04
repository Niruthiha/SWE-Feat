#!/usr/bin/env bash
# Restore a snapshot before a test sequence: users (default; users-only state) or seed (full HotCRP test data).
set -euo pipefail
cd "$(dirname "$0")"
export HOTCRP_DIR=${HOTCRP_DIR:-$HOME/features/hotcrp-ref/hotcrp}
docker compose exec -T db mariadb -uroot -proot < "state/${1:-users}.sql"
