#!/usr/bin/env python3
"""Draw the Part A samples from the 40 extension steps (101-110 of default, modular_plain, parnas_plain,
modular_reuse_plain).

Exploration sample (seed 20261215): 20 steps, 5 per design, stratified by design x pass/fail. Only one of the 40
steps fails (parnas_plain 106), so the fail stratum is taken whole (1) and the remaining 4 parnas_plain steps and all 5
of every other design are drawn at random from the passing steps. Within a stratum: random.Random(seed).sample over
step ids sorted by k.
Reliability sample (seed 20261216): 8 steps (20% of 40), simple random sample over the 40.

Run from the repo root (WSL): python3 HotCrp/runs/v2/navigation_full/partA/sample_partA.py
"""
import csv, random
P = 'HotCrp/runs/v2/navigation_full/'
S = [r for r in csv.DictReader(open(P + 'steps.csv')) if r['phase'] == 'extension']
S.sort(key=lambda r: (r['design'], int(r['k'])))
rng = random.Random(20261215)
picked = []
for d in ['default', 'modular_plain', 'parnas_plain', 'modular_reuse_plain']:
    fails = [r for r in S if r['design'] == d and r['passed'] == '0']
    passes = [r for r in S if r['design'] == d and r['passed'] == '1']
    take = fails + rng.sample(passes, 5 - len(fails))
    picked += take
with open(P + 'partA/sample_partA.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['design', 'k', 'step', 'passed'])
    for r in sorted(picked, key=lambda r: (r['design'], int(r['k']))): w.writerow([r['design'], r['k'], r['step'], r['passed']])
rel = random.Random(20261216).sample(S, 8)
with open(P + 'partA/sample_reliability.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['design', 'k', 'step', 'passed'])
    for r in sorted(rel, key=lambda r: (r['design'], int(r['k']))): w.writerow([r['design'], r['k'], r['step'], r['passed']])
print(len(picked), 'exploration;', len(rel), 'reliability')
