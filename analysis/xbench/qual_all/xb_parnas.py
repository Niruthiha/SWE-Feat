#!/usr/bin/env python3
"""Did information hiding (Parnas) help? Operationalised from the blind trace codes (TRACE_SPEC.md):
  HIDDEN  = the agent extended the system through an existing extension point: modularity kinds include
            plugin_or_backend_dispatch or registration or interface_or_protocol, AND NOT cross_package_types/layering
            (the change slots in behind an existing interface without re-shaping shared types or layers)
  LEAKY   = modularity kinds include cross_package_types or layering (a shared type or a layer boundary had to change)
  NEITHER = no boundary reasoning of these kinds (mostly single-spot changes)
Compare HIDDEN vs LEAKY within each benchmark at equal size (terciles of agent lines; labels shuffled within terciles):
spread (files, dirs), effort (tool calls, files read), late discoveries, struggles, round-0 pass, final pass.
Plus: quote mining of the readers' verbatim quotes for hiding vocabulary."""
import json, re
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats as S
A = Path.home() / 'features/xb_analysis'
SP = Path('$SCRATCH')
Q = pd.read_csv(A / 'qual_all_codes.csv'); X = pd.read_csv(A / 'xb_runs_merged.csv')
Q = Q.merge(X[['run', 'tool_calls', 'files_read', 'n_search', 'g_files', 'g_dirs']], on='run', how='left')
ext = (Q.mod_plugin_or_backend_dispatch + Q.mod_registration + Q.mod_interface_or_protocol) > 0
leak = (Q.mod_cross_package_types + Q.mod_layering) > 0
Q['ih'] = np.where(leak, 'leaky', np.where(ext, 'hidden', 'neither'))
rng = np.random.default_rng(20261124); BG = 5000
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
def bh(ps):
    ps = np.asarray(ps, float); n = len(ps); o = np.argsort(ps); q = np.empty(n); m = 1.0
    for i in range(n - 1, -1, -1): m = min(m, ps[o[i]] * n / (i + 1)); q[o[i]] = m
    return q
YS = [('a_files', 'files changed'), ('a_dirs', 'directories changed'), ('tool_calls', 'tool calls r0'), ('files_read', 'files read r0'),
      ('late_n', 'late discoveries'), ('struggles_n', 'struggle episodes'), ('str_locating_code', 'struggle: locating code'),
      ('str_scope_uncertainty', 'struggle: scope uncertainty'), ('r0_pass', 'passed round 0'), ('final_pass', 'passed (final)')]
print('category counts:'); print(pd.crosstab(Q.bench, Q.ih).to_string())
OUT = []
for b in ('deepswe', 'swebench_pro', 'featurebench'):
    D = Q[(Q.bench == b) & (Q.ih != 'neither')].reset_index(drop=True)
    st = pd.qcut(pd.Series(np.log10(D.a_lines.clip(lower=1))).rank(method='first'), 3, labels=False).values
    g = (D.ih == 'hidden').astype(int).values
    res = []
    for yk, yl in YS:
        r, p = rb_strat(D[yk].astype(float).values, g, st)
        res.append(dict(bench=b, y=yl, r=r, p=p, med_hidden=D.loc[g == 1, yk].mean(), med_leaky=D.loc[g == 0, yk].mean(), n_h=int(g.sum()), n_l=int((1 - g).sum())))
    ok = [x for x in res if not np.isnan(x['p'])]
    for x, q in zip(ok, bh([x['p'] for x in ok])): x['q'] = q
    OUT += res
    print(f'\n== {b}: hidden (extension point) n={int(g.sum())} vs leaky (shared types / layering) n={int((1 - g).sum())}; r<0 = hidden has LESS, at equal size')
    for x in res: print(f"   {x['y']:28s} mean hidden {x['med_hidden']:7.2f} | leaky {x['med_leaky']:7.2f} | r {x['r']:+.2f} p {x['p']:.3f} q {x.get('q', float('nan')):.2f}")
pd.DataFrame(OUT).to_csv(A / 'parnas_tests.csv', index=False)
# quote mining
K = pd.read_csv(A / 'qual_all/KEY_DO_NOT_SHARE.csv')
VOC = re.compile(r'(?i)\b(interface|abstract|protocol|encapsulat\w*|private|internal|hide|hidden|behind|registry|register\w*|plugin|dispatch\w*|backend\w*|extension point|hook|adapter|facade|boundary|leak\w*|public api|export\w*)\b')
hits = []
for f in sorted((SP / 'qual_json').glob('K*.json')):
    j = json.loads(f.read_text(encoding='utf-8'), strict=False); tid = f.stem
    texts = [('modularity', (j.get('modularity_reasoning') or {}).get('quote', ''))] + [('decision', d.get('rationale_quote', '') + ' || ' + d.get('decision', '')) for d in (j.get('key_decisions') or [])] + [('notes', j.get('scattering_notes', ''))]
    for kind, t in texts:
        if t and VOC.search(t): hits.append(dict(tid=tid, kind=kind, text=t[:230]))
H = pd.DataFrame(hits).merge(Q[['tid', 'bench', 'task', 'ih', 'a_files', 'a_dirs', 'late_n', 'final_pass']], on='tid')
H.to_csv(A / 'parnas_quotes.csv', index=False)
print(f'\nquotes with hiding vocabulary: {len(H)} from {H.tid.nunique()} runs; by category {H.drop_duplicates("tid").ih.value_counts().to_dict()}')
for cat in ('hidden', 'leaky'):
    print(f'\n--- examples, {cat}')
    for x in H[(H.ih == cat) & (H.kind != 'notes')].drop_duplicates('tid').sample(min(7, (H.ih == cat).sum()), random_state=3).itertuples():
        print(f"   [{x.bench[:5]} {x.task[:28]:28s} files {x.a_files:>2} dirs {x.a_dirs:>2} late {x.late_n} pass {x.final_pass}] {x.text[:200]}")
print('\n--- scattering notes that mention hiding/leaking explicitly')
for x in H[(H.kind == 'notes') & H.text.str.contains(r'(?i)leak|behind|interface|plugin|registry|dispatch')].head(10).itertuples():
    print(f"   [{x.bench[:5]} {x.ih:7s} files {x.a_files:>2}] {x.text[:200]}")
