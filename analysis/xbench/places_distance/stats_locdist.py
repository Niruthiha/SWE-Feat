#!/usr/bin/env python3
"""stats_locdist.py -- analyses C (number vs distance vs size), D (behavioural mediation), E (misses), F (BH) per benchmark.
Inputs: locdist_raw_<bench>.csv, perfile_misses_<bench>.csv (build_locdist.py), xb_runs_merged.csv, qual_all_codes.csv.
Outputs: runs_locdist.csv, tables.md, stats_*.csv. Never pools benchmarks for inference."""
import math, warnings, sys
from itertools import combinations
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats
import statsmodels.api as sm
from statsmodels.discrete.conditional_models import ConditionalLogit
from statsmodels.stats.outliers_influence import variance_inflation_factor
warnings.filterwarnings('ignore')
O = Path(__file__).resolve().parent; A = Path.home() / 'features/xb_analysis'
rng = np.random.default_rng(20261130)
NB_C = 2000; NB_MED = 5000
BENCHES = ['featurebench', 'swebench_pro', 'deepswe']

# ------------------------------------------------------------------ data
L = pd.concat([pd.read_csv(O / f'locdist_raw_{b}.csv') for b in BENCHES], ignore_index=True)
X = pd.read_csv(A / 'xb_runs_merged.csv')
Q = pd.read_csv(A / 'qual_all_codes.csv')[['run', 'late_n', 'struggles_n', 'str_locating_code', 'str_scope_uncertainty', 'mod_kinds_n']]
keep = ['run', 'r0_pass', 'final_pass', 'rounds', 'cost_r0', 'wall_r0', 'tool_calls', 'n_search', 'n_read', 'n_edit', 'files_read',
        'calls_pre_edit', 'share_pre_edit', 'searches_pre_edit', 'files_read_pre_edit', 'search_share', 'edit_switch_rate',
        'gold_found_pre_edit', 'a_files', 'a_lines']
D = L.merge(X[keep], on='run', how='left').merge(Q, on='run', how='left').merge(pd.read_csv(O / 'behav_extra.csv'), on='run', how='left')
assert len(D) == 132 and D.tool_calls.notna().all()
D.to_csv(O / 'runs_locdist.csv', index=False)

def lg(s, c=0): return np.log10(s.astype(float) + c)
for p in ('a0_', 'g_'):
    D[p + 'L'] = lg(D[p + 'lines'].clip(lower=1))
    D[p + 'N'] = lg(D[p + 'files'].clip(lower=1))
    D[p + 'Nunits'] = lg(D[p + 'units'].clip(lower=1)); D[p + 'Nhunks'] = lg(D[p + 'hunks'].clip(lower=1))
    D[p + 'Ndirs'] = lg(D[p + 'dirs'].clip(lower=1)); D[p + 'Nmods'] = lg(D[p + 'mods'].clip(lower=1))
    D[p + 'Ndefs'] = lg(D[p + 'new_defs'], 1)
    D[p + 'span1'] = lg(D[p + 'span'], 1)
Y = {'tool_calls': lambda d: lg(d.tool_calls.clip(lower=1)), 'searches': lambda d: lg(d.n_search, 1),
     'files_read': lambda d: lg(d.files_read, 1), 'cost_r0': lambda d: lg(d.cost_r0)}
for k, f in Y.items(): D['Y_' + k] = f(D)
MED = {'searches (log)': lambda d: lg(d.n_search, 1), 'files read pre-edit (log)': lambda d: lg(d.files_read_pre_edit, 1),
       'share of calls pre-edit': lambda d: d.share_pre_edit, 'late discoveries (qual)': lambda d: d.late_n.astype(float),
       'edit file-switch rate': lambda d: d.edit_switch2, 're-read share': lambda d: d.reread_share}
for k, f in MED.items(): D['M_' + k] = f(D)

