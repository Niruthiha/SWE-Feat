#!/usr/bin/env python3
"""analysis.py -- Steps 2-4 summaries and the exploratory link models.
Inputs: ../ana_dist/runs_locdist.csv, perfile_misses_<bench>.csv; xb_runs_merged.csv (nav_*); prompt_cues.csv;
run_meta.csv, repo_metrics.csv, run_repo_metrics.csv, perfile_imphops.csv, start_points.csv, fb_masking_perfile.csv.
Outputs: a_*.csv and a_log.txt. Benchmarks are described separately; pooling only in the step-4 interaction models (benchmark FE)."""
import math, warnings
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats
from statsmodels.discrete.conditional_models import ConditionalLogit
warnings.filterwarnings('ignore')
O = Path(__file__).resolve().parent; AD = O.parent / 'ana_dist'; A = Path.home() / 'features/xb_analysis'
rng = np.random.default_rng(20261202)
BEN = ['featurebench', 'swebench_pro', 'deepswe']; AB = {'featurebench': 'FB', 'swebench_pro': 'SWE-Pro', 'deepswe': 'DS'}
LOG = []
def say(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); LOG.append(s)
lg = lambda s, c=0: np.log10(s.astype(float) + c)

D = pd.read_csv(AD / 'runs_locdist.csv')
D = D.merge(pd.read_csv(O / 'run_meta.csv')[['run', 'repo', 'base_commit', 'iid', 'prompt']], on='run')
X = pd.read_csv(A / 'xb_runs_merged.csv')
NAV = [c for c in X.columns if c.startswith('nav_')]
D = D.merge(X[['run'] + NAV], on='run')
RM = pd.read_csv(O / 'repo_metrics.csv'); RR = pd.read_csv(O / 'run_repo_metrics.csv'); SP = pd.read_csv(O / 'start_points.csv')
D = D.merge(RM.drop(columns=['runs', 'lang', 'bench']), on=['repo', 'base_commit'], how='left')
D = D.merge(RR.drop(columns=['bench', 'repo', 'base_commit', 'ref_files']), on='run', how='left')
D = D.merge(SP.drop(columns=['bench', 'task', 'seed']), on='run', how='left', suffixes=('', '_sp'))
PC = pd.read_csv(A / 'prompt_cues.csv')
PC['cue_files_named_share'] = PC.files_named / PC.gold_files.clip(lower=1)
PC['cue_defined_named_share'] = PC.defined_named / PC.funcs_defined.replace(0, np.nan)
D = D.merge(PC[['bench', 'task', 'cue_files_named_share', 'cue_defined_named_share', 'files_named', 'defined_named']], on=['bench', 'task'], how='left')
assert len(D) == 132, len(D)
D['B'] = D.bench.map(AB)

# ---------------------------------------------------------------- per-run distance from seed to the other reference files
P = pd.concat([pd.read_csv(AD / f'perfile_misses_{b}.csv') for b in BEN], ignore_index=True)
IH = pd.read_csv(O / 'perfile_imphops.csv')
P = P.merge(IH[['run', 'file', 'imp_hops_recomputed']], on=['run', 'file'], how='left')
P['imp_any'] = P.imp_hops.fillna(P.imp_hops_recomputed)  # FB/DS: build_locdist values; SWE-Pro: recomputed here
P['imp_c'] = P.imp_any.clip(upper=7); P['log_lines'] = lg(P.lines.clip(lower=1))
prom = {r.run: Path(r.prompt).read_text(errors='replace') for r in D.itertuples()}
P['named'] = [int(f in prom[r] or ('/' in f and Path(f).name in prom[r] and len(Path(f).name) > 6)) for r, f in zip(P.run, P.file)]
FBM = pd.read_csv(O / 'fb_masking_perfile.csv')
P = P.merge(FBM[['run', 'file', 'disc_any', 'disc_import', 'disc_self']], on=['run', 'file'], how='left')
Pe = P[P.new_file == 0]
agg = Pe.groupby('run').agg(seed_dir_mean=('dir_dist', 'mean'), seed_imp_mean=('imp_c', 'mean'), seed_1hop_share=('imp_c', lambda s: (s <= 1).mean() if s.notna().any() else np.nan))
D = D.merge(agg, on='run', how='left')

