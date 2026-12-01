import pandas as pd
from pathlib import Path
O = Path(__file__).parent
P = pd.read_csv(O / 'perfile_misses_featurebench.csv'); old = pd.read_csv(Path.home() / 'features/xb_analysis/perfile_featurebench.csv')
M = P.merge(old[['run', 'file', 'status', 'import_hops', 'same_dir']], on=['run', 'file'], suffixes=('', '_old'))
print('rows new/old/merged', len(P), len(old), len(M))
print('status agree', (M.status == M.status_old).mean(), 'same_dir agree', (M.same_dir == M.same_dir_old).mean())
print('import hops spearman', M[['imp_hops', 'import_hops']].corr('spearman').iloc[0, 1], 'exact agree', (M.imp_hops == M.import_hops).mean())
print(pd.crosstab(M.status, M.status_old))
for b in ('swebench_pro', 'deepswe'):
    f = O / f'perfile_misses_{b}.csv'
    if f.exists():
        p = pd.read_csv(f); print(b, len(p), p.run.nunique(), p.status.value_counts().to_dict(), 'seed_in_gold', p.groupby('run').seed_in_gold.first().mean(), 'imp non-null', p.imp_hops.notna().sum())
R = pd.read_csv(O / 'locdist_raw_deepswe.csv') if (O / 'locdist_raw_deepswe.csv').exists() else None
if R is not None:
    print(R[['a0_files', 'g_files', 'a0_dist_mean', 'g_dist_mean', 'a0_imp_mean', 'g_imp_mean', 'a0_imp_disc', 'g_imp_disc', 'rereads', 'reread_share']].describe().round(2).to_string())
    print('seed missing', R.seed.isna().sum())