NUM = {'files': 'N', 'units (hunk contexts)': 'Nunits', 'hunks': 'Nhunks', 'directories': 'Ndirs', 'level-2 modules': 'Nmods', 'new defs': 'Ndefs'}
DIST = {'mean dir distance': 'dist_mean', 'max dir distance': 'dist_max', 'dir subtree span (log)': 'span1',
        'cross-module pair share': 'xmod_share', 'mean import hops': 'imp_mean', 'share pairs not import-connected': 'imp_disc'}

def bh(p):
    p = np.asarray(p, float); q = np.full(len(p), np.nan); ok = ~np.isnan(p)
    if ok.sum():
        pp = p[ok]; o = np.argsort(pp); m = len(pp); qq = np.empty(m); cur = 1.0
        for i in range(m - 1, -1, -1): cur = min(cur, pp[o[i]] * m / (i + 1)); qq[o[i]] = cur
        q[ok] = qq
    return q
def mdr(n, k):  # minimal detectable |r| (80% power, alpha .05 two-sided) for a partial r with k covariates
    return math.tanh((1.96 + 0.8416) / math.sqrt(max(n - 3 - k, 1)))

# ------------------------------------------------------------------ C1 Spearman partial correlations
def rankdf(M): return M.rank(axis=0)
def pcor(x, y, Z):
    if Z.shape[1]:
        Zc = np.column_stack([np.ones(len(x)), Z])
        x = x - Zc @ np.linalg.lstsq(Zc, x, rcond=None)[0]; y = y - Zc @ np.linalg.lstsq(Zc, y, rcond=None)[0]
    if x.std() == 0 or y.std() == 0: return np.nan
    return float(np.corrcoef(x, y)[0, 1])
def spearman_partial(d, xc, yc, zc, nb=NB_C):
    M = d[[xc, yc] + zc].dropna(); n = len(M)
    if n < 8 or M[xc].nunique() < 3: return dict(n=n, r=np.nan, lo=np.nan, hi=np.nan, p=np.nan)
    R = rankdf(M).values; r = pcor(R[:, 0], R[:, 1], R[:, 2:])
    k = len(zc); t = r * math.sqrt((n - 2 - k) / max(1e-12, 1 - r * r)); p = 2 * stats.t.sf(abs(t), n - 2 - k)
    bs = []
    V = M.values
    for _ in range(nb):
        i = rng.integers(0, n, n); S = stats.rankdata(V[i], axis=0)
        bs.append(pcor(S[:, 0], S[:, 1], S[:, 2:]))
    bs = np.array(bs, float); bs = bs[~np.isnan(bs)]
    return dict(n=n, r=r, lo=np.percentile(bs, 2.5), hi=np.percentile(bs, 97.5), p=p)

C1 = []
for b in BENCHES:
    d = D[D.bench == b]
    for side, pre in (('agent r0', 'a0_'), ('reference', 'g_')):
        for yk in Y:
            for lab, c in NUM.items():
                for ctrl, zc in (('lines', [pre + 'L']), ('lines+mean dist', [pre + 'L', pre + 'dist_mean'])):
                    C1.append(dict(bench=b, side=side, kind='number', measure=lab, outcome=yk, control=ctrl, **spearman_partial(d, pre + c, 'Y_' + yk, zc)))
            for lab, c in DIST.items():
                for ctrl, zc in (('lines', [pre + 'L']), ('lines+files', [pre + 'L', pre + 'N'])):
                    C1.append(dict(bench=b, side=side, kind='distance', measure=lab, outcome=yk, control=ctrl, **spearman_partial(d, pre + c, 'Y_' + yk, zc)))
                # robustness: distance is 0 by construction for single-file changes -> multi-file runs only (not in the BH family)
                if yk in ('tool_calls', 'cost_r0'):
                    C1.append(dict(bench=b, side=side, kind='distance', measure=lab, outcome=yk, control='lines+files, >=2 files only',
                                   **spearman_partial(d[d[pre + 'files'] >= 2], pre + c, 'Y_' + yk, [pre + 'L', pre + 'N'])))
        print('C1', b, side, flush=True)
