#!/usr/bin/env python3
"""xb_stats.py -- scattering vs effort / behaviour / outcome, WITHIN each benchmark (FeatureBench 21, SWE-bench Pro 61,
DeepSWE 50), same methods as analysis/STATISTICS.md:
  * Spearman rho; two-sided permutation p = (hits+1)/(B+1), B = 4000 shuffles of y; seed 20261123
  * size adjustment: y -> residual of y' on log10(lines) by OLS within the benchmark (y' = log10 y for effort counts/cost,
    log10(1+y) for zero-inflated counts, raw for shares). Agent-side x use agent lines; task-side x (g_*) use gold lines.
  * outcome (pass/fail): rank-biserial r = P(x_pass > x_fail) - P(<); 5000 label shuffles; size-adjusted = x residualised
  * localized vs scattered: rank-biserial within LOC strata (terciles of log lines; DeepSWE also lang x LOC-half strata),
    permutation of group labels WITHIN strata (5000) -> 'controls for lines of code' without a linear model
  * BH-FDR within each (benchmark, table, kind) family; power = min detectable |rho| at alpha .05 / power .8 (Fisher z)
Associational only; one seed per task.  Writes xb_stats.json and xb_stats.txt."""
import json, math, sys
import numpy as np, pandas as pd
from scipy import stats as S
from pathlib import Path
D = Path.home() / 'features/xb_analysis'
X = pd.read_csv(D / 'xb_runs.csv')
SP = Path.home() / 'features/SWE-Feat/deepswe/lists'
sp = pd.concat([pd.read_csv(SP / f, sep='\t') for f in ('pilot_spread.tsv', 'full_spread.tsv')]).drop_duplicates('task', keep='last')
X = X.merge(sp[['task', 'agent_units', 'lofo_files', 'lofo_units']].rename(columns={'agent_units': 'a_units'}), on='task', how='left')
X.loc[X.bench != 'deepswe', ['a_units', 'lofo_files', 'lofo_units']] = np.nan
X['g_units'] = pd.to_numeric(X['g_units'], errors='coerce')
rng = np.random.default_rng(20261123); B = 4000; BG = 5000
OUT = {}; TXT = []
def say(s=''): TXT.append(s); print(s)

def bh(ps):
    ps = np.asarray(ps, float); n = len(ps); o = np.argsort(ps); q = np.empty(n); m = 1.0
    for i in range(n - 1, -1, -1): m = min(m, ps[o[i]] * n / (i + 1)); q[o[i]] = m
    return q

def perm_spearman(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); ok = ~(np.isnan(x) | np.isnan(y)); x, y = x[ok], y[ok]
    if len(x) < 6 or np.ptp(x) == 0 or np.ptp(y) == 0: return np.nan, np.nan, len(x)
    rx, ry = S.rankdata(x), S.rankdata(y); rx = (rx - rx.mean()) / rx.std(); ry = (ry - ry.mean()) / ry.std()
    r = float(np.mean(rx * ry))
    P = rng.permuted(np.tile(ry, (B, 1)), axis=1)          # B shuffles of y at once
    null = P @ rx / len(rx)
    return r, (int(np.sum(np.abs(null) >= abs(r) - 1e-12)) + 1) / (B + 1), len(x)

def resid(y, s):
    y, s = np.asarray(y, float), np.asarray(s, float); ok = ~(np.isnan(y) | np.isnan(s)); out = np.full(len(y), np.nan)
    if ok.sum() > 3: b = np.polyfit(s[ok], y[ok], 1); out[ok] = y[ok] - np.polyval(b, s[ok])
    return out

def rbis(x, g):
    a, b = x[g == 1], x[g == 0]
    if len(a) == 0 or len(b) == 0: return np.nan
    U = S.mannwhitneyu(a, b).statistic; return 2 * U / (len(a) * len(b)) - 1

def _rb_from_ranks(R, G):
    """R: ranks within stratum (n,), G: (k, n) 0/1 labels -> rank-biserial per row."""
    n1 = G.sum(1); n0 = G.shape[1] - n1
    R1 = G @ R; U = R1 - n1 * (n1 + 1) / 2
    with np.errstate(invalid='ignore', divide='ignore'):
        return np.where((n1 > 0) & (n0 > 0), 2 * U / (n1 * n0) - 1, np.nan), n1 + n0

