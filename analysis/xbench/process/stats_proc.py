#!/usr/bin/env python3
"""stats_proc.py -- how process measures (build_proc.py) vary with scatter, per benchmark (never pooled).
Main: Spearman partial r (all variables ranked, controls residualised) of each process measure with
  units   = log a0_units (number of places, round-0 agent diff)        control log a0_lines
  dist    = a0_dist_mean (mean pairwise directory distance, agent)    control log a0_lines
  g_units = log g_units (number of places, reference patch)           control log g_lines
percentile bootstrap CI (2000), BH within benchmark x family (across the 3 predictors and the family's measures).
Robustness (raw p, not in the BH family): (R1) + log n_actions as an extra control (is it more than overall activity?),
(R2) distance + log a0_units (distance beyond the number of places), (R3) g_dist_mean controlling log g_lines.
Size check: partial r of each measure with log a0_lines alone (does the measure simply track size?).
Tertiles: residual of log units on log lines within benchmark -> lowest vs highest tertile, medians (descriptive).
Outputs: process_runs.csv, stats_main.csv, stats_robust.csv, tertiles.csv, tables.md"""
import math, warnings
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats
warnings.filterwarnings('ignore')
O = Path(__file__).resolve().parent; AD = O.parent / 'ana_dist'
rng = np.random.default_rng(20261130)
BENCH = ['featurebench', 'swebench_pro', 'deepswe']; BS = {'featurebench': 'FB', 'swebench_pro': 'SWE-Pro', 'deepswe': 'DS'}
P = pd.read_csv(O / 'process_runs_raw.csv')
L = pd.read_csv(AD / 'runs_locdist.csv')
keep = ['run', 'a0_files', 'a0_lines', 'a0_units', 'a0_dirs', 'a0_dist_mean', 'a0_imp_mean', 'g_files', 'g_lines', 'g_units', 'g_dist_mean',
        'tool_calls', 'cost_r0', 'r0_pass', 'seed_in_gold']
D = P.merge(L[keep], on='run', how='left'); assert len(D) == 132
D.to_csv(O / 'process_runs.csv', index=False)
lg = lambda s: np.log10(s.astype(float).clip(lower=1))
D['X_units'] = lg(D.a0_units); D['X_dist'] = D.a0_dist_mean.astype(float); D['C_lines'] = lg(D.a0_lines)
D['X_gunits'] = lg(D.g_units); D['C_glines'] = lg(D.g_lines); D['X_gdist'] = D.g_dist_mean.astype(float)
D['C_acts'] = lg(D.n_actions)
l1 = lambda c: (lambda d: np.log10(d[c].astype(float) + 1))
idn = lambda c: (lambda d: d[c].astype(float))
multi = lambda c, k=2: (lambda d: d[c].where(d.n_order_files >= k).astype(float))
FAM = {
 'phase': {'share of actions before first edit': idn('share_pre_edit_act'),
           'probes/program runs before first edit (log)': l1('pre_edit_probes'),
           'edit->verify cycles (log)': l1('edit_verify_cycles'),
           'exploration episodes after first edit (log)': l1('explore_blocks_after_edit'),
           'verification interleaved between edits (0/1)': idn('verif_interleaved'),
           'share of verification before last edit': idn('verif_before_last_edit_share'),
           'longest edit run / edit actions': idn('longest_edit_run_share'),
           'edit passes per file (mean)': idn('passes_per_file_mean'),
           'share of files edited in >1 pass': idn('share_files_multi_pass'),
           'edit actions per edited file': idn('edit_actions_per_file')},
 'order': {'bottom-up share, direct import pairs (>=2 files)': multi('bottomup_direct'),
           'bottom-up share, pre-existing definitions only': multi('bottomup_direct_old'),
           'edit-order locality ratio (>=3 files; <1 = area by area)': multi('edit_locality_ratio', 3),
           'share of directory moves that return (>=2 files)': multi('dir_return_share'),
           'read-order vs edit-order concordance (>=2 files)': multi('read_edit_concord'),
           'edited files read before their first edit (share)': idn('edited_read_before_share')},
 'search': {'exact-identifier searches (share)': idn('spat_ident'),
            'concept/keyword searches (share)': idn('spat_concept'),
            'regex/alternation searches (share)': idn('spat_pattern'),
            'alternation (a|b|c) searches (share)': idn('spat_alt'),
            'repo-wide searches (share)': idn('sscope_wide'),
            'directory-scoped searches (share)': idn('sscope_scoped'),
            'single-file searches (share)': idn('sscope_file'),
            'refined queries (share)': idn('search_refine_share'),
            'search->read conversion': idn('search_to_read'),
            'search terms taken from the prompt (share)': idn('search_terms_in_prompt'),
            'searches with context lines (share)': idn('search_ctx_share')},
 'reading': {'repo files read per place': idn('files_read_per_place'),
             'partial reads (share)': idn('reads_partial_share'),
             're-reads (share of reads)': idn('reread_share2'),
             'test files among files read (share)': idn('test_read_share'),
             'unchanged production files read (log)': l1('unchanged_prod_read'),
             'sibling/analogous among unchanged files read (share)': idn('sibling_analog_share'),
             'changed files among files read (share)': idn('changed_read_share'),
             'dependency/library files read (share)': idn('ext_read_share')},
 'planning': {'assistant text before first edit (log chars)': l1('pre_edit_text_chars'),
              'list-style plan before first edit (0/1)': idn('pre_edit_list_plan'),
              'plan recall (changed files named before first edit)': idn('plan_recall')},
 'verification': {'verification actions (log)': l1('n_verif'),
                  'tests among verification (share)': idn('verif_test_share'),
                  'build/typecheck/lint among verification (share)': idn('verif_build_share'),
                  'ad-hoc scripts + program runs among verification (share)': idn('verif_adhoc_share'),
                  'wrote new tests (0/1)': idn('wrote_tests'),
                  'ran the program end-to-end (0/1)': idn('any_e2e'),
                  'targeted (not whole-suite) test runs (share)': idn('test_share_targeted'),
                  'first test run position (share of actions)': idn('first_test_pos'),
                  'first verification position (share of actions)': idn('first_verif_pos'),
                  'verification actions after last edit (log)': l1('verif_after_last_edit'),
                  'changed files covered by targeted verification (share)': idn('verif_cover_targeted'),
                  'verified modules / changed modules': idn('verif_mods_ratio'),
                  'git diff/status self-review (log)': l1('git_diff_review')}}
