#!/usr/bin/env python3
"""build_locdist.py -- per-run LOCATION and DISTANCE measures for the round-0 agent diff and the reference (gold) patch,
plus per-reference-file rows for the miss analysis. READ-ONLY on the inputs; writes only next to this script.

LOCATION (production code only: same prod() filter as xb_extract.py; files with >=1 changed non-blank line):
  files, hunks, units (distinct (file, git hunk-header context) pairs; a new file counts as 1 unit; approximate enclosing
  function/class), new_defs (added def/class/func/function/fn/type declarations), dirs, mods (distinct level-2 path
  prefixes, e.g. 'mlflow/genai', 'pkg/foo'; root files = '<root>')
DISTANCE (between changed files):
  dist_mean / dist_max   pairwise directory-tree distance (hops up to the common ancestor + hops down; same dir = 0)
  span                   edges of the minimal directory subtree connecting all changed directories
  xmod_share             share of file pairs that lie in different level-2 modules
  imp_mean / imp_max / imp_disc   pairwise undirected import-graph hops (cap 6; not connected within 6 = 7) among changed
                         code files of the task language; graph = base tree + the diff's own new files/added import lines.
                         FeatureBench (python): repo at base via git cat-file (GIT_NO_LAZY_FETCH=1);
                         DeepSWE python/go/ts/js: `git archive HEAD` of /app in the offline task image dsexp-agent:<task>.
                         Rust (DeepSWE, 5 tasks) and SWE-bench Pro: not computed.
  Single-file changes have distance 0 by construction.
BEHAVIOUR additions (round-0 transcript, main thread): rereads (Read-type calls on a path read before), reread_share.
PER-FILE (miss analysis): every reference file except the seed = agent's first edited production file in round 0:
  status pre_edit / late / never (first opened or edited before/after the agent's first edit), in_r0 (in round-0 diff),
  dir distance and import hops from the seed, lines of the file's reference change."""
import os, re, json, sys, io, ast, tarfile, subprocess
from collections import Counter, defaultdict, deque
from pathlib import Path
import numpy as np, pandas as pd

os.environ['GIT_NO_LAZY_FETCH'] = '1'
A = Path.home() / 'features/xb_analysis'; W = Path('/mnt/c/Users/$USER/SWE-Feat'); H = Path.home() / 'features/SWE-Feat/deepswe/harness'
OUT = Path(__file__).resolve().parent
src = (A / 'xb_extract.py').read_text(); ns = {}
exec(src[:src.index('# ---------------- benchmark adapters')], ns)
prod, TEST_RE, load_events, first_round, categorize, touched_paths, match_gold = (ns[k] for k in
    ('prod', 'TEST_RE', 'load_events', 'first_round', 'categorize', 'touched_paths', 'match_gold'))
FB_REPO = {'sphinx': 'sphinx-doc_sphinx', 'seaborn': 'mwaskom_seaborn', 'mlflow': 'mlflow_mlflow', 'pandas': 'pandas-dev_pandas',
           'astropy': 'astropy_astropy', 'xarray': 'pydata_xarray'}
X = pd.read_csv(A / 'xb_runs_merged.csv')
ONLY = sys.argv[1:]  # optional bench filter

# ---------------------------------------------------------------- diffs
DEF_RE = re.compile(r'^\s*(?:export\s+)?(?:default\s+)?(?:pub(?:\([^)]*\))?\s+)?(?:async\s+)?(?:def|class|func|function|fn|interface|struct|enum|trait|impl|type)\b')
def parse_diff(text):
    files = {}; cur = None
    for l in text.splitlines():
        if l.startswith('diff --git'):
            m = re.match(r'diff --git a/(\S+) b/(\S+)', l); p = m.group(2) if m else None
            cur = files.setdefault(p, dict(lines=0, hunks=0, ctx=set(), new=False, added=[], defs=0)) if p and prod(p) else None
        elif cur is None: continue
        elif l.startswith('new file mode'): cur['new'] = True
        elif l.startswith('@@'):
            m = re.match(r'@@ -\d+(?:,\d+)? \+\d+(?:,\d+)? @@ ?(.*)', l)
            cur['hunks'] += 1; cur['ctx'].add(((m.group(1) if m else '') or '').strip() or '<top>')
        elif l and l[0] in '+-' and not l.startswith(('+++', '---')):
            if l[1:].strip(): cur['lines'] += 1
            if l[0] == '+':
                cur['added'].append(l[1:])
                if DEF_RE.match(l[1:]): cur['defs'] += 1
    return {p: v for p, v in files.items() if v['lines'] > 0}