# ---------------------------------------------------------------- helpers
def sexp(v): return float(np.exp(np.clip(v, -50, 50)))
def bmean(v, nb=2000):
    v = np.asarray(v, float); v = v[~np.isnan(v)]
    if len(v) < 2: return (np.nan, np.nan, np.nan, len(v))
    bs = [v[rng.integers(0, len(v), len(v))].mean() for _ in range(nb)]
    return v.mean(), np.percentile(bs, 2.5), np.percentile(bs, 97.5), len(v)
def describe(cols, labels, fname, by='run'):
    rows = []
    for c, lab in zip(cols, labels):
        rec = dict(measure=lab)
        groups = []
        for b in BEN:
            v = D[D.bench == b][c].astype(float)
            m, lo, hi, n = bmean(v)
            rec[AB[b]] = f'{m:.2f} [{lo:.2f}, {hi:.2f}] (med {np.nanmedian(v):.2f}, n={n})' if n else 'n/a'
            groups.append(v.dropna().values)
        ok = [g for g in groups if len(g) >= 3]
        rec['KW_p'] = stats.kruskal(*ok).pvalue if len(ok) >= 2 and np.concatenate(ok).std() > 0 else np.nan
        rows.append(rec)
    T = pd.DataFrame(rows); T.to_csv(O / fname, index=False); return T

# ---------------------------------------------------------------- Step 2 tables
D['log_loc'] = lg(D.src_loc.clip(lower=1)); D['log_src_files'] = lg(D.src_files.clip(lower=1)); D['log_density'] = lg(D.g_density)
T2 = describe(['src_files', 'anycode_files', 'src_loc', 'depth_mean', 'depth_max', 'files_per_dir_mean', 'src_dirs', 'mod2_units', 'manifest_roots',
               'g_nodes', 'g_density', 'g_mean_degree', 'g_mean_sp', 'g_lcc_share', 'ref_pairs_1hop_share', 'ref_files_with_1hop_neighbour_share',
               'ref_pairs_unconnected_share', 'ref_mean_degree', 'ref_depth_mean', 'ref_dir_size_mean'],
              ['task-language production source files', 'all-language production code files', 'production LOC (task language, non-blank)',
               'directory depth, mean', 'directory depth, max', 'files per directory, mean', 'directories holding source files (package units)',
               'level-2 modules', 'manifest roots (package.json / Cargo.toml / go.mod / pyproject)', 'import graph nodes', 'import graph density',
               'import graph mean degree', 'import graph mean shortest path', 'largest component share',
               'reference pairs within 1 import hop', 'reference files with another reference file within 1 hop',
               'reference pairs not connected (<=6 hops)', 'mean import degree of reference files', 'reference files: dir depth', 'reference files: files in their dir'],
              'a2_repo_by_bench.csv')
say('\nSTEP 2 (run-weighted: each run = its repo at its base commit)\n' + T2.to_string())
# one row per repo (median over the repo's commits)
RT = D.groupby(['B', 'repo']).agg(runs=('run', 'size'), lang=('lang', lambda s: '/'.join(sorted(set(s)))), src_files=('src_files', 'median'),
                                  src_loc=('src_loc', 'median'), depth_mean=('depth_mean', 'median'), depth_max=('depth_max', 'median'),
                                  files_per_dir=('files_per_dir_mean', 'median'), src_dirs=('src_dirs', 'median'), g_density=('g_density', 'median'),
                                  g_mean_degree=('g_mean_degree', 'median'), g_mean_sp=('g_mean_sp', 'median')).reset_index()
RT.to_csv(O / 'a2_per_repo.csv', index=False)
# language composition and Go same-package cliques caveat: density by language
LD = D.groupby(['B', 'lang']).agg(runs=('run', 'size'), density=('g_density', 'median'), mean_degree=('g_mean_degree', 'median'), mean_sp=('g_mean_sp', 'median'),
                                  depth=('depth_mean', 'median'), loc=('src_loc', 'median')).reset_index()
LD.to_csv(O / 'a2_by_language.csv', index=False); say(LD.round(4).to_string())

# ---------------------------------------------------------------- Step 3 tables
D['log_prompt_chars'] = lg(D.prompt_chars)
for c in ('fo_is_ref', 'fo_named', 'fpo_is_ref', 'seed_is_ref', 'seed_named', 'seed_sym', 'pre_edit_error_any', 'pre_edit_error_mentions_ref'):
    D[c] = D[c].astype(float)
