"""Freeze (or verify) one batch of catalogue features.

  python3 HotCrp/freeze2.py batch01            write HotCrp/FROZEN_batch01.json
  python3 HotCrp/freeze2.py batch01 --verify   recompute and compare; exit 1 if anything changed

Frozen per batch: specs/batchNN/*.md (what the agent sees), tests2/batchNN/tests.json, tests2/batchNN/expected/*.json,
tests2/batchNN/features_batch.json. The shared machinery (runner, registry, grader, run script) is frozen separately
by freeze_machinery.py, so changing it never invalidates a batch. The pilot freeze (FROZEN.json) never changes.
"""
import hashlib, json, os, sys, datetime
from pathlib import Path

H = Path(__file__).resolve().parent
b = sys.argv[1]
FILES = (sorted(H.glob(f'specs/{b}/*.md')) + [H / f'tests2/{b}/tests.json', H / f'tests2/{b}/features_batch.json']
         + sorted(H.glob(f'tests2/{b}/expected/*.json')))


def sha(p):
    return hashlib.sha256(p.read_bytes().replace(b'\r\n', b'\n')).hexdigest()


files = {p.relative_to(H).as_posix(): sha(p) for p in FILES}
combined = hashlib.sha256(''.join(f'{k} {v}\n' for k, v in sorted(files.items())).encode()).hexdigest()
out = H / f'FROZEN_{b}.json'
if '--verify' in sys.argv:
    old = json.load(open(out, encoding='utf-8'))
    changed = sorted(k for k in set(old['files']) | set(files) if old['files'].get(k) != files.get(k))
    print(f'{b} frozen', old['combined_sha256'][:16], '| now', combined[:16], '|', 'OK' if not changed else f'CHANGED: {changed}')
    sys.exit(1 if changed else 0)
json.dump(dict(spec_version=int(os.environ.get('SPEC_VERSION', '1')), batch=b, frozen_at=datetime.datetime.now().astimezone().isoformat(timespec='seconds'),
               n_files=len(files), combined_sha256=combined, files=files), open(out, 'w', encoding='utf-8'), indent=1)
print(f'{b}: frozen {len(files)} files; combined sha256 {combined}')
