#!/usr/bin/env python3
"""stats_interfaces.py -- tests and descriptives for the reading-beneath-interfaces measures (benchmarks analysed separately).
T1  partial Spearman of each measure with places changed (a0_units) controlling log10 lines changed in round 0 (a0_lines):
    ranks, residualised on the control's ranks; permutation p (residual permutation, B = 4000, two-sided, (hits+1)/(B+1));
    bootstrap 95% CI (B = 2000, rows resampled and re-ranked); BH q within benchmark.
T2  hidden vs leaky (definition of qual_all/xb_parnas.py), rank-biserial stratified by thirds of log round-0 lines, labels
    shuffled within thirds (B = 5000, as xb_parnas.py); BH q within benchmark. Sensitivity: thirds of final-diff lines (a_lines),
    which is what xb_parnas.py uses.
T3  each measure vs first-attempt success (r0_pass): rank-biserial (+ = passers have more), 5000 label shuffles; BH within benchmark.
T4  dependencies vs callers within run: paired difference dep_read_cov - caller_read_cov, sign-flip permutation (B = 4000).
Outputs: interfaces_runs.csv (one row per run, 132), interfaces_tests.csv, interfaces_desc.csv, stats_log.txt (printed)."""
import json, math
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats as S
O = Path(__file__).resolve().parent; XB = O.parent
rng = np.random.default_rng(20261201)
R = pd.read_csv(O / 'interfaces_raw.csv')
L = pd.read_csv(XB / 'places_distance/runs_locdist.csv')[['run', 'a0_units', 'a0_lines', 'a0_files', 'r0_pass']]
Q = pd.read_csv(XB / 'qual_all/qual_all_codes.csv')
ext = (Q.mod_plugin_or_backend_dispatch + Q.mod_registration + Q.mod_interface_or_protocol) > 0
leak = (Q.mod_cross_package_types + Q.mod_layering) > 0
Q['ih'] = np.where(leak, 'leaky', np.where(ext, 'hidden', 'neither'))
D = R.merge(L, on='run', how='left').merge(Q[['run', 'ih', 'a_lines']], on='run', how='left')
D['log_a0_lines'] = np.log10(D.a0_lines.clip(lower=1))
D.to_csv(O / 'interfaces_runs.csv', index=False)
ok = D[D.status == 'ok'].copy()
BENCH = ('featurebench', 'swebench_pro', 'deepswe')
MEAS = [('dep_read_cov', 'share of 1-hop dependencies read'), ('dep_read_share', 'dependency files / all files read'),
        ('deep_read_n', '2+-hop dependencies read (n)'), ('caller_read_cov', 'share of 1-hop callers read'),
        ('dep_exec', 'dependency exec actions (n)'), ('dep_full_share', 'touched dependency files read in full (share)'),
        ('dep1_mods_read', '1-hop dependencies read (n)'), ('deps1', '1-hop dependencies in graph (n)'),
        ('dep_read_cov_x', 'share of 1-hop dependencies read, entries as facades')]
def bh(p):
    p = np.asarray(p, float); q = np.full(len(p), np.nan); okk = ~np.isnan(p)
    if okk.sum():
        pp = p[okk]; o = np.argsort(pp); m = len(pp); qq = np.empty(m); cur = 1.0
        for i in range(m - 1, -1, -1): cur = min(cur, pp[o[i]] * m / (i + 1)); qq[o[i]] = cur
        q[okk] = qq
    return q
def resid(y, Z):
    Zc = np.column_stack([np.ones(len(y)), Z]); return y - Zc @ np.linalg.lstsq(Zc, y, rcond=None)[0]
def pcorr_ranked(V):
    R_ = S.rankdata(V, axis=0); ex = resid(R_[:, 0], R_[:, 2:]); ey = resid(R_[:, 1], R_[:, 2:])
    if ex.std() == 0 or ey.std() == 0: return np.nan, ex, ey
    return float(np.corrcoef(ex, ey)[0, 1]), ex, ey