C1 = pd.DataFrame(C1)
C1['q'] = np.nan
for key, g in C1[~C1.control.str.contains('only')].groupby(['bench', 'side']): C1.loc[g.index, 'q'] = bh(g.p.values)
C1.to_csv(O / 'stats_C1_partial_spearman.csv', index=False)

# ------------------------------------------------------------------ C2 standardised regression + VIF; C3 commonality / dominance
def zs(v): s = v.std(ddof=0); return (v - v.mean()) / s if s > 0 else v * 0
def ols_beta(Xm, y):
    Xc = np.column_stack([np.ones(len(y)), Xm]); b = np.linalg.lstsq(Xc, y, rcond=None)[0]; return b[1:]
def r2(Xm, y):
    if Xm.shape[1] == 0: return 0.0
    Xc = np.column_stack([np.ones(len(y)), Xm]); b = np.linalg.lstsq(Xc, y, rcond=None)[0]; e = y - Xc @ b
    return 1 - e.var() / y.var()
def commonality(Xm, y, names):
    k = Xm.shape[1]; R = {}
    for s in range(k + 1):
        for S in combinations(range(k), s): R[S] = r2(Xm[:, S], y)
    full = R[tuple(range(k))]
    uniq = {names[i]: full - R[tuple(j for j in range(k) if j != i)] for i in range(k)}
    # general dominance: mean over subset sizes of mean incremental R2
    dom = {}
    for i in range(k):
        per = []
        for s in range(k):
            inc = [R[tuple(sorted(S + (i,)))] - R[S] for S in combinations([j for j in range(k) if j != i], s)]
            per.append(np.mean(inc))
        dom[names[i]] = float(np.mean(per))
    out = dict(R2=full, shared=full - sum(uniq.values()))
    if k == 3:  # explicit 3-predictor commonality components
        a, b_, c = 0, 1, 2; Rr = lambda *S: R[tuple(sorted(S))]
        out['common_' + names[a] + '&' + names[b_]] = Rr(a, c) + Rr(b_, c) - Rr(c) - full
        out['common_' + names[a] + '&' + names[c]] = Rr(a, b_) + Rr(b_, c) - Rr(b_) - full
        out['common_' + names[b_] + '&' + names[c]] = Rr(a, b_) + Rr(a, c) - Rr(a) - full
        out['common_all3'] = Rr(a) + Rr(b_) + Rr(c) - Rr(a, b_) - Rr(a, c) - Rr(b_, c) + full
    for n_ in names: out['unique_' + n_] = uniq[n_]; out['dom_' + n_] = dom[n_]
    return out

C2, C3 = [], []
MODELS = [('lines+files+meandist', ['L', 'N', 'dist_mean'], ['lines', 'files', 'distance']),
          ('lines+units+meandist', ['L', 'Nunits', 'dist_mean'], ['lines', 'units', 'distance']),
          ('lines+files+importhops', ['L', 'N', 'imp_mean'], ['lines', 'files', 'importdist'])]
for b in BENCHES:
    d = D[D.bench == b]
    for side, pre in (('agent r0', 'a0_'), ('reference', 'g_')):
        for mname, cols, names in MODELS:
            cc = [pre + c for c in cols]
            for yk in Y:
                M = d[cc + ['Y_' + yk]].dropna()
                n = len(M)
                if n < 10 or any(M[c].nunique() < 3 for c in cc): continue
                Z = np.column_stack([zs(M[c].values.astype(float)) for c in cc]); y = zs(M['Y_' + yk].values.astype(float))
                beta = ols_beta(Z, y); com = commonality(Z, y, names)
                vif = [variance_inflation_factor(np.column_stack([np.ones(n), Z]), i + 1) for i in range(len(cc))]
                fit = sm.OLS(y, sm.add_constant(Z)).fit()
                BB, CB = [], []
                Vz = M[cc + ['Y_' + yk]].values.astype(float)
                for _ in range(NB_C):
                    i = rng.integers(0, n, n); S = Vz[i]
                    if any(np.unique(S[:, j]).size < 2 for j in range(len(cc))): continue
                    Zb = np.column_stack([zs(S[:, j]) for j in range(len(cc))]); yb = zs(S[:, -1])
                    BB.append(ols_beta(Zb, yb)); cb = commonality(Zb, yb, names); CB.append(cb)
                BB = np.array(BB)
                for j, nm in enumerate(names):
                    pb = 2 * min((BB[:, j] <= 0).mean(), (BB[:, j] >= 0).mean())
                    C2.append(dict(bench=b, side=side, model=mname, outcome=yk, term=nm, n=n, beta=beta[j], lo=np.percentile(BB[:, j], 2.5),
                                   hi=np.percentile(BB[:, j], 97.5), p_ols=fit.pvalues[j + 1], p_boot=pb, vif=vif[j], R2=com['R2']))
                rec = dict(bench=b, side=side, model=mname, outcome=yk, n=n, **com)
                for key in com:
                    if key.startswith(('unique_', 'dom_')):
                        v = np.array([c[key] for c in CB]); rec[key + '_lo'] = np.percentile(v, 2.5); rec[key + '_hi'] = np.percentile(v, 97.5)
                C3.append(rec)
        print('C2/C3', b, side, flush=True)
