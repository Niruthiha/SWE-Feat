"""Technique mix per benchmark: share of actions by kind, throwaway probes before the first edit,
end-to-end runs, scripted edits and test writing, plus partial Spearman with places changed
(controlling log lines). Reads process_runs.csv (this folder) and ../places_distance/runs_locdist.csv.
Numbers behind the "How the agent works" card on the results page."""
import numpy as np, pandas as pd
from pathlib import Path
from scipy.stats import rankdata
H = Path(__file__).resolve().parent
P = pd.read_csv(H / 'process_runs.csv')
L = pd.read_csv(H.parent / 'places_distance/runs_locdist.csv')[['run', 'a0_units', 'a0_lines', 'r0_pass']]
D = P.merge(L, on='run', suffixes=('', '_l'))
K = [c for c in P.columns if c.startswith('k_')]

def partial(g, y):
    x = rankdata(g.a0_units); z = rankdata(np.log10(g.a0_lines.clip(lower=1))); yy = rankdata(y)
    Z = np.column_stack([np.ones(len(g)), z])
    rx = x - Z @ np.linalg.lstsq(Z, x, rcond=None)[0]; ry = yy - Z @ np.linalg.lstsq(Z, yy, rcond=None)[0]
    return np.corrcoef(rx, ry)[0, 1]

for b, g in D.groupby('bench'):
    tot = g[K].sum()
    print(f'\n== {b}: {len(g)} runs; share of actions by kind')
    print((tot / tot.sum()).round(3).sort_values(ascending=False).to_string())
    print('runs with a probe before the first edit', round((g.pre_edit_probes > 0).mean(), 2),
          '| any end-to-end run', round(g.any_e2e.mean(), 2), '| wrote tests', round(g.wrote_tests.mean(), 2),
          '| any scripted edit', round((g.k_script_write > 0).mean(), 2))
    print('places ~', ', '.join(f'{k} share {partial(g, g[k] / g.n_actions):+.2f}' for k in ['k_probe', 'k_e2e', 'k_script_write', 'k_git']),
          f', pre-edit probes {partial(g, g.pre_edit_probes):+.2f}')
