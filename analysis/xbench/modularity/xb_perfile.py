#!/usr/bin/env python3
"""xb_perfile.py -- FeatureBench, one row per reference file (seed file excluded): what predicts that the agent MISSES it
(first touched only after its first edit, or never)? Within-run comparison (conditional logit, strata = run), so task
difficulty cancels; lines of code of the file's reference change is the only control. Features (all from the base commit /
history before it / the reference patch, never from tests):
  same_dir         file is in the same directory as the seed (first reference file the agent edited)
  import_hops      shortest undirected import-graph distance from the seed module (7 = not connected within 6)
  cochange_seed    commits (history before base) that changed both the seed and this file
  fan_in, fan_out  internal modules importing / imported by this file
  concept_link     the file's reference change mentions a name (def/class) that the SEED's reference change defines
  role             export | helper | core (registration/config folded into core: too rare)"""
import ast, json, re, subprocess, tempfile, shutil, math
from collections import Counter, defaultdict, deque
from pathlib import Path
import numpy as np, pandas as pd
A = Path.home() / 'features/xb_analysis'
src = (A / 'xb_modularity.py').read_text(); ns = {'__name__': 'lib', 'sys': __import__('sys')}
ns['sys'].argv = ['x', 'featurebench']
exec(src[:src.index('frows, rrows = [], []')], ns)
task_info, gold_changes, role, first_touch, history, is_code, git = ns['task_info'], ns['gold_changes'], ns['role'], ns['first_touch'], ns['history'], ns['is_code'], ns['git']
TEST_RE = ns['TEST_RE']; X = ns['X']
EDGES = {}
def import_edges(repo, base):
    k = (str(repo), base)
    if k in EDGES: return EDGES[k]
    wt = Path(tempfile.mkdtemp(prefix='wt_', dir=A))
    try:
        subprocess.run(['git', '-C', str(repo), 'worktree', 'add', '--detach', '-f', str(wt), base], capture_output=True, text=True, timeout=1800)
        files = [p for p in wt.rglob('*.py') if not TEST_RE.search(str(p.relative_to(wt)))]
        mod = {}
        for p in files:
            parts = list(p.relative_to(wt).with_suffix('').parts)
            if parts and parts[-1] == '__init__': parts = parts[:-1]
            if parts: mod['.'.join(parts)] = str(p.relative_to(wt))
        out = defaultdict(set)
        for p in files:
            relp = str(p.relative_to(wt)); pkg = '.'.join(p.relative_to(wt).with_suffix('').parts[:-1])
            try: tree = ast.parse(p.read_text(errors='replace'))
            except Exception: continue
            for node in ast.walk(tree):
                names = []
                if isinstance(node, ast.Import): names = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom):
                    bm = node.module or ''
                    if node.level:
                        up = pkg.split('.')[:max(0, len(pkg.split('.')) - node.level + 1)] if pkg else []
                        bm = '.'.join([x for x in up if x] + ([bm] if bm else []))
                    names = [bm] + [bm + '.' + a.name for a in node.names]
                for nm in names:
                    while nm and nm not in mod: nm = nm.rsplit('.', 1)[0] if '.' in nm else ''
                    if nm and mod[nm] != relp: out[relp].add(mod[nm])
        und = defaultdict(set)
        for a, bs in out.items():
            for b in bs: und[a].add(b); und[b].add(a)
        fan_in = Counter(t for s in out.values() for t in s)
        EDGES[k] = (und, fan_in, {a: len(b) for a, b in out.items()})
    finally:
        subprocess.run(['git', '-C', str(repo), 'worktree', 'remove', '--force', str(wt)], capture_output=True); shutil.rmtree(wt, ignore_errors=True)
    return EDGES[k]
def hops(und, s, t, cap=6):
    if s == t: return 0
    seen = {s}; dq = deque([(s, 0)])
    while dq:
        u, d = dq.popleft()
        if d >= cap: continue
        for v in und.get(u, ()):
            if v == t: return d + 1
            if v not in seen: seen.add(v); dq.append((v, d + 1))
    return cap + 1