for fam, ms in FAM.items():
    for m, f in ms.items(): D['M::' + m] = f(D)

def pcor(x, y, Z):
    if Z.shape[1]:
        Zc = np.column_stack([np.ones(len(x)), Z])
        x = x - Zc @ np.linalg.lstsq(Zc, x, rcond=None)[0]; y = y - Zc @ np.linalg.lstsq(Zc, y, rcond=None)[0]
    if x.std() < 1e-12 or y.std() < 1e-12: return np.nan
    return float(np.corrcoef(x, y)[0, 1])
def sp(d, x, y, z, nb):
    M = d[[x, y] + z].dropna(); n = len(M)
    if n < 8 or M[x].nunique() < 3 or M[y].nunique() < 2: return dict(n=n, r=np.nan, lo=np.nan, hi=np.nan, p=np.nan)
    R = M.rank().values; r = pcor(R[:, 0], R[:, 1], R[:, 2:])
    if np.isnan(r): return dict(n=n, r=np.nan, lo=np.nan, hi=np.nan, p=np.nan)
    k = len(z); df = n - 2 - k; t = r * math.sqrt(df / max(1e-12, 1 - r * r)); p = 2 * stats.t.sf(abs(t), df)
    V = M.values; bs = []
    for _ in range(nb):
        i = rng.integers(0, n, n); S = stats.rankdata(V[i], axis=0); bs.append(pcor(S[:, 0], S[:, 1], S[:, 2:]))
    bs = np.array(bs, float); bs = bs[~np.isnan(bs)]
    return dict(n=n, r=r, lo=np.percentile(bs, 2.5) if len(bs) else np.nan, hi=np.percentile(bs, 97.5) if len(bs) else np.nan, p=p)
def bh(p):
    p = np.asarray(p, float); q = np.full(len(p), np.nan); ok = ~np.isnan(p)
    if ok.sum():
        pp = p[ok]; o = np.argsort(pp); m = len(pp); qq = np.empty(m); cur = 1.0
        for i in range(m - 1, -1, -1): cur = min(cur, pp[o[i]] * m / (i + 1)); qq[o[i]] = cur
        q[ok] = qq
    return q

PRED = {'units': ('X_units', ['C_lines']), 'dist': ('X_dist', ['C_lines']), 'g_units': ('X_gunits', ['C_glines'])}
ROB = {'units|+acts': ('X_units', ['C_lines', 'C_acts']), 'dist|+acts': ('X_dist', ['C_lines', 'C_acts']),
       'g_units|+acts': ('X_gunits', ['C_glines', 'C_acts']), 'dist|+units': ('X_dist', ['C_lines', 'X_units']),
       'g_dist': ('X_gdist', ['C_glines']), 'lines_only': ('C_lines', [])}
main, rob = [], []
for b in BENCH:
    d = D[D.bench == b]
    for fam, ms in FAM.items():
        for m in ms:
            y = 'M::' + m
            for pn, (x, z) in PRED.items():
                main.append(dict(bench=b, family=fam, measure=m, pred=pn, **sp(d, x, y, z, 2000)))
            for pn, (x, z) in ROB.items():
                rob.append(dict(bench=b, family=fam, measure=m, pred=pn, **sp(d, x, y, z, 1000)))
    print('done', b, flush=True)
M = pd.DataFrame(main); R = pd.DataFrame(rob)
M['q'] = np.nan
for (b, f), g in M.groupby(['bench', 'family']): M.loc[g.index, 'q'] = bh(g.p.values)
M.to_csv(O / 'stats_main.csv', index=False); R.to_csv(O / 'stats_robust.csv', index=False)

