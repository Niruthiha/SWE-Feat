#!/usr/bin/env python3
"""xb_cues_stats.py -- DeepSWE (n=50): do prompt cues go with navigation / effort / outcome? (SWE-Pro shown as a check.)
Cues (prompt_cues.csv; prompt = the text the agent received): share of reference production files named; share of NEW
functions/classes named; share of CHANGED existing ones named; any function cue (binary); count of named symbols.
Mechanism: did the agent SEARCH for a cued name in round 0 (Grep pattern / grep|rg|ag command text), and how early?
Tests: Spearman, permutation p (B=4000), raw and size-adjusted (y residualised on log10 gold lines, as in xb_stats);
binary cue: rank-biserial within terciles of gold lines, labels shuffled within terciles (5000). BH within each family."""
import json, re, math
import numpy as np, pandas as pd
from scipy import stats as S
from pathlib import Path
A = Path.home() / 'features/xb_analysis'; DS = Path.home() / 'features/SWE-Feat/deepswe/harness'; W = Path('/mnt/c/Users/$USER/SWE-Feat')
X = pd.read_csv(A / 'xb_runs_merged.csv'); C = pd.read_csv(A / 'prompt_cues.csv')
C = C.drop_duplicates(['bench', 'task']); M = X.merge(C.drop(columns=['final_pass']), on=['bench', 'task'], how='left')
M['cue_file_share'] = M.files_named / M.gold_files.clip(lower=1)
M['cue_new_share'] = M.defined_named / M.funcs_defined.clip(lower=1)
M['cue_changed_share'] = M.changed_named / M.funcs_changed.clip(lower=1)
M['cue_names'] = M.defined_named + M.changed_named
M['cue_any'] = (M.cue_names > 0).astype(int)
rng = np.random.default_rng(20261124); B = 4000; BG = 5000

def first_round(path):
    ev = []
    for l in open(path, errors='replace'):
        try: e = json.loads(l)
        except Exception: continue
        ev.append(e)
        if e.get('type') == 'result': break
    return ev
def search_texts(ev):
    out = []
    for e in ev:
        if e.get('type') != 'assistant' or e.get('parent_tool_use_id'): continue
        for c in e.get('message', {}).get('content', []) or []:
            if isinstance(c, dict) and c.get('type') == 'tool_use':
                n, i = c.get('name'), c.get('input') or {}
                if n == 'Grep': out.append(('s', i.get('pattern', '')))
                elif n == 'Glob': out.append(('s', i.get('pattern', '')))
                elif n == 'Bash':
                    cmd = i.get('command', '') or ''
                    out.append(('s' if re.search(r'(^|[\s;&|(])(grep|rg|ag|git\s+grep)\b', cmd) else 'o', cmd))
                else: out.append(('o', json.dumps(i)[:400]))
    return out
def transcript(r):
    if r.bench == 'deepswe': return next(DS.glob(f'runs/{r.run}/rounds/r00/transcript.jsonl'))
    d = W / ('swebench-pro' if r.bench == 'swebench_pro' else 'featurebench') / 'runs' / r.run
    return d / 'attempt1.transcript.jsonl' if (d / 'attempt1.transcript.jsonl').exists() else d / 'transcript.jsonl'
used, first_at, share_s = [], [], []
for r in M.itertuples():
    names = [n for n in (str(r.defined_named_list) + ';' + str(r.changed_named_list)).split(';') if n and n != 'nan']
    if not names: used.append(np.nan); first_at.append(np.nan); share_s.append(np.nan); continue
    calls = search_texts(first_round(transcript(r)))
    pat = re.compile(r'(?<!\w)(' + '|'.join(re.escape(n) for n in names) + r')(?!\w)')
    hits = [i for i, (k, t) in enumerate(calls) if k == 's' and pat.search(t)]
    ns = sum(1 for k, _ in calls if k == 's')
    used.append(int(bool(hits))); first_at.append((hits[0] + 1) if hits else np.nan); share_s.append(len(hits) / ns if ns else 0.0)
M['searched_cued_name'] = used; M['first_cued_search_call'] = first_at; M['share_searches_cued'] = share_s

def bh(ps):
    ps = np.asarray(ps, float); n = len(ps); o = np.argsort(ps); q = np.empty(n); m = 1.0
    for i in range(n - 1, -1, -1): m = min(m, ps[o[i]] * n / (i + 1)); q[o[i]] = m
    return q
def pspear(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); ok = ~(np.isnan(x) | np.isnan(y)); x, y = x[ok], y[ok]
    if len(x) < 6 or np.ptp(x) == 0 or np.ptp(y) == 0: return np.nan, np.nan, len(x)
    rx, ry = S.rankdata(x), S.rankdata(y); rx = (rx - rx.mean()) / rx.std(); ry = (ry - ry.mean()) / ry.std(); r = float(np.mean(rx * ry))
    null = rng.permuted(np.tile(ry, (B, 1)), axis=1) @ rx / len(rx)
    return r, (np.sum(np.abs(null) >= abs(r) - 1e-12) + 1) / (B + 1), len(x)
def resid(y, s):
    y, s = np.asarray(y, float), np.asarray(s, float); ok = ~(np.isnan(y) | np.isnan(s)); out = np.full(len(y), np.nan)
    if ok.sum() > 3: b = np.polyfit(s[ok], y[ok], 1); out[ok] = y[ok] - np.polyval(b, s[ok])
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
LOGY = {'tool_calls', 'n_search', 'files_read', 'cost_r0'}; LOG1 = {'calls_pre_edit', 'searches_pre_edit', 'files_read_pre_edit', 'n_test_run'}
def tr(v, k):
    v = pd.to_numeric(v, errors='coerce').astype(float)
    return np.log10(v.clip(lower=1e-3)) if k in LOGY else np.log10(1 + v) if k in LOG1 else v
