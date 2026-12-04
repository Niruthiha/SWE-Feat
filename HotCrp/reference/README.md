# HotCRP reference server

Real HotCRP, run in Docker, as the reference that defines correct behaviour for the rebuild tests.

- `setup.sh` (run in WSL/Linux):
  - clones HotCRP at the pinned commit into `$HOTCRP_DIR` (default `~/features/hotcrp-ref/hotcrp`, outside this repo);
  - builds the image and starts it on `http://127.0.0.1:8080/`;
  - creates the database and seeds it with HotCRP's own test data (`test/db.json`);
  - makes API tokens;
  - snapshots the database.
- `reset.sh`: restores the snapshot (about 0.6 s). Run it before every test sequence.
- `state/` (not in git): `tokens.tsv` (API tokens per user) and `seed.sql` (the snapshot).

Call the API with `Authorization: Bearer <token>`, e.g. `curl -H "Authorization: Bearer $T" http://127.0.0.1:8080/api/whoami`.

HotCRP's source is never copied into this repo, and never shown to the rebuilding agent.
