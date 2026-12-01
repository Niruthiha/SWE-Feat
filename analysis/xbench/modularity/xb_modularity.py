#!/usr/bin/env python3
"""xb_modularity.py <bench>  -- repository modularity (analysis 1) and what gets missed (analysis 2), per run.
ANALYSIS 2 (per reference file): status from the round-0 transcript = pre_edit (opened/edited before the agent's first edit) |
  late (first touched after its first edit) | never; role by rules from the path and the reference change:
  config | export (__init__ / re-export lines) | registration_dispatch (registries, add_*/register/entry points, dispatch maps)
  | helper (util/common/compat paths) | core.
ANALYSIS 1 (per task, from history BEFORE/AT the base commit; commits touching 2..40 files, no merges, last 4000):
  cochange_breadth   distinct directories of strong co-change partners of the reference files (co >= 3 and co/n_file >= .10)
  cross_dir_share    share of co-change mass with partners in another directory
  footprint_linked   share of reference-file pairs that ever changed together in one commit
  hist_recall10      from the first reference file the agent edited: share of the OTHER reference files in the top-10
                     co-change partners of that file (would a co-change map have pointed to them?)
  hist_recall10_late the same, restricted to reference files the agent found late or never
  fan_in / fan_out   mean number of internal modules importing / imported by the reference modules (Python, base tree)
Writes modularity_<bench>_files.csv (per reference file) and modularity_<bench>_runs.csv (per run)."""
import json, os, re, subprocess, sys, tempfile, shutil, ast
from collections import Counter, defaultdict
from pathlib import Path
import pandas as pd
bench = sys.argv[1] if len(sys.argv) > 1 else 'featurebench'
A = Path.home() / 'features/xb_analysis'; W = Path('/mnt/c/Users/$USER/SWE-Feat'); RP = A / 'repos'
src = (A / 'xb_extract.py').read_text(); ns = {}
exec(src[:src.index('# ---------------- benchmark adapters')], ns)
prod, TEST_RE, first_round, load_events, categorize, touched_paths, match_gold = ns['prod'], ns['TEST_RE'], ns['first_round'], ns['load_events'], ns['categorize'], ns['touched_paths'], ns['match_gold']
X = pd.read_csv(A / 'xb_runs_merged.csv'); X = X[X.bench == bench]
Q = pd.read_csv(A / 'qual_all_codes.csv')[['run', 'late_n', 'struggles_n', 'str_locating_code', 'str_scope_uncertainty']]
FB_REPO = {'sphinx': 'sphinx-doc_sphinx', 'seaborn': 'mwaskom_seaborn', 'mlflow': 'mlflow_mlflow', 'pandas': 'pandas-dev_pandas', 'astropy': 'astropy_astropy', 'xarray': 'pydata_xarray'}

def git(repo, *a, **kw):
    return subprocess.run(['git', '-C', str(repo)] + list(a), capture_output=True, text=True, **kw).stdout

def task_info(r):
    """-> repo dir, base commit, gold patch text, transcript path"""
    if bench == 'featurebench':
        d = W / 'featurebench/runs' / r.run; iid = json.load(open(d / 'metrics.json'))['instance_id']
        m = json.load(open(W / 'featurebench/tasks' / iid / 'meta.json'))
        key = next(k for k in FB_REPO if k in m['repo'].lower() or k in iid.lower())
        tr = d / 'attempt1.transcript.jsonl' if (d / 'attempt1.transcript.jsonl').exists() else d / 'transcript.jsonl'
        return RP / FB_REPO[key], m['base_commit'], (A / 'fb_gold' / f'{iid}.patch').read_text(errors='replace'), tr
    if bench == 'deepswe':
        H = Path.home() / 'features/SWE-Feat/deepswe/harness'; m = json.load(open(H / 'tasks' / r.task / 'meta.json'))
        rm = json.load(open(A / 'ds_repo_map.json')); repo = Path(rm[r.task]) if rm.get(r.task) else RP / m['repo'].removeprefix('https://github.com/').removesuffix('.git').replace('/', '_')
        return repo, m['base_commit'], (H / 'tasks' / r.task / 'gold.patch').read_text(errors='replace'), H / 'runs' / r.run / 'rounds/r00/transcript.jsonl'
    raise SystemExit('bench not supported yet')

def gold_changes(patch):
    """per non-test file: changed lines (+/-) text"""
    per = defaultdict(list); cur = None
    for l in patch.splitlines():
        if l.startswith('diff --git'):
            m = re.match(r'diff --git a/(\S+) b/(\S+)', l); cur = m.group(2) if m else None
            if cur and (TEST_RE.search(cur) or re.search(r'(^|/)docs?/|\.(md|rst|txt)$|CHANGELOG|changelog', cur)): cur = None
        elif cur and l[:1] in '+-' and not l.startswith(('+++', '---')) and l[1:].strip():
            per[cur].append(l[1:])
    return per