CUES = [('cue_file_share', 'share of ref. files named'), ('cue_new_share', 'share of NEW functions/classes named'),
        ('cue_changed_share', 'share of CHANGED functions/classes named'), ('cue_names', 'number of named symbols')]
YS = [('calls_pre_edit', 'calls before first edit'), ('share_pre_edit', 'share of calls before first edit'), ('searches_pre_edit', 'searches before first edit'),
      ('files_read_pre_edit', 'files read before first edit'), ('search_share', 'search share'), ('gold_found_pre_edit', 'ref. files opened before first edit'),
      ('gold_found_by_end', 'ref. files ever opened'), ('nav_search', 'ref. files first seen via search'), ('nav_prompt', 'ref. files named in prompt (nav)'),
      ('nav_unseen_touched', 'ref. files edited unseen'), ('nav_not_found', 'ref. files never opened'), ('a_extra', 'agent files outside reference'),
      ('tool_calls', 'tool calls r0'), ('n_search', 'searches r0'), ('files_read', 'files read r0'), ('cost_r0', 'cost r0'), ('n_test_run', 'test runs r0')]
OUT = []
for bench in ('deepswe', 'swebench_pro'):
    D = M[M.bench == bench].reset_index(drop=True); n = len(D)
    sz = np.log10(D.g_lines.clip(lower=1)).values
    print(f'\n=========== {bench}  n={n}  (min detectable |rho| {math.tanh((1.959964 + .841621) / math.sqrt(n - 3)):.2f})')
    print(f"cue prevalence: file named {int((D.files_named > 0).sum())}, new def named {int((D.defined_named > 0).sum())}, changed named {int((D.changed_named > 0).sum())}, any function cue {int(D.cue_any.sum())}/{n}")
    sc = D[D.cue_any == 1]
    print(f"of runs with a function cue: searched for a cued name in round 0 {int(sc.searched_cued_name.sum())}/{len(sc)}; first such search at call {sc.first_cued_search_call.median():.0f} (median); "
          f"share of searches that use a cued name {sc.share_searches_cued.median():.2f} (median)")
    fam = []
    for ck, cl in CUES:
        for yk, yl in YS:
            y = tr(D[yk], yk).values
            for kind, yy in (('raw', y), ('size', resid(y, sz))):
                r, p, nn = pspear(D[ck].values, yy); fam.append(dict(bench=bench, test='spearman', kind=kind, cue=ck, cl=cl, y=yk, yl=yl, stat=r, p=p, n=nn))
    st = pd.qcut(pd.Series(sz).rank(method='first'), 3, labels=False).values
    for yk, yl in YS + [('r0_pass', 'passed round 0'), ('final_pass', 'passed (final)')]:
        y = tr(D[yk], yk).values if yk not in ('r0_pass', 'final_pass') else D[yk].astype(float).values
        r, p = rb_strat(y, D.cue_any.values, st); fam.append(dict(bench=bench, test='any-cue vs none (LOC strata)', kind='strat', cue='cue_any', cl='any function cue', y=yk, yl=yl, stat=r, p=p, n=n))
    # mechanism: did searching a cued name go with finding reference files earlier?
    E = D[D.cue_any == 1].reset_index(drop=True); st2 = pd.qcut(pd.Series(np.log10(E.g_lines.clip(lower=1))).rank(method='first'), 2, labels=False).values
    for yk, yl in [('gold_found_pre_edit', 'ref. files opened before first edit'), ('calls_pre_edit', 'calls before first edit'), ('nav_search', 'ref. files first seen via search'), ('final_pass', 'passed (final)')]:
        y = tr(E[yk], yk).values if yk != 'final_pass' else E[yk].astype(float).values
        r, p = rb_strat(y, E.searched_cued_name.fillna(0).astype(int).values, st2)
        fam.append(dict(bench=bench, test='searched cued name vs not (within cued runs)', kind='mech', cue='searched_cued_name', cl='searched a cued name', y=yk, yl=yl, stat=r, p=p, n=len(E)))
    for key in {(d['test'], d['kind']) for d in fam}:
        sub = [d for d in fam if (d['test'], d['kind']) == key and not np.isnan(d['p'])]
        for d, q in zip(sub, bh([d['p'] for d in sub])): d['q'] = q
    OUT += fam
    for d in fam:
        if d['p'] < .10 or (d['test'] != 'spearman'):
            if d['test'] == 'spearman' or d['p'] < .2 or d['y'] in ('final_pass', 'r0_pass', 'calls_pre_edit', 'gold_found_pre_edit'):
                print(f"  [{d['test'][:34]:34s} {d['kind']:5s}] {d['cl'][:38]:38s} ~ {d['yl']:38s} {d['stat']:+.2f}  p {d['p']:.3f}  q {d.get('q', float('nan')):.2f}")
pd.DataFrame(OUT).to_csv(A / 'cue_tests.csv', index=False)
M[M.bench == 'deepswe'][['task', 'lang', 'final_pass', 'files_named', 'gold_files', 'defined_named', 'funcs_defined', 'changed_named', 'funcs_changed', 'cue_any',
                         'searched_cued_name', 'first_cued_search_call', 'share_searches_cued', 'calls_pre_edit', 'gold_found_pre_edit', 'search_share', 'tool_calls']].to_csv(A / 'cue_runs_deepswe.csv', index=False)
