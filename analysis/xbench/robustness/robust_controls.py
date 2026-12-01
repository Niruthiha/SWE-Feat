"""Sensitivity check: does places -> effort survive controls beyond lines of code?
Main analysis controls log lines (+ mean directory distance). Here we add, one at a time and together:
  prompt length (log words of the task prompt the agent received) and repository (fixed effects).
Partial Spearman: rank every variable, residualise x and y on the ranked controls (+ repo dummies), correlate residuals.
p: permutation of the x residual (B = 4000); 95% CI: bootstrap over runs (B = 2000; repo dummies re-built per resample).
Also first-attempt success (r0_pass) vs places with the same controls (point-biserial on residuals).
Input: ../repos/runs_repos_merged.csv. Output: robust_controls.csv + printed table."""
import numpy as np, pandas as pd
from pathlib import Path
from scipy.stats import rankdata
H = Path(__file__).resolve().parent
D = pd.read_csv(H.parent / 'repos/runs_repos_merged.csv')
rng = np.random.default_rng(20261201); B, NB = 4000, 2000
BN = {'featurebench': 'FeatureBench', 'swebench_pro': 'SWE-bench Pro', 'deepswe': 'DeepSWE'}

def design(d, ctrl, repo):
    Z = [rankdata(np.log10(d[c].clip(lower=1))) if c in ('a0_lines', 'prompt_words') else rankdata(d[c]) for c in ctrl]
    Z = np.column_stack([np.ones(len(d))] + Z)
    if repo == 'traits':   # repository characteristics instead of fixed effects: size, depth, language
        lang = pd.get_dummies(d['lang'], drop_first=True).to_numpy(float)
        Z = np.column_stack([Z, rankdata(d['log_loc']), rankdata(d['depth_mean'])] + ([lang] if lang.size else []))
        return Z
    if repo == 'traits+graph':
        lang = pd.get_dummies(d['lang'], drop_first=True).to_numpy(float)
        Z = np.column_stack([Z, rankdata(d['log_loc']), rankdata(d['depth_mean']), rankdata(d['g_density'])] + ([lang] if lang.size else []))
        return Z
    if repo:
        dm = pd.get_dummies(d['repo'], drop_first=True).to_numpy(float)
        if dm.size: Z = np.column_stack([Z, dm])
    return Z
def resid(v, Z): return v - Z @ np.linalg.lstsq(Z, v, rcond=None)[0]
def pr(d, y, ctrl, repo):
    Z = design(d, ctrl, repo)
    x = resid(rankdata(d['a0_units']), Z); yy = resid(rankdata(d[y]) if y != 'r0_pass' else d[y].astype(float).to_numpy(), Z)
    if x.std() == 0 or yy.std() == 0: return np.nan, x, yy
    return np.corrcoef(x, yy)[0, 1], x, yy

MODELS = [('lines + distance (main)', ['a0_lines', 'a0_dist_mean'], False),
          ('+ prompt length', ['a0_lines', 'a0_dist_mean', 'prompt_words'], False),
          ('+ repository', ['a0_lines', 'a0_dist_mean'], True),
          ('+ prompt length + repository', ['a0_lines', 'a0_dist_mean', 'prompt_words'], True),
          ('+ repo traits (size, depth, language)', ['a0_lines', 'a0_dist_mean'], 'traits'),
          ('+ prompt length + repo traits', ['a0_lines', 'a0_dist_mean', 'prompt_words'], 'traits'),
          ('+ prompt length + repo traits + import density', ['a0_lines', 'a0_dist_mean', 'prompt_words'], 'traits+graph')]
OUT = []
for b in ['featurebench', 'swebench_pro', 'deepswe']:
    d0 = D[D.bench == b].dropna(subset=['a0_units', 'a0_lines', 'a0_dist_mean', 'prompt_words', 'tool_calls']).reset_index(drop=True)
    n_rep = d0.repo.nunique(); n_within = int((d0.groupby('repo').size() >= 2).sum())
    for y in ['tool_calls', 'n_search', 'files_read', 'cost_r0', 'r0_pass']:
        if d0[y].nunique() < 2: continue
        for name, ctrl, repo in MODELS:
            du = d0.dropna(subset=['log_loc', 'depth_mean'] + (['g_density'] if repo == 'traits+graph' else [])).reset_index(drop=True) if isinstance(repo, str) else d0
            if du[y].nunique() < 2: continue
            r, x, yy = pr(du, y, ctrl, repo)
            df_left = len(du) - np.linalg.matrix_rank(design(du, ctrl, repo))
            if np.isnan(r) or df_left < 5:
                OUT.append(dict(benchmark=BN[b], outcome=y, model=name, n=len(du), df_resid=df_left, rho=np.nan, lo=np.nan, hi=np.nan, p=np.nan)); continue
            perm = np.array([np.corrcoef(rng.permutation(x), yy)[0, 1] for _ in range(B)])
            p = (np.sum(np.abs(perm) >= abs(r)) + 1) / (B + 1)
            bs = []
            for _ in range(NB):
                i = rng.integers(0, len(du), len(du)); s = du.iloc[i].reset_index(drop=True)
                try:
                    rb = pr(s, y, ctrl, repo)[0]
                    if not np.isnan(rb): bs.append(rb)
                except np.linalg.LinAlgError: pass
            lo, hi = np.percentile(bs, [2.5, 97.5]) if len(bs) > 100 else (np.nan, np.nan)
            OUT.append(dict(benchmark=BN[b], outcome=y, model=name, n=len(du), df_resid=df_left, rho=round(r, 3), lo=round(lo, 3), hi=round(hi, 3), p=round(p, 4)))
    print(f'{BN[b]}: {len(d0)} runs, {n_rep} repositories, {n_within} with 2+ runs; prompt words median {d0.prompt_words.median():.0f} (IQR {d0.prompt_words.quantile(.25):.0f}-{d0.prompt_words.quantile(.75):.0f})')
R = pd.DataFrame(OUT)
q = np.full(len(R), np.nan)
for (bm, mo), g in R.dropna(subset=['p']).groupby(['benchmark', 'model']):
    ps = g.p.to_numpy(); o = np.argsort(ps); m = len(ps); adj = np.minimum.accumulate((ps[o] * m / np.arange(1, m + 1))[::-1])[::-1]
    q[g.index[o]] = np.minimum(adj, 1)
R['q'] = np.round(q, 4)
R.to_csv(H / 'robust_controls.csv', index=False)
pd.set_option('display.width', 200)
print(R.to_string(index=False))
