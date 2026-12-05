"""Freeze (or verify) the specifications and tests used by every design condition.

  python3 HotCrp/freeze.py            write HotCrp/FROZEN.json (SHA-256 of every frozen file + one combined hash)
  python3 HotCrp/freeze.py --verify   recompute and compare; exit 1 if anything changed

Frozen: specs/*.md (what the agent sees), tests/pilot_tests.json, tests/expected/*.json, tests/registry.py,
tests/runner.py, and the fixture the rebuild loads (reference/state/fixture/*.json; not in git because it holds
tokens, so only its hash is recorded). Also recorded: the pinned HotCRP commit.
"""
import hashlib, json, os, sys, datetime
from pathlib import Path

H = Path(__file__).resolve().parent
FILES = (sorted(H.glob('specs/*.md')) + [H / 'tests/pilot_tests.json'] + sorted(H.glob('tests/expected/*.json'))
         + [H / 'tests/registry.py', H / 'tests/runner.py'] + sorted(H.glob('reference/state/fixture/*.json')))


def sha(p):
    # normalise line endings so a Windows checkout gives the same hash
    return hashlib.sha256(p.read_bytes().replace(b'\r\n', b'\n')).hexdigest()


files = {str(p.relative_to(H)).replace('\\', '/'): sha(p) for p in FILES}
combined = hashlib.sha256(''.join(f'{k} {v}\n' for k, v in sorted(files.items())).encode()).hexdigest()
out = H / 'FROZEN.json'
if '--verify' in sys.argv:
    old = json.load(open(out, encoding='utf-8'))
    changed = sorted(k for k in set(old['files']) | set(files) if old['files'].get(k) != files.get(k))
    print('frozen hash', old['combined_sha256'][:16], '| now', combined[:16], '|', 'OK' if not changed else f'CHANGED: {changed}')
    sys.exit(1 if changed else 0)
commit = (H / 'reference/setup.sh').read_text().split('HOTCRP_COMMIT=')[1].split()[0]
json.dump(dict(spec_version=int(os.environ.get('SPEC_VERSION', '1')), frozen_at=datetime.datetime.now().astimezone().isoformat(timespec='seconds'), hotcrp_commit=commit,
               n_files=len(files), combined_sha256=combined, files=files), open(out, 'w', encoding='utf-8'), indent=1)
print(f'frozen {len(files)} files; combined sha256 {combined}')