def partial_spearman(d, x, y, z, B=4000, NB=2000):
    M = d[[x, y, z]].dropna(); n = len(M)
    if n < 8 or M[y].nunique() < 2: return dict(n=n, r=np.nan, lo=np.nan, hi=np.nan, p=np.nan)
    V = M.values.astype(float); r, ex, ey = pcorr_ranked(V)
    if np.isnan(r): return dict(n=n, r=np.nan, lo=np.nan, hi=np.nan, p=np.nan)
    P = np.array([np.corrcoef(ex, rng.permutation(ey))[0, 1] for _ in range(B)])
    p = (np.sum(np.abs(P) >= abs(r) - 1e-12) + 1) / (B + 1)
    bs = []
    for _ in range(NB):
        i = rng.integers(0, n, n); b_, _, _ = pcorr_ranked(V[i]); bs.append(b_)
    bs = np.array(bs, float); bs = bs[~np.isnan(bs)]
    return dict(n=n, r=r, lo=np.percentile(bs, 2.5), hi=np.percentile(bs, 97.5), p=p)
def rb_perm(x, g, B=5000):
    x = np.asarray(x, float); g = np.asarray(g, int); m = ~np.isnan(x); x, g = x[m], g[m]
    n1 = g.sum(); n0 = len(g) - n1
    if n1 == 0 or n0 == 0: return np.nan, np.nan, int(n1), int(n0)
    R_ = S.rankdata(x)
    def rb(G): return 2 * (G @ R_ - n1 * (n1 + 1) / 2) / (n1 * n0) - 1
    r = float(rb(g[None, :])[0]); null = rb(rng.permuted(np.tile(g, (B, 1)), axis=1))
    return r, (np.sum(np.abs(null) >= abs(r) - 1e-12) + 1) / (B + 1), int(n1), int(n0)
def rb_strat(x, g, st, B=5000):
    x, g, st = np.asarray(x, float), np.asarray(g, int), np.asarray(st); m = ~np.isnan(x); x, g, st = x[m], g[m], st[m]
    def rb(R_, G):
        n1 = G.sum(1); n0 = G.shape[1] - n1; U = G @ R_ - n1 * (n1 + 1) / 2
        with np.errstate(all='ignore'): return np.where((n1 > 0) & (n0 > 0), 2 * U / (n1 * n0) - 1, np.nan)
    obs, nul, w = [], [], []
    for s in np.unique(st):
        k = st == s
        if g[k].min() == g[k].max(): continue
        R_ = S.rankdata(x[k]); obs.append(rb(R_, g[k][None, :])[0]); nul.append(rb(R_, rng.permuted(np.tile(g[k], (B, 1)), axis=1))); w.append(k.sum())
    if not obs: return np.nan, np.nan
    w = np.array(w, float); r = float(np.dot(obs, w) / w.sum()); null = np.vstack(nul).T @ w / w.sum()
    return r, (np.sum(np.abs(null) >= abs(r) - 1e-12) + 1) / (B + 1)
def boot_ci(v, f, B=2000):
    v = np.asarray(v, float); v = v[~np.isnan(v)]
    if len(v) < 3: return np.nan, np.nan
    bs = [f(v[rng.integers(0, len(v), len(v))]) for _ in range(B)]
    return float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))

