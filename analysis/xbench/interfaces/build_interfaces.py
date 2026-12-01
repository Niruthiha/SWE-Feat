#!/usr/bin/env python3
"""build_interfaces.py -- does the agent read (or run) the code beneath the interfaces it uses?
Round 0 (first unaided attempt), main thread, production files only (prod() filter of xb_extract.py).

E        = production code files of the task language changed in the round-0 diff (parse_diff of build_locdist.py).
GRAPH    = DIRECTED import graph at the task's base commit (import resolution of build_locdist.py, as in process/graph_dir.py),
           plus the import lines the agent ADDED to E files (overlay, as build_locdist.py does).
MODULE   = the unit of the graph: a file (Python, TS/JS) or a package directory (Go; a Go import names a package).
DEPS1    = modules that E's modules import (1 hop down), minus E's modules.
CALLERS1 = modules that import one of E's modules (1 hop up), minus E's modules.
DEEP     = modules reachable 2+ hops down (directed BFS, uncapped), minus E, DEPS1 and CALLERS1 (cycles through package
           entries otherwise put most callers 'beneath' E).
DEPS1X   = sensitivity: DEPS1 plus what each package entry in DEPS1 (__init__.py, index.*) imports (entries as re-export facades).
File roles for reads: E > dep1 > caller1 > deep > other; coverages use set membership.

READ events: build_proc.py's action parser (heredocs cut out, commands split on ; && || newline, each segment classified by
its leading command): Read tool, cat/head/tail/sed -n/nl/awk/less/bat, git show <rev>:<path>. Paths resolved against the
shell cwd and the repo root of the init event; then matched to the base tree (exact, else unique path suffix).
Targeted GREP = a content search whose path argument is one existing file (grep -n 'def f' pkg/mod.py; Grep tool with path).
SHOWN LINES per read: Read offset/limit (no limit = 2000 lines), sed -n 'A,Bp', head/tail -n, awk NR ranges, piped
head/tail/sed -n; cat/nl/Read without range = whole file; a read piped into grep = 'filtered' (treated like a grep).
Per dependency file: mode full (>= 80% of its lines shown in some union of reads) | partial | grep (only targeted greps).

EXEC events (heuristic; see results.md): probe/e2e/ad-hoc-script/go test actions from build_proc.py's classifier, with the
code they run taken from python -c / node -e arguments, heredoc bodies, or scripts the agent wrote earlier (Write tool or
cat > file << EOF), or the target itself (python -m mod, go run ./pkg, go test ./pkg). Imports in that code are resolved
with the same resolver as the graph. An action is a DEPENDENCY EXEC if the code names a DEPS1 or DEEP module that is not a
package entry (__init__.py, index.*: importing those also runs E's code); 'pure' if it does not also name one of E's modules.
go test on packages is counted separately (dep_gotest).

Output: interfaces_raw.csv (one row per run), dep_files.csv (one row per run x touched dependency file),
exec_actions.csv (classified exec actions, command text truncated), quote_candidates.jsonl (for manual selection).
Read-only on all inputs. SWE-bench Pro and DeepSWE trees come from ./clones (fetch_repos.sh: depth-1 public snapshots; the
local DeepSWE clones are partial and miss blobs), FeatureBench from $HOME/features/xb_analysis/repos (git cat-file)."""
import os, re, json, sys, shlex, math
from collections import Counter, defaultdict, deque
from pathlib import Path
import numpy as np, pandas as pd
import subprocess

os.environ['GIT_NO_LAZY_FETCH'] = '1'
O = Path(__file__).resolve().parent; XB = O.parent
A = Path.home() / 'features/xb_analysis'; W = Path('/mnt/c/Users') / os.environ.get('USER', '') / 'SWE-Feat'
H = Path.home() / 'features/SWE-Feat/deepswe/harness'

