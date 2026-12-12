"""Counts of each Part A code by phase, design and pass/fail (coder 1, all 80 coded steps).
Writes partA/code_counts.csv. Run from the repository root:  python3 HotCrp/runs/v2/navigation_full/partA/code_tables.py"""
import csv, os
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
EXT = ['default', 'modular_plain', 'parnas_plain', 'modular_reuse_plain']
BUILD = ['default', 'modular', 'parnas', 'modular_reuse']
rows = list(csv.DictReader(open(os.path.join(HERE, 'coding_v1.csv'))))
codes = list(dict.fromkeys(r['code'] for r in rows))
n = defaultdict(set)      # (phase, group) -> steps
hit = defaultdict(set)    # (code, phase, group) -> steps where present
for r in rows:
    groups = [r['design'], 'pass' if r['passed'] == '1' else 'fail', 'all']
    for g in groups:
        n[(r['phase'], g)].add(r['step'])
        if r['present'] == '1':
            hit[(r['code'], r['phase'], g)].add(r['step'])
cols = [('extension', g) for g in EXT + ['pass', 'fail', 'all']] + [('build', g) for g in BUILD + ['pass', 'fail', 'all']]
with open(os.path.join(HERE, 'code_counts.csv'), 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['code'] + [f'{p}_{g}' for p, g in cols])
    w.writerow(['(steps coded)'] + [len(n[c]) for c in cols])
    for c in codes:
        w.writerow([c] + [len(hit[(c,) + col]) for col in cols])
print('wrote code_counts.csv;', ', '.join(f'{p}/{g}={len(n[(p, g)])}' for p, g in cols))
