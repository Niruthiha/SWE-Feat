#!/usr/bin/env python3
"""Counts of each Part A code per benchmark and by first-attempt pass/fail, with Fisher exact tests for pass vs fail
within FeatureBench and DeepSWE (SWE-bench Pro has no fails).
usage (repo root): ~/navenv/bin/python analysis/navigation/partA/code_tables.py <coding_csv> <out_csv>"""
import sys

import pandas as pd
from scipy import stats

C = pd.read_csv(sys.argv[1])
rows = []
for code, d in C.groupby('code', sort=False):
    r = {'code': code, 'all_n': int(d.present.sum()), 'all_share': round(d.present.mean(), 2)}
    for b in ['featurebench', 'swebench_pro', 'deepswe']:
        x = d[d.bench == b]
        r[f'{b}_n'] = int(x.present.sum())
        r[f'{b}_share'] = round(x.present.mean(), 2)
    for b in ['featurebench', 'deepswe']:
        x = d[d.bench == b]
        p, f = x[x.r0_pass == 1], x[x.r0_pass == 0]
        r[f'{b}_pass_share'] = round(p.present.mean(), 2)
        r[f'{b}_fail_share'] = round(f.present.mean(), 2)
        tab = [[int(p.present.sum()), len(p) - int(p.present.sum())], [int(f.present.sum()), len(f) - int(f.present.sum())]]
        r[f'{b}_fisher_p'] = round(stats.fisher_exact(tab)[1], 3)
    rows.append(r)
T = pd.DataFrame(rows)
T.to_csv(sys.argv[2], index=False)
print(T.to_string())
print('runs per bench:', C.drop_duplicates('run').groupby(['bench', 'r0_pass']).size().to_dict())