C2 = pd.DataFrame(C2); C3 = pd.DataFrame(C3)
C2['q'] = np.nan
for key, g in C2.groupby(['bench', 'side']): C2.loc[g.index, 'q'] = bh(g.p_boot.values)
C2.to_csv(O / 'stats_C2_regression.csv', index=False); C3.to_csv(O / 'stats_C3_commonality.csv', index=False)

# collinearity among the three predictors
COL = []
for b in BENCHES:
    d = D[D.bench == b]
    for side, pre in (('agent r0', 'a0_'), ('reference', 'g_')):
        cs = [pre + 'L', pre + 'N', pre + 'dist_mean', pre + 'imp_mean']
        R = d[cs].corr(method='spearman')
        COL.append(dict(bench=b, side=side, n=len(d), single_file_share=(d[pre + 'files'] <= 1).mean(),
                        rho_L_N=R.iloc[0, 1], rho_L_D=R.iloc[0, 2], rho_N_D=R.iloc[1, 2], rho_N_imp=R.iloc[1, 3], rho_D_imp=R.iloc[2, 3],
                        n_imp=d[pre + 'imp_mean'].notna().sum()))
COL = pd.DataFrame(COL); COL.to_csv(O / 'stats_collinearity.csv', index=False)

# ------------------------------------------------------------------ D mediation
def med_boot(d, xc, mcols, yc, cov, nb=NB_MED):
    M = d[[xc, yc] + mcols + cov].dropna(); n = len(M)
    V = np.column_stack([zs(M[c].values.astype(float)) for c in [xc, yc] + mcols + cov])
    def est(V):
        x, y = V[:, 0], V[:, 1]; m = V[:, 2:2 + len(mcols)]; C = V[:, 2 + len(mcols):]
        one = np.ones(len(x))
        c_tot = np.linalg.lstsq(np.column_stack([one, x, C]), y, rcond=None)[0][1]
        a = [np.linalg.lstsq(np.column_stack([one, x, C]), m[:, j], rcond=None)[0][1] for j in range(m.shape[1])]
        bfull = np.linalg.lstsq(np.column_stack([one, x, m, C]), y, rcond=None)[0]
        c_dir = bfull[1]; bb = bfull[2:2 + m.shape[1]]
        return np.r_[c_tot, c_dir, np.array(a) * bb, a, bb]
    pt = est(V); BS = []
    for _ in range(nb):
        i = rng.integers(0, n, n); S = V[i]
        if np.unique(S[:, 0]).size < 3: continue
        BS.append(est(S))
    return n, pt, np.array(BS)

