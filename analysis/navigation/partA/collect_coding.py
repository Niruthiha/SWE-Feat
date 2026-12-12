#!/usr/bin/env python3
"""Collect the structured coding outputs and compute Cohen's kappa between the two independent coders.

usage (repo root): python3 analysis/navigation/partA/collect_coding.py <sessions_dir> <version> [second_coder_folder, default code2]
  <sessions_dir>/code1/<run>/out.json   first coder, all 132 runs
  <sessions_dir>/code2/<run>/out.json   second coder, the reliability sample
Writes analysis/navigation/partA/coding_<version>.csv (run, code, present, lines, evidence),
       analysis/navigation/partA/coding_<version>_second.csv (same, second coder),
       analysis/navigation/partA/kappa_<version>.csv, and copies the raw JSON to partA/raw_<version>/.
Kappa: Cohen's kappa on present/absent over the reliability runs; undefined (blank) when both coders mark every run
the same single value; then only raw agreement is given.
"""
import csv
import glob
import json
import os
import shutil
import sys

S, V = sys.argv[1], sys.argv[2]
SECOND = sys.argv[3] if len(sys.argv) > 3 else 'code2'   # folder of the second coder
TAG = '' if SECOND == 'code2' else '_' + SECOND
P = 'analysis/navigation/partA'
runs = {r['run']: r for r in csv.DictReader(open('analysis/regression/runs_132.csv', encoding='utf-8'))}


def load(sub):
    out, cost = {}, 0.0
    raw = os.path.join(P, f'raw_{V}', sub)
    os.makedirs(raw, exist_ok=True)
    for f in sorted(glob.glob(os.path.join(S, sub, '*', 'out.json'))):
        run = os.path.basename(os.path.dirname(f))
        j = json.load(open(f, encoding='utf-8'))
        cost += j.get('total_cost_usd') or 0
        out[run] = j['structured_output']
        json.dump({'run': run, 'cost_usd': j.get('total_cost_usd'), 'structured_output': j['structured_output']},
                  open(os.path.join(raw, run + '.json'), 'w', encoding='utf-8'), indent=0)
    return out, cost


def write(rows, name):
    with open(os.path.join(P, name), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['bench', 'r0_pass', 'run', 'code', 'present', 'lines', 'evidence'])
        for run, so in sorted(rows.items()):
            for code, v in so.items():
                w.writerow([runs[run]['bench'], runs[run]['r0_pass'], run, code, int(bool(v['present'])),
                            ';'.join(str(x) for x in v.get('lines', [])), (v.get('evidence') or '').replace('\n', ' ')[:500]])


c1, cost1 = load('code1')
c2, cost2 = load(SECOND)
write(c1, f'coding_{V}.csv')
write(c2, f'coding_{V}_second{TAG}.csv')
codes = list(next(iter(c1.values())).keys())
rel = sorted(set(c1) & set(c2))
krows = []
for code in codes:
    a = [int(bool(c1[r][code]['present'])) for r in rel]
    b = [int(bool(c2[r][code]['present'])) for r in rel]
    n = len(rel)
    po = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(a) / n, sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    kappa = (po - pe) / (1 - pe) if pe < 1 else None
    krows.append(dict(code=code, n_runs=n, coder1_present=sum(a), coder2_present=sum(b), agreement=round(po, 3),
                      kappa='' if kappa is None else round(kappa, 3),
                      prevalence_all_runs_coder1=round(sum(int(bool(c1[r][code]['present'])) for r in c1) / len(c1), 3)))
with open(os.path.join(P, f'kappa_{V}{TAG}.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(krows[0]))
    w.writeheader()
    w.writerows(krows)
print(f'coder1 runs {len(c1)} cost {cost1:.2f}; coder2 runs {len(c2)} cost {cost2:.2f}; reliability runs {len(rel)}')
for r in krows:
    print(f"{r['code']:34s} k={r['kappa']!s:7s} agree={r['agreement']} c1={r['coder1_present']} c2={r['coder2_present']} prev={r['prevalence_all_runs_coder1']}")
