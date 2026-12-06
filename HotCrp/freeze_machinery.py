"""Freeze (or verify) the shared run-and-grade machinery, separately from specs and tests.

  python3 HotCrp/freeze_machinery.py            write HotCrp/FROZEN_machinery.json (the previous version is archived
                                                in HotCrp/machinery_versions/<hash>.json)
  python3 HotCrp/freeze_machinery.py --verify   recompute and compare; exit 1 if anything changed

Every run step verifies this and records the machinery hash in its isolation.txt, so each run says exactly which
version of the runner, registry, grader, run script, prompt template and image recipe produced it. Batch freezes
(freeze2.py) cover only a batch's specs and tests, so a machinery change never invalidates them.
"""
import hashlib, json, os, shutil, sys, datetime
from pathlib import Path

H = Path(__file__).resolve().parent
FILES = [H / 'tests2/runner2.py', H / 'tests2/features.json', H / 'tests2/check_coverage2.py', H / 'runs/grade2.py',
         H / 'runs/run_feature.sh', H / 'runs/run_condition.sh', H / 'runs/prompt_default.txt', H / 'runs/prompt_modular.txt', H / 'runs/prompt_modular_plain.txt', H / 'runs/prompt_parnas.txt', H / 'runs/prompt_parnas_plain.txt', H / 'runs/prompt_modular_reuse.txt', H / 'runs/prompt_modular_reuse_plain.txt',
         H / 'runs/Dockerfile.agent']


def sha(p):
    return hashlib.sha256(p.read_bytes().replace(b'\r\n', b'\n')).hexdigest()


files = {p.relative_to(H).as_posix(): sha(p) for p in FILES}
combined = hashlib.sha256(''.join(f'{k} {v}\n' for k, v in sorted(files.items())).encode()).hexdigest()
out = H / 'FROZEN_machinery.json'
if '--verify' in sys.argv:
    old = json.load(open(out, encoding='utf-8'))
    changed = sorted(k for k in set(old['files']) | set(files) if old['files'].get(k) != files.get(k))
    print('machinery frozen', old['combined_sha256'][:16], '| now', combined[:16], '|', 'OK' if not changed else f'CHANGED: {changed}')
    sys.exit(1 if changed else 0)
if out.exists():
    prev = json.load(open(out, encoding='utf-8'))
    (H / 'machinery_versions').mkdir(exist_ok=True)
    shutil.copy(out, H / 'machinery_versions' / f"{prev['combined_sha256'][:16]}.json")
json.dump(dict(spec_version=int(os.environ.get('SPEC_VERSION', '1')), frozen_at=datetime.datetime.now().astimezone().isoformat(timespec='seconds'), n_files=len(files),
               combined_sha256=combined, files=files), open(out, 'w', encoding='utf-8'), indent=1)
print(f'machinery: frozen {len(files)} files; combined sha256 {combined}')
