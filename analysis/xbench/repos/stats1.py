#!/usr/bin/env python3
"""stats1.py -- Step 1: are the between-benchmark differences real?
(a) reproduce partial Spearman(places, tool calls | lines, mean dir distance) per benchmark; bootstrap CIs (B=4000)
(b) Fisher z tests (pairwise + 3-group Q) and bootstrap differences
(c) range restriction: SD / IQR of places, files, lines; rho on an overlapping range
(d) between- vs within-repo: repo-demeaned ranks, within-repo ranks, cluster bootstrap by repo, leave-one-repo-out
(e) same questions for the FB-only distance beta and for the per-hop miss odds (pooled conditional logit with bench interaction)
Writes s1_*.csv and s1_log.txt."""
import math, warnings
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats
from statsmodels.discrete.conditional_models import ConditionalLogit
warnings.filterwarnings('ignore')
O = Path(__file__).resolve().parent
AD = O.parent / 'ana_dist'
rng = np.random.default_rng(20261201)
B = 4000
BEN = ['featurebench', 'swebench_pro', 'deepswe']; AB = {'featurebench': 'FB', 'swebench_pro': 'SWE-Pro', 'deepswe': 'DS'}
D = pd.read_csv(AD / 'runs_locdist.csv').merge(pd.read_csv(O / 'run_meta.csv')[['run', 'repo']], on='run')
lg = lambda s, c=0: np.log10(s.astype(float) + c)
D['x'] = lg(D.a0_units.clip(lower=1)); D['y'] = lg(D.tool_calls.clip(lower=1)); D['L'] = lg(D.a0_lines.clip(lower=1)); D['dist'] = D.a0_dist_mean
D['N'] = lg(D.a0_files.clip(lower=1))
LOG = []
def say(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); LOG.append(s)

def pcor(x, y, Z):
    if Z.shape[1]:
        Zc = np.column_stack([np.ones(len(x)), Z])
        x = x - Zc @ np.linalg.lstsq(Zc, x, rcond=None)[0]; y = y - Zc @ np.linalg.lstsq(Zc, y, rcond=None)[0]
    if x.std() < 1e-12 or y.std() < 1e-12: return np.nan
    return float(np.corrcoef(x, y)[0, 1])
def prho(M):  # M: n x (x, y, z...) raw -> partial Spearman
    R = stats.rankdata(M, axis=0); return pcor(R[:, 0], R[:, 1], R[:, 2:])
COLS = ['x', 'y', 'L', 'dist']
def boot(M, nb=B):
    n = len(M); out = np.array([prho(M[rng.integers(0, n, n)]) for _ in range(nb)]); return out[~np.isnan(out)]
def ci(v): return np.percentile(v, 2.5), np.percentile(v, 97.5)

# ---------------------------------------------------------------- (a)+(b)
R1 = []; BS = {}
for b in BEN:
    M = D[D.bench == b][COLS].values; r = prho(M); bs = boot(M); BS[b] = bs; lo, hi = ci(bs)
    n = len(M); k = 2; t = r * math.sqrt((n - 2 - k) / (1 - r * r)); p = 2 * stats.t.sf(abs(t), n - 2 - k)
    R1.append(dict(bench=AB[b], n=n, rho=r, lo=lo, hi=hi, p=p, boot_se=bs.std()))
    say(f'{AB[b]}: partial rho {r:+.3f} [{lo:+.3f},{hi:+.3f}] n={n}')
R1 = pd.DataFrame(R1)
def fz(r): return np.arctanh(r)
k = 2; pair = []
for i in range(3):
    for j in range(i + 1, 3):
        a, c = R1.iloc[i], R1.iloc[j]
        se = math.sqrt(1 / (a.n - 3 - k) + 1 / (c.n - 3 - k)); z = (fz(a.rho) - fz(c.rho)) / se; p = 2 * stats.norm.sf(abs(z))
        d = BS[BEN[i]][:min(len(BS[BEN[i]]), len(BS[BEN[j]]))] - BS[BEN[j]][:min(len(BS[BEN[i]]), len(BS[BEN[j]]))]
        pb = 2 * min((d <= 0).mean(), (d >= 0).mean())
        pair.append(dict(contrast=f'{a.bench} - {c.bench}', diff=a.rho - c.rho, boot_lo=np.percentile(d, 2.5), boot_hi=np.percentile(d, 97.5),
                         p_boot=pb, fisher_z=z, p_fisher=p))