REG = re.compile(r'(?i)\bregister|registry|_REGISTRY|entry_points|\.add_(directive|role|node|builder|config_value|event|transform|post_transform|html_theme|source_parser|domain|autodocumenter|lexer)|\bdispatch|_dispatch|backends?\[|ENGINES|_engines|\bplugin|\.connect\(\'')
def role(path, lines):
    if re.search(r'\.(cfg|toml|ini|ya?ml|json)$', path) or os.path.basename(path) in ('setup.py', 'conftest.py'): return 'config'
    nb = [x.strip() for x in lines if x.strip() and not x.strip().startswith('#')]
    if not nb: return 'core'
    imp = sum(1 for x in nb if re.match(r'(from\s+\S+\s+import|import\s|__all__|[\'"][\w.]+[\'"],?\s*$|\)|\(|[\w, ]+,?$)', x))
    if os.path.basename(path) == '__init__.py' and imp / len(nb) >= .6: return 'export'
    if sum(1 for x in nb if REG.search(x)) / len(nb) >= .25: return 'registration_dispatch'
    if re.search(r'(^|/)(_?utils?|helpers?|common|_?compat|_?tools)(/|\.py$|_)', path): return 'helper'
    return 'core'

def first_touch(tr, gold):
    ev = first_round(load_events(tr)); calls = []
    for e in ev:
        if e.get('type') != 'assistant' or e.get('parent_tool_use_id'): continue
        for c in e.get('message', {}).get('content', []) or []:
            if isinstance(c, dict) and c.get('type') == 'tool_use':
                inp = c.get('input') or {}; cats, cmd = categorize(c.get('name'), inp); calls.append((c.get('name'), inp, cats, cmd))
    fe = next((i for i, c in enumerate(calls) if 'edit' in c[2]), len(calls))
    ft, fedit = {}, []
    for i, (n, inp, cats, cmd) in enumerate(calls):
        for p in touched_paths(n, inp, cmd):
            for g in match_gold(p, gold):
                ft.setdefault(g, i)
                if 'edit' in cats and g not in fedit: fedit.append(g)
    return fe, ft, fedit

HIST = {}
def history(repo, base, n=4000):
    k = (str(repo), base)
    if k not in HIST:
        out = git(repo, 'log', '--no-merges', '--name-only', '--format=@@%H', '-n', str(n), base)
        commits, cur = [], None
        for l in out.splitlines():
            if l.startswith('@@'): cur = []; commits.append(cur)
            elif l.strip() and cur is not None: cur.append(l.strip())
        HIST[k] = [c for c in commits if 2 <= len(c) <= 40]
    return HIST[k]

def is_code(p): return not TEST_RE.search(p) and re.search(r'\.(py|go|ts|tsx|js|mjs|rs)$', p) is not None

IMPORTS = {}
def import_graph(repo, base):
    k = (str(repo), base)
    if k in IMPORTS: return IMPORTS[k]
    wt = Path(tempfile.mkdtemp(prefix='wt_', dir=A))
    try:
        subprocess.run(['git', '-C', str(repo), 'worktree', 'add', '--detach', '-f', str(wt), base], capture_output=True, text=True, timeout=1800)
        files = [p for p in wt.rglob('*.py') if not TEST_RE.search(str(p.relative_to(wt))) and '/.git/' not in str(p)]
        mod = {}
        for p in files:
            rel = p.relative_to(wt).with_suffix(''); parts = list(rel.parts)
            if parts and parts[-1] == '__init__': parts = parts[:-1]
            if parts: mod['.'.join(parts)] = str(p.relative_to(wt))
        # also allow src-layout: strip a leading 'src' / 'lib'
        for k2 in list(mod):
            if k2.split('.')[0] in ('src', 'lib'): mod.setdefault(k2.split('.', 1)[1] if '.' in k2 else k2, mod[k2])
        fan_out = defaultdict(set)
        for p in files:
            relp = str(p.relative_to(wt)); pkg = '.'.join(p.relative_to(wt).with_suffix('').parts[:-1])
            try: tree = ast.parse(p.read_text(errors='replace'))
            except Exception: continue
            for node in ast.walk(tree):
                names = []
                if isinstance(node, ast.Import): names = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom):
                    base_m = node.module or ''
                    if node.level:
                        up = pkg.split('.')[:max(0, len(pkg.split('.')) - node.level + 1)] if pkg else []
                        base_m = '.'.join([x for x in up if x] + ([base_m] if base_m else []))
                    names = [base_m] + [base_m + '.' + a.name for a in node.names]
                for nm in names:
                    while nm and nm not in mod: nm = nm.rsplit('.', 1)[0] if '.' in nm else ''
                    if nm and mod[nm] != relp: fan_out[relp].add(mod[nm])
        fan_in = Counter(t for s in fan_out.values() for t in s)
        IMPORTS[k] = (fan_in, {k3: len(v) for k3, v in fan_out.items()})
    finally:
        subprocess.run(['git', '-C', str(repo), 'worktree', 'remove', '--force', str(wt)], capture_output=True)
        shutil.rmtree(wt, ignore_errors=True)
    return IMPORTS[k]