MD = []
for b in BENCHES:
    d = D[D.bench == b]
    for side, pre in (('agent r0', 'a0_'), ('reference', 'g_')):
        for xlab, xc, other in (('files (number)', pre + 'N', pre + 'dist_mean'), ('mean dir distance', pre + 'dist_mean', pre + 'N')):
            cov = [pre + 'L', other]
            for yk in ('cost_r0', 'tool_calls'):
                # one mediator at a time
                for mk in MED:
                    n, pt, BS = med_boot(d, xc, ['M_' + mk], 'Y_' + yk, cov)
                    ab = BS[:, 2]; tot = BS[:, 0]
                    prop = pt[2] / pt[0] if abs(pt[0]) > 1e-9 else np.nan
                    pb = np.where(np.abs(tot) > 1e-9, ab / np.where(np.abs(tot) > 1e-9, tot, 1), np.nan)
                    MD.append(dict(bench=b, side=side, X=xlab, outcome=yk, mediator=mk, n=n, total=pt[0], total_lo=np.percentile(tot, 2.5), total_hi=np.percentile(tot, 97.5),
                                   direct=pt[1], a=pt[3], b=pt[4], indirect=pt[2], ind_lo=np.percentile(ab, 2.5), ind_hi=np.percentile(ab, 97.5),
                                   p_ind=2 * min((ab <= 0).mean(), (ab >= 0).mean()), prop_med=prop,
                                   prop_lo=np.nanpercentile(pb, 2.5), prop_hi=np.nanpercentile(pb, 97.5)))
                # all mediators jointly (total indirect = c - c')
                mcols = ['M_' + m for m in MED]
                n, pt, BS = med_boot(d, xc, mcols, 'Y_' + yk, cov)
                ti = BS[:, 0] - BS[:, 1]; tpt = pt[0] - pt[1]
                MD.append(dict(bench=b, side=side, X=xlab, outcome=yk, mediator='ALL six jointly', n=n, total=pt[0], total_lo=np.percentile(BS[:, 0], 2.5),
                               total_hi=np.percentile(BS[:, 0], 97.5), direct=pt[1], a=np.nan, b=np.nan, indirect=tpt, ind_lo=np.percentile(ti, 2.5),
                               ind_hi=np.percentile(ti, 97.5), p_ind=2 * min((ti <= 0).mean(), (ti >= 0).mean()), prop_med=tpt / pt[0] if abs(pt[0]) > 1e-9 else np.nan,
                               prop_lo=np.nanpercentile(ti / BS[:, 0], 2.5), prop_hi=np.nanpercentile(ti / BS[:, 0], 97.5)))
        print('D', b, side, flush=True)
MD = pd.DataFrame(MD); MD['q'] = np.nan
for key, g in MD.groupby(['bench', 'side']): MD.loc[g.index, 'q'] = bh(g.p_ind.values)
MD.to_csv(O / 'stats_D_mediation.csv', index=False)

# ------------------------------------------------------------------ E misses (per reference file, within run)
P = pd.concat([pd.read_csv(O / f'perfile_misses_{b}.csv') for b in BENCHES], ignore_index=True)
P['log_lines'] = lg(P.lines.clip(lower=1)); P['imp_c'] = P.imp_hops.clip(upper=7); P['not_in_r0'] = 1 - P.in_r0
E = []
for b in BENCHES:
    # PRIMARY: files that exist at the base commit (a reference NEW file cannot be opened before the first edit, so
    # 'missed' is true by construction for it); secondary: all files with a new-file indicator as extra covariate
    for subset in ('existing files, all seeds', 'existing files, seed is a reference file', 'all files (+new-file covariate)'):
        p = P[P.bench == b]
        if subset.startswith('existing'): p = p[p.new_file == 0]
        if 'seed is a reference' in subset: p = p[p.seed_in_gold == 1]
        extra = ['new_file'] if subset.startswith('all files') else []
        for out in ('missed', 'never', 'not_in_r0'):
            for f, lab in (('dir_dist', 'dir distance from seed (+1 hop)'), ('same_dir', 'same directory as seed'),
                           ('same_mod', 'same level-2 module as seed'), ('imp_c', 'import hops from seed (+1; 7 = unconnected)')):
                M = p[[out, f, 'log_lines', 'run'] + extra].dropna()
                inf = M.groupby('run')[out].transform(lambda s: s.nunique() > 1)
                Mi = M[inf.astype(bool)]
                rec = dict(bench=b, subset=subset, outcome=out, feature=lab, n_files=len(M), n_inf_files=len(Mi), n_inf_runs=Mi.run.nunique(),
                           rate=M[out].mean())
                try:
                    if Mi[f].nunique() < 2 or Mi.run.nunique() < 3: raise ValueError('no variation / <3 informative runs')
                    fit = ConditionalLogit(Mi[out], Mi[[f, 'log_lines'] + [e for e in extra if Mi[e].nunique() > 1]], groups=Mi.run).fit(disp=0)
                    bb, se = fit.params[f], fit.bse[f]
                    rec.update(OR=math.exp(bb), lo=math.exp(bb - 1.96 * se), hi=math.exp(bb + 1.96 * se), p=fit.pvalues[f])
                except Exception as e:
                    rec.update(OR=np.nan, lo=np.nan, hi=np.nan, p=np.nan, err=str(e)[:60])
                E.append(rec)
