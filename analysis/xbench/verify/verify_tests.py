import os, numpy as np, pandas as pd
from scipy import stats
import statsmodels.api as sm
HERE = os.path.dirname(os.path.abspath(__file__))
d = pd.read_csv(os.path.join(HERE, 'runs.csv'))
rng = np.random.default_rng(12345)
B_SP = 5000; B_RB = 5000
rows = []
notes = []

def bh(p):
    p = np.asarray(p, float); n = len(p); o = np.argsort(p)
    q = np.empty(n); prev = 1.0
    for i in range(n-1, -1, -1):
        prev = min(prev, p[o[i]] * n / (i+1)); q[o[i]] = prev
    return q

def logy(s):
    s = s.astype(float)
    if (s <= 0).any():
        return np.log10(s + 1), True
    return np.log10(s), False

def resid(y, x):
    X = sm.add_constant(np.asarray(x, float))
    return np.asarray(sm.OLS(np.asarray(y, float), X).fit().resid)

def spearman_perm(x, y, B=B_SP):
    rx = stats.rankdata(x); ry = stats.rankdata(y)
    rx = rx - rx.mean(); ry = ry - ry.mean()
    if rx.std() == 0 or ry.std() == 0: return np.nan, np.nan
    den = np.sqrt((rx@rx)*(ry@ry))
    rho = (rx @ ry) / den
    P = np.argsort(rng.random((B, len(ry))), axis=1)
    perm = (ry[P] @ rx) / den
    hits = np.sum(np.abs(perm) >= abs(rho) - 1e-12)
    assert abs(rho - stats.spearmanr(x, y).statistic) < 1e-9
    return rho, (hits + 1) / (B + 1)

def rb(x, g):
    x = np.asarray(x, float); g = np.asarray(g, bool)
    a = x[g]; b = x[~g]
    if len(a) == 0 or len(b) == 0: return np.nan
    diff = a[:, None] - b[None, :]
    return (np.sum(diff > 0) - np.sum(diff < 0)) / (len(a)*len(b))

def rb_perm(x, g, B=B_RB):
    x = np.asarray(x, float); g = np.asarray(g, bool)
    r = rb(x, g)
    if np.isnan(r): return np.nan, np.nan
    rk = stats.rankdata(x); n1 = g.sum(); n0 = len(g) - n1
    def rfrom(s):
        U = s - n1*(n1+1)/2
        return 2*U/(n1*n0) - 1
    assert abs(rfrom(rk[g].sum()) - r) < 1e-9
    P = np.argsort(rng.random((B, len(g))), axis=1)
    perm = rfrom((g[P] * rk).sum(axis=1))
    hits = np.sum(np.abs(perm) >= abs(r) - 1e-12)
    return r, (hits + 1) / (B + 1)

def add(test, bench, kind, x, y, stat, p, n, q=np.nan):
    rows.append(dict(test=test, bench=bench, kind=kind, x=x, y=y, stat=stat, p=p, q=q, n=n))

def bh_since(start):
    ps = [r['p'] for r in rows[start:]]
    for r, q in zip(rows[start:], bh(ps)): r['q'] = q

YS = ['tool_calls', 'n_search', 'files_read', 'cost_r0']
# ---------------- V1
for bench, g in d.groupby('bench'):
    g = g.reset_index(drop=True)
    xs = ['a_files', 'a_dirs', 'a_dos_dir', 'a_focus']
    if bench == 'deepswe': xs += ['a_units', 'g_units', 'g_files']
    for kind in ['raw', 'adj']:
        start = len(rows)
        for y in YS:
            ly, used1 = logy(g[y])
            if used1: notes.append(f'{bench}: {y} has zeros -> log10(y+1) used (affects adj only; raw rho is rank-invariant)')
            for x in xs:
                if kind == 'raw':
                    yy = ly
                else:
                    size = 'g_lines' if x.startswith('g_') else 'a_lines'
                    yy = resid(ly, np.log10(g[size]))
                rho, p = spearman_perm(g[x].values, np.asarray(yy))
                add('V1', bench, kind, x, y, rho, p, len(g))
        bh_since(start)

# sensitivity: SWE-Pro adj with zero rows dropped
sp = d[d.bench == 'swebench_pro']
for y in ['n_search', 'files_read']:
    s = sp[sp[y] > 0].reset_index(drop=True)
    yy = resid(np.log10(s[y]), np.log10(s.a_lines))
    for x in ['a_files', 'a_dirs', 'a_dos_dir', 'a_focus']:
        rho, p = spearman_perm(s[x].values, yy)
        add('V1sens', 'swebench_pro', 'adj_drop0', x, y, rho, p, len(s))