T3 = describe(['prompt_chars', 'prompt_words', 'prompt_code_spans', 'prompt_ids', 'prompt_ids_defined', 'prompt_ids_specific', 'prompt_ids_defined_in_ref',
               'prompt_paths_in_repo', 'ref_named_by_path_share', 'ref_pointed_by_symbol_share', 'ref_pointed_any_share',
               'cue_files_named_share', 'cue_defined_named_share',
               'fb_disc_any_share', 'fb_disc_import_share', 'fb_disc_self_share',
               'fo_is_ref', 'fo_named', 'fpo_is_ref', 'first_open_call', 'seed_is_ref', 'seed_named', 'seed_sym',
               'seed_dir_mean', 'seed_imp_mean', 'seed_1hop_share', 'pre_edit_error_any', 'pre_edit_error_mentions_ref'] + NAV,
              ['prompt length, chars', 'prompt length, words', 'backticked code spans', 'code-like identifiers in prompt', '... defined in production code',
               '... specific (defined in <=3 files)', '... defined in a reference file', 'path tokens that resolve in the repo',
               'share of reference files named by path', 'share of reference files defining a specific prompt identifier', 'share of reference files pointed to (path or symbol)',
               'prompt_cues.csv: gold files named / gold files', 'prompt_cues.csv: gold-defined functions named / defined',
               'FB: share of reference files with a masking signal (any)', 'FB: ... via dangling imports in other files', 'FB: ... via undefined names / __all__ in the file',
               'first opened file is a reference file', 'first opened file is named by the prompt', 'first opened production file is a reference file',
               'tool-call index of the first open', 'first edited file (seed) is a reference file', 'seed named by the prompt', 'seed defines a specific prompt identifier',
               'seed -> other reference files: mean dir distance', 'seed -> other reference files: mean import hops (cap 6, 7 = none)',
               'seed -> other reference files: share within 1 import hop', 'import/name error seen before first edit', '... mentioning a reference file']
              + ['nav: ' + c[4:] for c in NAV], 'a3_start_by_bench.csv')
say('\nSTEP 3\n' + T3.to_string())
# FB masking: per reference file, discoverable vs found before the first edit
F = P[(P.bench == 'featurebench') & (P.new_file == 0)].dropna(subset=['disc_any'])
say('\nFB per-file: discoverable', F.disc_any.mean().round(3), 'missed rate | disc=1:', F[F.disc_any == 1].missed.mean().round(3), '| disc=0:', F[F.disc_any == 0].missed.mean().round(3), 'n', len(F))
# nav source per benchmark as gold-file-weighted shares
NW = D.groupby('B').apply(lambda g: pd.Series({c[4:]: np.average(g[c], weights=g.g_files.clip(lower=1)) for c in NAV})).round(3)
NW.to_csv(O / 'a3_nav_weighted.csv'); say('\nnav shares weighted by reference files\n' + NW.to_string())

# ---------------------------------------------------------------- Step 4a: does the places -> tool calls slope vary with Z?
D['y'] = lg(D.tool_calls.clip(lower=1)); D['x'] = lg(D.a0_units.clip(lower=1)); D['L'] = lg(D.a0_lines.clip(lower=1)); D['N'] = lg(D.a0_files.clip(lower=1))
D['dist'] = D.a0_dist_mean
ZS = {'log production LOC': 'log_loc', 'log production source files': 'log_src_files', 'dir depth (mean)': 'depth_mean', 'files per directory': 'files_per_dir_mean',
      'log import-graph density': 'log_density', 'import-graph mean shortest path': 'g_mean_sp', 'reference pairs within 1 import hop': 'ref_pairs_1hop_share',
      'prompt: share of reference files pointed to': 'ref_pointed_any_share', 'log prompt length': 'log_prompt_chars',
      'seed -> reference files, mean import hops': 'seed_imp_mean', 'nav: found by following code': 'nav_following_code', 'nav: found by search': 'nav_search'}
def fit_ols(Xm, y):
    Xc = np.column_stack([np.ones(len(y)), Xm]); b, *_ = np.linalg.lstsq(Xc, y, rcond=None); return b[1:]
