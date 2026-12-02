"""Does the directory structure matter for which needed files the agent misses, once import distance is known?
Per needed file that existed before the task (reference solution files, round 0), relative to the first file the agent edited (the seed):
  same_dir  = same directory as the seed;  dir_dist = steps in the directory tree;  imp_hops = import links (recomputed graphs).
Missed = not opened or edited before the agent's first edit.
Models: conditional logit within run (task difficulty cancels), control log lines of the file's change.
  M1 same directory alone; M2 import hops alone; M3 both together; M4 directory distance + import hops.
Inputs: ../places_distance/perfile_misses_<bench>.csv, ../repos/perfile_imphops.csv. Output: dir_effect.csv, printed tables."""
import numpy as np, pandas as pd, warnings
from pathlib import Path
from statsmodels.discrete.conditional_models import ConditionalLogit
warnings.filterwarnings('ignore')
H = Path(__file__).resolve().parent; X = H.parent
IMP = pd.read_csv(X / 'repos/perfile_imphops.csv')
BN = {'featurebench': 'FeatureBench', 'swebench_pro': 'SWE-bench Pro', 'deepswe': 'DeepSWE'}
rows, desc = [], []
for b in BN:
    d = pd.read_csv(X / f'places_distance/perfile_misses_{b}.csv')
    d = d[(d.new_file == 0) & d.dir_dist.notna()].merge(IMP[IMP.bench == b][['run', 'file', 'imp_hops_recomputed']], on=['run', 'file'], how='left')
    d['loglines'] = np.log10(d.lines.clip(lower=1) + 1)
    d['ddbin'] = pd.cut(d.dir_dist, [-1, 0, 1, 2, 99], labels=['same directory', '1 step', '2 steps', '3+ steps'])
    for k, g in d.groupby('ddbin', observed=True):
        desc.append(dict(benchmark=BN[b], where=k, files=len(g), missed=round(g.missed.mean(), 3)))
    def fit(cols, outcome='missed', dd=d):
        s = dd.dropna(subset=cols + [outcome])
        keep = s.groupby('run')[outcome].transform(lambda v: 0 < v.mean() < 1); s = s[keep]
        if s.run.nunique() < 3: return None
        m = ConditionalLogit(s[outcome].astype(float), s[cols + ['loglines']].astype(float), groups=s.run).fit(disp=0)
        out = []
        for c in cols:
            lo, hi = m.conf_int().loc[c]
            out.append(dict(benchmark=BN[b], feature=c, model=' + '.join(cols), OR=round(np.exp(m.params[c]), 2), lo=round(np.exp(lo), 2), hi=round(np.exp(hi), 2), p=round(m.pvalues[c], 4), files=len(s), runs=s.run.nunique()))
        return out
    for cols in (['same_dir'], ['imp_hops_recomputed'], ['same_dir', 'imp_hops_recomputed'], ['dir_dist', 'imp_hops_recomputed']):
        r = fit(cols)
        if r: rows += r
R = pd.DataFrame(rows); Dsc = pd.DataFrame(desc)
R.to_csv(H / 'dir_effect.csv', index=False); Dsc.to_csv(H / 'dir_missrates.csv', index=False)
pd.set_option('display.width', 200)
print(Dsc.pivot(index='where', columns='benchmark', values=['missed', 'files']).to_string())
print(R.to_string(index=False))