E = pd.DataFrame(E); E['q'] = np.nan
for key, g in E.groupby(['bench', 'subset']): E.loc[g.index, 'q'] = bh(g.p.values)
E.to_csv(O / 'stats_E_misses.csv', index=False)
# descriptive miss rates by distance band
NEWSHARE = P.groupby('bench').new_file.mean().round(2).to_dict()
P = P[P.new_file == 0].copy()  # descriptive tables: existing files only
P['band'] = pd.cut(P.dir_dist, [-0.5, 0.5, 2.5, 4.5, 99], labels=['same dir', '1-2 hops', '3-4 hops', '5+ hops'])
P['iband'] = pd.cut(P.imp_c, [-0.5, 1.5, 2.5, 6.5, 7.5], labels=['1 hop', '2 hops', '3-6 hops', 'unconnected'])
EDESC = P.groupby(['bench', 'band'], observed=True).agg(files=('missed', 'size'), missed=('missed', 'mean'), never=('never', 'mean'), not_in_r0=('not_in_r0', 'mean')).round(2)
EDESCI = P.dropna(subset=['imp_c']).groupby(['bench', 'iband'], observed=True).agg(files=('missed', 'size'), missed=('missed', 'mean'), never=('never', 'mean'), not_in_r0=('not_in_r0', 'mean')).round(2)

# ------------------------------------------------------------------ tables.md
def f2(x, k=2): return '' if pd.isna(x) else f'{x:.{k}f}'
T = []
w = T.append
def md(df):
    df = df.reset_index(); cols = [str(c) for c in df.columns]
    lines = ['| ' + ' | '.join(cols) + ' |', '|' + '---|' * len(cols)]
    for row in df.itertuples(index=False): lines.append('| ' + ' | '.join(str(x) for x in row) + ' |')
    return '\n'.join(lines)
w('## Descriptives and collinearity (Spearman)\n')
w('| bench | side | n | single-file share | rho(lines,files) | rho(lines,meandist) | rho(files,meandist) | n with import dist | rho(files,imphops) | rho(meandist,imphops) |')
w('|---|---|---|---|---|---|---|---|---|---|')
for r in COL.itertuples(): w(f'| {r.bench} | {r.side} | {r.n} | {r.single_file_share:.2f} | {r.rho_L_N:.2f} | {r.rho_L_D:.2f} | {r.rho_N_D:.2f} | {r.n_imp} | {f2(r.rho_N_imp)} | {f2(r.rho_D_imp)} |')
w('')
w('Medians per benchmark:\n')
desc = D.groupby('bench')[['a0_files', 'a0_units', 'a0_dirs', 'a0_mods', 'a0_dist_mean', 'a0_dist_max', 'a0_imp_mean', 'g_files', 'g_units', 'g_dirs', 'g_dist_mean', 'g_imp_mean', 'tool_calls', 'n_search', 'files_read', 'cost_r0']].median().round(2)
w(md(desc.T)); w('')
w('Agent round-0 diff vs reference: share of runs with the same number of files AND the same mean directory distance (proxy for '
  'an identical file set): ' + ', '.join(f'{b} {(D[D.bench == b].a0_files.eq(D[D.bench == b].g_files) & np.isclose(D[D.bench == b].a0_dist_mean, D[D.bench == b].g_dist_mean)).mean():.2f}' for b in BENCHES)
  + '; Spearman(agent files, reference files): ' + ', '.join(f'{b} {D[D.bench == b][["a0_files", "g_files"]].corr("spearman").iloc[0, 1]:.2f}' for b in BENCHES) + '\n')

