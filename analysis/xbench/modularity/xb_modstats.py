#!/usr/bin/env python3
"""xb_modstats.py <bench> -- repo modularity measures vs effort / late discoveries, within the benchmark.
Spearman, permutation p (B=4000), raw and size-adjusted (y residualised on log10 reference lines -- these are task-side
measures, so the size control is the task's reference lines of code); BH within each (kind) family. Lines of code is the only control."""
import sys, math
import numpy as np, pandas as pd
from scipy import stats as S
from pathlib import Path
bench = sys.argv[1] if len(sys.argv) > 1 else 'featurebench'
A = Path.home() / 'features/xb_analysis'; R = pd.read_csv(A / f'modularity_{bench}_runs.csv')
R['late_share'] = R.gold_late / R.n_gold.clip(lower=1); R['missed_share'] = (R.gold_late + R.gold_never) / R.n_gold.clip(lower=1)
rng = np.random.default_rng(20261124); B = 4000
def bh(ps):
    ps = np.asarray(ps, float); n = len(ps); o = np.argsort(ps); q = np.empty(n); m = 1.0
    for i in range(n - 1, -1, -1): m = min(m, ps[o[i]] * n / (i + 1)); q[o[i]] = m
    return q
def pspear(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); ok = ~(np.isnan(x) | np.isnan(y)); x, y = x[ok], y[ok]
    if len(x) < 6 or np.ptp(x) == 0 or np.ptp(y) == 0: return np.nan, np.nan, len(x)
    rx, ry = S.rankdata(x), S.rankdata(y); rx = (rx - rx.mean()) / rx.std(); ry = (ry - ry.mean()) / ry.std(); r = float(np.mean(rx * ry))
    null = rng.permuted(np.tile(ry, (B, 1)), axis=1) @ rx / len(rx); return r, (np.sum(np.abs(null) >= abs(r) - 1e-12) + 1) / (B + 1), len(x)
def resid(y, s):
    y, s = np.asarray(y, float), np.asarray(s, float); ok = ~(np.isnan(y) | np.isnan(s)); out = np.full(len(y), np.nan)
    if ok.sum() > 3 and np.ptp(y[ok]) > 0: b = np.polyfit(s[ok], y[ok], 1); out[ok] = y[ok] - np.polyval(b, s[ok])
    return out
LOG = {'tool_calls', 'files_read', 'n_search', 'cost_r0', 'fan_in', 'fan_out', 'cochange_breadth'}
tr = lambda v, k: np.log10(np.asarray(v, float) + (1 if k in ('fan_in', 'fan_out', 'cochange_breadth') else 0)) if k in LOG else np.asarray(v, float)
XS = [('cochange_breadth', 'co-change breadth (dirs)'), ('cross_dir_share', 'cross-directory co-change share'), ('footprint_linked', 'footprint pairs linked in history'),
      ('fan_in', 'import fan-in of reference modules'), ('fan_out', 'import fan-out of reference modules')]
YS = [('tool_calls', 'tool calls r0'), ('files_read', 'files read r0'), ('n_search', 'searches r0'), ('cost_r0', 'cost r0'), ('late_n', 'late discoveries (reader)'),
      ('late_share', 'share of reference files found late'), ('missed_share', 'share found late or never'), ('struggles_n', 'struggle episodes'), ('gold_found_pre_edit', 'reference files opened before first edit')]
sz = np.log10(R.g_lines.clip(lower=1)).values; out = []
for xk, xl in XS:
    x = tr(R[xk], xk)
    for yk, yl in YS:
        y = tr(R[yk], yk)
        for kind, yy in (('raw', y), ('loc', resid(y, sz))):   # lines of code is the ONLY control (user decision 2026-11-24)
            r, p, n = pspear(x, yy); out.append(dict(x=xl, y=yl, kind=kind, rho=r, p=p, n=n))
O = pd.DataFrame(out)
for k, idx in O.groupby('kind').groups.items():
    sub = O.loc[idx]; ok = sub.p.notna(); O.loc[sub.index[ok], 'q'] = bh(sub.p[ok].values)
O.to_csv(A / f'modularity_{bench}_tests.csv', index=False)
n = len(R); print(f'{bench}: n={n}, min detectable |rho| {math.tanh((1.959964 + .841621) / math.sqrt(n - 3)):.2f}')
print('\nrepo measures (median, IQR):'); print(R[[k for k, _ in XS] + ['hist_recall10', 'hist_recall10_late']].describe().loc[['50%', '25%', '75%']].round(2).to_string())
print(f"\nhistory as a co-change map: from the first reference file edited, top-10 partners contain a median {R.hist_recall10.median():.0%} of the other reference files, "
      f"and {R.hist_recall10_late.median():.0%} of those found late/never (mean {R.hist_recall10_late.mean():.0%}, runs with any late file: {R.hist_recall10_late.notna().sum()})")
print('\nresults with p < .10:')
for d in O[O.p < .10].sort_values(['kind', 'p']).itertuples(): print(f"  [{d.kind:11s}] {d.x:38s} ~ {d.y:40s} rho {d.rho:+.2f} p {d.p:.3f} q {d.q:.2f}")
print('\nkey pairs, all kinds:')
for xl, yl in [('co-change breadth (dirs)', 'tool calls r0'), ('cross-directory co-change share', 'share found late or never'), ('import fan-in of reference modules', 'tool calls r0'), ('footprint pairs linked in history', 'share found late or never')]:
    s = O[(O.x == xl) & (O.y == yl)]
    print('  ', xl, '~', yl, ' | '.join(f"{d.kind}: {d.rho:+.2f} (p {d.p:.3f})" for d in s.itertuples()))
