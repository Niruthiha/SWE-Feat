#!/usr/bin/env python3
"""xb_qualall.py -- join the 132 trace JSONs (blind Sonnet readers, TRACE_SPEC.md) with spread measures and test, WITHIN each
benchmark, which navigation techniques / modularity reasoning / late discoveries / struggles go with scattering.
Numeric codes: technique counts as SHARES of tool calls; counts of late discoveries, struggles, modularity kinds.
Tests: Spearman (perm B=4000), raw and size-adjusted (code residualised on log10 agent lines); localized (agent changed 1 dir)
vs scattered: rank-biserial within terciles of agent lines (5000 within-stratum shuffles). BH within (bench, family, kind)."""
import json, math, sys
from pathlib import Path
from collections import Counter
import numpy as np, pandas as pd
from scipy import stats as S
SP = Path('$SCRATCH')
A = Path.home() / 'features/xb_analysis'
K = pd.read_csv(A / 'qual_all/KEY_DO_NOT_SHARE.csv'); X = pd.read_csv(A / 'xb_runs_merged.csv')
TECH = ['keyword_search', 'sibling_template', 'caller_or_usage_search', 'definition_lookup', 'reference_following', 'directory_listing',
        'doc_or_readme', 'test_reading', 'recall_jump', 'git_history']
MODK = ['registration', 'exports_public_api', 'interface_or_protocol', 'layering', 'dependency_direction', 'config_or_cli_wiring',
        'cross_package_types', 'plugin_or_backend_dispatch']
STRU = ['env_or_tooling', 'build_errors', 'test_failures', 'locating_code', 'understanding_api', 'scope_uncertainty', 'regression', 'other']
rows, bad = [], []
for f in sorted((SP / 'qual_json').glob('K*.json')):
    try: j = json.loads(open(f, encoding='utf-8').read(), strict=False)
    except Exception as e: bad.append((f.name, str(e)[:80])); continue
    n = max(1, int(j.get('n_tool_calls_approx') or 0)); t = j.get('navigation_techniques') or {}
    r = dict(tid=f.stem, truncated=bool(j.get('trace_truncated')), calls=n, entry=j.get('entry_strategy', ''), primary=j.get('primary_navigation', ''),
             depth=(j.get('exploration_before_first_edit') or {}).get('depth', ''), pre_calls=(j.get('exploration_before_first_edit') or {}).get('calls', np.nan),
             plan=int(bool((j.get('plan') or {}).get('explicit'))), mod_level={'none': 0, 'partial': 1, 'explicit': 2}.get((j.get('modularity_reasoning') or {}).get('level', ''), np.nan),
             edit_pattern=j.get('edit_pattern', ''), late_n=len(j.get('late_discoveries') or []), struggles_n=len(j.get('struggles') or []),
             struggle_calls=sum(int(s.get('approx_calls_spent') or 0) for s in (j.get('struggles') or [])),
             unresolved=sum(1 for s in (j.get('struggles') or []) if s.get('resolved') is False),
             thinking=j.get('thinking_style', ''), notes=j.get('scattering_notes', ''), mod_quote=(j.get('modularity_reasoning') or {}).get('quote', ''))
    for k in TECH: r['tech_' + k] = int(t.get(k) or 0); r['share_' + k] = int(t.get(k) or 0) / n
    kinds = set((j.get('modularity_reasoning') or {}).get('kinds') or [])
    for k in MODK: r['mod_' + k] = int(k in kinds)
    r['mod_kinds_n'] = len(kinds & set(MODK))
    for k in STRU: r['str_' + k] = sum(1 for s in (j.get('struggles') or []) if s.get('type') == k)
    for h in ('search', 'build_or_type_error', 'test_failure', 'reading_code', 'reasoning'):
        r['late_via_' + h] = sum(1 for d in (j.get('late_discoveries') or []) if d.get('how_found') == h)
    ver = set(j.get('verification') or []); r['ver_own_tests'] = int('writes_own_tests' in ver); r['ver_probe'] = int('ad_hoc_probe' in ver); r['ver_existing'] = int('runs_existing_tests' in ver)
    rows.append(r)