# ---------------- V2 / V3 (DeepSWE)
ds = d[d.bench == 'deepswe'].reset_index(drop=True)
la, lg = np.log10(ds.a_lines), np.log10(ds.g_lines)
v2x = ['a_files', 'a_dirs', 'a_dos_dir', 'a_focus', 'a_units', 'g_units', 'g_files', 'g_lines', 'a_lines']
for outc in ['r0_pass', 'final_pass']:
    grp = ds[outc].values == 1
    for kind in ['raw', 'adj']:
        start = len(rows)
        for x in v2x:
            if kind == 'adj':
                if x in ('g_lines', 'a_lines'): continue
                xv = resid(ds[x], lg if x.startswith('g_') else la)
            else:
                xv = ds[x].values
            r, p = rb_perm(xv, grp)
            add('V2', 'deepswe', kind, x, outc, r, p, len(ds))
        bh_since(start)
v3x = ['nav_unseen_touched', 'nav_following_code', 'search_share', 'subagent_calls', 'gold_found_pre_edit']
for outc in ['final_pass', 'final_pass_committed']:
    grp = ds[outc].values == 1
    for kind in ['raw', 'adj']:
        start = len(rows)
        for x in v3x:
            xv = ds[x].values if kind == 'raw' else resid(ds[x], lg)
            r, p = rb_perm(xv, grp)
            add('V3', 'deepswe', kind, x, outc, r, p, len(ds))
        bh_since(start)

# ---------------- V4 stratified rank-biserial
def strat_rb(y, grp, strata):
    tot = 0; acc = 0.0
    for s in np.unique(strata):
        m = strata == s
        r = rb(y[m], grp[m])
        if np.isnan(r): continue
        acc += r * m.sum(); tot += m.sum()
    return (acc / tot if tot else np.nan), tot

def strat_perm(y, grp, strata, B=B_RB):
    obs, used = strat_rb(y, grp, strata)
    if np.isnan(obs): return obs, np.nan, used
    idx = [np.where(strata == s)[0] for s in np.unique(strata)]
    hits = 0
    for _ in range(B):
        gp = grp.copy()
        for ix in idx: gp[ix] = grp[rng.permutation(ix)]
        r, _ = strat_rb(y, gp, strata)
        hits += abs(r) >= abs(obs) - 1e-12
    return obs, (hits + 1) / (B + 1), used

v4_counts = []
for bench, g in d.groupby('bench'):
    g = g.reset_index(drop=True)
    specs = [('a_dirs>1', g.a_dirs.values > 1, np.log10(g.a_lines.values))]
    if bench == 'deepswe': specs.append(('g_units>1', g.g_units.values > 1, np.log10(g.g_lines.values)))
    for name, grp, sz in specs:
        strata = np.asarray(pd.qcut(stats.rankdata(sz, method='ordinal'), 3, labels=False))
        for s in range(3):
            m = strata == s
            v4_counts.append(f'{bench} {name} tercile{s}: n={m.sum()} scattered={grp[m].sum()} localized={(~grp[m]).sum()}')
        for y in ['tool_calls', 'n_search', 'files_read']:
            ly, _ = logy(g[y])
            r, p, used = strat_perm(np.asarray(ly), grp.copy(), strata)
            add('V4', bench, name, name, y, r, p, used)

# ---------------- V5
z = stats.norm.ppf(0.975) + stats.norm.ppf(0.8)
for bench, n in d.bench.value_counts().items():
    add('V5', bench, 'mdr', '', 'min_detectable_rho', np.tanh(z/np.sqrt(n-3)), np.nan, n)

# ---------------- V6
X = sm.add_constant(pd.DataFrame({'log10_g_lines': lg, 'g_units': ds.g_units}))
v6txt = []
try:
    m = sm.Logit(ds.final_pass.astype(float), X).fit(disp=0)
    for k in m.params.index:
        add('V6', 'deepswe', 'logit_coef', k, 'final_pass', m.params[k], m.pvalues[k], len(ds))
        add('V6', 'deepswe', 'logit_se', k, 'final_pass', m.bse[k], np.nan, len(ds))
    v6txt.append(str(m.summary()))
    v6txt.append(f'converged={m.mle_retvals.get("converged")} llf={m.llf:.4f} llnull={m.llnull:.4f} LLR p={m.llr_pvalue:.4g} pseudoR2={m.prsquared:.4f}')
    v6txt.append('pred prob range: %.4f..%.4f' % (m.predict().min(), m.predict().max()))
    v6txt.append('corr(log10 g_lines, g_units) spearman = %.4f' % stats.spearmanr(lg, ds.g_units).statistic)
