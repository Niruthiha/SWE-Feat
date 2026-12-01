#!/usr/bin/env python3
"""graph_dir.py -- DIRECTED import edges among the files changed in the round-0 agent diff (FeatureBench python; DeepSWE
python/go/ts/js). Reuses the base-tree loaders and import resolution of ../ana_dist/build_locdist.py (same graph as there,
but kept directed: a -> b means file a imports b, i.e. b is a definition a uses).
Go: an import of a package links to every file of that package; files of the same package are NOT given a direction.
Output: graph_dir.json  {run: {cf: [changed code files], direct: [[a, b]], reach: [[a, b, hops]]}}  (reach = directed BFS
over the whole base+diff graph, cap 6). Read-only: FB via git cat-file (GIT_NO_LAZY_FETCH=1), DS via `docker run --rm
--network none` on the offline task image (git archive HEAD of /app)."""
import os, json, sys
from collections import defaultdict, deque
from pathlib import Path
os.environ['GIT_NO_LAZY_FETCH'] = '1'
O = Path(__file__).resolve().parent; AD = O.parent / 'ana_dist'
src = (AD / 'build_locdist.py').read_text(); ns = {'__file__': str(AD / 'build_locdist.py')}
exec(src[:src.index('# ---------------------------------------------------------------- main')], ns)
g = ns.get
parse_diff, make_repo, tree_from_git, tree_from_image, lang_exts, graph_file, py_specs, go_specs, js_specs = (ns[k] for k in (
    'parse_diff', 'make_repo', 'tree_from_git', 'tree_from_image', 'lang_exts', 'graph_file', 'py_specs', 'go_specs', 'js_specs'))
A, W, H, X, FB_REPO = ns['A'], ns['W'], ns['H'], ns['X'], ns['FB_REPO']

def directed(repo, contents, extra):
    files = set(contents) | set(extra); out = defaultdict(set)
    if repo.lang == 'python':
        mod = repo._modmap(files)
        for f in files:
            specs = (py_specs(contents[f]) if f in contents else []) + (py_specs(extra[f], try_ast=f not in contents) if f in extra else [])
            for t in repo._resolve_py(mod, f, specs):
                if t != f: out[f].add(t)
    elif repo.lang == 'go':
        bydir = defaultdict(set)
        for f in files: bydir[os.path.dirname(f)].add(f)
        for f in files:
            specs = (go_specs(contents[f]) if f in contents else set()) | (go_specs(extra[f]) if f in extra else set())
            for d in repo._resolve_go(specs):
                if d == os.path.dirname(f): continue
                for t in bydir.get(d, ()): out[f].add(t)
    else:
        for f in files:
            specs = (js_specs(contents[f]) if f in contents else set()) | (js_specs(extra[f]) if f in extra else set())
            for t in repo._resolve_js(files, f, specs):
                if t != f: out[f].add(t)
    return out

REPOS = {}; res = {}
for r in X.itertuples():
    if r.bench == 'swebench_pro': continue
    if r.bench == 'deepswe':
        rd = H / 'runs' / r.run; meta = json.load(open(H / 'tasks' / r.task / 'meta.json'))
        lang = {'javascript': 'js', 'typescript': 'ts'}.get(meta.get('lang', r.lang), meta.get('lang', r.lang))
        key = ('img', r.task, lang, meta['base_commit'])
    else:
        rd = W / 'featurebench/runs' / r.run; iid = json.load(open(rd / 'metrics.json'))['instance_id']
        m = json.load(open(W / 'featurebench/tasks' / iid / 'meta.json'))
        k = next(k for k in FB_REPO if k in m['repo'].lower() or k in iid.lower())
        key = ('git', A / 'repos' / FB_REPO[k], 'python', m['base_commit'])
    exts = lang_exts(key[2])
    if not exts: res[r.run] = None; continue
    if key not in REPOS:
        try:
            if key[0] == 'git': cont, mt, paths, _ = tree_from_git(key[1], key[3], exts)
            else: cont, mt, paths, _ = tree_from_image(key[1], exts, key[3])
            REPOS[key] = make_repo(key[2], cont, mt, paths)
        except Exception as e:
            print('FAILED', r.task, e, flush=True); REPOS[key] = None
    repo = REPOS[key]
    if repo is None: res[r.run] = None; continue
    F = parse_diff((rd / 'rounds/r00/diff.patch').read_text(errors='replace'))
    extra = {p: '\n'.join(v['added']) for p, v in F.items() if graph_file(p, exts)}
    contents = {p: t for p, t in repo.base.items() if not (p in F and F[p]['new'])}
    out = directed(repo, contents, extra)
    cf = sorted(p for p in F if graph_file(p, exts)); cs = set(cf)
    direct = [[a, b] for a in cf for b in sorted(out.get(a, ())) if b in cs]
    reach = []
    for a in cf:
        dist = {a: 0}; dq = deque([a])
        while dq:
            u = dq.popleft()
            if dist[u] >= 6: continue
            for v in out.get(u, ()):
                if v not in dist: dist[v] = dist[u] + 1; dq.append(v)
        reach += [[a, b, dist[b]] for b in cf if b != a and b in dist]
    res[r.run] = dict(cf=cf, direct=direct, reach=reach, lang=key[2])
    print(r.bench[:5], r.task[:40], len(cf), 'direct', len(direct), 'reach', len(reach), flush=True)
(O / 'graph_dir.json').write_text(json.dumps(res))
print('done', len(res))