w = np.array([R1.n[i] - 3 - k for i in range(3)], float); zz = fz(R1.rho.values); zbar = (w * zz).sum() / w.sum()
Q = float((w * (zz - zbar) ** 2).sum()); pQ = stats.chi2.sf(Q, 2)
pair.append(dict(contrast='3-group heterogeneity (Cochran Q on Fisher z)', diff=np.nan, fisher_z=Q, p_fisher=pQ))
P1 = pd.DataFrame(pair)
# power: smallest difference detectable (80%, alpha .05) between FB (n=21) and the others
for nb_ in (61, 50):
    se = math.sqrt(1 / (21 - 5) + 1 / (nb_ - 5)); say(f'MDD Fisher z FB vs n={nb_}: {2.8 * se:.2f} in z units -> e.g. rho .46 vs {math.tanh(fz(.46) + 2.8 * se):.2f}')
say('pooled (inverse-variance) Fisher-z rho', round(math.tanh(zbar), 3), 'Q', round(Q, 2), 'p', round(pQ, 3))
R1.to_csv(O / 's1_rho_boot.csv', index=False); P1.to_csv(O / 's1_rho_contrasts.csv', index=False)

# ---------------------------------------------------------------- (c) range restriction
RR = []
for b in BEN:
    d = D[D.bench == b]
    rec = dict(bench=AB[b], n=len(d))
    for nm, col in (('places', 'a0_units'), ('files', 'a0_files'), ('lines', 'a0_lines'), ('tool_calls', 'tool_calls'), ('dist', 'a0_dist_mean')):
        v = d[col].astype(float); lv = np.log10(v.clip(lower=1)) if nm != 'dist' else v
        rec.update({f'{nm}_median': v.median(), f'{nm}_p10': v.quantile(.1), f'{nm}_p90': v.quantile(.9), f'{nm}_min': v.min(), f'{nm}_max': v.max(),
                    f'{nm}_logSD': lv.std(), f'{nm}_logIQR': lv.quantile(.75) - lv.quantile(.25)})
    rec['single_file_share'] = (d.a0_files <= 1).mean(); rec['single_place_share'] = (d.a0_units <= 1).mean()
    RR.append(rec)
RR = pd.DataFrame(RR); RR.to_csv(O / 's1_range.csv', index=False)
say(RR[['bench', 'places_median', 'places_p10', 'places_p90', 'places_logSD', 'places_logIQR', 'lines_median', 'lines_logSD', 'files_logSD', 'single_place_share']].round(2).to_string())
# overlapping range: intersection of each benchmark's 10th-90th percentile range (places and lines), and a wider min-max overlap
OV = []
for lab, qlo, qhi in (('P10-P90 overlap', .1, .9), ('P5-P95 overlap', .05, .95), ('min-max overlap', 0, 1)):
    lim = {}
    for col in ('a0_units', 'a0_lines'):
        lim[col] = (max(D[D.bench == b][col].quantile(qlo) for b in BEN), min(D[D.bench == b][col].quantile(qhi) for b in BEN))
    for b in BEN:
        d = D[(D.bench == b) & D.a0_units.between(*lim['a0_units']) & D.a0_lines.between(*lim['a0_lines'])]
        M = d[COLS].values
        if len(M) < 8: OV.append(dict(window=lab, bench=AB[b], n=len(M))); continue
        r = prho(M); lo, hi = ci(boot(M, 2000))
        OV.append(dict(window=lab, places_range=f'{lim["a0_units"][0]:.0f}-{lim["a0_units"][1]:.0f}', lines_range=f'{lim["a0_lines"][0]:.0f}-{lim["a0_lines"][1]:.0f}',
                       bench=AB[b], n=len(M), rho=r, lo=lo, hi=hi, places_logSD=np.log10(d.a0_units.clip(lower=1)).std()))
# variance-matched: subsample SWE-Pro and DS to FB's places distribution? use equal-SD windows by trimming largest
OV = pd.DataFrame(OV); OV.to_csv(O / 's1_overlap.csv', index=False); say(OV.round(3).to_string())

# ---------------------------------------------------------------- (d) between vs within repo
def within_ranks(d, mode):
    """mode 'demean': global ranks minus repo mean; 'withinrank': rank inside repo centred and scaled to (-.5,.5)"""
    out = np.zeros((len(d), len(COLS)))
    if mode == 'demean':
        R = stats.rankdata(d[COLS].values, axis=0)
        g = d.repo.values
        for rp in np.unique(g):
            m = g == rp; out[m] = R[m] - R[m].mean(0)
    else:
        g = d.repo.values
        for rp in np.unique(g):
            m = g == rp; nr = m.sum()
            if nr < 2: continue
            out[m] = (stats.rankdata(d[COLS].values[m], axis=0) - (nr + 1) / 2) / nr
    return out