frows, rrows = [], []
for r in X.itertuples():
    repo, base, gp, tr = task_info(r)
    ch = gold_changes(gp); gold_all = sorted(ch); gold_code = [g for g in gold_all if is_code(g)]
    fe, ft, fedit = first_touch(tr, gold_all)
    status = {g: ('never' if g not in ft else 'pre_edit' if ft[g] < fe else 'late') for g in gold_all}
    for g in gold_all: frows.append(dict(bench=bench, run=r.run, task=r.task, file=g, role=role(g, ch[g]), status=status[g], lines=len(ch[g])))
    # history
    hist = history(repo, base); nfile = Counter(); co = defaultdict(Counter)
    gs = set(gold_code)
    for c in hist:
        cs = set(c)
        for g in gs & cs:
            nfile[g] += 1
            for p in cs:
                if p != g and is_code(p): co[g][p] += 1
    breadth = set(); cross = tot = 0
    for g in gold_code:
        for p, k in co[g].items():
            tot += k; cross += k * (os.path.dirname(p) != os.path.dirname(g))
            if k >= 3 and nfile[g] and k / nfile[g] >= .10: breadth.add(os.path.dirname(p))
    pairs = [(a, b) for i, a in enumerate(gold_code) for b in gold_code[i + 1:]]
    linked = sum(1 for a, b in pairs if co[a][b] > 0) / len(pairs) if pairs else float('nan')
    seed = next((g for g in fedit if g in gs), None) or next((g for g in sorted(ft, key=ft.get) if g in gs), None)
    rec = rec_late = float('nan')
    if seed and len(gold_code) > 1:
        top = [p for p, _ in co[seed].most_common(10)]
        others = [g for g in gold_code if g != seed]; rec = sum(g in top for g in others) / len(others)
        lateo = [g for g in others if status[g] in ('late', 'never')]
        rec_late = sum(g in top for g in lateo) / len(lateo) if lateo else float('nan')
    fi = fo = float('nan')
    if gold_code and all(g.endswith('.py') for g in gold_code):
        try:
            fan_in, fan_out = import_graph(repo, base)
            fi = sum(fan_in.get(g, 0) for g in gold_code) / len(gold_code); fo = sum(fan_out.get(g, 0) for g in gold_code) / len(gold_code)
        except Exception as e: print('import graph failed', r.task, e)
    st = Counter(status[g] for g in gold_all)
    rrows.append(dict(bench=bench, run=r.run, task=r.task, n_gold=len(gold_all), n_gold_code=len(gold_code), hist_commits=len(hist),
                      cochange_breadth=len(breadth), cross_dir_share=round(cross / tot, 3) if tot else float('nan'), footprint_linked=linked,
                      hist_recall10=rec, hist_recall10_late=rec_late, fan_in=fi, fan_out=fo, seed=seed or '',
                      gold_pre=st['pre_edit'], gold_late=st['late'], gold_never=st['never']))
    print(f"{r.task[:40]:40s} gold {len(gold_all):2d} pre/late/never {st['pre_edit']}/{st['late']}/{st['never']}  breadth {len(breadth):3d} cross {rrows[-1]['cross_dir_share']} linked {linked:.2f} rec10 {rec:.2f} late-rec10 {rec_late:.2f} fan_in {fi:.1f}", flush=True)
F = pd.DataFrame(frows); R = pd.DataFrame(rrows).merge(X[['run', 'a_files', 'a_dirs', 'a_lines', 'g_lines', 'tool_calls', 'files_read', 'n_search', 'cost_r0', 'final_pass', 'r0_pass', 'gold_found_pre_edit']], on='run').merge(Q, on='run', how='left')
F.to_csv(A / f'modularity_{bench}_files.csv', index=False); R.to_csv(A / f'modularity_{bench}_runs.csv', index=False)
print('\n=== ANALYSIS 2: reference files by role x when the agent first touched them'); print(pd.crosstab(F.role, F.status, margins=True).to_string())
print('\nshare found late or never, by role:'); print(F.assign(miss=F.status.isin(['late', 'never'])).groupby('role').miss.agg(['mean', 'sum', 'count']).round(2).to_string())