def design(d, z, spec, slope_var='x', controls=('L', 'dist')):
    bdum = np.column_stack([(d.bench == b).astype(float) for b in BEN[1:]])
    # centre slope variable and Z within benchmark? centre slope var within benchmark (so main effects are within-bench), Z overall standardised
    xs = d[slope_var] - d.groupby('bench')[slope_var].transform('mean')
    zz = (d[z] - d[z].mean()) / d[z].std()
    cols = [xs.values, zz.values, (xs * zz).values] + [d[c].values for c in controls] + [bdum[:, j] for j in range(bdum.shape[1])]
    if spec == 'bench slopes':
        for b in BEN[1:]: cols.append((xs * (d.bench == b)).values)
    return np.column_stack(cols), d.y.values
I4 = []
for lab, z in ZS.items():
    d = D.dropna(subset=[z, 'y', 'x', 'L', 'dist']).reset_index(drop=True)
    for spec in ('bench intercepts', 'bench slopes'):
        Xm, y = design(d, z, spec); est = fit_ols(Xm, y)[2]
        bs = []
        idx = [np.where(d.bench == b)[0] for b in BEN]
        for _ in range(2000):
            s = np.concatenate([i[rng.integers(0, len(i), len(i))] for i in idx]); ds = d.iloc[s].reset_index(drop=True)
            if ds[z].std() == 0: continue
            Xb, yb = design(ds, z, spec); bs.append(fit_ols(Xb, yb)[2])
        bs = np.array(bs)
        # slope of x per benchmark for reference
        I4.append(dict(Z=lab, spec=spec, n=len(d), interaction=est, lo=np.percentile(bs, 2.5), hi=np.percentile(bs, 97.5),
                       p_boot=2 * min((bs <= 0).mean(), (bs >= 0).mean()), slope_x_mean=fit_ols(Xm, y)[0]))
I4 = pd.DataFrame(I4)
def bh(p):
    p = np.asarray(p, float); o = np.argsort(p); m = len(p); q = np.empty(m); cur = 1.0
    for i in range(m - 1, -1, -1): cur = min(cur, p[o[i]] * m / (i + 1)); q[o[i]] = cur
    return q
for s in I4.spec.unique(): I4.loc[I4.spec == s, 'q'] = bh(I4[I4.spec == s].p_boot.values)
I4.to_csv(O / 'a4_slope_moderation.csv', index=False); say('\nSTEP 4a places x Z (outcome log tool calls; slope per 1 SD of Z; units log10)\n' + I4.round(3).to_string())
# within FB only: masking discoverability as moderator
d = D[D.bench == 'featurebench'].copy()
def fbmod(d, zc):
    xs = d.x - d.x.mean(); zz = (d[zc] - d[zc].mean()) / d[zc].std()
    Xm = np.column_stack([xs, zz, xs * zz, d.L, d.dist]); return fit_ols(Xm, d.y.values)[2]
FBI = []
for zc in ('fb_disc_any_share', 'fb_disc_import_share', 'fb_disc_self_share'):
    est = fbmod(d, zc); bs = []
    for _ in range(2000):
        s = d.iloc[rng.integers(0, len(d), len(d))]
        if s[zc].std() == 0: continue
        bs.append(fbmod(s, zc))
    FBI.append(dict(Z=zc, n=len(d), interaction=est, lo=np.percentile(bs, 2.5), hi=np.percentile(bs, 97.5), p_boot=2 * min((np.array(bs) <= 0).mean(), (np.array(bs) >= 0).mean())))
    say('FB-only places x', zc, round(est, 3), np.round(np.percentile(bs, [2.5, 97.5]), 3))
pd.DataFrame(FBI).to_csv(O / 'a4_fb_masking_moderation.csv', index=False)

# ---------------------------------------------------------------- Step 4b: the FB-only distance effect
def beta_dist_model(d, extra=None, fe=False):
    cols = ['L', 'N', 'dist'] + (extra or [])
    M = d[cols + ['y']].astype(float)
    if fe: M = M - M.groupby(d.repo.values).transform('mean')
    Z = (M[cols] - M[cols].mean()) / M[cols].std().replace(0, 1); y = (M.y - M.y.mean()) / M.y.std()
    return fit_ols(Z.values, y.values)[2]
