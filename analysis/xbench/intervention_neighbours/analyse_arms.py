"""Outcome analysis for the NEIGHBOURS arm vs fresh base reruns (FeatureBench, goal-only prompt). Fixed before any run.

Arms: base = runs/<ts>-<task>-s<k>-goalrw (started on/after SINCE), nb = runs/<ts>-<task>-s<k>-goalrw-nb.
Unit: a needed file = a production file in the reference (gold) patch that existed before the task, minus the seed
(the agent's first landed production edit in round 0). Same rules as places_distance/build_locdist.py.

PRIMARY (round 0):
  P1 miss rate   = needed files not opened or edited before the seed edit landed (the 'first' note targets this).
  P2 never found = needed files never opened or edited in round 0 (the 'each' notes target this).
  Test: per-file logit with task fixed effects, arm coefficient (odds ratio, 95% CI); plus per-task paired difference
  (nb minus base share; sign test across tasks). With ~12 tasks this is a pilot: report effect sizes and CIs.
SECONDARY: import-hop slope of P1 by arm (graph = the arm's own neighbours_graph.json for the task, same tree for both
  arms); round-0 tool calls and distinct files read (the cost of the notes); notes shown and files listed (hook log);
  first-attempt success (descriptive only).
Usage: python analyse_arms.py [SINCE=20261201]. Writes arms_perfile.csv, arms_runs.csv, prints the tables."""
import json, re, sys
from collections import deque
from pathlib import Path
import numpy as np, pandas as pd
import statsmodels.formula.api as smf
from scipy.stats import binomtest
HOME = Path.home(); H = Path(__file__).resolve().parent
L = HOME / 'features/fbrun/featurebench/harness'
SINCE = sys.argv[1] if len(sys.argv) > 1 else '20261201'
RUNS = Path(sys.argv[2]) if len(sys.argv) > 2 else L / 'runs'   # 2nd arg only to validate on the published runs
src = (HOME / 'features/xb_analysis/xb_extract.py').read_text(); ns = {}
exec(src[:src.index('# ---------------- benchmark adapters')], ns)
load_events, categorize, touched_paths, prod = ns['load_events'], ns['categorize'], ns['touched_paths'], ns['prod']

def gold_files(p):
    out, new, cur = {}, set(), None
    for l in open(p, errors='replace'):
        if l.startswith('diff --git '): cur = l.split(' b/', 1)[1].strip()
        elif l.startswith('--- /dev/null') and cur: new.add(cur)
        elif cur and l.startswith(('+', '-')) and not l.startswith(('+++', '---')) and l[1:].strip(): out[cur] = out.get(cur, 0) + 1
    return {f: n for f, n in out.items() if prod(f) and f not in new}

def hops(G, a, b, cap=6):
    adj = lambda u: set(G['imports'].get(u, [])) | set(G['imported_by'].get(u, []))
    seen, q = {a: 0}, deque([a])
    while q:
        u = q.popleft()
        if u == b: return seen[u]
        if seen[u] >= cap: continue
        for v in adj(u):
            if v not in seen: seen[v] = seen[u] + 1; q.append(v)
    return cap + 1

