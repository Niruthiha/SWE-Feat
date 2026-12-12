#!/usr/bin/env python3
"""Draw the build-phase sample for Part A coding (seed 20261218): 10 steps per design (default, modular, parnas,
modular_reuse; steps 0-100), stratified by pass/fail: up to 3 failing steps per design (all of them where there are
fewer), the rest passing steps. Reliability sample for these (seed 20261219): 8 of the 40 (20%).
Run from the repo root (WSL): python3 HotCrp/runs/v2/navigation_full/partA/sample_build.py"""
import csv, random
P = 'HotCrp/runs/v2/navigation_full/'
S = [r for r in csv.DictReader(open(P + 'steps.csv')) if r['phase'] == 'build']
S.sort(key=lambda r: (r['design'], int(r['k'])))
rng = random.Random(20261218)
pick = []
for d in ['default', 'modular', 'parnas', 'modular_reuse']:
    f = [r for r in S if r['design'] == d and r['passed'] == '0']
    p = [r for r in S if r['design'] == d and r['passed'] == '1']
    nf = min(3, len(f))
    pick += rng.sample(f, nf) + rng.sample(p, 10 - nf)
pick.sort(key=lambda r: (r['design'], int(r['k'])))
with open(P + 'partA/sample_build.csv', 'w', newline='') as fh:
    w = csv.writer(fh); w.writerow(['design', 'k', 'step', 'passed']); w.writerows((r['design'], r['k'], r['step'], r['passed']) for r in pick)
rel = sorted(random.Random(20261219).sample(pick, 8), key=lambda r: (r['design'], int(r['k'])))
with open(P + 'partA/sample_build_reliability.csv', 'w', newline='') as fh:
    w = csv.writer(fh); w.writerow(['design', 'k', 'step', 'passed']); w.writerows((r['design'], r['k'], r['step'], r['passed']) for r in rel)
print(len(pick), sum(r['passed'] == '0' for r in pick), 'fails;', len(rel), 'reliability')