B4 = []
for b in BEN:
    d = D[D.bench == b].dropna(subset=['depth_mean', 'log_loc']).reset_index(drop=True)
    for lab, extra, fe in (('lines+files+dist', None, False), ('+ repo depth, LOC (repo-level covariates)', ['depth_mean', 'log_loc'], False),
                           ('+ seed import hops', ['seed_imp_mean'], False), ('+ prompt pointing share', ['ref_pointed_any_share'], False),
                           ('repo fixed effects', None, True)):
        dd = d.dropna(subset=extra) if extra else d
        if len(dd) < 12 or (fe and (dd.repo.map(dd.repo.value_counts()) >= 2).sum() < 12): continue
        if fe: dd = dd[dd.repo.map(dd.repo.value_counts()) >= 2].reset_index(drop=True)
        est = beta_dist_model(dd, extra, fe); bs = []
        for _ in range(2000):
            s = dd.iloc[rng.integers(0, len(dd), len(dd))].reset_index(drop=True)
            try: bs.append(beta_dist_model(s, extra, fe))
            except Exception: pass
        bs = np.array(bs); bs = bs[~np.isnan(bs)]
        B4.append(dict(bench=AB[b], model=lab, n=len(dd), beta_dist=est, lo=np.percentile(bs, 2.5), hi=np.percentile(bs, 97.5)))
B4 = pd.DataFrame(B4); B4.to_csv(O / 'a4_distance_beta.csv', index=False); say('\nSTEP 4b distance beta (std) on log tool calls\n' + B4.round(3).to_string())
# pooled: dist x FB interaction, then add dist x Z
def pooled_dist(d, zcols):
    bdum = [(d.bench == b).astype(float).values for b in BEN[1:]]
    ds = d.dist - d.groupby('bench').dist.transform('mean')
    cols = [ds.values * (d.bench == 'featurebench').values, ds.values, d.L.values, d.N.values] + bdum
    for z in zcols:
        zz = ((d[z] - d[z].mean()) / d[z].std()).values; cols += [zz, ds.values * zz]
    return fit_ols(np.column_stack(cols), d.y.values)[0]
PD = []
for lab, zc in (('none', []), ('depth', ['depth_mean']), ('LOC', ['log_loc']), ('mean shortest path', ['g_mean_sp']), ('depth+LOC', ['depth_mean', 'log_loc']),
                ('prompt pointing', ['ref_pointed_any_share'])):
    d = D.dropna(subset=['depth_mean', 'log_loc'] + zc).reset_index(drop=True); est = pooled_dist(d, zc); bs = []
    idx = [np.where(d.bench == b)[0] for b in BEN]
    for _ in range(2000):
        s = np.concatenate([i[rng.integers(0, len(i), len(i))] for i in idx]); bs.append(pooled_dist(d.iloc[s].reset_index(drop=True), zc))
    PD.append(dict(moderators=lab, n=len(d), FB_extra_dist_slope=est, lo=np.percentile(bs, 2.5), hi=np.percentile(bs, 97.5)))
PD = pd.DataFrame(PD); PD.to_csv(O / 'a4_distance_FBextra_pooled.csv', index=False); say('\npooled: extra distance slope in FB (unstd, log10 tool calls per dir hop)\n' + PD.round(3).to_string())

# ---------------------------------------------------------------- Step 4c: per-hop miss odds
def clogit(df, out, feats):
    M = df[[out, 'run'] + feats].dropna()
    inf = M.groupby('run')[out].transform(lambda s: s.nunique() > 1).astype(bool); Mi = M[inf]
    feats = [f for f in feats if Mi[f].nunique() > 1]
    if Mi.run.nunique() < 3: return None, Mi
    return ConditionalLogit(Mi[out], Mi[feats], groups=Mi.run).fit(disp=0), Mi
E = []
def rec(b, lab, out, fit, Mi, term):
    if fit is None or term not in fit.params: E.append(dict(bench=b, model=lab, outcome=out, term=term, n_files=len(Mi), runs=Mi.run.nunique())); return
    bb, se = fit.params[term], fit.bse[term]
    E.append(dict(bench=b, model=lab, outcome=out, term=term, n_files=len(Mi), runs=Mi.run.nunique(), OR=sexp(bb), lo=sexp(bb - 1.96 * se), hi=sexp(bb + 1.96 * se), p=fit.pvalues[term]))