Q = pd.DataFrame(rows).merge(K[['tid', 'run', 'bench', 'task']], on='tid').merge(X[['run', 'a_files', 'a_dirs', 'a_dos_dir', 'a_focus', 'a_units', 'g_units', 'a_lines', 'g_lines', 'final_pass', 'r0_pass', 'lang']], on='run')
print(f'JSON parsed {len(rows)} (bad {len(bad)}: {bad[:5]}) joined {len(Q)}  by bench {Q.bench.value_counts().to_dict()}  truncated {int(Q.truncated.sum())}')
Q.to_csv(A / 'qual_all_codes.csv', index=False)
rng = np.random.default_rng(20261124); B = 4000; BG = 5000
def bh(ps):
    ps = np.asarray(ps, float); n = len(ps); o = np.argsort(ps); q = np.empty(n); m = 1.0
    for i in range(n - 1, -1, -1): m = min(m, ps[o[i]] * n / (i + 1)); q[o[i]] = m
    return q
def pspear(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); ok = ~(np.isnan(x) | np.isnan(y)); x, y = x[ok], y[ok]
    if len(x) < 6 or np.ptp(x) == 0 or np.ptp(y) == 0: return np.nan, np.nan
    rx, ry = S.rankdata(x), S.rankdata(y); rx = (rx - rx.mean()) / rx.std(); ry = (ry - ry.mean()) / ry.std(); r = float(np.mean(rx * ry))
    null = rng.permuted(np.tile(ry, (B, 1)), axis=1) @ rx / len(rx); return r, (np.sum(np.abs(null) >= abs(r) - 1e-12) + 1) / (B + 1)
def resid(y, s):
    y, s = np.asarray(y, float), np.asarray(s, float); ok = ~(np.isnan(y) | np.isnan(s)); out = np.full(len(y), np.nan)
    if ok.sum() > 3 and np.ptp(y[ok]) > 0: b = np.polyfit(s[ok], y[ok], 1); out[ok] = y[ok] - np.polyval(b, s[ok])
    return out
def rb_strat(x, g, st):
    x, g, st = np.asarray(x, float), np.asarray(g, int), np.asarray(st); ok = ~np.isnan(x); x, g, st = x[ok], g[ok], st[ok]
    def rb(R, G):
        n1 = G.sum(1); n0 = G.shape[1] - n1; U = G @ R - n1 * (n1 + 1) / 2
        with np.errstate(all='ignore'): return np.where((n1 > 0) & (n0 > 0), 2 * U / (n1 * n0) - 1, np.nan)
    obs, nul, w = [], [], []
    for s in np.unique(st):
        m = st == s
        if g[m].min() == g[m].max(): continue
        R = S.rankdata(x[m]); obs.append(rb(R, g[m][None, :])[0]); nul.append(rb(R, rng.permuted(np.tile(g[m], (BG, 1)), axis=1))); w.append(m.sum())
    if not obs: return np.nan, np.nan
    w = np.array(w, float); r = float(np.dot(obs, w) / w.sum()); null = np.vstack(nul).T @ w / w.sum()
    return r, (np.sum(np.abs(null) >= abs(r) - 1e-12) + 1) / (BG + 1)
CODES = [('share_' + k, k.replace('_', ' ') + ' (share of calls)') for k in TECH] + \
        [('mod_level', 'modularity reasoning (0-2)'), ('mod_kinds_n', 'modularity kinds mentioned')] + [('mod_' + k, 'mod: ' + k.replace('_', ' ')) for k in MODK] + \
        [('late_n', 'late discoveries'), ('late_via_search', 'late discovery via search'), ('late_via_build_or_type_error', 'late discovery via build/type error'),
         ('late_via_test_failure', 'late discovery via test failure'), ('late_via_reasoning', 'late discovery via reasoning'),
         ('struggles_n', 'struggle episodes'), ('struggle_calls', 'calls spent struggling'), ('str_locating_code', 'struggle: locating code'),
         ('str_build_errors', 'struggle: build errors'), ('str_env_or_tooling', 'struggle: env/tooling'), ('str_understanding_api', 'struggle: understanding API'),
         ('str_scope_uncertainty', 'struggle: scope uncertainty'), ('plan', 'explicit plan'), ('pre_calls', 'calls before first edit (reader)')]