def dparts(p): return p.split('/')[:-1]
def dirdist(a, b):
    da, db = dparts(a), dparts(b); k = 0
    while k < min(len(da), len(db)) and da[k] == db[k]: k += 1
    return len(da) - k + len(db) - k
def mod2(p):
    d = dparts(p); return '/'.join(d[:2]) if d else '<root>'

def loc_measures(F, pre):
    fs = sorted(F); n = len(fs)
    r = {f'{pre}files': n, f'{pre}lines': sum(v['lines'] for v in F.values()), f'{pre}hunks': sum(v['hunks'] for v in F.values()),
         f'{pre}units': sum(1 if v['new'] else len(v['ctx']) for v in F.values()), f'{pre}new_defs': sum(v['defs'] for v in F.values()),
         f'{pre}new_files': sum(v['new'] for v in F.values()),
         f'{pre}dirs': len({os.path.dirname(f) for f in fs}), f'{pre}mods': len({mod2(f) for f in fs})}
    pairs = [(a, b) for i, a in enumerate(fs) for b in fs[i + 1:]]
    ds = [dirdist(a, b) for a, b in pairs]
    r[f'{pre}dist_mean'] = float(np.mean(ds)) if ds else 0.0
    r[f'{pre}dist_max'] = max(ds) if ds else 0
    r[f'{pre}xmod_share'] = float(np.mean([mod2(a) != mod2(b) for a, b in pairs])) if pairs else 0.0
    dirs = {tuple(dparts(f)) for f in fs}
    if dirs:
        nodes = {d[:i] for d in dirs for i in range(1, len(d) + 1)}
        l = list(dirs); k = 0
        while all(len(d) > k for d in l) and len({d[k] for d in l}) == 1: k += 1
        r[f'{pre}span'] = len(nodes) - k
    else: r[f'{pre}span'] = 0
    return r

# ---------------------------------------------------------------- import graphs
PY_EXT = ('.py',); GO_EXT = ('.go',); JS_EXT = ('.ts', '.tsx', '.js', '.jsx', '.mjs', '.cjs', '.mts', '.cts')
SKIP_DIR = re.compile(r'(^|/)(node_modules|vendor|dist|build|\.git|third_party|_vendor)/')
def lang_exts(lang): return {'python': PY_EXT, 'go': GO_EXT, 'ts': JS_EXT, 'js': JS_EXT}.get(lang)
def graph_file(p, exts): return p.endswith(exts) and not TEST_RE.search(p) and not SKIP_DIR.search(p) and not p.endswith('.d.ts')

PY_FROM = re.compile(r'^\s*from\s+(\.*[\w.]*)\s+import\s+\(?([\w\s,*]+)')
PY_IMP = re.compile(r'^\s*import\s+([\w.]+(?:\s*,\s*[\w.]+)*)')
def py_specs(text, try_ast=True):
    """-> list of (level, module, [names])"""
    out = []
    if try_ast:
        try:
            for node in ast.walk(ast.parse(text)):
                if isinstance(node, ast.Import): out += [(0, a.name, []) for a in node.names]
                elif isinstance(node, ast.ImportFrom): out.append((node.level or 0, node.module or '', [a.name for a in node.names]))
            return out
        except Exception: pass
    for l in text.splitlines():
        m = PY_FROM.match(l)
        if m:
            mod = m.group(1); lev = len(mod) - len(mod.lstrip('.'))
            out.append((lev, mod.lstrip('.'), [x.strip().split(' ')[0] for x in m.group(2).split(',') if x.strip()])); continue
        m = PY_IMP.match(l)
        if m: out += [(0, x.strip(), []) for x in m.group(1).split(',')]
    return out
