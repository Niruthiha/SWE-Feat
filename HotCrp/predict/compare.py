"""Spec-only prediction check, step 2: set the predictions against the recorded reference answers.

A test is FLAGGED when any of these holds:
  - a set-up step predicted to fail (false) or UNSPECIFIED (the recorded run had every unmarked set-up step succeed);
  - a predicted check/control field differs from the recorded value, or is UNSPECIFIED, or is missing;
  - an invariant assertion predicted false or UNSPECIFIED (recorded: all hold);
  - the predictor noted a gap, even if its prediction matches (a right guess can hide a gap).
Each flag is then reviewed by hand: spec gap (fix the spec), test defect (fix the test) or predictor error (no change).
Usage (WSL, repo root):  python3 HotCrp/predict/compare.py <version>    -> HotCrp/predict/v<version>/flags.csv, FLAGS.md
"""
import csv, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
HC = HERE.parent
VER = sys.argv[1]           # e.g. 2, or 2final for the final-specs pass
FEATS = json.load(open(HC / 'tests2' / 'features.json', encoding='utf-8'))
U = 'UNSPECIFIED'


def tests_of(f):
    b = f.get('batch') or 0
    src = HC / 'tests' / 'pilot_tests.json' if not b else HC / 'tests2' / f'batch{b:02d}' / 'tests.json'
    exp = HC / 'tests' / 'expected' if not b else HC / 'tests2' / f'batch{b:02d}' / 'expected'
    for t in json.load(open(src, encoding='utf-8')):
        if t['feature'] == f['id']:
            yield t, json.load(open(exp / f"{t['id']}.json", encoding='utf-8'))['expected']


def diff(pred, rec, where):
    out = []
    for key, v in rec.items():
        if key in ('_assert', '_control'):
            continue
        p = pred.get(key, '<not predicted>') if isinstance(pred, dict) else '<not predicted>'
        # a predicted download (raw content) that leaves out `ok` says the answer has no `ok` (SHARED.md, v2):
        # read the missing key as "<absent>" (added 2026-12-05 after checking every such prediction by hand)
        if key == 'ok' and p == '<not predicted>' and isinstance(pred, dict) and '_raw' in pred:
            p = '<absent>'
        if p == U:
            out.append((where, key, 'unspecified', v, p))
        elif p != v:
            out.append((where, key, 'mismatch', v, p))
    return out


rows, summary, cost = [], [], 0.0
for k, f in enumerate(FEATS):
    d = HERE / f'v{VER}' / f"{k:03d}-{f['id']}"
    if not (d / 'predictions.json').exists():
        continue
    cost += float((d / 'cost_usd').read_text() or 0) if (d / 'cost_usd').exists() else 0
    P = json.load(open(d / 'predictions.json', encoding='utf-8'))
    n = flagged = 0
    for t, rec in tests_of(f):
        n += 1
        p = P.get(t['id'])
        fl = []
        if not isinstance(p, dict):
            fl.append(('test', '-', 'not predicted', '', ''))
        else:
            for i, s in enumerate(t['steps']):
                if s.get('expect_fail'):
                    continue
                ps = (p.get('setup') or [])[i] if i < len(p.get('setup') or []) else '<not predicted>'
                if ps is not True:
                    fl.append(('setup', f'step {i} {s["method"]} {s["path"]}', 'unspecified' if ps == U else 'setup fails',
                               True, ps))
            fl += diff(p.get('check') or {}, rec, 'check')
            if '_control' in rec:
                fl += diff(p.get('control') or {}, rec['_control'], 'control')
            if '_assert' in rec:
                pa = p.get('assert') or []
                for i, v in enumerate(rec['_assert']):
                    pv = pa[i] if i < len(pa) else '<not predicted>'
                    if pv != v:
                        fl.append(('assert', f'assert {i}', 'unspecified' if pv == U else 'mismatch', v, pv))
        gaps0 = (p.get("gaps") or []) if isinstance(p, dict) else []
        if gaps0 and not fl:
            fl.append(("gaps", "-", "gap noted", "", ""))
        if fl:
            flagged += 1
        gaps = '; '.join(p.get('gaps') or []) if isinstance(p, dict) else ''
        for where, key, kind, v, pv in fl:
            rows.append(dict(feature=f['id'], test=t['id'], where=where, field=key, kind=kind,
                             recorded=json.dumps(v, ensure_ascii=False)[:300], predicted=json.dumps(pv, ensure_ascii=False)[:300],
                             gaps=gaps[:1500]))
    summary.append((k, f['id'], n, flagged))

with open(HERE / f'v{VER}' / 'flags.csv', 'w', newline='', encoding='utf-8') as fo:
    w = csv.DictWriter(fo, fieldnames=['feature', 'test', 'where', 'field', 'kind', 'recorded', 'predicted', 'gaps'])
    w.writeheader(); w.writerows(rows)
tot = sum(s[2] for s in summary); fl = sum(s[3] for s in summary)
lines = [f'# Spec-only prediction check, specification version {VER}', '',
         f'Features checked: {len(summary)}; tests: {tot}; flagged tests: {fl}; predictor cost ${cost:.2f}.', '',
         '| k | feature | tests | flagged |', '|---|---|---|---|'] + [f'| {a} | {b} | {c} | {e} |' for a, b, c, e in summary]
(HERE / f'v{VER}' / 'SUMMARY.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
print('\n'.join(lines[:3]))
