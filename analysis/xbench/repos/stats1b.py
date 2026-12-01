#!/usr/bin/env python3
"""stats1b.py -- range restriction, second pass. The three benchmarks barely overlap jointly in places AND lines
(the P10-P90 joint window is empty), so: (1) windows on places only, pairwise and three-way; (2) Thorndike case-2
correction of each rho to a common SD of log places (rough: applied to a partial rho). Writes s1_overlap.csv (replaces)."""
import math
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats
O = Path(__file__).resolve().parent; AD = O.parent / 'ana_dist'
rng = np.random.default_rng(7)
BEN = ['featurebench', 'swebench_pro', 'deepswe']; AB = {'featurebench': 'FB', 'swebench_pro': 'SWE-Pro', 'deepswe': 'DS'}
D = pd.read_csv(AD / 'runs_locdist.csv')
lg = lambda s: np.log10(s.astype(float).clip(lower=1))
D['x'] = lg(D.a0_units); D['y'] = lg(D.tool_calls); D['L'] = lg(D.a0_lines); D['dist'] = D.a0_dist_mean
COLS = ['x', 'y', 'L', 'dist']
def pcor(x, y, Z):
    Zc = np.column_stack([np.ones(len(x)), Z])
    x = x - Zc @ np.linalg.lstsq(Zc, x, rcond=None)[0]; y = y - Zc @ np.linalg.lstsq(Zc, y, rcond=None)[0]
    return float(np.corrcoef(x, y)[0, 1]) if x.std() > 1e-12 and y.std() > 1e-12 else np.nan
def prho(M): R = stats.rankdata(M, axis=0); return pcor(R[:, 0], R[:, 1], R[:, 2:])
def bci(M, nb=2000):
    n = len(M); v = np.array([prho(M[rng.integers(0, n, n)]) for _ in range(nb)]); v = v[~np.isnan(v)]
    return np.percentile(v, 2.5), np.percentile(v, 97.5)
rows = []
WIN = [('3-way places 4-20', ['featurebench', 'swebench_pro', 'deepswe'], 4, 20),
       ('3-way places 3-30', ['featurebench', 'swebench_pro', 'deepswe'], 3, 30),
       ('FB & DS places 5-31 (P10-P90 overlap)', ['featurebench', 'deepswe'], 5, 31),
       ('SWE-Pro & DS places 3-15', ['swebench_pro', 'deepswe'], 3, 15),
       ('FB & SWE-Pro places 3-15', ['featurebench', 'swebench_pro'], 3, 15)]
for lab, bs, lo, hi in WIN:
    for b in bs:
        d = D[(D.bench == b) & D.a0_units.between(lo, hi)]; M = d[COLS].values
        rec = dict(window=lab, bench=AB[b], n=len(d), places_logSD=d.x.std(), lines_logSD=d.L.std(), lines_median=d.a0_lines.median())
        if len(d) >= 10: rec['rho'] = prho(M); rec['lo'], rec['hi'] = bci(M)
        rows.append(rec)
# Thorndike case 2 to common SD of log places (pooled within-benchmark SD)
sd = {b: D[D.bench == b].x.std() for b in BEN}; target = float(np.sqrt(np.mean([sd[b] ** 2 for b in BEN])))
R1 = pd.read_csv(O / 's1_rho_boot.csv').set_index('bench')
for b in BEN:
    r = R1.loc[AB[b], 'rho']; u = target / sd[b]
    rc = r * u / math.sqrt(1 + r * r * (u * u - 1))
    rows.append(dict(window=f'Thorndike correction to common log-places SD {target:.2f}', bench=AB[b], n=int(R1.loc[AB[b], 'n']), places_logSD=sd[b], rho=rc))
OV = pd.DataFrame(rows); OV.to_csv(O / 's1_overlap.csv', index=False); print(OV.round(3).to_string())