T = []
for b in BENCH:
    d = ok[ok.bench == b]
    # T1
    res = []
    for m, lab in MEAS:
        x = partial_spearman(d, 'a0_units', m, 'log_a0_lines'); res.append(dict(bench=b, table='T1_places_partial_spearman', measure=m, label=lab,
                                                                                  n=x['n'], stat=x['r'], lo=x['lo'], hi=x['hi'], p=x['p']))
    for x, q in zip(res, bh([x['p'] for x in res])): x['q'] = q
    T += res
    # T2 hidden vs leaky
    for strat_col, tname in (('a0_lines', 'T2_hidden_vs_leaky'), ('a_lines', 'T2s_hidden_vs_leaky_final_lines')):
        dd = d[d.ih.isin(['hidden', 'leaky'])].reset_index(drop=True)
        res = []
        if len(dd) >= 6:
            st = pd.qcut(pd.Series(np.log10(dd[strat_col].clip(lower=1))).rank(method='first'), 3, labels=False).values
            gg = (dd.ih == 'hidden').astype(int).values
            for m, lab in MEAS:
                r, p = rb_strat(dd[m].astype(float).values, gg, st)
                v = dd[m].astype(float)
                res.append(dict(bench=b, table=tname, measure=m, label=lab, n=int(v.notna().sum()), stat=r, p=p,
                                n_hidden=int(((gg == 1) & v.notna()).sum()), n_leaky=int(((gg == 0) & v.notna()).sum()),
                                mean_hidden=v[gg == 1].mean(), mean_leaky=v[gg == 0].mean(),
                                median_hidden=v[gg == 1].median(), median_leaky=v[gg == 0].median()))
            for x, q in zip(res, bh([x['p'] for x in res])): x['q'] = q
        T += res
    # T3 r0_pass
    res = []
    for m, lab in MEAS:
        r, p, n1, n0 = rb_perm(d[m].values, d.r0_pass.values)
        v = d[m].astype(float)
        res.append(dict(bench=b, table='T3_r0_pass', measure=m, label=lab, n=int(v.notna().sum()), stat=r, p=p, n_pass=n1, n_fail=n0,
                        mean_pass=v[d.r0_pass == 1].mean(), mean_fail=v[d.r0_pass == 0].mean()))
    for x, q in zip(res, bh([x['p'] for x in res])): x['q'] = q
    T += res
    # T4 deps vs callers
    dd = d[['dep_read_cov', 'caller_read_cov']].dropna(); diff = (dd.dep_read_cov - dd.caller_read_cov).values
    if len(diff):
        obs = diff.mean(); null = np.array([(diff * rng.choice([-1, 1], len(diff))).mean() for _ in range(4000)])
        p = (np.sum(np.abs(null) >= abs(obs) - 1e-12) + 1) / 4001; lo, hi = boot_ci(diff, np.mean)
        T.append(dict(bench=b, table='T4_deps_minus_callers', measure='dep_read_cov - caller_read_cov', label='mean paired difference',
                      n=len(diff), stat=obs, lo=lo, hi=hi, p=p, q=p, mean_dep=dd.dep_read_cov.mean(), mean_caller=dd.caller_read_cov.mean()))
TT = pd.DataFrame(T); TT.to_csv(O / 'interfaces_tests.csv', index=False)