# ---- reuse: build_locdist.py (prod filter, diff parsing, import resolution) up to its transcript section
_src = (XB / 'places_distance/build_locdist.py').read_text()
NS = {'__file__': str(XB / 'places_distance/build_locdist.py')}
exec(_src[:_src.index('# ---------------------------------------------------------------- transcripts')], NS)
prod, TEST_RE, SKIP_DIR = NS['prod'], NS['TEST_RE'], NS['SKIP_DIR']
parse_diff, make_repo, graph_file, lang_exts = NS['parse_diff'], NS['make_repo'], NS['graph_file'], NS['lang_exts']
py_specs, go_specs, js_specs, FB_REPO = NS['py_specs'], NS['go_specs'], NS['js_specs'], NS['FB_REPO']
load_events, first_round, match_gold = NS['load_events'], NS['first_round'], NS['match_gold']
print('prod override present:', 'mobly/base_test.py' in str(NS.get('PROD_OVERRIDE', '')) or prod('mobly/base_test.py'))
# ---- reuse: build_proc.py shell parser (classify_segment, Paths, heredoc stripping, segment splitting)
_bp = (XB / 'process/build_proc.py').read_text()
BP = dict(re=re, os=os, shlex=shlex, np=np, prod=prod, TEST_RE=TEST_RE, match_gold=match_gold)
exec(_bp[_bp.index('CODE_EXT = '):_bp.index('# ------------------------------------------------------------------ search pattern kinds')], BP)
classify_segment, Paths, strip_heredocs, split_segments, split_pipe, toks, lead = (BP[k] for k in (
    'classify_segment', 'Paths', 'strip_heredocs', 'split_segments', 'split_pipe', 'toks', 'lead'))
def result_text(c):
    if isinstance(c, str): return c
    if isinstance(c, list): return '\n'.join(x.get('text', '') for x in c if isinstance(x, dict))
    return ''

# ---------------------------------------------------------------- runs and repos
L = pd.read_csv(XB / 'places_distance/runs_locdist.csv')
M = pd.read_csv(XB / 'repos/run_meta.csv')
L = L.merge(M[['run', 'repo', 'base_commit', 'iid', 'transcript', 'local_repo']], on='run', how='left')
# runs whose reference patch has no code-language majority: the repo's language from its other runs (as repos/common.fix_lang)
maj = L[L.lang != 'other'].groupby('repo').lang.agg(lambda s: s.value_counts().index[0])
L.loc[L.lang == 'other', 'lang'] = L.loc[L.lang == 'other', 'repo'].map(maj)
rm = json.load(open(A / 'ds_repo_map.json'))

def repo_dir(r):
    if r.bench == 'featurebench':
        key = next(k for k in FB_REPO if k in str(r.repo).lower() or k in str(r.iid).lower()); return A / 'repos' / FB_REPO[key]
    # SWE-bench Pro and DeepSWE: depth-1 snapshots fetched by fetch_repos.sh (the local DeepSWE clones are partial: blobs missing)
    return O / 'clones' / re.sub(r'[^A-Za-z0-9]', '_', r.repo)

def git(d, *a, inp=None): return subprocess.run(['git', '-C', str(d)] + list(a), capture_output=True, input=inp, env=os.environ)
def load_tree(d, sha, exts):
    r = git(d, 'ls-tree', '-r', '--name-only', sha)
    if r.returncode: raise RuntimeError(r.stderr.decode()[-200:])
    paths = r.stdout.decode(errors='replace').splitlines()
    want = [p for p in paths if graph_file(p, exts)]
    meta = [p for p in paths if p.endswith(('go.mod', 'package.json')) and not SKIP_DIR.search(p)]
    out = git(d, 'cat-file', '--batch', inp=''.join(f'{sha}:{p}\n' for p in want + meta).encode()).stdout
    res = {}; i = 0
    for p in want + meta:
        nl = out.index(b'\n', i); hdr = out[i:nl].decode(); i = nl + 1
        if hdr.endswith('missing') or hdr.endswith('ambiguous'): continue
        size = int(hdr.split()[2]); res[p] = out[i:i + size].decode(errors='replace'); i += size + 1
    return {p: res[p] for p in want if p in res}, {p: res[p] for p in meta if p in res}, paths