def perm_rbis(x, g, strata=None):
    x, g = np.asarray(x, float), np.asarray(g, int); ok = ~np.isnan(x); x, g = x[ok], g[ok]
    st = np.zeros(len(x), int) if strata is None else np.asarray(strata)[ok]
    if g.min() == g.max(): return np.nan, np.nan, int(g.sum()), int((1 - g).sum())
    obs_r, obs_w, null_r, null_w = [], [], [], []
    for s_ in np.unique(st):
        m = st == s_; gs = g[m]
        if gs.min() == gs.max(): continue
        R = S.rankdata(x[m]); r0, _ = _rb_from_ranks(R, gs[None, :])
        Gp = rng.permuted(np.tile(gs, (BG, 1)), axis=1); rp, _ = _rb_from_ranks(R, Gp)
        obs_r.append(r0[0]); null_r.append(rp); obs_w.append(m.sum())
    if not obs_r: return np.nan, np.nan, int(g.sum()), int((1 - g).sum())
    w = np.array(obs_w, float); r = float(np.dot(obs_r, w) / w.sum())
    null = (np.vstack(null_r).T @ w) / w.sum()
    return r, (int(np.sum(np.abs(null) >= abs(r) - 1e-12)) + 1) / (BG + 1), int(g.sum()), int((1 - g).sum())

def power_rho(n): return (2.8016 / math.sqrt(n - 3) if n > 3 else float('nan'))
def mdr(n):  # min detectable |rho| via Fisher z, alpha .05 two-sided, power .8
    return math.tanh((1.959964 + 0.841621) / math.sqrt(n - 3)) if n > 3 else float('nan')

LOGY = {'tool_calls', 'cost_usd', 'cost_r0', 'wall_s', 'wall_r0', 'n_search', 'files_read'}
LOG1 = {'n_test_run', 'files_read_pre_edit', 'searches_pre_edit', 'subagent_calls', 'n_edit', 'calls_pre_edit', 'rounds'}
def ytrans(v, k):
    v = pd.to_numeric(v, errors='coerce').astype(float)
    return np.log10(v.clip(lower=1e-3)) if k in LOGY else np.log10(1 + v) if k in LOG1 else v

BENCH = [('featurebench', 'FeatureBench'), ('swebench_pro', 'SWE-bench Pro'), ('deepswe', 'DeepSWE')]
XA = [('a_files', 'files changed'), ('a_dirs', 'directories changed'), ('a_dos_dir', 'directory dispersion'), ('a_focus', 'focus (share in largest file)')]
XDS = [('a_units', 'package units changed (agent)'), ('g_units', 'package units (task, gold)'), ('g_files', 'files (task, gold)')]
YE = [('tool_calls', 'tool calls (r0)'), ('n_search', 'searches (r0)'), ('files_read', 'files read (r0)'), ('cost_r0', 'cost, round 0'), ('cost_usd', 'cost, whole run'), ('rounds', 'rounds used')]
YB = [('share_pre_edit', 'share of calls before first edit'), ('calls_pre_edit', 'calls before first edit'), ('search_share', 'search share (search/(search+read))'),
      ('gold_found_pre_edit', 'gold files opened before first edit'), ('gold_found_by_end', 'gold files ever opened'),
      ('nav_search', 'gold first seen via search'), ('nav_following_code', 'gold first seen via following code'),
      ('nav_listing', 'gold first seen via listing'), ('nav_prompt', 'gold named in prompt'), ('nav_unseen_touched', 'gold touched unseen (recall)'),
      ('nav_not_found', 'gold never opened'), ('edit_switch_rate', 'edit file-switch rate'), ('n_test_run', 'test runs (r0)'),
      ('test_before_edit', 'ran tests before first edit'), ('subagent_calls', 'subagent tool calls')]

def table(name, S_, xs, ys, kinds=('raw', 'size')):
    res = []
    for xk, xl in xs:
        sz = np.log10(S_['g_lines' if xk.startswith('g_') else 'a_lines'].clip(lower=1)).values
        for yk, yl in ys:
            if yk not in S_ or S_[yk].isna().all(): continue
            y = ytrans(S_[yk], yk).values; x = pd.to_numeric(S_[xk], errors='coerce').values
            for kind in kinds:
                yy = y if kind == 'raw' else resid(y, sz)
                r, p, n = perm_spearman(x, yy); res.append(dict(table=name, kind=kind, x=xk, xl=xl, y=yk, yl=yl, rho=r, p=p, n=n))
    for kind in kinds:
        sub = [d for d in res if d['kind'] == kind and not np.isnan(d['p'])]
        for d, q in zip(sub, bh([d['p'] for d in sub])): d['q'] = q
    return res

