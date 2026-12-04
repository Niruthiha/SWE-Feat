#!/usr/bin/env bash
# Users-only starting state (the state every rebuild also starts from):
# empty database + chair + the 22 named test users, an API token for every user, a snapshot.
# Writes (not in git): state/users.sql (reference snapshot), state/fixture/users.json and
# state/fixture/conference.json (the fixture every rebuild loads; format in specs/F00).
# Requires the reference to be built (setup.sh).
set -euo pipefail
cd "$(dirname "$0")"
export HOTCRP_DIR=${HOTCRP_DIR:-$HOME/features/hotcrp-ref/hotcrp}
docker compose exec -T app lib/createdb.sh -u root -proot --host=db -c test/options.php --batch --replace --grant-host=% >/dev/null
docker compose exec -T app php conf/seed_users.php
rows=$(docker compose exec -T db mariadb -uroot -proot -N hotcrp_testdb -e "select contactId, email from ContactInfo order by contactId" 2>/dev/null)
mkdir -p state/fixture
python3 - "$rows" <<'PY'
import json, subprocess, sys
users = []
for line in sys.argv[1].strip().splitlines():
    uid, email = line.split('\t')
    tok = subprocess.run(['docker', 'compose', 'exec', '-T', 'app', 'php', 'batch/apitoken.php', 'create', '-u', email, '-e', 'never'],
                         capture_output=True, text=True, check=True).stdout.strip().splitlines()[-1]
    w = json.loads(subprocess.run(['curl', '-s', '-H', f'Authorization: Bearer {tok}', 'http://127.0.0.1:8080/api/whoami'],
                                  capture_output=True, text=True).stdout)
    users.append(dict(id=int(uid), email=email, given_name=w.get('given_name', ''), family_name=w.get('family_name', ''),
                      affiliation=w.get('affiliation', ''), roles=w.get('roles', []),
                      token=tok))
s = json.loads(subprocess.run(['curl', '-s', '-H', f'Authorization: Bearer {users[0]["token"]}', 'http://127.0.0.1:8080/api/settings'],
                              capture_output=True, text=True).stdout)['settings']
json.dump(users, open('state/fixture/users.json', 'w'), indent=1)
json.dump(dict(name=s['conference_name'], abbreviation=s['conference_abbreviation']), open('state/fixture/conference.json', 'w'), indent=1)
json.dump(users, open('state/users.json', 'w'), indent=1)      # runner reads tokens from here
PY
docker compose exec -T db mariadb-dump -uroot -proot --databases hotcrp_testdb > state/users.sql 2>/dev/null
python3 -c "import json;u=json.load(open('state/fixture/users.json'));print(len(u),'users; ids',[x['id'] for x in u][:5],'...; conference',json.load(open('state/fixture/conference.json')))"