GO_IMP_BLOCK = re.compile(r'import\s*\(([^)]*)\)', re.S); GO_IMP_ONE = re.compile(r'import\s+(?:[\w.]+\s+)?"([^"]+)"')
def go_specs(text):
    s = set(GO_IMP_ONE.findall(text))
    for b in GO_IMP_BLOCK.findall(text): s |= set(re.findall(r'"([^"]+)"', b))
    if not s:  # added lines of a modified file: bare quoted import paths inside an import block
        s |= {m for m in re.findall(r'^\s*(?:[\w.]+\s+)?"([\w.-]+(?:/[\w.-]+)+)"\s*$', text, re.M)}
    return s
JS_IMP = re.compile(r'''(?:import|export)\s[^'"]*?from\s*['"]([^'"]+)['"]|import\s*['"]([^'"]+)['"]|require\(\s*['"]([^'"]+)['"]\s*\)|import\(\s*['"]([^'"]+)['"]\s*\)''')
def js_specs(text): return {next(g for g in m if g) for m in JS_IMP.findall(text)}

class Repo:
    """file contents of graph-language files at base; resolution + adjacency."""
    def __init__(self, lang, contents, extra_files):
        self.lang = lang; self.base = contents; self.all_paths = extra_files  # all paths in tree (for go.mod / package.json)
        self.base_adj = self._adjacency(contents, {})
    def _modmap(self, files):
        mod = {}
        for p in files:
            parts = p[:-3].split('/')
            if parts[-1] == '__init__': parts = parts[:-1]
            if parts: mod['.'.join(parts)] = p
        for k in list(mod):
            ps = k.split('.')
            if ps[0] in ('src', 'lib', 'python') and len(ps) > 1: mod.setdefault('.'.join(ps[1:]), mod[k])
        return mod
    def _resolve_py(self, mod, f, specs):
        pkg = '.'.join(f[:-3].split('/')[:-1]) if not f.endswith('__init__.py') else '.'.join(f.split('/')[:-1])
        if f.endswith('__init__.py'): pkg = '.'.join(f.split('/')[:-1])
        else: pkg = '.'.join(f.split('/')[:-1])
        out = set()
        for lev, m, names in specs:
            bm = m
            if lev:
                up = pkg.split('.')[:max(0, len(pkg.split('.')) - lev + 1)] if pkg else []
                bm = '.'.join([x for x in up if x] + ([m] if m else []))
            for nm in [bm] + [bm + '.' + a for a in names if a != '*']:
                cands = [nm]
                ps = nm.split('.')
                while nm and nm not in mod: nm = nm.rsplit('.', 1)[0] if '.' in nm else ''
                if nm and mod[nm] != f: out.add(mod[nm])
        return out
    def _go_mods(self):
        mods = []
        for p in self.all_paths:
            if p.endswith('go.mod') and not SKIP_DIR.search(p):
                mods.append((os.path.dirname(p), self.gomod.get(p, '')))
        return mods
    def _resolve_go(self, specs):
        out = set()
        for s in specs:
            for d, mp in self.gomods:
                if mp and (s == mp or s.startswith(mp + '/')):
                    rel = s[len(mp):].lstrip('/'); out.add('/'.join(x for x in (d, rel) if x)); break
        return out
    def _resolve_js(self, files, f, specs):
        out = set(); base = os.path.dirname(f)
        for s in specs:
            if s.startswith('.'):
                t = os.path.normpath(os.path.join(base, s)).replace('\\', '/')
            else:
                hit = None
                for name, d in self.pkgs:
                    if s == name or s.startswith(name + '/'):
                        rest = s[len(name):].lstrip('/'); hit = '/'.join(x for x in (d, rest) if x)
                        if not rest:
                            for c in ('src/index', 'index', 'lib/index', 'src/main'):
                                if self._js_file(files, '/'.join(x for x in (d, c) if x)): hit = '/'.join(x for x in (d, c) if x); break
                        break
                if hit is None: continue
                t = hit
            r = self._js_file(files, t)
            if r and r != f: out.add(r)
        return out
    @staticmethod
    def _js_file(files, t):
        if t in files: return t
        stem = re.sub(r'\.(m|c)?js$', '', t)
        for e in JS_EXT:
            if stem + e in files: return stem + e
        for e in JS_EXT:
            if t + '/index' + e in files: return t + '/index' + e
        return None
    def _adjacency(self, contents, extra_imports):
        """contents: path->text (base files); extra_imports: path->text to parse additionally (new files / added lines)"""
        files = set(contents) | set(extra_imports)
        adj = defaultdict(set)
        def link(a, b):
            if a != b: adj[a].add(b); adj[b].add(a)
        if self.lang == 'python':
            mod = self._modmap(files)
            for f in files:
                specs = (self._spec(f, contents[f], py_specs) if f in contents else []) + (py_specs(extra_imports[f], try_ast=f not in contents) if f in extra_imports else [])
                for t in self._resolve_py(mod, f, specs): link(f, t)
        elif self.lang == 'go':
            bydir = defaultdict(set)
            for f in files: bydir[os.path.dirname(f)].add(f)
            for d, fs in bydir.items():
                fs = sorted(fs)
                for i, a in enumerate(fs):
                    for b in fs[i + 1:]: link(a, b)
            for f in files:
                specs = (self._spec(f, contents[f], go_specs) if f in contents else set()) | (go_specs(extra_imports[f]) if f in extra_imports else set())
                for d in self._resolve_go(specs):
                    for t in bydir.get(d, ()): link(f, t)
        else:
            for f in files:
                specs = (self._spec(f, contents[f], js_specs) if f in contents else set()) | (js_specs(extra_imports[f]) if f in extra_imports else set())
                for t in self._resolve_js(files, f, specs): link(f, t)
        return adj
    def _spec(self, f, text, fn):
        c = self.__dict__.setdefault('_cache', {})
        if f not in c: c[f] = fn(text)
        return c[f]
    def setup_meta(self, meta_texts):
        self.gomod = {p: (re.search(r'^module\s+(\S+)', t, re.M) or [None, ''])[1] for p, t in meta_texts.items() if p.endswith('go.mod')}
        self.gomods = sorted(self._go_mods(), key=lambda x: -len(x[1]))
        self.pkgs = []
        for p, t in meta_texts.items():
            if p.endswith('package.json'):
                try: nm = json.loads(t).get('name')
                except Exception: nm = None
                if nm: self.pkgs.append((nm, os.path.dirname(p)))
        self.pkgs.sort(key=lambda x: -len(x[0]))

