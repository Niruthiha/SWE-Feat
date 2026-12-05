"""Spec-only prediction check, step 1: build the sealed input folder for one feature.

The predictor agent sees ONLY what this script copies (no recorded answers, no test purposes, no evidence,
NOTES or AUDIT files, no HotCRP source):
  specs/SHARED.md, specs/<id>.md for every feature up to and including k, specs/ORDER.txt (build order);
  users.json (fixture users without tokens);
  tests.json (the tests of feature k: set-up steps, check request, compared fields, control, assertions;
              `purpose` is dropped because it often states the answer).
Usage (WSL, repo root):  python3 HotCrp/predict/make_inputs.py <k> <outdir> [upto]
  upto: build the specs folder up to feature index `upto` instead of k (final-specs pass: does a LATER spec contradict k's tests?)
"""
import json, shutil, sys
from pathlib import Path

HC = Path(__file__).resolve().parent.parent
k, out = int(sys.argv[1]), Path(sys.argv[2])
upto = int(sys.argv[3]) if len(sys.argv) > 3 else k   # final-specs pass: specs up to the last feature, tests of k
FEATS = json.load(open(HC / 'tests2' / 'features.json', encoding='utf-8'))
F = FEATS[k]['id']


def spec_path(f):
    b = f.get('batch') or 0
    return HC / 'specs' / (f"{f['id']}.md" if not b else f"batch{b:02d}/{f['id']}.md")


if out.exists():
    shutil.rmtree(out)
(out / 'specs').mkdir(parents=True)
shutil.copy(HC / 'specs' / 'SHARED.md', out / 'specs' / 'SHARED.md')
order = []
for f in FEATS[:upto + 1]:
    shutil.copy(spec_path(f), out / 'specs' / f"{f['id']}.md")
    order.append(f"{f['id']}  {f['name']}")
(out / 'specs' / 'ORDER.txt').write_text('\n'.join(order) + '\n', encoding='utf-8')

users = json.load(open(HC / 'reference' / 'state' / 'fixture' / 'users.json', encoding='utf-8'))
json.dump([{x: u[x] for x in ('id', 'email', 'given_name', 'family_name', 'affiliation', 'roles')} for u in users],
          open(out / 'users.json', 'w', encoding='utf-8'), indent=1)

b = FEATS[k].get('batch') or 0
src = HC / 'tests' / 'pilot_tests.json' if not b else HC / 'tests2' / f'batch{b:02d}' / 'tests.json'
STEP_KEYS = ('as', 'method', 'path', 'query', 'json', 'form', 'raw', 'content_type', 'save', 'expect_fail')
strip = lambda s: {x: s[x] for x in STEP_KEYS if x in s}
tests = []
for t in json.load(open(src, encoding='utf-8')):
    if t['feature'] != F:
        continue
    r = {'id': t['id'], 'steps': [strip(s) for s in t['steps']], 'check': strip(t['check'])}
    if t.get('group') == 'invariant':
        r['assert'] = t['assert']
    else:
        r['compare'] = t.get('compare', [])
    if t.get('control'):
        r['control'] = {'request': strip(t['control']['request']), 'compare': t['control']['compare']}
    tests.append(r)
json.dump(tests, open(out / 'tests.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(F, len(tests))
