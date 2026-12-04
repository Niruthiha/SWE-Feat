#!/usr/bin/env bash
# Restore the seeded database (including the API tokens) before a test sequence.
set -euo pipefail
cd "$(dirname "$0")"
export HOTCRP_DIR=${HOTCRP_DIR:-$HOME/features/hotcrp-ref/hotcrp}
docker compose exec -T db mariadb -uroot -proot < state/seed.sql