runs, files = [], []
for d in sorted(RUNS.glob('2*')):
    m = re.match(r'(\d{8})-\d{6}-(.+)-s(\d+)-goalrw(-nb)?$', d.name)
    if not m or m.group(1) < SINCE: continue
    arm = 'nb' if m.group(4) else 'base'
    tr = d / 'rounds/r00/transcript.jsonl'; mt = d / 'metrics.json'
    if not tr.exists() or not mt.exists(): continue
    iid = json.load(open(mt))['instance_id']
    gp_ = L / 'tasks' / iid / 'gold.patch'
    needed = gold_files(gp_ if gp_.exists() else HOME / 'features/xb_analysis/fb_gold' / f'{iid}.patch')
    seen_at, seed, seed_i, n_calls, reads = {}, None, None, 0, set()
    for e in load_events(tr):
        if e.get('type') != 'assistant': continue
        for c in (e.get('message', {}).get('content') or []):
            if not (isinstance(c, dict) and c.get('type') == 'tool_use'): continue
            name, inp = c.get('name'), c.get('input') or {}; cats, cmd = categorize(name, inp)
            for p in touched_paths(name, inp, cmd):
                rel = p.replace('/testbed/', ''); seen_at.setdefault(rel, n_calls)
                if {'read', 'read_partial'} & set(cats): reads.add(rel)
                if seed is None and 'edit' in cats and prod(rel): seed, seed_i = rel, n_calls
            n_calls += 1
    gp = d / 'neighbours_graph.json'
    log = [json.loads(l) for l in open(d / 'neighbours/log.jsonl')] if (d / 'neighbours/log.jsonl').exists() else []
    rows = []
    for f, n in needed.items():
        if f == seed: continue
        t = seen_at.get(f)
        rows.append(dict(run=d.name, task=m.group(2), arm=arm, file=f, lines=n, missed=int(t is None or seed_i is None or t >= seed_i), never=int(t is None)))
    files += rows
    acc = (d / 'rounds/r00/accept_result').read_text().strip() if (d / 'rounds/r00/accept_result').exists() else ''
    runs.append(dict(run=d.name, task=m.group(2), arm=arm, seed=seed, needed=len(rows), missed=sum(r['missed'] for r in rows), never=sum(r['never'] for r in rows),
                     r0_calls=n_calls, r0_files_read=len(reads), notes=sum(1 for x in log if x.get('note', x.get('shown'))), listed=sum(len(x.get('listed', [])) for x in log),
                     r0_accept=acc))
F, R = pd.DataFrame(files), pd.DataFrame(runs)
if F.empty: print('no runs on/after', SINCE); sys.exit(0)
# import hops from the seed, on the task's graph (taken from any nb run of the task: same tree in both arms)
graphs = {}
for d in L.glob('runs/*-goalrw-nb'):
    if (d / 'neighbours_graph.json').exists(): graphs.setdefault(re.sub(r'^\d{8}-\d{6}-|-s\d+-goalrw-nb$', '', d.name), json.load(open(d / 'neighbours_graph.json')))
seeds = R.set_index('run').seed.to_dict()
F['hops'] = [hops(graphs[t], seeds[r], f) if t in graphs and seeds.get(r) else np.nan for r, t, f in zip(F.run, F.task, F.file)]
F['loglines'] = np.log10(F.lines.clip(lower=1) + 1); F['nb'] = (F.arm == 'nb').astype(int)
F.to_csv(H / 'arms_perfile.csv', index=False); R.to_csv(H / 'arms_runs.csv', index=False)
print(R.groupby('arm')[['needed', 'missed', 'never', 'r0_calls', 'r0_files_read', 'notes', 'listed']].sum().to_string())
for y in ('missed', 'never'):
    print(f'\n== {y}: share by arm', F.groupby('arm')[y].mean().round(3).to_dict())
    try:
        fit = smf.logit(f'{y} ~ nb + loglines + C(task)', F).fit(disp=0)
        lo, hi = fit.conf_int().loc['nb']; print(f'   task-FE logit: OR {np.exp(fit.params.nb):.2f} [{np.exp(lo):.2f}, {np.exp(hi):.2f}], p {fit.pvalues.nb:.3f}')
    except Exception as e: print('   logit failed:', e)
    T = F.groupby(['task', 'arm'])[y].mean().unstack()
    if {'nb', 'base'} <= set(T.columns):
        dlt = (T.nb - T.base).dropna(); k = int((dlt < 0).sum()); n = int((dlt != 0).sum())
        print(f'   per task (nb - base): median {dlt.median():+.3f}; lower in {k} of {n} tasks with a difference; sign test p {binomtest(k, n).pvalue if n else float("nan"):.3f}')
if F.hops.notna().any():
    try:
        fit = smf.logit('missed ~ hops * nb + loglines + C(task)', F.dropna(subset=['hops'])).fit(disp=0)
        print(f'\n== hop slope: base OR/hop {np.exp(fit.params.hops):.2f}; nb x hops interaction OR {np.exp(fit.params["hops:nb"]):.2f} (p {fit.pvalues["hops:nb"]:.3f})')
    except Exception as e: print('hop model failed:', e)
print('\nfirst-attempt success (descriptive):', R.groupby('arm').r0_accept.value_counts().to_dict())