except Exception as e:
    v6txt.append('Logit failed: %r' % e)
fails = ds[ds.final_pass == 0][['task', 'g_lines', 'g_units', 'a_lines', 'phase', 'lang', 'auth', 'rounds']]
v6txt.append('final_pass==0 runs:\n' + fails.to_string())
v6txt.append('g_units x final_pass:\n' + pd.crosstab(ds.g_units, ds.final_pass).to_string())
for c in ['g_lines', 'g_units']:
    f = ds[ds.final_pass == 0][c]; s = ds[ds.final_pass == 1][c]
    v6txt.append(f'{c}: fail range {f.min()}..{f.max()}, pass range {s.min()}..{s.max()}')
v6txt.append('final_pass vs final_pass_committed:\n' + pd.crosstab(ds.final_pass, ds.final_pass_committed).to_string())
v6txt.append('r0_pass vs final_pass:\n' + pd.crosstab(ds.r0_pass, ds.final_pass).to_string())

res = pd.DataFrame(rows)
res.to_csv(os.path.join(HERE, 'verify_results.csv'), index=False)

# ---------------- data checks
chk = []
fb = d[d.bench == 'featurebench']
for a, gcol in [('a_files', 'g_files'), ('a_dirs', 'g_dirs'), ('a_lines', 'g_lines'), ('a_dos_dir', 'g_dos_dir'), ('a_focus', 'g_focus')]:
    for bench, g in d.groupby('bench'):
        chk.append(f'{bench}: {a}=={gcol} in {(g[a]==g[gcol]).sum()}/{len(g)}; spearman={stats.spearmanr(g[a], g[gcol]).statistic:.3f}')
for bench, g in d.groupby('bench'):
    chk.append(f'{bench}: a_files != a_in_gold + a_extra in {(g.a_files != g.a_in_gold + g.a_extra).sum()} rows; cost_r0>cost_usd in {(g.cost_r0 > g.cost_usd + 1e-9).sum()}; a_dirs>a_files in {(g.a_dirs > g.a_files).sum()}; files_read>n_read+n_read_partial in {(g.files_read > g.n_read + g.n_read_partial).sum()}')
chk.append('deepswe subagent_calls nonzero: ' + str(ds.subagent_calls[ds.subagent_calls > 0].tolist()) + ' n_subagent nonzero: ' + str(int((ds.n_subagent > 0).sum())))
chk.append('deepswe nav_following_code nonzero: ' + str(ds.nav_following_code[ds.nav_following_code > 0].tolist()))
chk.append('deepswe phase counts: ' + str(ds.phase.value_counts().to_dict()) + ' auth: ' + str(ds.auth.value_counts().to_dict()) + ' lang: ' + str(ds.lang.value_counts().to_dict()))
chk.append('deepswe a_units>a_files rows: %d; g_units>g_files rows: %d' % ((ds.a_units > ds.a_files).sum(), (ds.g_units > ds.g_files).sum()))

pd.set_option('display.width', 200)
fmt = lambda v: f'{v:.4f}'
out = ['# Independent verification report', '', f'B (Spearman perms)={B_SP}, B (rank-biserial perms)={B_RB}, seed 12345 (numpy default_rng). Two-sided p=(hits+1)/(B+1). BH within each (test, bench, kind[, outcome]) family.', '']
out += ['## Notes', *sorted(set(notes)), '', '## Data checks', *chk, '']
for bench in ['featurebench', 'swebench_pro', 'deepswe']:
    for kind in ['raw', 'adj']:
        t = res[(res.test == 'V1') & (res.bench == bench) & (res.kind == kind)].copy()
        t = t.reindex(t.stat.abs().sort_values(ascending=False).index)
        out += [f'## V1 {bench} {kind} (n={t.n.iloc[0]}, {len(t)} tests)', '```', t[['x','y','stat','p','q']].to_string(index=False, float_format=fmt), '```', '']
for test in ['V1sens', 'V2', 'V3', 'V4', 'V5', 'V6']:
    t = res[res.test == test]
    out += [f'## {test}', '```', t[['bench','kind','x','y','stat','p','q','n']].to_string(index=False, float_format=fmt), '```', '']
out += ['## V4 stratum counts', '```', *v4_counts, '```', '', '## V6 detail', '```', *v6txt, '```']
open(os.path.join(HERE, 'verify_report.md'), 'w').write('\n'.join(out))
print('\n'.join(out))