def show(res, title):
    say(f'\n--- {title}  (rho raw | size-adjusted; p, q = BH within column)')
    keyed = {}
    for d in res: keyed.setdefault((d['xl'], d['yl']), {})[d['kind']] = d
    for (xl, yl), kv in keyed.items():
        a, b = kv.get('raw'), kv.get('size')
        f = lambda d: (f"{d['rho']:+.2f} (p {d['p']:.3f}, q {d.get('q', float('nan')):.2f})" if d and not np.isnan(d['rho']) else '   n/a          ')
        star = ' **' if b and b.get('q', 1) < .05 else (' *' if b and b['p'] < .05 else '')
        say(f"  {xl:32s} ~ {yl:38s} {f(a):26s} | {f(b)}{star}")

for b, bl in BENCH:
    S_ = X[X.bench == b].copy(); n = len(S_); O = OUT.setdefault(b, {})
    say(f'\n================ {bl}  n={n}  (min detectable |rho| {mdr(n):.2f})')
    say(f"r0 pass {int(S_.r0_pass.sum())}/{n}, final pass {int(S_.final_pass.sum())}/{n}"
        + (f", final committed-only {int(S_.final_pass_committed.sum())}/{n}" if b == 'deepswe' else ''))
    say('medians: ' + ', '.join(f"{k} {S_[k].median():.3g}" for k in ('g_files', 'g_dirs', 'g_lines', 'a_files', 'a_dirs', 'a_lines', 'tool_calls', 'n_search', 'cost_r0', 'share_pre_edit', 'search_share', 'gold_found_pre_edit')))
    xs = XA + (XDS if b == 'deepswe' else [])
    O['effort'] = table('effort', S_, xs, YE); show(O['effort'], 'T1 scattering vs effort')
    O['behaviour'] = table('behaviour', S_, xs, YB); show(O['behaviour'], 'T2 scattering vs navigation behaviour')
    # T3 outcome vs scattering (rank-biserial; + size-adjusted x)
    O['outcome'] = []
    for ok_, ol in (('r0_pass', 'passed round 0'), ('final_pass', 'passed (final)')) + ((('final_pass_committed', 'passed (committed only)'),) if b == 'deepswe' else ()):
        g = S_[ok_].astype(int).values
        if g.min() == g.max(): say(f'\n--- T3 {ol}: no variation ({g.sum()}/{len(g)}), skipped'); continue
        for xk, xl in xs + [('g_lines', 'gold lines'), ('a_lines', 'agent lines')]:
            x = pd.to_numeric(S_[xk], errors='coerce').values.astype(float)
            sz = np.log10(S_['g_lines' if xk.startswith('g_') else 'a_lines'].clip(lower=1)).values
            for kind in ('raw', 'size'):
                if kind == 'size' and xk in ('g_lines', 'a_lines'): continue
                xx = x if kind == 'raw' else resid(x, sz)
                r, p, n1, n0 = perm_rbis(xx, g); O['outcome'].append(dict(outcome=ok_, ol=ol, x=xk, xl=xl, kind=kind, r=r, p=p, n_pass=n1, n_fail=n0))
        # behaviour vs outcome (do navigation behaviours go with failing?)
        for yk, yl in YB + YE[:3]:
            x = ytrans(S_[yk], yk).values
            r, p, n1, n0 = perm_rbis(x, g); O['outcome'].append(dict(outcome=ok_, ol=ol, x=yk, xl=yl, kind='behaviour', r=r, p=p, n_pass=n1, n_fail=n0))
            xs_ = resid(x, np.log10(S_['g_lines'].clip(lower=1)).values)
            r, p, n1, n0 = perm_rbis(xs_, g); O['outcome'].append(dict(outcome=ok_, ol=ol, x=yk, xl=yl, kind='behaviour_size', r=r, p=p, n_pass=n1, n_fail=n0))
    for fam in {(d['outcome'], d['kind']) for d in O['outcome']}:
        sub = [d for d in O['outcome'] if (d['outcome'], d['kind']) == fam and not np.isnan(d['p'])]
        for d, q in zip(sub, bh([d['p'] for d in sub])): d['q'] = q
    for d in O['outcome']:
        if d.get('p', 1) < .10 or d['x'] in ('a_files', 'g_units', 'a_units', 'g_lines'):
            say(f"  T3 {d['ol']:24s} {d['kind']:15s} {d['xl']:38s} r {d['r']:+.2f}  p {d['p']:.3f}  q {d.get('q', float('nan')):.2f}  (pass {d['n_pass']} / fail {d['n_fail']})")
    # T4 localized vs scattered, LOC-stratified
    O['split'] = []
    terc = pd.qcut(np.log10(S_.a_lines.clip(lower=1)).rank(method='first'), 3, labels=False).values
    groups = [('a_dirs>1', (S_.a_dirs > 1).astype(int).values, terc)]
    if b == 'deepswe':
        gt = pd.qcut(np.log10(S_.g_lines.clip(lower=1)).rank(method='first'), 3, labels=False).values
        half = pd.qcut(np.log10(S_.g_lines.clip(lower=1)).rank(method='first'), 2, labels=False).values
        groups += [('g_units>1', (S_.g_units > 1).astype(int).values, gt),
                   ('g_units>1 | lang x LOC', (S_.g_units > 1).astype(int).values, pd.factorize(S_.lang.astype(str) + half.astype(str))[0]),
                   ('a_units>1', (S_.a_units > 1).astype(int).values, terc)]
    say('\n--- T4 localized vs scattered, rank-biserial within LOC strata (r>0: scattered higher)')
    for gn, g, st in groups:
        for yk, yl in YE[:4] + YB + [('r0_pass', 'passed round 0'), ('final_pass', 'passed (final)')]:
            if yk not in S_: continue
            y = ytrans(S_[yk], yk).values if yk not in ('r0_pass', 'final_pass') else S_[yk].astype(float).values
            r, p, n1, n0 = perm_rbis(y, g, st)
            O['split'].append(dict(group=gn, y=yk, yl=yl, r=r, p=p, n_scat=n1, n_loc=n0,
                                   med_scat=float(np.nanmedian(pd.to_numeric(S_[yk], errors='coerce')[g == 1])) if n1 else None,
                                   med_loc=float(np.nanmedian(pd.to_numeric(S_[yk], errors='coerce')[g == 0])) if n0 else None))
    for gn in {d['group'] for d in O['split']}:
        sub = [d for d in O['split'] if d['group'] == gn and not np.isnan(d['p'])]
        for d, q in zip(sub, bh([d['p'] for d in sub])): d['q'] = q
    for d in O['split']:
        if d.get('p', 1) < .10:
            say(f"  {d['group']:24s} {d['yl']:40s} r {d['r']:+.2f}  p {d['p']:.3f} q {d.get('q', float('nan')):.2f}  median scattered {d['med_scat']:.3g} vs localized {d['med_loc']:.3g}  (n {d['n_scat']}/{d['n_loc']})")
    O['n'] = n; O['mdr'] = mdr(n)

# DeepSWE robustness: main-run only (harness ds-1.1, 40 runs) and without the API/subscription split mattering
S_ = X[(X.bench == 'deepswe') & (X.phase == 'main')]
OUT['deepswe_main'] = {'effort': table('effort', S_, XA + XDS, YE[:4]), 'n': len(S_)}
show(OUT['deepswe_main']['effort'], f'DeepSWE main run only (n={len(S_)}) - T1 robustness')
# auth check: did API-key vs subscription runs differ in effort? (should not)
A = X[(X.bench == 'deepswe') & (X.phase == 'main')]
g = (A.auth == 'api_key').astype(int).values
for yk in ('tool_calls', 'cost_r0', 'n_search'):
    r, p, n1, n0 = perm_rbis(ytrans(A[yk], yk).values, g); say(f'  auth api_key vs subscription: {yk} r {r:+.2f} p {p:.3f} (n {n1}/{n0})')

json.dump(OUT, open(D / 'xb_stats.json', 'w'), indent=1, default=lambda o: None if (isinstance(o, float) and np.isnan(o)) else (o.item() if hasattr(o, 'item') else str(o)))
(D / 'xb_stats.txt').write_text('\n'.join(TXT))
X.to_csv(D / 'xb_runs_merged.csv', index=False)