def make_repo(lang, contents, meta_texts, all_paths):
    r = Repo.__new__(Repo); r.lang = lang; r.base = contents; r.all_paths = all_paths
    r.setup_meta(meta_texts); r.base_adj = r._adjacency(contents, {}); return r

def overlay_adj(repo, F):
    """adjacency for base + this diff's new files and added lines (only the changed files are re-parsed: if nothing new
    appears, it equals base). Returns a neighbour function."""
    exts = lang_exts(repo.lang)
    extra = {p: '\n'.join(v['added']) for p, v in F.items() if graph_file(p, exts)}
    if not extra: return lambda u: repo.base_adj.get(u, ()), set()
    contents = dict(repo.base)
    for p, v in F.items():
        if v['new'] and p in contents: del contents[p]
    full = repo._adjacency(contents, extra)
    return lambda u: full.get(u, ()), set(extra)

def bfs(nb, s, cap=6):
    dist = {s: 0}; dq = deque([s])
    while dq:
        u = dq.popleft()
        if dist[u] >= cap: continue
        for v in nb(u):
            if v not in dist: dist[v] = dist[u] + 1; dq.append(v)
    return dist

def imp_measures(repo, F, pre):
    if repo is None: return {f'{pre}imp_mean': np.nan, f'{pre}imp_max': np.nan, f'{pre}imp_disc': np.nan, f'{pre}imp_n': np.nan}, None
    exts = lang_exts(repo.lang)
    nb, _ = overlay_adj(repo, F)
    cf = sorted(p for p in F if graph_file(p, exts))
    if not cf: return {f'{pre}imp_mean': np.nan, f'{pre}imp_max': np.nan, f'{pre}imp_disc': np.nan, f'{pre}imp_n': 0}, nb
    hs = []
    for i, a in enumerate(cf):
        d = bfs(nb, a)
        for b in cf[i + 1:]: hs.append(d.get(b, 7))
    return {f'{pre}imp_mean': float(np.mean(hs)) if hs else 0.0, f'{pre}imp_max': max(hs) if hs else 0,
            f'{pre}imp_disc': float(np.mean([h == 7 for h in hs])) if hs else 0.0, f'{pre}imp_n': len(cf)}, nb

