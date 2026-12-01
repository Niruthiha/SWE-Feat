#!/usr/bin/env python3
"""extra2.py -- (1) per-benchmark UNSTANDARDISED distance slope (log10 tool calls per directory hop | log lines, log files)
with bootstrap CIs and pairwise differences, plus SD of mean distance; (2) DS import-hop miss OR without the TS runs and
leave-one-run-out range; (3) SWE-Pro import-hop OR leave-one-run-out range."""
import math, warnings
import numpy as np, pandas as pd
from pathlib import Path
from statsmodels.discrete.conditional_models import ConditionalLogit
warnings.filterwarnings('ignore')
O = Path(__file__).resolve().parent
rng = np.random.default_rng(5)
BEN = ['featurebench', 'swebench_pro', 'deepswe']; AB = {'featurebench': 'FB', 'swebench_pro': 'SWE-Pro', 'deepswe': 'DS'}
D = pd.read_csv(O / 'runs_repos_merged.csv')
def slope(M):
    Xc = np.column_stack([np.ones(len(M)), M[:, 0], M[:, 1], M[:, 2]]); return np.linalg.lstsq(Xc, M[:, 3], rcond=None)[0][3]
BS = {}; rows = []
for b in BEN:
    M = D[D.bench == b][['L', 'N', 'dist', 'y']].values.astype(float); n = len(M)
    bs = np.array([slope(M[rng.integers(0, n, n)]) for _ in range(4000)]); BS[b] = bs
    rows.append(dict(bench=AB[b], n=n, dist_SD=M[:, 2].std(ddof=1), dist_median=np.median(M[:, 2]), slope=slope(M), lo=np.percentile(bs, 2.5), hi=np.percentile(bs, 97.5),
                     pct_change_tool_calls_per_hop=100 * (10 ** slope(M) - 1)))
for i, j in ((0, 1), (0, 2), (1, 2)):
    d = BS[BEN[i]] - BS[BEN[j]]
    rows.append(dict(bench=f'{AB[BEN[i]]} - {AB[BEN[j]]}', slope=np.nan, lo=np.percentile(d, 2.5), hi=np.percentile(d, 97.5), p_boot=2 * min((d <= 0).mean(), (d >= 0).mean())))
R = pd.DataFrame(rows); R.to_csv(O / 'x_distance_unstd.csv', index=False); print(R.round(3).to_string())

P = pd.read_csv(O / 'perfile_with_cues.csv'); P = P[P.new_file == 0]
def cl(p, f='imp_c'):
    M = p[['missed', 'run', f, 'log_lines']].dropna()
    inf = M.groupby('run').missed.transform(lambda s: s.nunique() > 1).astype(bool); M = M[inf]
    if M.run.nunique() < 3 or M[f].nunique() < 2: return np.nan, np.nan, np.nan, M.run.nunique()
    fit = ConditionalLogit(M.missed, M[[f, 'log_lines']], groups=M.run).fit(disp=0); b, se = fit.params[f], fit.bse[f]
    return math.exp(b), math.exp(b - 1.96 * se), math.exp(b + 1.96 * se), M.run.nunique()
out = []
for b, lab, q in (('deepswe', 'DS all', None), ('deepswe', 'DS without TS/JS runs', ['go', 'python']), ('swebench_pro', 'SWE-Pro all', None),
                  ('featurebench', 'FB all', None)):
    p = P[P.bench == b]
    if q: p = p[p.lang.isin(q)]
    o, lo, hi, nr = cl(p); out.append(dict(subset=lab, OR=o, lo=lo, hi=hi, runs=nr))
    runs = p.dropna(subset=['imp_c']).run.unique(); loo = []
    for r in runs:
        o2 = cl(p[p.run != r])[0]
        if not np.isnan(o2): loo.append(o2)
    out[-1].update(loo_min=min(loo) if loo else np.nan, loo_max=max(loo) if loo else np.nan)
X = pd.DataFrame(out); X.to_csv(O / 'x_imp_or_robust.csv', index=False); print(X.round(3).to_string())