class G:
    """directed module graph of one (repo, commit, lang)."""
    def __init__(self, lang, cont, meta, paths):
        self.lang = lang; self.repo = make_repo(lang, cont, meta, paths); self.files = set(cont); self.paths = set(paths)
        self.nlines = {p: max(1, t.count('\n') + (0 if t.endswith('\n') else 1)) for p, t in cont.items()}
        self.modmap = self.repo._modmap(self.files) if lang == 'python' else None
        self.fout = {f: self.targets_of_file(f, cont[f]) for f in cont}          # file -> set of target MODULES
        self.mout = defaultdict(set)
        for f, ts in self.fout.items(): self.mout[self.mod(f)] |= ts - {self.mod(f)}
        self.min_ = defaultdict(set)
        for m, ts in self.mout.items():
            for t in ts: self.min_[t].add(m)
        self.sfx = {}
        for p in paths:
            parts = p.split('/')
            for k in range(1, len(parts)): self.sfx.setdefault('/'.join(parts[k:]), set()).add(p)
    def mod(self, f): return os.path.dirname(f) if self.lang == 'go' else f
    def is_entry(self, m):
        if self.lang == 'go': return False
        b = os.path.basename(m); return b == '__init__.py' or b.split('.')[0] == 'index'
    def targets_of_specs(self, f, specs, modmap=None):
        if self.lang == 'python': return set(self.repo._resolve_py(modmap or self.modmap, f, specs))
        if self.lang == 'go': return {d for d in self.repo._resolve_go(specs)}
        return {t for t in self.repo._resolve_js(self.files_with_new, f, specs)}
    def targets_of_file(self, f, text, modmap=None):
        self.files_with_new = getattr(self, 'files_with_new', None) or self.files
        if self.lang == 'python': ts = self.targets_of_specs(f, py_specs(text, try_ast=True), modmap)
        elif self.lang == 'go': ts = self.targets_of_specs(f, go_specs(text))
        else: ts = self.targets_of_specs(f, js_specs(text))
        return {self.mod(t) if self.lang != 'go' else t for t in ts}
    def resolve(self, p):
        """repo-relative path (any file type) -> path in the base tree or None"""
        if p in self.paths: return p
        parts = [x for x in p.split('/') if x not in ('', '.')]
        for k in range(len(parts)):
            s = '/'.join(parts[k:])
            if s in self.paths: return s
            c = self.sfx.get(s)
            if c and len(c) == 1 and k > 0: return next(iter(c))
        return None

# ---------------------------------------------------------------- line ranges shown by a read
def _int(x, d=None):
    try: return int(x)
    except Exception: return d
def sed_ranges(script):
    if re.search(r'/[^/]*/', script) and not re.search(r'^\s*\d', script): return None   # address by regex: unknown
    rs = []
    for a, b in re.findall(r'(\d+)\s*(?:,\s*(\d+|\$))?\s*p', script):
        rs.append((int(a), (10 ** 9 if b == '$' else int(b)) if b else int(a)))
    return rs or None
def head_n(w, default=10):
    for i, a in enumerate(w[1:], 1):
        m = re.match(r'^-n?(\d+)$', a) or re.match(r'^--lines=(\d+)$', a)
        if m: return int(m.group(1))
        if a in ('-n', '--lines') and i + 1 < len(w):
            v = w[i + 1]
            if v.startswith('+'): return ('from', _int(v[1:], 1))
            return _int(v.lstrip('-'), default)
    return default
def shown_spec(seg):
    """-> ('full'|'ranges'|'unknown'|'filter', ranges, tailN)"""
    parts = split_pipe(seg)
    w = lead(toks(parts[0])) if parts else []
    if not w: return ('unknown', [], None)
    c0 = os.path.basename(w[0]); rest = ' '.join(w[1:])
    spec = ('full', [], None)
    if c0 == 'sed':
        scr = next((x for x in w[1:] if not x.startswith('-')), '')
        if '-e' in w: scr = ' '.join(w[i + 1] for i, x in enumerate(w) if x == '-e' and i + 1 < len(w))
        r = sed_ranges(scr); spec = ('ranges', r, None) if r else ('unknown', [], None)
    elif c0 == 'head':
        n = head_n(w); spec = ('ranges', [(1, n if isinstance(n, int) else 10)], None)
    elif c0 == 'tail':
        n = head_n(w)
        spec = ('ranges', [(n[1], 10 ** 9)], None) if isinstance(n, tuple) else ('tail', [], n)
    elif c0 == 'awk':
        lo = re.search(r'NR\s*>=?\s*(\d+)', rest); hi = re.search(r'NR\s*<=?\s*(\d+)', rest); eq = re.findall(r'NR\s*==\s*(\d+)', rest)
        if lo and hi: spec = ('ranges', [(int(lo.group(1)), int(hi.group(1)))], None)
        elif len(eq) >= 2: spec = ('ranges', [(int(eq[0]), int(eq[1]))], None)
        else: spec = ('unknown', [], None)
    for p in parts[1:]:
        pw = lead(toks(p));
        if not pw: continue
        c = os.path.basename(pw[0])
        if c in ('grep', 'egrep', 'rg'): return ('filter', [], None)
        if c == 'head':
            n = head_n(pw); n = n if isinstance(n, int) else 10
            if spec[0] == 'full': spec = ('ranges', [(1, n)], None)
            elif spec[0] == 'ranges' and spec[1]: spec = ('ranges', [(spec[1][0][0], spec[1][0][0] + n - 1)], None)
        elif c == 'tail' and spec[0] == 'full':
            n = head_n(pw); spec = ('ranges', [(n[1], 10 ** 9)], None) if isinstance(n, tuple) else ('tail', [], n)
        elif c == 'sed' and '-n' in pw and spec[0] == 'full':
            r = sed_ranges(next((x for x in pw[1:] if not x.startswith('-')), '')); spec = ('ranges', r, None) if r else ('unknown', [], None)
        elif c == 'awk' and 'NR' in p and spec[0] == 'full': spec = ('unknown', [], None)
    return spec

