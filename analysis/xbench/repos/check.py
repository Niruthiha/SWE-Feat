import pandas as pd, numpy as np
from pathlib import Path
O = Path(__file__).resolve().parent; AD = O.parent / 'ana_dist'
RM = pd.read_csv(O / 'repo_metrics.csv'); RR = pd.read_csv(O / 'run_repo_metrics.csv'); L = pd.read_csv(AD / 'runs_locdist.csv')
print(RM.columns.tolist()); print('errors', RM.get('error', pd.Series(dtype=str)).dropna().tolist()[:5])
print(RM.groupby('bench')[['blobs_missing', 'blobs_wanted']].sum())
print(RM[RM.blobs_missing > 0][['repo', 'base_commit', 'blobs_missing']].head(20).to_string())
m = L.merge(RR.drop(columns=['bench']), on='run')
for b, g in m.groupby('bench'):
    ok = g.dropna(subset=['g_imp_mean', 'ref_imp_mean_recomputed'])
    print(b, 'ref imp: n', len(ok), 'exact', np.isclose(ok.g_imp_mean, ok.ref_imp_mean_recomputed).mean().round(2), 'spearman', ok[['g_imp_mean', 'ref_imp_mean_recomputed']].corr('spearman').iloc[0, 1].round(3))
    ok = g.dropna(subset=['a0_imp_mean', 'a0_imp_mean_recomputed'])
    if len(ok): print(b, 'a0 imp exact', np.isclose(ok.a0_imp_mean, ok.a0_imp_mean_recomputed).mean().round(2), len(ok))
    print(b, 'ref 1hop share mean', g.ref_pairs_1hop_share.mean().round(3), 'n', g.ref_pairs_1hop_share.notna().sum())
IH = pd.read_csv(O / 'perfile_imphops.csv'); P = pd.concat([pd.read_csv(AD / f'perfile_misses_{b}.csv') for b in ('featurebench', 'swebench_pro', 'deepswe')])
q = P.merge(IH.drop(columns=['bench']), on=['run', 'file'], how='left')
for b, g in q.groupby('bench'):
    ok = g.dropna(subset=['imp_hops', 'imp_hops_recomputed'])
    print(b, 'perfile hop exact', np.isclose(ok.imp_hops, ok.imp_hops_recomputed).mean().round(3) if len(ok) else None, len(ok), 'recomputed nonnull', g.imp_hops_recomputed.notna().sum(), 'of', len(g))
SP = pd.read_csv(O / 'start_points.csv'); print(SP.groupby('bench')[['fo_is_ref', 'seed_is_ref', 'ref_named_by_path_share', 'ref_pointed_any_share', 'pre_edit_error_any']].mean().round(3))
print(SP.first_open.eq('').sum(), SP.first_open.isna().sum())