def c1_table(side, outcome, control_num='lines', control_dist='lines'):
    w(f'\n### C1. Spearman partial correlation with {outcome} (side: {side}; number controls: {control_num}; distance controls: {control_dist})\n')
    w('| measure | kind | ' + ' | '.join(f'{b}: r [95% CI] q' for b in BENCHES) + ' |'); w('|---|---|' + '---|' * len(BENCHES))
    for kind, labs in (('number', NUM), ('distance', DIST)):
        for lab in labs:
            cells = []
            for ctrl in ((control_num,) if kind == 'number' else (control_dist,)):
                for b in BENCHES:
                    r = C1[(C1.bench == b) & (C1.side == side) & (C1.outcome == outcome) & (C1.measure == lab) & (C1.control == ctrl)]
                    if not len(r) or pd.isna(r.r.iloc[0]): cells.append('n/a'); continue
                    r = r.iloc[0]; cells.append(f'{r.r:+.2f} [{r.lo:+.2f},{r.hi:+.2f}] q={r.q:.3f}{"*" if r.q < .05 else ""}')
            w(f'| {lab} | {kind} ctrl {control_num if kind == "number" else control_dist} | ' + ' | '.join(cells) + ' |')
for side in ('agent r0', 'reference'):
    for oc in Y:
        c1_table(side, oc, 'lines', 'lines')
    for oc in ('tool_calls', 'cost_r0'):
        c1_table(side, oc, 'lines+mean dist', 'lines+files')
w('\n### C1 robustness: distance measures in multi-file runs only (>= 2 changed files), controls lines + files; raw p (not in the BH family)\n')
w('| side | outcome | measure | ' + ' | '.join(f'{b}: n, r [95% CI], p' for b in BENCHES) + ' |'); w('|---|---|---|' + '---|' * len(BENCHES))
RB = C1[C1.control.str.contains('only')]
for (side, oc, ms), g in RB.groupby(['side', 'outcome', 'measure'], sort=False):
    cells = []
    for b in BENCHES:
        r = g[g.bench == b]
        cells.append('n/a' if not len(r) or pd.isna(r.r.iloc[0]) else f'n={r.n.iloc[0]}, {r.r.iloc[0]:+.2f} [{r.lo.iloc[0]:+.2f},{r.hi.iloc[0]:+.2f}], p={r.p.iloc[0]:.3f}')
    w(f'| {side} | {oc} | {ms} | ' + ' | '.join(cells) + ' |')
w('\nn per cell: FeatureBench 21, SWE-bench Pro 61, DeepSWE 50 (import hops: FeatureBench 21, DeepSWE ' +
  str(int(D[(D.bench == 'deepswe')].g_imp_mean.notna().sum())) + '). Minimal detectable |partial r| (80% power, alpha .05, 1 covariate): ' +
  ', '.join(f'n={n}: {mdr(n, 1):.2f}' for n in (21, 61, 50)) + '; BH q within benchmark x side.\n')

w('\n## C2. Standardised OLS of log effort on log lines + log files + mean dir distance (bootstrap 95% CI, 2000)\n')
for mname in [m[0] for m in MODELS]:
    w(f'\n### model {mname}\n')
    w('| bench | side | outcome | n | R2 | ' + ' | '.join(['term1', 'term2', 'term3']) + ' | max VIF |'); w('|---|---|---|---|---|---|---|---|---|')
    for (b, side, oc), g in C2[C2.model == mname].groupby(['bench', 'side', 'outcome'], sort=False):
        cells = [f'{r.term} {r.beta:+.2f} [{r.lo:+.2f},{r.hi:+.2f}]{"*" if r.q < .05 else ""}' for r in g.itertuples()]
        w(f'| {b} | {side} | {oc} | {g.n.iloc[0]} | {g.R2.iloc[0]:.2f} | ' + ' | '.join(cells) + f' | {g.vif.max():.1f} |')