for b in BEN:
    p = Pe[Pe.bench == b]
    for out in ('missed', 'not_in_r0') if b != 'featurebench' else ('missed',):
        if out == 'not_in_r0': p = p.assign(not_in_r0=1 - p.in_r0)
        for f in ('dir_dist', 'imp_c'):
            fit, Mi = clogit(p, out, [f, 'log_lines']); rec(AB[b], 'baseline', out, fit, Mi, f)
            fit, Mi = clogit(p, out, [f, 'log_lines', 'named']); rec(AB[b], '+ file named by prompt', out, fit, Mi, f); rec(AB[b], '+ file named by prompt', out, fit, Mi, 'named')
            if b == 'featurebench':
                for dv in ('disc_any', 'disc_import', 'disc_self'):
                    fit, Mi = clogit(p, out, [f, 'log_lines', dv]); rec(AB[b], f'+ masking signal ({dv})', out, fit, Mi, f); rec(AB[b], f'+ masking signal ({dv})', out, fit, Mi, dv)
E = pd.DataFrame(E); E.to_csv(O / 'a4_miss_models.csv', index=False); say('\nSTEP 4c miss models (existing files; conditional logit by run; control log lines)\n' + E.round(3).to_string())
# pooled: hop x benchmark and hop x run-level Z
E2 = []
Pz = Pe.merge(D[['run', 'depth_mean', 'log_loc', 'g_mean_sp', 'log_density', 'ref_pointed_any_share', 'log_prompt_chars']], on='run', how='left')
for f in ('dir_dist', 'imp_c'):
    for zl, zc in (('none', None), ('depth', 'depth_mean'), ('LOC', 'log_loc'), ('mean shortest path', 'g_mean_sp'), ('graph density', 'log_density'),
                   ('prompt pointing', 'ref_pointed_any_share'), ('prompt length', 'log_prompt_chars')):
        q = Pz.dropna(subset=[f] + ([zc] if zc else [])).copy()
        q = q.assign(fxSWE=q[f] * (q.bench == 'swebench_pro'), fxDS=q[f] * (q.bench == 'deepswe'))
        feats = [f, 'log_lines', 'fxSWE', 'fxDS']
        if zc:
            q['fxZ'] = q[f] * (q[zc] - q[zc].mean()) / q[zc].std(); feats.append('fxZ')
        fit, Mi = clogit(q, 'missed', feats)
        if fit is None: continue
        r = dict(feature=f, Z=zl, n_files=len(Mi), runs=Mi.run.nunique(), OR_FB=sexp(fit.params[f]))
        for t in ('fxSWE', 'fxDS', 'fxZ'):
            if t in fit.params: r[t + '_ratio'] = sexp(fit.params[t]); r[t + '_lo'] = sexp(fit.params[t] - 1.96 * fit.bse[t]); r[t + '_hi'] = sexp(fit.params[t] + 1.96 * fit.bse[t]); r[t + '_p'] = fit.pvalues[t]
        E2.append(r)
E2 = pd.DataFrame(E2); E2.to_csv(O / 'a4_miss_pooled_moderation.csv', index=False); say('\npooled miss models: hop x bench, hop x Z\n' + E2.round(3).to_string())

# ---------------------------------------------------------------- correlations of starting-point measures with effort, per benchmark (descriptive)
C = []
for b in BEN:
    d = D[D.bench == b]
    for z in ['ref_pointed_any_share', 'fb_disc_any_share', 'seed_imp_mean', 'seed_dir_mean', 'log_prompt_chars', 'log_loc', 'depth_mean', 'g_mean_sp', 'nav_following_code', 'nav_search', 'nav_prompt']:
        M = d[[z, 'y', 'L']].dropna()
        if len(M) < 8 or M[z].nunique() < 3: continue
        R = stats.rankdata(M.values, axis=0); Zc = np.column_stack([np.ones(len(R)), R[:, 2]])
        rx = R[:, 0] - Zc @ np.linalg.lstsq(Zc, R[:, 0], rcond=None)[0]; ry = R[:, 1] - Zc @ np.linalg.lstsq(Zc, R[:, 1], rcond=None)[0]
        r = np.corrcoef(rx, ry)[0, 1]; t = r * math.sqrt((len(M) - 3) / (1 - r * r)); p = 2 * stats.t.sf(abs(t), len(M) - 3)
        C.append(dict(bench=AB[b], Z=z, n=len(M), partial_rho_with_tool_calls_ctrl_lines=r, p=p))
C = pd.DataFrame(C); C.to_csv(O / 'a4_start_vs_effort.csv', index=False); say('\nstarting points vs tool calls (partial Spearman | lines)\n' + C.round(3).to_string())
D.to_csv(O / 'runs_repos_merged.csv', index=False)
(O / 'a_log.txt').write_text('\n'.join(LOG) + '\n')
