#!/usr/bin/env bash
# Build and seed the HotCRP reference. Run inside WSL/Linux from this folder:  bash setup.sh
set -euo pipefail
cd "$(dirname "$0")"
HOTCRP_COMMIT=0e62c2ebde044101755bd6c5ca2f6d65b524ca27     # pinned 2026-12-04 (master, 2 Dec 2026)
export HOTCRP_DIR=${HOTCRP_DIR:-$HOME/features/hotcrp-ref/hotcrp}
[ -d "$HOTCRP_DIR/.git" ] || git clone -q https://github.com/kohler/hotcrp.git "$HOTCRP_DIR"
git -C "$HOTCRP_DIR" fetch -q origin "$HOTCRP_COMMIT" 2>/dev/null || true
git -C "$HOTCRP_DIR" checkout -q "$HOTCRP_COMMIT"
mkdir -p state
docker compose up -d --build
# database and user (the app container connects from another host, so grant '%')
docker compose exec -T app lib/createdb.sh -u root -proot --host=db -c test/options.php --batch --replace --grant-host=%
docker compose exec -T app php conf/seed.php
# API tokens for a few roles (never expire); kept out of git
: > state/tokens.tsv
for who in chair@_.com estrin@usc.edu kohler@seas.harvard.edu; do
  tok=$(docker compose exec -T app php batch/apitoken.php create -u "$who" -e never | tail -1)
  printf '%s\t%s\n' "$who" "$tok" >> state/tokens.tsv
done
# snapshot for reset.sh
docker compose exec -T db mariadb-dump -uroot -proot --databases hotcrp_testdb > state/seed.sql
echo "reference up at http://127.0.0.1:${HOTCRP_PORT:-8080}/ ; tokens in state/tokens.tsv"