def pc_from(Rm): return pcor(Rm[:, 0], Rm[:, 1], Rm[:, 2:])
WR = []
for b in BEN:
    d = D[D.bench == b].reset_index(drop=True)
    multi = d.repo.map(d.repo.value_counts()) >= 2
    nrep = d.repo.nunique(); neff = int(multi.sum())
    rec = dict(bench=AB[b], n=len(d), repos=nrep, runs_in_multi_run_repos=neff)
    rec['rho_all'] = prho(d[COLS].values)
    for mode in ('demean', 'withinrank'):
        Rm = within_ranks(d, mode)[multi.values]
        r = pc_from(Rm) if neff >= 8 else np.nan
        # bootstrap: resample repos (clusters) among multi-run repos, recompute within-repo ranks
        bs = []
        if neff >= 8:
            reps = d[multi].repo.unique()
            for _ in range(2000):
                pick = rng.choice(reps, len(reps)); parts = []
                for t, rp in enumerate(pick):
                    q = d[d.repo == rp].copy(); q['repo'] = f'{rp}#{t}'; parts.append(q)
                dd = pd.concat(parts, ignore_index=True)
                v = pc_from(within_ranks(dd, mode)); bs.append(v)
            bs = np.array(bs, float); bs = bs[~np.isnan(bs)]
        rec[f'rho_within_{mode}'] = r
        rec[f'within_{mode}_lo'], rec[f'within_{mode}_hi'] = (ci(bs) if len(bs) else (np.nan, np.nan))
    # between-repo: Spearman partial on repo means (only meaningful with many repos)
    gm = d.groupby('repo')[COLS].mean()
    rec['repos_for_between'] = len(gm); rec['rho_between_repo_means'] = prho(gm.values) if len(gm) >= 6 else np.nan
    # cluster bootstrap of the ordinary rho
    reps = d.repo.unique(); cb = []
    for _ in range(B):
        pick = rng.choice(reps, len(reps)); dd = pd.concat([d[d.repo == rp] for rp in pick], ignore_index=True)
        cb.append(prho(dd[COLS].values))
    cb = np.array(cb, float); cb = cb[~np.isnan(cb)]
    rec['cluster_boot_lo'], rec['cluster_boot_hi'] = ci(cb); rec['cluster_boot_se'] = cb.std(); rec['run_boot_se'] = BS[b].std()
    # leave one repo out
    loo = {rp: prho(d[d.repo != rp][COLS].values) for rp in reps if (d.repo != rp).sum() >= 8}
    rec['loo_min'] = min(loo.values()); rec['loo_max'] = max(loo.values())
    rec['loo_min_repo'] = min(loo, key=loo.get); rec['loo_max_repo'] = max(loo, key=loo.get)
    WR.append(rec)
    if b != 'deepswe':
        say(AB[b], 'LOO by repo', {k: round(v, 2) for k, v in loo.items()})
WR = pd.DataFrame(WR); WR.to_csv(O / 's1_within_repo.csv', index=False); say(WR.round(3).T.to_string())
# variance decomposition: share of each variable's rank variance that is between repos (ICC-like, eta^2)
VD = []
for b in BEN:
    d = D[D.bench == b]; R = pd.DataFrame(stats.rankdata(d[COLS].values, axis=0), columns=COLS); R['repo'] = d.repo.values
    for c in COLS:
        tot = ((R[c] - R[c].mean()) ** 2).sum(); bet = (R.groupby('repo')[c].transform('mean') - R[c].mean()).pow(2).sum()
        VD.append(dict(bench=AB[b], var={'x': 'places', 'y': 'tool calls', 'L': 'lines', 'dist': 'mean dir dist'}[c], between_repo_eta2=bet / tot,
                       repos=d.repo.nunique()))
VD = pd.DataFrame(VD); VD.to_csv(O / 's1_between_share.csv', index=False); say(VD.pivot(index='var', columns='bench', values='between_repo_eta2').round(2).to_string())

# ---------------------------------------------------------------- (e1) FB-only distance beta: per-bench beta, differences
def zs(v): s = v.std(); return (v - v.mean()) / s if s > 0 else v * 0
def beta_dist(M):
    Z = np.column_stack([zs(M[:, j]) for j in range(3)]); y = zs(M[:, 3])
    Xc = np.column_stack([np.ones(len(y)), Z]); return np.linalg.lstsq(Xc, y, rcond=None)[0][3]