# ---------------------------------------------------------------- per run
def code_of(seg, bodies, langflag):
    parts = split_pipe(seg); w = lead(toks(parts[0])) if parts else []
    hd = [int(x) for x in re.findall(r'__HD(\d+)__', seg)]
    body = '\n'.join(bodies[k] for k in hd if k < len(bodies))
    for fl in langflag:
        if fl in w and w.index(fl) + 1 < len(w): return w[w.index(fl) + 1], w
    return body, w

def run_one(r, g):
    rd = Path(str(r.transcript).replace('$USER', os.environ.get('USER', ''))).parent
    if r.bench == 'deepswe': rd = H / 'runs' / r.run; tr = rd / 'rounds/r00/transcript.jsonl'
    else:
        rd = W / {'swebench_pro': 'swebench-pro', 'featurebench': 'featurebench'}[r.bench] / 'runs' / r.run
        tr = rd / 'attempt1.transcript.jsonl' if (rd / 'attempt1.transcript.jsonl').exists() else rd / 'transcript.jsonl'
    a0 = parse_diff((rd / 'rounds/r00/diff.patch').read_text(errors='replace'))
    exts = lang_exts(g.lang)
    E = sorted(p for p in a0 if graph_file(p, exts))
    out = dict(bench=r.bench, run=r.run, task=r.task, lang=g.lang, E_n=len(E))
    if not E: out['status'] = 'no_graph_files_in_E'; return out, [], [], []
    Em = {g.mod(f) for f in E}
    # overlay: imports on the lines the agent added to E files (new files: their whole content)
    newf = {p for p in E if a0[p]['new']}
    if g.lang == 'python' and newf: mm = g.repo._modmap(g.files | newf)
    else: mm = None
    g.files_with_new = g.files | newf
    dep_from = defaultdict(set)
    for f in E:
        ts = set(g.fout.get(f, set())) if f in g.files and not a0[f]['new'] else set()
        ts |= g.targets_of_file(f, '\n'.join(a0[f]['added']), mm)
        for t in ts: dep_from[t].add(f)
    g.files_with_new = g.files
    D1 = set(dep_from) - Em
    # deep: directed BFS down from E's modules
    dist = {m: 0 for m in Em}; dq = deque(Em)
    while dq:
        u = dq.popleft()
        nxt = set(g.mout.get(u, ())) | ({t for t, fs in dep_from.items()} if u in Em else set())
        for v in nxt:
            if v not in dist: dist[v] = dist[u] + 1; dq.append(v)
    C1 = set().union(*[g.min_.get(m, set()) for m in Em]) - Em if Em else set()
    # a direct caller is not 'beneath' E even when a cycle through a package entry (__init__.py re-exporting everything)
    # makes it reachable downwards: DEEP excludes callers
    DEEP = {m for m, d in dist.items() if d >= 2} - Em - D1 - C1
    # sensitivity: package entries as re-export facades -- what an entry in DEPS1 imports also counts as 1 hop (D1X)
    D1X = set(D1)
    for m in D1:
        if g.is_entry(m): D1X |= set(g.mout.get(m, ()))
    D1X -= Em
    out.update(status='ok', E_mods=len(Em), deps1=len(D1), deep=len(DEEP), callers1=len(C1), deps1_both_caller=len(D1 & C1),
               deps1x=len(D1X), deps1_entries=sum(g.is_entry(m) for m in D1))

    # ---- transcript
    ev = first_round(load_events(tr))
    root = next((e.get('cwd') for e in ev if e.get('type') == 'system' and e.get('subtype') == 'init' and e.get('cwd')), '/app')
    P = Paths(root)
    res = {}
    for e in ev:
        if e.get('type') == 'user':
            for c in (e.get('message', {}).get('content') or []):
                if isinstance(c, dict) and c.get('type') == 'tool_result': res[c.get('tool_use_id')] = result_text(c.get('content'))
    calls = []; texts = defaultdict(list)
    for e in ev:
        if e.get('type') != 'assistant' or e.get('parent_tool_use_id'): continue
        for c in e.get('message', {}).get('content', []) or []:
            if not isinstance(c, dict): continue
            if c.get('type') == 'text' and c.get('text'): texts[len(calls)].append(c['text'])
            if c.get('type') == 'tool_use': calls.append((c.get('name'), c.get('input') or {}, res.get(c.get('id'), '')))
    reads = []     # (ci, file, spec)
    greps = []     # (ci, file)
    execs = []     # (ci, kind, targets(modules), text)
    edits_ci = []
    scripts = {}   # normalised path -> text
    def rel(p, cwd=None):
        k, v = P.norm(p, cwd)
        if k == 'repo':
            return ('repo', g.resolve(v) if v != '.' else None, v)
        return (k, None, v)
    def exec_targets_py(code, cwd):
        if g.lang != 'python': return set()
        specs = py_specs(code, try_ast=True)
        t = set(g.repo._resolve_py(g.modmap, '__probe__.py', specs))
        cr = os.path.relpath(cwd, P.root) if cwd.startswith(P.root) else '.'
        if cr not in ('.', ''):
            pre = cr.replace('/', '.')
            t |= set(g.repo._resolve_py(g.modmap, '__probe__.py', [(0, pre + '.' + m if m else pre, n) for lv, m, n in specs if lv == 0]))
        return {g.mod(x) for x in t}
    def exec_targets_js(code, cwd):
        if g.lang not in ('ts', 'js'): return set()
        cr = os.path.relpath(cwd, P.root) if cwd.startswith(P.root) else '.'
        f = os.path.normpath(os.path.join(cr, '__probe__.js'))
        return {g.mod(x) for x in g.repo._resolve_js(g.files, f, js_specs(code))}
    def exec_targets_go_pkgs(args, cwd):
        ts = set()
        for a in args:
            if a.startswith('-') or '...' in a or a.endswith('.go'): continue
            if a.startswith('.'):
                k, v = P.norm(a, cwd)
                if k == 'repo': ts.add('' if v == '.' else v)
            elif '/' in a: ts |= set(g.repo._resolve_go({a}))
        return {t for t in ts if any(os.path.dirname(f) == t for f in g.files)}
    for ci, (n, inp, outp) in enumerate(calls):
        if n == 'Bash':
            cmd = inp.get('command', '') or ''
            s, bodies = strip_heredocs(cmd)
            for seg in split_segments(s):
                if re.fullmatch(r'(?:export\s+)?([A-Za-z_]\w*)=(.*)', seg): continue
                for kind, info in classify_segment(seg, bodies):
                    if kind == 'cd': P.cd(info['dir']); continue
                    cw = P.cwd
                    if kind == 'read':
                        spec = shown_spec(seg)
                        for p in info.get('paths', []):
                            k, f, v = rel(p, cw)
                            if f: reads.append((ci, f, spec, seg[:160]))
                    elif kind == 'search':
                        for p in info.get('paths', []):
                            k, f, v = rel(p, cw)
                            if f: greps.append((ci, f, seg[:160]))
                    elif kind in ('write', 'edit'):
                        hd = [int(x) for x in re.findall(r'__HD(\d+)__', seg)]
                        body = '\n'.join(bodies[k] for k in hd if k < len(bodies))
                        for p in info.get('paths', []):
                            k, f, v = rel(p, cw)
                            if body: scripts[(k, v)] = body
                            if k == 'repo' and prod(v): edits_ci.append(ci)
                    elif kind == 'heredoc_write':
                        edits_ci.append(ci)
                    elif kind in ('probe', 'e2e', 'test'):
                        parts = split_pipe(seg); w = lead(toks(parts[0])) if parts else []
                        c0 = os.path.basename(w[0]) if w else ''
                        tg = set(); how = ''
                        if re.match(r'^python[\d.]*$', c0) or c0 in ('uv', 'poetry', 'pipenv'):
                            if kind == 'e2e' and info.get('module'):
                                tg = exec_targets_py(f"import {info['module']}", cw); how = 'python -m'
                            elif kind == 'test' and info.get('runner') not in ('script',):
                                continue
                            else:
                                code, _ = code_of(seg, bodies, ('-c',))
                                if not code:
                                    scr = info.get('script') or next((a for a in (info.get('args') or []) if a.endswith('.py')), '')
                                    if scr:
                                        k, f, v = rel(scr, cw)
                                        code = scripts.get((k, v), '')
                                        if not code and f and f in g.files: tg = {g.mod(f)}; how = 'repo script'
                                tg |= exec_targets_py(code, cw) if code else set(); how = how or 'python code'
                        elif c0 in ('node', 'tsx', 'ts-node', 'deno', 'bun', 'npx') and kind in ('probe', 'e2e', 'test'):
                            if kind == 'test' and not (info.get('runner') in ('node', 'tsx', 'ts-node') and info.get('args')): continue
                            code, _ = code_of(seg, bodies, ('-e', '--eval', '-p'))
                            if not code:
                                scr = info.get('script') or info.get('module') or next(iter(info.get('args') or []), '')
                                if scr:
                                    k, f, v = rel(str(scr), cw); code = scripts.get((k, v), '')
                                    if not code and f and f in g.files: tg = {g.mod(f)}
                            if code: tg |= exec_targets_js(code, cw)
                            how = 'node code'
                        elif c0 == 'go':
                            sub = w[1] if len(w) > 1 else ''
                            if sub == 'test':
                                tg = exec_targets_go_pkgs(w[2:], cw); how = 'go test'
                            elif sub == 'run':
                                gofiles = [a for a in w[2:] if a.endswith('.go')]
                                for a in gofiles:
                                    k, f, v = rel(a, cw); code = scripts.get((k, v), '')
                                    if code: tg |= {d for d in g.repo._resolve_go(go_specs(code))}
                                    elif f: tg.add(os.path.dirname(f))
                                if not gofiles: tg = exec_targets_go_pkgs(w[2:3], cw)
                                how = 'go run'
                        else: continue
                        if g.lang == 'go': tg = {t for t in tg}
                        execs.append((ci, kind, tg, how, seg[:200]))
            if not (P.cwd == P.root or P.cwd.startswith(P.root + '/')): P.cwd = P.root
        elif n == 'Read':
            k, f, v = rel(inp.get('file_path', ''))
            if f:
                o = _int(inp.get('offset')); l = _int(inp.get('limit'))
                if o or l: spec = ('ranges', [((o or 1), (o or 1) + (l or 2000) - 1)], None)
                else: spec = ('ranges', [(1, 2000)], None)
                reads.append((ci, f, spec, f'Read {v} offset={o} limit={l}'))
        elif n == 'Grep':
            if inp.get('path'):
                k, f, v = rel(inp['path'])
                if f: greps.append((ci, f, f"Grep '{inp.get('pattern', '')}' {v}"))
        elif n in ('Edit', 'MultiEdit', 'Write', 'NotebookEdit'):
            p = inp.get('file_path') or inp.get('notebook_path') or ''
            k, f, v = rel(p)
            if n == 'Write' and inp.get('content'): scripts[(k, v)] = inp['content']
            if k == 'repo' and prod(v): edits_ci.append(ci)
    fe = min(edits_ci) if edits_ci else len(calls)
    # ---- aggregate reads per file
    shown = defaultdict(list); modes = defaultdict(set); first_ci = {}
    for ci, f, spec, txt in reads:
        first_ci.setdefault(f, ci)
        kind, rs, tn = spec
        if kind == 'filter': modes[f].add('grep'); continue
        modes[f].add('read')
        nl = g.nlines.get(f)
        if kind == 'full': rs = [(1, 10 ** 9)]
        elif kind == 'tail': rs = [(max(1, (nl or 10) - (tn or 10) + 1), 10 ** 9)]
        elif kind == 'unknown': modes[f].add('unknown'); rs = []
        shown[f] += rs
    for ci, f, txt in greps: modes[f].add('grep'); first_ci.setdefault(f, ci)
    def frac(f):
        nl = g.nlines.get(f)
        if not nl: return np.nan
        cov = np.zeros(nl + 1, bool)
        for a, b in shown[f]: cov[max(1, a):min(nl, b) + 1] = True
        return cov[1:].mean()
    read_files = {f for f in modes if 'read' in modes[f]}
    Eset = set(E)
    def module_of_read(f): return g.mod(f) if f in g.files else None
    rows = []
    for f in sorted(modes):
        m = module_of_read(f)
        if m is None: continue
        role = 'E' if m in Em else 'dep1' if m in D1 else 'caller1' if m in C1 else 'deep' if m in DEEP else 'other'
        fr = frac(f) if 'read' in modes[f] else 0.0
        mode = ('full' if fr >= 0.8 else 'partial') if 'read' in modes[f] else 'grep'
        rows.append(dict(bench=r.bench, run=r.run, file=f, module=m, role=role, mode=mode, shown_frac=fr, nlines=g.nlines.get(f),
                         pre_edit=int(first_ci[f] < fe), entry=int(g.is_entry(m))))
    F = pd.DataFrame(rows, columns=['bench', 'run', 'file', 'module', 'role', 'mode', 'shown_frac', 'nlines', 'pre_edit', 'entry'])
    rr = F[F['mode'] != 'grep']
    SETS = {'dep1': D1, 'caller1': C1, 'deep': DEEP, 'dep1x': D1X}
    def mods_read(role, pre=False):
        """modules of a set with >= 1 file read (set membership, so a module both imported by and importing E counts for both)"""
        x = rr if not pre else rr[rr.pre_edit == 1]
        return set(x.module) & SETS[role]
    all_repo_read = {f for f in read_files}                       # distinct existing repo files read (any type)
    code_read = {f for f in read_files if f in g.files}
    dr = rr[rr.role == 'dep1']
    out.update(files_read_all=len(all_repo_read), files_read_code=len(code_read),
               dep1_mods_read=len(mods_read('dep1')), dep_read_cov=len(mods_read('dep1')) / len(D1) if D1 else np.nan,
               dep_read_cov_pre=len(mods_read('dep1', True)) / len(D1) if D1 else np.nan,
               dep_read_cov_specific=(len({m for m in mods_read('dep1') if not g.is_entry(m)}) / len({m for m in D1 if not g.is_entry(m)}))
                                     if {m for m in D1 if not g.is_entry(m)} else np.nan,
               dep_files_read=len(dr), dep_read_share=len(dr) / len(all_repo_read) if all_repo_read else np.nan,
               dep_read_share_code=len(dr) / len(code_read) if code_read else np.nan,
               deep_read_n=len(mods_read('deep')), deep_read_any=int(len(mods_read('deep')) > 0) if DEEP else 0,
               caller1_mods_read=len(mods_read('caller1')), caller_read_cov=len(mods_read('caller1')) / len(C1) if C1 else np.nan,
               other_code_read=len(set(rr[rr.role == 'other'].file)), E_files_read=len(set(rr[rr.role == 'E'].file)),
               dep_read_cov_x=len(mods_read('dep1x')) / len(D1X) if D1X else np.nan,
               deep_read_n_x=len(mods_read('deep') - D1X), deep_read_any_x=int(len(mods_read('deep') - D1X) > 0))
    # interface-only signal over touched dependency FILES (1 hop): grep-only / partial / full
    dt = F[F.role == 'dep1']
    out.update(dep_touched=len(dt), dep_mode_grep=int((dt['mode'] == 'grep').sum()), dep_mode_partial=int((dt['mode'] == 'partial').sum()),
               dep_mode_full=int((dt['mode'] == 'full').sum()),
               dep_full_share=float((dt['mode'] == 'full').mean()) if len(dt) else np.nan,
               dep_iface_share=float((dt['mode'] != 'full').mean()) if len(dt) else np.nan,
               dep_shown_frac_mean=float(dr.shown_frac.mean()) if len(dr) else np.nan,
               dep_touch_cov=len(set(dt.module)) / len(D1) if D1 else np.nan)
    # ---- exec classification
    # classes (first match): dep_pure = names a non-entry dependency module (DEPS1/DEEP) and none of E's modules;
    # dep_with_own = names a non-entry dependency module and one of E's modules; own_only = names E's modules only;
    # entry_only = names only package entries (import pandas, index.ts) -- this runs E's code too, so it is NOT dependency exec;
    # other_internal = other repo modules (callers, unrelated); no_internal = no repo module resolved.
    # 'go test' on packages is kept apart (how == 'go test'): running a package's existing tests, not code the agent wrote.
    ex_rows = []
    for ci, kind, tg, how, txt in execs:
        dep = tg & (D1 | DEEP); own = tg & Em
        spec_dep = {m for m in dep if not g.is_entry(m)}
        other = tg - Em - D1 - DEEP
        cls = ('dep_pure' if spec_dep and not own else 'dep_with_own' if spec_dep else 'own_only' if own
               else 'entry_only' if dep else 'other_internal' if other else 'no_internal')
        ex_rows.append(dict(bench=r.bench, run=r.run, ci=ci, kind=kind, how=how, cls=cls, n_dep=len(dep), n_dep_specific=len(spec_dep),
                            n_dep1_specific=len(spec_dep & D1), n_own=len(own), pre_edit=int(ci < fe), cmd=txt[:160]))
    X = pd.DataFrame(ex_rows, columns=['bench', 'run', 'ci', 'kind', 'how', 'cls', 'n_dep', 'n_dep_specific', 'n_dep1_specific', 'n_own', 'pre_edit', 'cmd'])
    gt = X.how == 'go test'; pr = ~gt
    isdep = pr & X.cls.isin(['dep_pure', 'dep_with_own'])
    pure = pr & (X.cls == 'dep_pure')
    out.update(exec_actions=int(pr.sum()), exec_internal=int((pr & ~X.cls.isin(['no_internal'])).sum()),
               dep_exec=int(isdep.sum()), dep_exec_pure=int(pure.sum()),
               dep_exec_pre=int((isdep & (X.pre_edit == 1)).sum()), dep_exec_pure_pre=int((pure & (X.pre_edit == 1)).sum()),
               dep_exec_any=int(isdep.sum() > 0), dep_exec_pure_any=int(pure.sum() > 0),
               dep_exec_entry_only=int((pr & (X.cls == 'entry_only')).sum()),
               gotest_actions=int(gt.sum()), dep_gotest=int((gt & X.cls.isin(['dep_pure', 'dep_with_own'])).sum()),
               dep_gotest_pure=int((gt & (X.cls == 'dep_pure')).sum()),
               n_calls=len(calls), first_edit_ci=fe)
    # ---- quote candidates: assistant text right before/after touching a dependency file
    Q = []
    for ci, f, spec, txt in reads:
        if module_of_read(f) in D1:
            t = ' '.join(texts.get(ci, [])) + ' || ' + ' '.join(texts.get(ci + 1, []))
            Q.append(dict(run=r.run, bench=r.bench, ci=ci, file=f, kind='read', spec=spec[0], frac=round(frac(f), 2), cmd=txt[:160], text=t[:500]))
    for ci, f, txt in greps:
        if module_of_read(f) in D1:
            t = ' '.join(texts.get(ci, [])) + ' || ' + ' '.join(texts.get(ci + 1, []))
            Q.append(dict(run=r.run, bench=r.bench, ci=ci, file=f, kind='grep', spec='grep', frac=None, cmd=txt[:160], text=t[:500]))
    for x in ex_rows:
        if x['cls'] in ('dep_pure', 'dep_with_own'):
            t = ' '.join(texts.get(x['ci'], [])) + ' || ' + ' '.join(texts.get(x['ci'] + 1, []))
            Q.append(dict(run=r.run, bench=r.bench, ci=x['ci'], file='', kind='exec_' + x['cls'], spec=x['how'], frac=None, cmd=x['cmd'], text=t[:500]))
    return out, rows, ex_rows, Q

