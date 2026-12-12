#!/usr/bin/env python3
"""Draw the 20 runs for Part A (open exploration) and the 20% reliability sample for Part A step 5.

Part A sample (seed 20261212), stratified by benchmark x first-attempt pass/fail:
  allocation  FeatureBench 5 (3 pass, 2 fail), SWE-bench Pro 8 (8 pass; it has no fails), DeepSWE 7 (4 pass, 3 fail).
  Rule: every benchmark gets at least 5 runs and the rest goes roughly by size (SWE-bench Pro is largest);
  failures are over-sampled (at least 2 per benchmark that has any) because there are only 17 of them,
  and a proportional draw would give about 2 in total.
  Within a stratum: random.Random(seed).sample over runs sorted by run id.
Reliability sample (seed 20261213): 27 runs (20% of 132, rounded up), simple random sample over all runs sorted by id.

Run from the repo root: python3 analysis/navigation/partA/sample_partA.py
Writes analysis/navigation/partA/sample_partA.csv and analysis/navigation/partA/sample_reliability.csv
"""
import csv
import math
import random

SEED_A, SEED_REL = 20261212, 20261213
ALLOC = {('featurebench', 1): 3, ('featurebench', 0): 2,
         ('swebench_pro', 1): 8, ('swebench_pro', 0): 0,
         ('deepswe', 1): 4, ('deepswe', 0): 3}

runs = sorted(csv.DictReader(open('analysis/regression/runs_132.csv', encoding='utf-8')), key=lambda r: r['run'])
rng = random.Random(SEED_A)
picked = []
for (b, p), k in ALLOC.items():
    pool = [r for r in runs if r['bench'] == b and int(r['r0_pass']) == p]
    for r in rng.sample(pool, k):
        picked.append({'bench': b, 'r0_pass': p, 'run': r['run']})
with open('analysis/navigation/partA/sample_partA.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=['bench', 'r0_pass', 'run'])
    w.writeheader()
    w.writerows(picked)

k = math.ceil(0.2 * len(runs))
rel = random.Random(SEED_REL).sample(runs, k)
with open('analysis/navigation/partA/sample_reliability.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=['bench', 'r0_pass', 'run'])
    w.writeheader()
    for r in sorted(rel, key=lambda r: r['run']):
        w.writerow({'bench': r['bench'], 'r0_pass': r['r0_pass'], 'run': r['run']})
print(len(picked), 'Part A runs;', k, 'reliability runs')