# ---- base trees
def git(repo, *a, inp=None):
    return subprocess.run(['git', '-C', str(repo)] + list(a), capture_output=True, input=inp, env=os.environ)
def tree_from_git(repo, base, exts):
    paths = git(repo, 'ls-tree', '-r', '--name-only', base).stdout.decode(errors='replace').splitlines()
    want = [p for p in paths if graph_file(p, exts)]
    meta = [p for p in paths if p.endswith(('go.mod', 'package.json')) and not SKIP_DIR.search(p)]
    out = git(repo, 'cat-file', '--batch', inp=''.join(f'{base}:{p}\n' for p in want + meta).encode()).stdout
    res = {}; i = 0; missing = 0
    for p in want + meta:
        nl = out.index(b'\n', i); hdr = out[i:nl].decode(); i = nl + 1
        if hdr.endswith('missing'): missing += 1; continue
        size = int(hdr.split()[2]); res[p] = out[i:i + size].decode(errors='replace'); i += size + 1
    return {p: res[p] for p in want if p in res}, {p: res[p] for p in meta if p in res}, paths, missing
def tree_from_image(task, exts, base_commit):
    sh = ('git config --global --add safe.directory /app >/dev/null 2>&1; cd /app; '
          'if command -v git >/dev/null && git rev-parse HEAD >/dev/null 2>&1; then echo "HEAD $(git rev-parse HEAD) DIRTY $(git status --porcelain | wc -l)" >&2; git archive --format=tar HEAD; '
          'else echo "NOGIT" >&2; tar -cf - --exclude=./.git --exclude=node_modules .; fi')
    p = subprocess.run(['docker', 'run', '--rm', '--network', 'none', '--entrypoint', 'sh', f'dsexp-agent:{task}', '-c', sh], capture_output=True, timeout=900)
    info = p.stderr.decode(errors='replace').strip().splitlines()
    tf = tarfile.open(fileobj=io.BytesIO(p.stdout), mode='r:')
    cont, meta, paths = {}, {}, []
    for m in tf:
        if not m.isfile(): continue
        n = m.name[2:] if m.name.startswith('./') else m.name
        paths.append(n)
        if graph_file(n, exts) or (n.endswith(('go.mod', 'package.json')) and not SKIP_DIR.search(n)):
            t = tf.extractfile(m).read().decode(errors='replace')
            (cont if graph_file(n, exts) else meta)[n] = t
    head = next((l for l in info if l.startswith('HEAD')), 'NOGIT')
    return cont, meta, paths, head