# ---------------- tertiles (descriptive)
T = []
for b in BENCH:
    d = D[D.bench == b].copy()
    X = np.column_stack([np.ones(len(d)), d.C_lines]); res = d.X_units - X @ np.linalg.lstsq(X, d.X_units, rcond=None)[0]
    d['ter'] = pd.qcut(res.rank(method='first'), 3, labels=['low', 'mid', 'high'])
    for t in ('low', 'high'):
        s = d[d.ter == t]
        row = dict(bench=b, tertile=t, n=len(s), med_units=s.a0_units.median(), med_lines=s.a0_lines.median(), med_files=s.a0_files.median(),
                   med_dist=s.a0_dist_mean.median(), med_actions=s.n_actions.median())
        for fam, ms in FAM.items():
            for m in ms: row[m] = s['M::' + m].mean()
        T.append(row)
T = pd.DataFrame(T); T.to_csv(O / 'tertiles.csv', index=False)

# ---------------- tables.md
def fmt(r): return '' if pd.isna(r.r) else f"{r.r:+.2f} [{r.lo:+.2f},{r.hi:+.2f}]{'**' if r.q < .05 else '*' if r.q < .10 else ''}"
out = ['# Tables (generated by stats_proc.py)', '',
       'Cells: Spearman partial r [bootstrap 95% CI]; ** BH q<.05, * q<.10 (BH within benchmark x family, over the 3 predictors).',
       'units = log number of places (distinct functions/classes changed, round-0 agent diff) | dist = mean directory distance between changed files (agent) | '
       'g_units = places in the reference patch. Controls: log lines of the same side.', '']
mdr = {b: math.tanh((1.96 + 0.8416) / math.sqrt(max((D.bench == b).sum() - 4, 1))) for b in BENCH}
out.append('Minimal detectable |r| (80% power, n-1 control): ' + ', '.join(f'{BS[b]} {mdr[b]:.2f}' for b in BENCH)); out.append('')
for fam, ms in FAM.items():
    out.append(f'## {fam}'); out.append('')
    out.append('| measure | ' + ' | '.join(f'{BS[b]} {p}' for p in PRED for b in BENCH) + ' |')
    out.append('|---' * (1 + 3 * len(PRED)) + '|')
    for m in ms:
        cells = []
        for p in PRED:
            for b in BENCH:
                r = M[(M.bench == b) & (M.measure == m) & (M.pred == p)].iloc[0]; cells.append(fmt(r) + f" n={r.n}" if not pd.isna(r.r) else f'n={r.n}')
        out.append(f'| {m} | ' + ' | '.join(cells) + ' |')
    out.append('')
out.append('## Robustness (raw p; ^ p<.05, ~ p<.10)'); out.append('')
out.append('| measure | pred | ' + ' | '.join(BS[b] for b in BENCH) + ' |'); out.append('|---|---|---|---|---|')
for fam, ms in FAM.items():
    for m in ms:
        for p in ROB:
            cells = []
            for b in BENCH:
                r = R[(R.bench == b) & (R.measure == m) & (R.pred == p)].iloc[0]
                cells.append('' if pd.isna(r.r) else f"{r.r:+.2f} [{r.lo:+.2f},{r.hi:+.2f}]{'^' if r.p < .05 else '~' if r.p < .10 else ''}")
            out.append(f'| {m} | {p} | ' + ' | '.join(cells) + ' |')
out.append(''); out.append('## Tertiles of places at matched lines (residual of log units on log lines), means'); out.append('')
cols = ['n', 'med_units', 'med_lines', 'med_files', 'med_dist', 'med_actions'] + [m for ms in FAM.values() for m in ms]
out.append('| | ' + ' | '.join(f'{BS[b]} {t}' for b in BENCH for t in ('low', 'high')) + ' |'); out.append('|---' * 7 + '|')
for c in cols:
    out.append(f'| {c} | ' + ' | '.join(f"{T[(T.bench == b) & (T.tertile == t)][c].iloc[0]:.2f}" for b in BENCH for t in ('low', 'high')) + ' |')
(O / 'tables.md').write_text('\n'.join(out) + '\n')

# ---------------- console summary
pd.set_option('display.width', 250); pd.set_option('display.max_rows', 500)
M['cell'] = M.apply(lambda r: '' if pd.isna(r.r) else f"{r.r:+.2f}{'**' if r.q < .05 else '*' if r.q < .10 else ''}", axis=1)
W = M.pivot_table(index=['family', 'measure'], columns=['pred', 'bench'], values='cell', aggfunc='first')
print(W.to_string())
R['cell'] = R.apply(lambda r: '' if pd.isna(r.r) else f"{r.r:+.2f}{'^' if r.p < .05 else '~' if r.p < .10 else ''}", axis=1)
print(R.pivot_table(index=['family', 'measure'], columns=['pred', 'bench'], values='cell', aggfunc='first').to_string())