# ---- descriptives
F = pd.read_csv(O / 'dep_files.csv'); X = pd.read_csv(O / 'exec_actions.csv')
DS = []
def add(b, k, v, lo=np.nan, hi=np.nan, n=np.nan, note=''): DS.append(dict(bench=b, stat=k, value=v, lo=lo, hi=hi, n=n, note=note))
for b in BENCH:
    d = ok[ok.bench == b]; n = len(d)
    add(b, 'runs computed', n, n=int((D.bench == b).sum()), note='of all runs in benchmark')
    for m in ('E_n', 'deps1', 'deep', 'callers1', 'files_read_all'):
        add(b, f'median {m}', d[m].median(), *boot_ci(d[m], np.median), n=n)
    v = d.dep_read_cov.dropna()
    add(b, 'median dep_read_cov', v.median(), *boot_ci(v, np.median), n=len(v)); add(b, 'mean dep_read_cov', v.mean(), *boot_ci(v, np.mean), n=len(v))
    add(b, 'share runs reading >=1 1-hop dependency', (v > 0).mean(), *boot_ci((v > 0).astype(float), np.mean), n=len(v))
    add(b, 'share runs touching (read or targeted grep) >=1 1-hop dependency', (d.dep_touched[d.deps1 > 0] > 0).mean(),
        *boot_ci((d.dep_touched[d.deps1 > 0] > 0).astype(float), np.mean), n=int((d.deps1 > 0).sum()))
    v = d.dep_read_share.dropna(); add(b, 'median dep_read_share', v.median(), *boot_ci(v, np.median), n=len(v)); add(b, 'mean dep_read_share', v.mean(), *boot_ci(v, np.mean), n=len(v))
    v = d.deep_read_any; add(b, 'share runs reading any 2+-hop dependency', v.mean(), *boot_ci(v.astype(float), np.mean), n=len(v))
    v2 = d.deep_read_any[d.deep > 0]; add(b, 'share runs reading any 2+-hop dependency (runs with any 2+-hop module)', v2.mean(), *boot_ci(v2.astype(float), np.mean), n=len(v2))
    v = d.caller_read_cov.dropna(); add(b, 'median caller_read_cov', v.median(), *boot_ci(v, np.median), n=len(v)); add(b, 'mean caller_read_cov', v.mean(), *boot_ci(v, np.mean), n=len(v))
    add(b, 'share runs reading >=1 1-hop caller', (v > 0).mean(), *boot_ci((v > 0).astype(float), np.mean), n=len(v))
    v = d.dep_exec_any; add(b, 'share runs with >=1 dependency exec (agent-written code)', v.mean(), *boot_ci(v.astype(float), np.mean), n=len(v))
    v = d.dep_exec_pure_any; add(b, 'share runs with >=1 pure dependency exec (no edited module named)', v.mean(), *boot_ci(v.astype(float), np.mean), n=len(v))
    v = (d.dep_exec_pre > 0); add(b, 'share runs with >=1 dependency exec before first edit', v.mean(), *boot_ci(v.astype(float), np.mean), n=len(v))
    v = (d.dep_gotest > 0)[d.lang == 'go']; add(b, 'share Go runs running go test on a dependency package', v.mean() if len(v) else np.nan, n=len(v))
    v = (d.dep_exec_entry_only > 0); add(b, 'share runs importing only a package entry (import pkg; not counted)', v.mean(), n=len(v))
    f = F[(F.bench == b) & (F.role == 'dep1') & F.run.isin(d.run)]
    for mo in ('grep', 'partial', 'full'): add(b, f'touched 1-hop dependency files: {mo}', (f['mode'] == mo).mean(), n=len(f), note=f'count {(f["mode"] == mo).sum()}')
    fr = f[f['mode'] != 'grep'].shown_frac; add(b, 'median share of lines shown, read dependency files', fr.median(), *boot_ci(fr, np.median), n=len(fr))
    v = d.dep_full_share.dropna(); add(b, 'share runs (with touched deps) reading >=1 dependency in full', (v > 0).mean(), *boot_ci((v > 0).astype(float), np.mean), n=len(v))
    fa = F[(F.bench == b) & F.run.isin(d.run) & (F.role != 'E') & (F['mode'] != 'grep')]
    for ro in ('dep1', 'deep', 'caller1', 'other'): add(b, f'non-edited code files read: role {ro}', (fa.role == ro).mean(), n=len(fa), note=f'count {(fa.role == ro).sum()}')
    fs = f[f.nlines > 200]
    add(b, 'touched 1-hop dependency files > 200 lines: read in full', (fs['mode'] == 'full').mean() if len(fs) else np.nan, n=len(fs))
    add(b, 'median lines of touched 1-hop dependency files', f.nlines.median(), n=len(f))
    v = d.dep_read_cov_x.dropna(); add(b, 'median dep_read_cov_x (entries as facades)', v.median(), *boot_ci(v, np.median), n=len(v))
    add(b, 'mean dep_read_cov_x (entries as facades)', v.mean(), *boot_ci(v, np.mean), n=len(v))
    v = d.deep_read_any_x; add(b, 'share runs reading any 2+-hop dependency beyond entry facades', v.mean(), *boot_ci(v.astype(float), np.mean), n=len(v))
    for lg, dl in d.groupby('lang'):
        add(b, f'median dep_read_cov, lang {lg}', dl.dep_read_cov.median(), n=int(dl.dep_read_cov.notna().sum()))
    add(b, 'r0 failures among computed runs', int((d.r0_pass == 0).sum()), n=n)
    for ih in ('hidden', 'leaky', 'neither'): add(b, f'runs coded {ih}', int((d.ih == ih).sum()), n=n)
DD = pd.DataFrame(DS); DD.to_csv(O / 'interfaces_desc.csv', index=False)
pd.set_option('display.width', 250); pd.set_option('display.max_rows', 500); pd.set_option('display.max_columns', 30)
print(DD.to_string()); print(TT.round(3).to_string())
print(D.groupby(['bench', 'status']).size())
