import pandas as pd, numpy as np
from scipy.stats import spearmanr
X = pd.read_csv('$HOME/features/xb_analysis/xb_runs.csv')
C = pd.read_csv('/mnt/c/Users/$USER/SWE-Feat/analysis/cells.csv')
M = X.merge(C, left_on='run', right_on='cell', suffixes=('', '_pub'))
print('merged', len(M), M.bench.value_counts().to_dict())
pairs = [('tool_calls', 'tool_calls_pub'), ('n_search', 'searches'), ('files_read', 'files_opened'), ('n_test_run', 'test_runs'),
         ('calls_pre_edit', 'orient_calls'), ('gold_found_pre_edit', 'gold_found_pre_edit_pub'), ('g_files', 'n_files'),
         ('g_lines', 'impl_lines'), ('g_dirs', 'n_dirs'), ('nav_search', 'navshare_search'), ('nav_following_code', 'navshare_following_code'),
         ('nav_not_found', 'navshare_not_found')]
for b in ('featurebench', 'swebench_pro'):
    S = M[M.bench == b]; print(f'\n== {b} (n={len(S)})   ours vs published: Spearman rho | median ours / pub | exact-equal share')
    for a, p in pairs:
        if a not in S or p not in S: print('  missing', a, p); continue
        x, y = pd.to_numeric(S[a], errors='coerce'), pd.to_numeric(S[p], errors='coerce'); ok = x.notna() & y.notna()
        r = spearmanr(x[ok], y[ok]).statistic if ok.sum() > 3 else float('nan')
        print(f'  {a:22s} vs {p:26s} rho {r:+.2f} | {x[ok].median():8.2f} / {y[ok].median():8.2f} | eq {np.mean(np.isclose(x[ok], y[ok])):.2f}')
D = X[X.bench == 'deepswe']
print('\nDeepSWE: n', len(D), 'g_units filled', D.g_units.notna().sum(), '| r0 pass', D.r0_pass.sum(), 'final', D.final_pass.sum(), 'committed', D.final_pass_committed.sum())
print(D[['g_files', 'g_units', 'g_lines', 'a_files', 'a_lines', 'tool_calls', 'n_search', 'n_read', 'gold_found_pre_edit']].describe().T[['min', '50%', 'max']])