XS = [('a_files', 'files changed'), ('a_dirs', 'directories changed'), ('a_dos_dir', 'directory dispersion'), ('a_focus', 'focus (largest-file share)')]
OUT = []
for b in ('deepswe', 'swebench_pro', 'featurebench'):
    D = Q[Q.bench == b].reset_index(drop=True); n = len(D)
    if n < 8: continue
    sz = np.log10(D.a_lines.clip(lower=1)).values
    xs = XS + ([('a_units', 'package units (agent)'), ('g_units', 'package units (task)')] if b == 'deepswe' else [])
    for xk, xl in xs:
        for ck, cl in CODES:
            y = D[ck].astype(float).values
            for kind, yy in (('raw', y), ('size', resid(y, sz))):
                r, p = pspear(D[xk].values, yy); OUT.append(dict(bench=b, family='spearman', kind=kind, x=xk, xl=xl, code=ck, cl=cl, stat=r, p=p, n=n))
    st = pd.qcut(pd.Series(sz).rank(method='first'), 3, labels=False).values; g = (D.a_dirs > 1).astype(int).values
    for ck, cl in CODES:
        r, p = rb_strat(D[ck].astype(float).values, g, st)
        OUT.append(dict(bench=b, family='scattered_vs_localized', kind='strat', x='a_dirs>1', xl='scattered (>1 dir) vs localized', code=ck, cl=cl, stat=r, p=p, n=n,
                        mean_scat=float(D.loc[g == 1, ck].mean()), mean_loc=float(D.loc[g == 0, ck].mean()), n_scat=int(g.sum()), n_loc=int((1 - g).sum())))
R = pd.DataFrame(OUT)
for key, idx in R.groupby(['bench', 'family', 'kind', 'x']).groups.items():
    sub = R.loc[idx]; ok = sub.p.notna(); R.loc[sub.index[ok], 'q'] = bh(sub.p[ok].values)
R.to_csv(A / 'qual_all_tests.csv', index=False)
pd.set_option('display.width', 250)
for b in ('deepswe', 'swebench_pro', 'featurebench'):
    D = Q[Q.bench == b]
    print(f'\n================ {b} n={len(D)} (localized {int((D.a_dirs <= 1).sum())}, scattered {int((D.a_dirs > 1).sum())})')
    print('primary navigation by spread:'); print(pd.crosstab(D.primary, D.a_dirs > 1).rename(columns={False: 'localized', True: 'scattered'}).to_string())
    print('modularity reasoning level by spread:'); print(pd.crosstab(D.mod_level, D.a_dirs > 1).rename(columns={False: 'localized', True: 'scattered'}).to_string())
    S_ = R[(R.bench == b) & (R.p < .05)].sort_values('p')
    for d in S_.itertuples():
        extra = f'  mean scattered {d.mean_scat:.3g} vs localized {d.mean_loc:.3g}' if d.family == 'scattered_vs_localized' else ''
        print(f"  [{d.family[:10]} {d.kind:5s}] {d.xl[:28]:28s} ~ {d.cl[:44]:44s} {d.stat:+.2f} p {d.p:.3f} q {d.q:.2f}{extra}")
print('\nPOOLED (descriptive) means by spread group:')
P = Q.assign(scat=(Q.a_dirs > 1)).groupby('scat')[['share_' + k for k in TECH] + ['mod_level', 'mod_kinds_n', 'late_n', 'struggles_n', 'plan'] + ['mod_' + k for k in MODK]].mean().T
P.columns = ['localized', 'scattered']; print(P.round(3).to_string())