BD = {}; E1 = []
for b in BEN:
    M = D[D.bench == b][['L', 'N', 'dist', 'y']].values.astype(float); n = len(M)
    bs = []
    for _ in range(B):
        S = M[rng.integers(0, n, n)]
        if np.unique(S[:, 2]).size < 3: continue
        bs.append(beta_dist(S))
    BD[b] = np.array(bs); lo, hi = ci(BD[b])
    # within-repo version (repo fixed effects) and cluster bootstrap
    d = D[D.bench == b]; Mm = d[['L', 'N', 'dist', 'y']].astype(float)
    Mw = Mm - Mm.groupby(d.repo.values).transform('mean'); keep = (d.repo.map(d.repo.value_counts()) >= 2).values
    bw = beta_dist(Mw.values[keep]) if keep.sum() >= 10 else np.nan
    reps = d.repo.unique(); cb = []
    for _ in range(2000):
        pick = rng.choice(reps, len(reps)); S = np.vstack([Mm.values[(d.repo == rp).values] for rp in pick])
        if np.unique(S[:, 2]).size < 3: continue
        cb.append(beta_dist(S))
    E1.append(dict(bench=AB[b], n=n, beta_dist=beta_dist(M), lo=lo, hi=hi, cluster_lo=np.percentile(cb, 2.5), cluster_hi=np.percentile(cb, 97.5),
                   beta_dist_repoFE=bw, n_repoFE=int(keep.sum())))
for i, j in ((0, 1), (0, 2), (1, 2)):
    m = min(len(BD[BEN[i]]), len(BD[BEN[j]])); dd = BD[BEN[i]][:m] - BD[BEN[j]][:m]
    E1.append(dict(bench=f'{AB[BEN[i]]} - {AB[BEN[j]]}', beta_dist=np.nan, lo=np.percentile(dd, 2.5), hi=np.percentile(dd, 97.5),
                   p_boot=2 * min((dd <= 0).mean(), (dd >= 0).mean())))
E1 = pd.DataFrame(E1); E1.to_csv(O / 's1_distance_beta.csv', index=False); say(E1.round(3).to_string())

# ---------------------------------------------------------------- (e2) per-hop miss odds: do they differ by benchmark?
P = pd.concat([pd.read_csv(AD / f'perfile_misses_{b}.csv') for b in BEN], ignore_index=True)
P = P[P.new_file == 0].copy(); P['log_lines'] = lg(P.lines.clip(lower=1)); P['imp_c'] = P.imp_hops.clip(upper=7)
E2 = []
for f in ('dir_dist', 'imp_c'):
    M = P[['missed', f, 'log_lines', 'run', 'bench']].dropna()
    inf = M.groupby('run').missed.transform(lambda s: s.nunique() > 1).astype(bool); M = M[inf]
    benches = [b for b in BEN if (M.bench == b).sum() and M[M.bench == b].run.nunique() >= 3]
    Xm = pd.DataFrame({'f': M[f], 'll': M.log_lines})
    ref = benches[0]
    for b in benches[1:]:
        Xm[f'f_x_{AB[b]}'] = M[f] * (M.bench == b); Xm[f'll_x_{AB[b]}'] = M.log_lines * (M.bench == b)
    fit = ConditionalLogit(M.missed, Xm, groups=M.run).fit(disp=0)
    for b in benches:
        e = dict(feature=f, bench=AB[b], n_files=(M.bench == b).sum(), runs=M[M.bench == b].run.nunique())
        if b == ref:
            bb, se = fit.params['f'], fit.bse['f']; e.update(OR=math.exp(bb), lo=math.exp(bb - 1.96 * se), hi=math.exp(bb + 1.96 * se))
        else:
            c = f'f_x_{AB[b]}'; bb, se = fit.params[c], fit.bse[c]
            e.update(ratio_vs_ref=math.exp(bb), ratio_lo=math.exp(bb - 1.96 * se), ratio_hi=math.exp(bb + 1.96 * se), p_vs_ref=fit.pvalues[c], ref=AB[ref])
        E2.append(e)
    # joint Wald test that all interactions are 0
    cs = [c for c in Xm.columns if c.startswith('f_x_')]
    if cs:
        Rm = np.zeros((len(cs), len(Xm.columns)))
        for i, c in enumerate(cs): Rm[i, list(Xm.columns).index(c)] = 1
        wt = fit.wald_test(Rm, scalar=True)
        E2.append(dict(feature=f, bench='joint test: same per-hop OR in all benchmarks', p_vs_ref=float(wt.pvalue), n_files=len(M)))
# also SWE-Pro DS dir-dist ORs direct
E2 = pd.DataFrame(E2); E2.to_csv(O / 's1_miss_or_contrasts.csv', index=False); say(E2.round(3).to_string())
(O / 's1_log.txt').write_text('\n'.join(LOG) + '\n')
