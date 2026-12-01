#!/usr/bin/env python3
"""extra.py -- follow-ups to analysis.py:
(a) FB-specific distance slope in a FULLY interacted pooled model (bench-specific intercepts and slopes for lines, files),
    with and without distance x repo covariates;
(b) per-hop miss odds by language (Go import graph = same-package cliques) and benchmark;
(c) per-reference-file prompt symbol cue: the file (at base) defines a 'specific' prompt identifier (prompt_ids.csv) ->
    does it predict being found before the first edit, and does it change the hop ORs? (FB, SWE-Pro, DS)."""
import math, warnings
from common import *
from statsmodels.discrete.conditional_models import ConditionalLogit
warnings.filterwarnings('ignore')
rng = np.random.default_rng(99)
BEN = ['featurebench', 'swebench_pro', 'deepswe']; AB = {'featurebench': 'FB', 'swebench_pro': 'SWE-Pro', 'deepswe': 'DS'}
D = pd.read_csv(O / 'runs_repos_merged.csv')
LOG = []
def say(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); LOG.append(s)
def sexp(v): return float(np.exp(np.clip(v, -50, 50)))
def fit_ols(Xm, y):
    Xc = np.column_stack([np.ones(len(y)), Xm]); return np.linalg.lstsq(Xc, y, rcond=None)[0][1:]

# (a) fully interacted
def full_int(d, zc):
    cols = []
    ds = d.dist - d.groupby('bench').dist.transform('mean')
    cols.append(ds.values * (d.bench == 'featurebench').values); cols.append(ds.values)
    for b in BEN:
        m = (d.bench == b).values.astype(float)
        if b != BEN[0]: cols.append(m)
        cols += [d.L.values * m, d.N.values * m]
    for z in zc:
        zz = ((d[z] - d[z].mean()) / d[z].std()).values; cols += [zz, ds.values * zz]
    return fit_ols(np.column_stack(cols), d.y.values)[0]
R = []
for lab, zc in (('none', []), ('depth', ['depth_mean']), ('LOC', ['log_loc']), ('mean shortest path', ['g_mean_sp']), ('depth+LOC', ['depth_mean', 'log_loc']),
                ('prompt pointing', ['ref_pointed_any_share']), ('seed import hops', ['seed_imp_mean'])):
    d = D.dropna(subset=['depth_mean', 'log_loc'] + zc).reset_index(drop=True); est = full_int(d, zc); bs = []
    idx = [np.where(d.bench == b)[0] for b in BEN]
    for _ in range(2000):
        s = np.concatenate([i[rng.integers(0, len(i), len(i))] for i in idx]); bs.append(full_int(d.iloc[s].reset_index(drop=True), zc))
    R.append(dict(moderators=lab, n=len(d), FB_minus_others_dist_slope=est, lo=np.percentile(bs, 2.5), hi=np.percentile(bs, 97.5),
                  p_boot=2 * min((np.array(bs) <= 0).mean(), (np.array(bs) >= 0).mean())))
R = pd.DataFrame(R); R.to_csv(O / 'x_distance_FB_fullint.csv', index=False)
say('(a) FB minus SWE-Pro/DS distance slope, fully interacted (log10 tool calls per dir hop)\n' + R.round(3).to_string())

# (c) per-file symbol cue
M = fix_lang(pd.read_csv(O / 'run_meta.csv').merge(pd.read_csv(AD / 'runs_locdist.csv')[['run', 'lang']], on='run'))
IDS = pd.read_csv(O / 'prompt_ids.csv').fillna('')
spec = {r.run: {t.split('.')[-1] for t in r.specific.split(';') if t} for r in IDS.itertuples()}
from start_points_defs import defs_of
P = pd.concat([pd.read_csv(AD / f'perfile_misses_{b}.csv') for b in BEN], ignore_index=True)
IH = pd.read_csv(O / 'perfile_imphops.csv')
P = P.merge(IH[['run', 'file', 'imp_hops_recomputed']], on=['run', 'file'], how='left')
P['imp_c'] = P.imp_hops.fillna(P.imp_hops_recomputed).clip(upper=7); P['log_lines'] = np.log10(P.lines.clip(lower=1))
P = P.merge(M[['run', 'repo', 'base_commit', 'lang']], on='run')
sym = []
for (repo, sha, bench, lang), g in P.groupby(['repo', 'base_commit', 'bench', 'lang']):
    gd = gitdir_for(bench, repo); files = sorted(set(g.file))
    cont, _ = cat_files(gd, sha, files)
    for r in g.itertuples():
        t = cont.get(r.file); sym.append((r.run, r.file, int(bool(t) and bool(defs_of(t, lang) & spec.get(r.run, set())))))