DEFN = re.compile(r'^\s*(?:async\s+)?(?:def|class)\s+([A-Za-z_]\w*)')
WORD = re.compile(r'[A-Za-z_]\w{3,}')
rows = []
for r in X.itertuples():
    repo, base, gp, tr = task_info(r)
    ch = gold_changes(gp); gold = sorted(ch); fe, ft, fedit = first_touch(tr, gold)
    seed = next(iter(fedit), None) or next(iter(sorted(ft, key=ft.get)), None)
    if not seed: continue
    und, fan_in, fan_out = import_edges(repo, base)
    hist = history(repo, base); co_seed = Counter()
    for c in hist:
        if seed in c:
            for p in c: co_seed[p] += 1
    seed_defs = {m.group(1) for l in ch[seed] for m in [DEFN.match(l)] if m}
    for g in gold:
        if g == seed: continue
        st = 'never' if g not in ft else ('pre_edit' if ft[g] < fe else 'late')
        words = set(WORD.findall(' '.join(ch[g])))
        rows.append(dict(task=r.task, run=r.run, file=g, status=st, missed=int(st != 'pre_edit'), never=int(st == 'never'),
                         lines=len(ch[g]), role=role(g, ch[g]), same_dir=int(Path(g).parent == Path(seed).parent),
                         import_hops=hops(und, seed, g) if g.endswith('.py') and seed.endswith('.py') else np.nan,
                         cochange_seed=co_seed.get(g, 0), fan_in=fan_in.get(g, 0), fan_out=fan_out.get(g, 0),
                         concept_link=int(bool(seed_defs & words))))
    print(f'{r.task[:34]:34s} seed {seed[-40:]:40s} files {len(gold) - 1}', flush=True)
D = pd.DataFrame(rows); D.to_csv(A / 'perfile_featurebench.csv', index=False)
D['role'] = D.role.replace({'registration_dispatch': 'core', 'config': 'core'})
print(f'\nfiles {len(D)} in {D.run.nunique()} runs | missed {D.missed.mean():.0%} (late {(D.status == "late").mean():.0%}, never {D.never.mean():.0%})')
def tab(col, bins=None, labels=None):
    s = pd.cut(D[col], bins, labels=labels, include_lowest=True) if bins is not None else D[col]
    t = D.groupby(s, observed=True).missed.agg(['mean', 'count']); t['mean'] = (t['mean'] * 100).round(0).astype(int).astype(str) + '%'; return t
print('\nmiss rate by feature (descriptive):')
print(tab('same_dir').rename(index={0: 'other dir', 1: 'same dir as seed'}).to_string())
print(tab('import_hops', [-0.5, 1.5, 2.5, 6.5, 7.5], ['1 hop', '2 hops', '3-6 hops', 'not connected']).to_string())
print(tab('cochange_seed', [-0.5, 0.5, 4.5, 1e9], ['never co-changed', '1-4 commits', '5+ commits']).to_string())
print(tab('concept_link').rename(index={0: 'no shared name', 1: 'shares a name with seed'}).to_string())
print(tab('role').to_string())
# conditional logit within run, LOC control
from statsmodels.discrete.conditional_models import ConditionalLogit
D['log_lines'] = np.log10(D.lines.clip(lower=1)); D['log_co'] = np.log10(1 + D.cochange_seed); D['log_fi'] = np.log10(1 + D.fan_in); D['log_fo'] = np.log10(1 + D.fan_out)
D['hops_c'] = D.import_hops.fillna(7).clip(upper=7); D['is_export'] = (D.role == 'export').astype(int); D['is_helper'] = (D.role == 'helper').astype(int)
res = []
for f, lab in [('same_dir', 'same directory as seed'), ('hops_c', 'import hops from seed (+1)'), ('log_co', 'log co-change with seed (+1 = 10x)'),
               ('concept_link', 'shares a defined name with seed'), ('is_export', 'export site (vs core)'), ('is_helper', 'helper (vs core)'),
               ('log_fi', 'log fan-in (10x)'), ('log_fo', 'log fan-out (10x)')]:
    M = D[['missed', 'log_lines', f, 'run']].dropna()
    try:
        fit = ConditionalLogit(M.missed, M[[f, 'log_lines']], groups=M.run).fit(disp=0)
        b, se, p = fit.params[f], fit.bse[f], fit.pvalues[f]
        res.append(dict(feature=lab, OR=math.exp(b), lo=math.exp(b - 1.96 * se), hi=math.exp(b + 1.96 * se), p=p, n=len(M)))
    except Exception as e: res.append(dict(feature=lab, OR=np.nan, lo=np.nan, hi=np.nan, p=np.nan, n=len(M))); print('fit failed', f, e)
Rz = pd.DataFrame(res); ps = Rz.p.values; o = np.argsort(ps); q = np.empty(len(ps)); m = 1
for i in range(len(ps) - 1, -1, -1): m = min(m, ps[o[i]] * len(ps) / (i + 1)); q[o[i]] = m
Rz['q'] = q; Rz.to_csv(A / 'perfile_featurebench_tests.csv', index=False)
print('\nconditional logit within run, controlling log lines changed (OR > 1 = more likely MISSED):')
for x in Rz.itertuples(): print(f'  {x.feature:38s} OR {x.OR:5.2f} [{x.lo:4.2f}, {x.hi:5.2f}]  p {x.p:.3f}  q {x.q:.2f}  n {x.n}')
