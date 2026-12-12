#!/usr/bin/env python3
"""List every step of the seven HotCRP runs with its phase, previous step, pass/fail and effort -> steps.csv.

Run in WSL from the repo root:  python3 HotCrp/runs/v2/navigation_full/steps.py

Phases:
  build      default, modular, parnas, modular_reuse, steps 0-100 (design-specific prompt; default's prompt is plain)
  extension  default 101-110, modular_plain, parnas_plain, modular_reuse_plain 101-110 (plain prompt); the plain designs'
             step 101 starts from the base design's step-100 code (modular, parnas, modular_reuse).
pass (this study's definition, DECISIONS.md): all of the step's new tests pass AND no earlier test that passed after the
  previous step fails after this one (no regression). Dropped tests (runs/DROPPED.txt) are ignored.
report_result: runs/report.py's own definition (fail = any graded test fails after the step); it marks every extension
  step "fail" because of earlier failures carried over, so it is kept only for reference.
Effort columns are copied from measures.json (cost_usd, tool_calls, compactions, peak_context, code size).
"""
import csv
import glob
import json
import os
import re

R = 'HotCrp/runs/v2'
OUT = os.path.join(R, 'navigation_full', 'steps.csv')
DROP = {l.split('#')[0].strip() for l in open('HotCrp/runs/DROPPED.txt')} - {''}
BASE = {'modular_plain': 'modular', 'parnas_plain': 'parnas', 'modular_reuse_plain': 'modular_reuse'}
DESIGNS = ['default', 'modular', 'parnas', 'modular_reuse', 'modular_plain', 'parnas_plain', 'modular_reuse_plain']
# design family: the build-phase design each run descends from (for comparing the two phases)
FAMILY = {'default': 'default', 'modular': 'modular', 'parnas': 'parnas', 'modular_reuse': 'modular_reuse',
          'modular_plain': 'modular', 'parnas_plain': 'parnas', 'modular_reuse_plain': 'modular_reuse'}


def steps(d):
    out = {}
    for p in glob.glob(f'{R}/{d}/*-*'):
        m = re.match(r'^(\d+)-(\w+)$', os.path.basename(p))
        if m and os.path.exists(os.path.join(p, 'grade.json')):
            out[int(m.group(1))] = (m.group(2), p)
    return out


def failing(p):
    g = json.load(open(os.path.join(p, 'grade.json')))
    return {x['test'] for x in g if not x['passed'] and x['test'] not in DROP}, g


rows = []
for d in DESIGNS:
    S = steps(d)
    for k in sorted(S):
        f, p = S[k]
        if k - 1 in S:
            prev = S[k - 1][1]
        elif d in BASE:
            prev = steps(BASE[d])[k - 1][1]
        else:
            prev = ''
        fk, g = failing(p)
        pf = failing(prev)[0] if prev else set()
        new = [x for x in g if x['test'].startswith(f + '-') and x['test'] not in DROP]
        newf = [x['test'] for x in new if not x['passed']]
        reg = sorted(t for t in fk - pf if not t.startswith(f + '-'))
        m = json.load(open(os.path.join(p, 'measures.json')))
        phase = 'extension' if k >= 101 else 'build'
        rows.append(dict(design=d, family=FAMILY[d], phase=phase, k=k, feature=f, step=f'{d}__{k}', dir=p, prev_dir=prev,
                         new_tests=len(new), new_failed=len(newf), regressions=len(reg),
                         passed=int(not newf and not reg), report_result='pass' if not fk else 'fail',
                         failing_new=' '.join(newf), regressed=' '.join(reg),
                         cost_usd=m.get('cost_usd'), tool_calls=m.get('tool_calls'), subagent_tool_calls=m.get('subagent_tool_calls'),
                         turns=m.get('turns'), output_tokens=m.get('output_tokens'), compactions=m.get('compactions'),
                         peak_context=m.get('peak_context'), code_files=m.get('code_files'), code_lines=m.get('code_lines'),
                         code_tokens_est=m.get('code_tokens_est'), context_window=m.get('context_window'), size=m.get('size'),
                         stop=m.get('stop')))
with open(OUT, 'w', newline='', encoding='utf-8') as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
from collections import Counter
print('steps', len(rows), Counter((r['design'], r['phase'], r['passed']) for r in rows))