S = pd.DataFrame(sym, columns=['run', 'file', 'sym_cue']); P = P.merge(S, on=['run', 'file'])
P.to_csv(O / 'perfile_with_cues.csv', index=False)
Pe = P[P.new_file == 0].copy(); Pe['not_in_r0'] = 1 - Pe.in_r0
say('\nper-file symbol cue rate (existing reference files):', Pe.groupby('bench').sym_cue.mean().round(3).to_dict())
def clogit(df, out, feats):
    Mx = df[[out, 'run'] + feats].dropna()
    inf = Mx.groupby('run')[out].transform(lambda s: s.nunique() > 1).astype(bool); Mi = Mx[inf]
    feats = [f for f in feats if Mi[f].nunique() > 1]
    if Mi.run.nunique() < 3: return None, Mi, feats
    return ConditionalLogit(Mi[out], Mi[feats], groups=Mi.run).fit(disp=0), Mi, feats
E = []
for b in BEN:
    p = Pe[Pe.bench == b]
    for out in ('missed', 'not_in_r0'):
        for f in ('dir_dist', 'imp_c'):
            for lab, feats in (('baseline', [f, 'log_lines']), ('+ symbol cue', [f, 'log_lines', 'sym_cue'])):
                fit, Mi, fs = clogit(p, out, feats)
                if fit is None: continue
                for t in fs:
                    if t == 'log_lines': continue
                    bb, se = fit.params[t], fit.bse[t]
                    E.append(dict(bench=AB[b], outcome=out, feature=f, model=lab, term=t, n_files=len(Mi), runs=Mi.run.nunique(),
                                  cue_rate=(Mi.sym_cue.mean() if 'sym_cue' in Mi else np.nan), OR=sexp(bb), lo=sexp(bb - 1.96 * se), hi=sexp(bb + 1.96 * se), p=fit.pvalues[t]))
E = pd.DataFrame(E); E.to_csv(O / 'x_miss_symbol_cue.csv', index=False); say('\n(c) symbol cue models\n' + E.round(3).to_string())
# descriptive: missed rate by cue
say(Pe.groupby(['bench', 'sym_cue']).agg(files=('missed', 'size'), missed=('missed', 'mean'), not_in_r0=('not_in_r0', 'mean')).round(3).to_string())

# (b) language: import-hop OR for Go vs non-Go, pooled with benchmark interactions
L2 = []
Pe['go'] = (Pe.lang == 'go').astype(float)
for f in ('imp_c', 'dir_dist'):
    q = Pe.dropna(subset=[f]).copy()
    q['fxSWE'] = q[f] * (q.bench == 'swebench_pro'); q['fxDS'] = q[f] * (q.bench == 'deepswe'); q['fxGo'] = q[f] * q.go
    for lab, feats in (('bench only', [f, 'log_lines', 'fxSWE', 'fxDS']), ('bench + Go', [f, 'log_lines', 'fxSWE', 'fxDS', 'fxGo'])):
        fit, Mi, fs = clogit(q, 'missed', feats)
        r = dict(feature=f, model=lab, n_files=len(Mi), runs=Mi.run.nunique())
        for t in fs:
            if t == 'log_lines': continue
            r[t] = f'{sexp(fit.params[t]):.2f} [{sexp(fit.params[t] - 1.96 * fit.bse[t]):.2f}, {sexp(fit.params[t] + 1.96 * fit.bse[t]):.2f}] p={fit.pvalues[t]:.3f}'
        L2.append(r)
    # per bench x language
    for (b, lg_), g in q.groupby(['bench', 'lang']):
        fit, Mi, fs = clogit(g, 'missed', [f, 'log_lines'])
        if fit is None or f not in fit.params: continue
        L2.append(dict(feature=f, model=f'{AB[b]} {lg_} only', n_files=len(Mi), runs=Mi.run.nunique(),
                       **{f: f'{sexp(fit.params[f]):.2f} [{sexp(fit.params[f] - 1.96 * fit.bse[f]):.2f}, {sexp(fit.params[f] + 1.96 * fit.bse[f]):.2f}] p={fit.pvalues[f]:.3f}'}))
L2 = pd.DataFrame(L2); L2.to_csv(O / 'x_miss_language.csv', index=False); say('\n(b) language\n' + L2.to_string())
# DS: seed not a reference file
d = D.copy()
say('\nDS seed is reference:', d[d.bench == 'deepswe'].seed_is_ref.mean().round(2), '| r0 diff = reference file set proxy (a0_files==g_files):',
    d.groupby('bench').apply(lambda g: (g.a0_files == g.g_files).mean()).round(2).to_dict())
(O / 'x_log.txt').write_text('\n'.join(LOG) + '\n')