w('\n(* = BH q < .05 within benchmark x side, bootstrap p)\n')

w('\n## C3. Commonality / dominance (R2 units; bootstrap 95% CI)\n')
for mname, cols, names in MODELS:
    w(f'\n### model {mname}\n')
    w('| bench | side | outcome | n | R2 | ' + ' | '.join(f'unique {nm}' for nm in names) + ' | shared (all overlap) | ' + ' | '.join(f'dominance {nm}' for nm in names) + ' |')
    w('|---|---|---|---|---|' + '---|' * (2 * len(names) + 1))
    for r in C3[C3.model == mname].to_dict('records'):
        cells = [f'{r["unique_" + nm]:.3f} [{r["unique_" + nm + "_lo"]:.3f},{r["unique_" + nm + "_hi"]:.3f}]' for nm in names]
        doms = [f'{r["dom_" + nm]:.3f} [{r["dom_" + nm + "_lo"]:.3f},{r["dom_" + nm + "_hi"]:.3f}]' for nm in names]
        w(f'| {r["bench"]} | {r["side"]} | {r["outcome"]} | {r["n"]} | {r["R2"]:.2f} | ' + ' | '.join(cells) + f' | {r["shared"]:.3f} | ' + ' | '.join(doms) + ' |')

w('\n## D. Mediation (observational; standardised; covariates: log lines + the other location measure; bootstrap 5000)\n')
for side in ('agent r0', 'reference'):
    for oc in ('cost_r0', 'tool_calls'):
        w(f'\n### side {side}, outcome {oc}\n')
        w('| bench | X | mediator | n | total c [CI] | a | b | indirect ab [CI] | q | prop. mediated [CI] |'); w('|---|---|---|---|---|---|---|---|---|---|')
        for r in MD[(MD.side == side) & (MD.outcome == oc)].itertuples():
            w(f'| {r.bench} | {r.X} | {r.mediator} | {r.n} | {r.total:+.2f} [{r.total_lo:+.2f},{r.total_hi:+.2f}] | {f2(r.a)} | {f2(r.b)} | {r.indirect:+.3f} [{r.ind_lo:+.3f},{r.ind_hi:+.3f}] | {r.q:.3f}{"*" if r.q < .05 else ""} | {f2(r.prop_med)} [{f2(r.prop_lo)},{f2(r.prop_hi)}] |')

w('\n## E. Which reference files are missed? Conditional logit within run (strata = run), control log lines of the file\'s reference change\n')
w('Outcomes: missed = not opened/edited before the agent\'s first edit (late or never); never = not touched in round 0; not_in_r0 = not in the round-0 diff. Seed = agent\'s first edited production file. '
  f'Share of reference files that are NEW files (excluded from the primary subsets and from the descriptive tables): {NEWSHARE}.\n')
w('| bench | seeds | outcome | feature | files (informative / runs) | base rate | OR [95% CI] | p | q |'); w('|---|---|---|---|---|---|---|---|---|')
for r in E.itertuples():
    w(f'| {r.bench} | {r.subset} | {r.outcome} | {r.feature} | {r.n_files} ({r.n_inf_files}/{r.n_inf_runs}) | {r.rate:.2f} | {f2(r.OR)} [{f2(r.lo)},{f2(r.hi)}] | {f2(r.p, 3)} | {f2(r.q, 3)}{"*" if (not pd.isna(r.q)) and r.q < .05 else ""} |')
w('\nMiss rates by directory distance from the seed:\n'); w(md(EDESC))
w('\nMiss rates by import hops from the seed (FeatureBench; DeepSWE python/go/ts/js):\n'); w(md(EDESCI))
(O / 'tables.md').write_text('\n'.join(T) + '\n')
print('written', O / 'tables.md')