# ---------------------------------------------------------------- transcripts
def transcript_info(tr, gold, r0files):
    ev = first_round(load_events(tr)); calls = []
    for e in ev:
        if e.get('type') != 'assistant' or e.get('parent_tool_use_id'): continue
        for c in e.get('message', {}).get('content', []) or []:
            if isinstance(c, dict) and c.get('type') == 'tool_use':
                inp = c.get('input') or {}; cats, cmd = categorize(c.get('name'), inp); calls.append((c.get('name'), inp, cats, cmd))
    fe = next((i for i, c in enumerate(calls) if 'edit' in c[2]), len(calls))
    # resolve Bash-relative paths against the shell cwd (Claude Code keeps the cwd between Bash calls)
    cwd = ''; resolved = []
    for n, inp, cats, cmd in calls:
        ps = [p.replace('\\', '/') for p in touched_paths(n, inp, cmd)]
        if n == 'Bash' and cmd:
            cds = re.findall(r'(?:^|[;&|(]\s*|\n\s*)cd\s+([^\s;&|)]+)', cmd)
            here = cwd
            for d in cds:
                d = d.strip('"\'')
                here = d if d.startswith('/') else os.path.normpath(os.path.join(here or '/', d))
            ps = [p if p.startswith('/') else os.path.normpath(os.path.join(here, p)) if here else p for p in ps]
            cwd = here
        resolved.append(ps)
    seen = set(); rereads = 0; nread = 0
    for (n, inp, cats, cmd), ps in zip(calls, resolved):
        if 'read' in cats:
            ps = set(ps); nread += 1
            if ps & seen: rereads += 1
            seen |= ps
    ft = {}
    cand = sorted(set(gold) | set(r0files)); seed = None
    for i, ((n, inp, cats, cmd), ps) in enumerate(zip(calls, resolved)):
        for p in ps:
            for g in match_gold(p, gold): ft.setdefault(g, i)
            if seed is None and 'edit' in cats:
                m = match_gold(p, cand)
                if m: seed = max(m, key=len)
    return dict(rereads=rereads, reread_share=rereads / nread if nread else 0.0), ft, fe, seed

# ---------------------------------------------------------------- main
sbp_gold = {}
for l in open(Path.home() / 'features/SWE-bench_Pro-os/helper_code/sweap_eval_full_v2.jsonl'):
    j = json.loads(l); sbp_gold[j['instance_id']] = j['patch']