# ---------------------------------------------------------------- main
CACHE = {}; RUNS = []; FILES = []; EXECS = []; QS = []; notes = []
for r in L.itertuples():
    lang = r.lang
    if lang == 'rust' or not lang_exts(lang):
        RUNS.append(dict(bench=r.bench, run=r.run, task=r.task, lang=lang, status='not_computed_rust' if lang == 'rust' else 'no_graph_lang')); continue
    key = (str(repo_dir(r)), r.base_commit, lang)
    if key not in CACHE:
        try:
            cont, meta, paths = load_tree(repo_dir(r), r.base_commit, lang_exts(lang))
            CACHE[key] = G(lang, cont, meta, paths)
            ne = sum(len(v) for v in CACHE[key].mout.values())
            notes.append(f'{r.bench} {r.repo} {r.base_commit[:10]} {lang}: files {len(cont)} modules {len(CACHE[key].mout)} directed module edges {ne}')
        except Exception as e:
            CACHE[key] = None; notes.append(f'{r.bench} {r.repo} {r.base_commit[:10]} {lang}: FAILED {e!r}')
        print(notes[-1], flush=True)
    g = CACHE[key]
    if g is None:
        RUNS.append(dict(bench=r.bench, run=r.run, task=r.task, lang=lang, status='graph_failed')); continue
    try:
        o, fr, ex, q = run_one(r, g)
    except Exception as e:
        import traceback; traceback.print_exc()
        RUNS.append(dict(bench=r.bench, run=r.run, task=r.task, lang=lang, status='error ' + repr(e)[:80])); continue
    RUNS.append(o); FILES += fr; EXECS += ex; QS += q
    print(f"{r.bench[:5]} {r.task[:38]:38s} E {o.get('E_n')} D1 {o.get('deps1')} deep {o.get('deep')} C1 {o.get('callers1')} | "
          f"cov {o.get('dep_read_cov', float('nan')):.2f} share {o.get('dep_read_share', float('nan')):.2f} deepN {o.get('deep_read_n')} "
          f"ccov {o.get('caller_read_cov', float('nan')):.2f} exec {o.get('dep_exec')} pure {o.get('dep_exec_pure')}", flush=True)
pd.DataFrame(RUNS).to_csv(O / 'interfaces_raw.csv', index=False)
pd.DataFrame(FILES).to_csv(O / 'dep_files.csv', index=False)
pd.DataFrame(EXECS).to_csv(O / 'exec_actions.csv', index=False)
with open(O / 'quote_candidates.jsonl', 'w') as fo:
    for q in QS: fo.write(json.dumps(q) + '\n')
(O / 'graph_notes.txt').write_text('\n'.join(notes) + '\n')
print('done', pd.DataFrame(RUNS).groupby(['bench', 'status']).size().to_dict())
