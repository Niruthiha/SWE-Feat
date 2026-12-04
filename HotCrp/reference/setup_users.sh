#!/usr/bin/env bash
# Users-only starting state (the state every rebuild also starts from):
# empty database + chair + the 22 named test users, an API token for every user, a snapshot.
# Requires the reference to be built (setup.sh). Writes state/users.sql and state/users.json (not in git).
set -euo pipefail
cd "$(dirname "$0")"
export HOTCRP_DIR=${HOTCRP_DIR:-$HOME/features/hotcrp-ref/hotcrp}
docker compose exec -T app lib/createdb.sh -u root -proot --host=db -c test/options.php --batch --replace --grant-host=% >/dev/null
docker compose exec -T app php conf/seed_users.php
emails=$(docker compose exec -T db mariadb -uroot -proot -N hotcrp_testdb -e "select email from ContactInfo order by contactId" 2>/dev/null)
python3 - "$emails" > state/users.json <<'PY'
import json, subprocess, sys
users = []
for e in sys.argv[1].split():
    tok = subprocess.run(['docker', 'compose', 'exec', '-T', 'app', 'php', 'batch/apitoken.php', 'create', '-u', e, '-e', 'never'],
                         capture_output=True, text=True, check=True).stdout.strip().splitlines()[-1]
    who = subprocess.run(['curl', '-s', '-H', f'Authorization: Bearer {tok}', 'http://127.0.0.1:8080/api/whoami'],
                         capture_output=True, text=True).stdout
    w = json.loads(who)
    users.append(dict(email=e, given_name=w.get('given_name', ''), family_name=w.get('family_name', ''),
                      affiliation=w.get('affiliation', ''), roles=w.get('roles', []), token=tok))
json.dump(users, sys.stdout, indent=1)
PY
docker compose exec -T db mariadb-dump -uroot -proot --databases hotcrp_testdb > state/users.sql 2>/dev/null
python3 -c "import json;u=json.load(open('state/users.json'));print(len(u),'users with tokens;', sum('pc' in x['roles'] for x in u),'PC;', sum('chair' in x['roles'] for x in u),'chair')"