rm = json.load(open(A / 'ds_repo_map.json'))
REPOS = {}; rows = []; frows = []; notes = []
for r in X.itertuples():
    if ONLY and r.bench not in ONLY: continue
    lang = r.lang; repo_key = None
    if r.bench == 'deepswe':
        rd = H / 'runs' / r.run; meta = json.load(open(H / 'tasks' / r.task / 'meta.json'))
        gp = (H / 'tasks' / r.task / 'gold.patch').read_text(errors='replace'); tr = rd / 'rounds/r00/transcript.jsonl'
        lang = meta.get('lang', lang); lang = {'javascript': 'js', 'typescript': 'ts'}.get(lang, lang)
        repo_key = ('img', r.task, lang, meta['base_commit'])
    else:
        rd = W / {'swebench_pro': 'swebench-pro', 'featurebench': 'featurebench'}[r.bench] / 'runs' / r.run
        iid = json.load(open(rd / 'metrics.json'))['instance_id']
        tr = rd / 'attempt1.transcript.jsonl' if (rd / 'attempt1.transcript.jsonl').exists() else rd / 'transcript.jsonl'
        if r.bench == 'swebench_pro': gp = sbp_gold.get(iid) or sbp_gold.get('instance_' + iid) or ''
        else:
            gp = (A / 'fb_gold' / f'{iid}.patch').read_text(errors='replace')
            m = json.load(open(W / 'featurebench/tasks' / iid / 'meta.json'))
            key = next(k for k in FB_REPO if k in m['repo'].lower() or k in iid.lower())
            repo_key = ('git', A / 'repos' / FB_REPO[key], 'python', m['base_commit'])
    a0 = parse_diff((rd / 'rounds/r00/diff.patch').read_text(errors='replace')); G = parse_diff(gp)
    row = dict(bench=r.bench, run=r.run, task=r.task, lang=lang)
    row.update(loc_measures(a0, 'a0_')); row.update(loc_measures(G, 'g_'))
    repo = None
    if repo_key and lang_exts(repo_key[2]):
        if repo_key not in REPOS:
            try:
                exts = lang_exts(repo_key[2])
                if repo_key[0] == 'git':
                    cont, mt, paths, miss = tree_from_git(repo_key[1], repo_key[3], exts); head = f'git base {repo_key[3][:10]} missing_blobs {miss}'
                else:
                    cont, mt, paths, head = tree_from_image(repo_key[1], exts, repo_key[3])
                    head += ' base_match ' + str(repo_key[3] in head)
                REPOS[repo_key] = make_repo(repo_key[2], cont, mt, paths)
                ne = sum(len(v) for v in REPOS[repo_key].base_adj.values()) // 2
                notes.append(f'{r.bench} {r.task}: {repo_key[2]} files {len(cont)} edges {ne} | {head}'); print(notes[-1], flush=True)
            except Exception as e:
                REPOS[repo_key] = None; notes.append(f'{r.bench} {r.task}: graph FAILED {e!r}'); print(notes[-1], flush=True)
        repo = REPOS[repo_key]
    ia, _ = imp_measures(repo, a0, 'a0_'); ig, nbg = imp_measures(repo, G, 'g_'); row.update(ia); row.update(ig)
    bi, ft, fe, seed = transcript_info(tr, sorted(G), sorted(a0)); row.update(bi); row['seed'] = seed or ''
    row['seed_in_gold'] = int(seed in G) if seed else np.nan
    rows.append(row)
    # per reference file
    if seed:
        exts = lang_exts(repo.lang) if repo else None
        dseed = None
        if repo and exts and graph_file(seed, exts):
            nb_a, _ = overlay_adj(repo, {**{k: v for k, v in G.items()}, **({seed: a0[seed]} if seed in a0 and seed not in G else {})})
            dseed = bfs(nb_a, seed)
        for g, v in G.items():
            if g == seed: continue
            st = 'never' if g not in ft else ('pre_edit' if ft[g] < fe else 'late')
            frows.append(dict(bench=r.bench, run=r.run, task=r.task, file=g, status=st, missed=int(st != 'pre_edit'), never=int(st == 'never'),
                              in_r0=int(g in a0), lines=v['lines'], new_file=int(v['new']), dir_dist=dirdist(seed, g),
                              same_dir=int(os.path.dirname(seed) == os.path.dirname(g)), same_mod=int(mod2(seed) == mod2(g)),
                              imp_hops=(dseed.get(g, 7) if dseed is not None and graph_file(g, exts) else np.nan), seed_in_gold=int(seed in G)))
    print(f'{r.bench[:5]} {r.task[:40]:40s} a0 files {row["a0_files"]:3d} dist {row["a0_dist_mean"]:.2f} imp {row["a0_imp_mean"]} | g files {row["g_files"]:3d} dist {row["g_dist_mean"]:.2f} imp {row["g_imp_mean"]} seed {seed}', flush=True)

D = pd.DataFrame(rows); P = pd.DataFrame(frows)
suffix = ('_' + '_'.join(ONLY)) if ONLY else ''
D.to_csv(OUT / f'locdist_raw{suffix}.csv', index=False); P.to_csv(OUT / f'perfile_misses{suffix}.csv', index=False)
(OUT / f'graph_notes{suffix}.txt').write_text('\n'.join(notes) + '\n')
print('done', D.groupby('bench').size().to_dict(), 'perfile', len(P))
