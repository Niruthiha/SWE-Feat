#!/usr/bin/env python3
"""Import-neighbours hook (intervention arm NEIGHBOURS, 2026-12-01).

Theory: the agent misses needed files more often the more import hops they are from its first edit (odds ×~3 per hop).
Information foraging predicts that strengthening the scent along import links should reduce those misses.

What it does: once, at the agent's FIRST edit of a production source file, the edit is held back (PreToolUse, exit 2)
and the agent is shown the modules directly linked to that file in the repository's import graph:
the modules that import it and the modules it imports. Then it re-runs its edit. Nothing else changes.

Information used: only the source tree the agent itself sees (built at container start, before the agent exists).
No tests, reference solution, task metadata or grader output. The same code and wording are used for every task.

Usage:
  build <root> <graph.json>        build the import graph of <root> (production source files only)
  hook                             PreToolUse handler: reads the hook JSON on stdin (env NB_GRAPH, NB_ROOT, NB_STATE)
  note <root> <graph.json> <file>  print the note that would be shown for <file> (testing)
Standard library only; python3 -I.
"""
import ast, json, os, re, sys, time

TEST_RE = re.compile(r'(^|/)(tests?|testing|__tests__|__mocks__|spec|specs|e2e|fixtures?)/|(^|/)test_[^/]*\.py$|_test\.(py|go)$|'
                     r'\.(test|spec)\.[cm]?[jt]sx?$|(^|/)conftest\.py$|(^|/)(setup|noxfile|tasks)\.py$')
SKIP_DIRS = {'.git', 'node_modules', 'vendor', 'build', 'dist', '.tox', '.venv', 'venv', '__pycache__', 'site-packages',
             '.mypy_cache', '.pytest_cache', 'target', 'coverage', '.next', 'out', 'docs', 'doc', 'examples', 'benchmarks', 'asv_bench'}
EXT = {'.py': 'py', '.go': 'go', '.ts': 'js', '.tsx': 'js', '.js': 'js', '.jsx': 'js', '.mjs': 'js', '.cjs': 'js', '.mts': 'js', '.cts': 'js'}
CAP = 15                                    # names listed per direction; the rest are counted

def is_prod(rel): return os.path.splitext(rel)[1] in EXT and not TEST_RE.search(rel) and not rel.endswith('.d.ts')

def walk(root):
    out = []
    for d, dirs, files in os.walk(root):
        dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS and not x.startswith('.'))
        for f in files:
            rel = os.path.relpath(os.path.join(d, f), root).replace(os.sep, '/')
            if is_prod(rel): out.append(rel)
    return sorted(out)

# ---------------------------------------------------------------- python
def py_index(files):
    idx = {}
    for f in files:
        if not f.endswith('.py'): continue
        parts = f[:-3].split('/')
        if parts[-1] == '__init__': parts = parts[:-1]
        for k in range(len(parts)):              # also index src/ and lib/ style layouts
            if k == 0 or parts[k - 1] in ('src', 'lib', 'python', 'pkg'):
                idx.setdefault('.'.join(parts[k:]), f)
    return idx

def py_edges(root, f, idx):
    try: tree = ast.parse(open(os.path.join(root, f), encoding='utf-8', errors='replace').read())
    except Exception: return set()
    pkg = f[:-3].split('/');  pkg = pkg[:-1] if pkg[-1] != '__init__' else pkg[:-1]
    out = set()
    def add(mod):
        if mod in idx: out.add(idx[mod])
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                p = a.name.split('.')
                for k in range(len(p), 0, -1):
                    if '.'.join(p[:k]) in idx: add('.'.join(p[:k])); break
        elif isinstance(n, ast.ImportFrom):
            if n.level:
                base = pkg[:len(pkg) - (n.level - 1)] if n.level - 1 <= len(pkg) else []
                mod = '.'.join(base + (n.module.split('.') if n.module else []))
            else: mod = n.module or ''
            add(mod)
            for a in n.names: add(f'{mod}.{a.name}' if mod else a.name)
    out.discard(f)
    return out

# ---------------------------------------------------------------- go
def go_edges_all(root, files):
    mods = {}
    for d, dirs, fs in os.walk(root):
        dirs[:] = [x for x in dirs if x not in SKIP_DIRS and not x.startswith('.')]
        if 'go.mod' in fs:
            m = re.search(r'^module\s+(\S+)', open(os.path.join(d, 'go.mod'), errors='replace').read(), re.M)
            rel = os.path.relpath(d, root).replace(os.sep, '/')
            if m: mods['' if rel == '.' else rel] = m.group(1)
    bydir = {}
    for f in files:
        if f.endswith('.go'): bydir.setdefault(os.path.dirname(f), []).append(f)
    E = {}
    for f in files:
        if not f.endswith('.go'): continue
        try: src = open(os.path.join(root, f), errors='replace').read()
        except Exception: continue
        imps = re.findall(r'"([^"\s]+)"', ' '.join(re.findall(r'import\s*\(([^)]*)\)', src, re.S) + re.findall(r'import\s+(?:\w+\s+)?("[^"]+")', src)))
        out = set()
        for ip in imps:
            for mdir, mpath in mods.items():
                if ip == mpath or ip.startswith(mpath + '/'):
                    d = '/'.join(x for x in [mdir, ip[len(mpath):].strip('/')] if x)
                    out |= set(bydir.get(d, []))
        out.discard(f); E[f] = out
    return E

# ---------------------------------------------------------------- ts / js (relative imports)
JS_IMP = re.compile(r'''(?:import|export)\s[^'"]*?from\s*['"]([^'"]+)['"]|import\s*\(\s*['"]([^'"]+)['"]\s*\)|require\(\s*['"]([^'"]+)['"]\s*\)|import\s+['"]([^'"]+)['"]''')
def js_edges(root, f, fileset):
    try: src = open(os.path.join(root, f), errors='replace').read()
    except Exception: return set()
    out = set()
    for m in JS_IMP.finditer(src):
        spec = next(x for x in m.groups() if x)
        if not spec.startswith('.'): continue
        base = os.path.normpath(os.path.join(os.path.dirname(f), spec)).replace(os.sep, '/')
        stem = re.sub(r'\.(m|c)?[jt]sx?$', '', base)
        for c in [base] + [stem + e for e in ('.ts', '.tsx', '.js', '.jsx', '.mjs', '.cjs', '.mts', '.cts')] + [stem + '/index' + e for e in ('.ts', '.tsx', '.js', '.jsx', '.mjs')]:
            if c in fileset: out.add(c); break
    out.discard(f)
    return out

def build(root, outp):
    files = walk(root); fs = set(files); idx = py_index(files)
    E = {f: set() for f in files}
    for f in files:
        if f.endswith('.py'): E[f] |= py_edges(root, f, idx)
        elif EXT.get(os.path.splitext(f)[1]) == 'js': E[f] |= js_edges(root, f, fs)
    for f, o in go_edges_all(root, files).items(): E[f] |= o
    imported_by = {f: set() for f in files}
    for f, o in E.items():
        for g in o: imported_by.setdefault(g, set()).add(f)
    G = {'files': len(files), 'imports': {f: sorted(o) for f, o in E.items() if o}, 'imported_by': {f: sorted(o) for f, o in imported_by.items() if o}}
    json.dump(G, open(outp, 'w'), indent=0, sort_keys=True)
    print(f'graph: {len(files)} production files, {sum(len(v) for v in E.values())} import edges')

# ---------------------------------------------------------------- the note
def note(G, f):
    callers = [x for x in G['imported_by'].get(f, []) if x != f]
    deps = [x for x in G['imports'].get(f, []) if x != f]
    if not callers and not deps: return None
    def block(title, xs):
        if not xs: return f'{title}: none'
        more = f'\n  … and {len(xs) - CAP} more' if len(xs) > CAP else ''
        return f'{title} ({len(xs)}):\n' + '\n'.join('  ' + x for x in xs[:CAP]) + more
    return (f'[import neighbours] Before this edit: in this repository\'s import graph, these modules are directly linked to {f}. '
            f'The list comes only from the import statements in the code.\n'
            + block(f'Modules that import {f}', callers) + '\n' + block(f'Modules that {f} imports', deps) + '\n'
            'A change to one module often needs matching changes in modules linked to it. Check whether yours does. '
            'This note is shown once; then run your edit again.')

# ---------------------------------------------------------------- edit detection (Edit/Write tools, and edits made through Bash)
EDIT_BASH = re.compile(r'sed\s+-i|perl\s+-\w*i|\bpatch\b\s+-p|git\s+apply|>\s*[\w./-]+\.(py|go|ts|tsx|js|jsx|mjs|cjs)\b|tee\s+(-a\s+)?[\w./-]+\.(py|go|ts|tsx|js|jsx|mjs)|'
                       r'open\([^)]*[\'"][wa]\+?[\'"]|write_text\(|\.write\(|replace\([^)]*\)\s*\)\s*$|os\.replace|shutil\.(copy|move)', re.M)
PATH_RE = re.compile(r'[\w./-]+\.(?:py|go|tsx?|jsx?|mjs|cjs|mts|cts)\b')

def edit_targets(tool, inp, cwd, root, G_files):
    def norm(p):
        p = p if os.path.isabs(p) else os.path.join(cwd or root, p)
        p = os.path.normpath(p).replace(os.sep, '/')
        r = root.rstrip('/') + '/'
        return p[len(r):] if p.startswith(r) else None
    if tool in ('Edit', 'MultiEdit', 'Write', 'NotebookEdit'):
        rel = norm(inp.get('file_path') or inp.get('notebook_path') or '')
        return [rel] if rel in G_files else []
    if tool == 'Bash':
        cmd = inp.get('command') or ''
        if not EDIT_BASH.search(cmd): return []
        m = re.match(r'\s*cd\s+([^\s;&|]+)\s*(?:&&|;)', cmd)          # a leading `cd dir;` sets the directory for relative paths
        if m: cwd = m.group(1) if os.path.isabs(m.group(1)) else os.path.join(cwd or root, m.group(1))
        out = []
        for p in PATH_RE.findall(cmd):
            for cand in (norm(p), norm(os.path.join(root, p)) if not os.path.isabs(p) else None):
                if cand in G_files and cand not in out: out.append(cand); break
        return out
    return []

def note_each(G, new_files, already):
    """Variant 'each': after the agent edits files it has not edited before, list their neighbours not shown before
    (and not already edited). Returns (message or None, the neighbours listed)."""
    callers, deps = [], []
    for f in new_files:
        callers += [x for x in G['imported_by'].get(f, []) if x not in already and x not in callers and x not in new_files]
        deps += [x for x in G['imports'].get(f, []) if x not in already and x not in deps and x not in new_files]
    if not callers and not deps: return None, []
    shown = callers[:CAP] + deps[:CAP]
    def block(title, xs):
        if not xs: return f'{title}: none new'
        more = f'\n  … and {len(xs) - CAP} more' if len(xs) > CAP else ''
        return f'{title}:\n' + '\n'.join('  ' + x for x in xs[:CAP]) + more
    names = ', '.join(new_files)
    msg = (f'[import neighbours] You just edited {names}. In this repository\'s import graph these modules are directly linked to it '
           f'(from the import statements in the code only; modules already listed or edited are left out).\n'
           + block('Modules that import it', callers) + '\n' + block('Modules it imports', deps) + '\n'
           'A change to one module often needs matching changes in modules linked to it. Check whether yours does.')
    return msg, shown

def hook_each():
    """PostToolUse handler for variant 'each': non-blocking note (exit 2 on PostToolUse feeds stderr to the agent;
    the tool call itself has already run)."""
    ev = json.load(sys.stdin)
    root = os.environ.get('NB_ROOT', '/testbed'); state = os.environ.get('NB_STATE', '/tmp/.neighbours')
    os.makedirs(state, exist_ok=True)
    G = json.load(open(os.environ.get('NB_GRAPH', '/opt/neighbours/graph.json')))
    files = set(G['imports']) | set(G['imported_by'])
    t = edit_targets(ev.get('tool_name'), ev.get('tool_input') or {}, ev.get('cwd'), root, files)
    sp = os.path.join(state, 'each.json')
    st = json.load(open(sp)) if os.path.exists(sp) else {'edited': [], 'listed': []}
    new = [f for f in t if f not in st['edited']]
    if not new: return 0
    msg, shown = note_each(G, new, set(st['edited']) | set(st['listed']))
    st['edited'] += new; st['listed'] += shown; json.dump(st, open(sp, 'w'))
    with open(os.path.join(state, 'log.jsonl'), 'a') as fh: fh.write(json.dumps({'t': time.time(), 'tool': ev.get('tool_name'), 'new': new, 'listed': shown, 'note': bool(msg)}) + '\n')
    if not msg: return 0
    sys.stderr.write(msg + '\n')
    return 2

def hook():
    ev = json.load(sys.stdin)
    root = os.environ.get('NB_ROOT', '/testbed'); state = os.environ.get('NB_STATE', '/tmp/.neighbours')
    os.makedirs(state, exist_ok=True)
    fired = os.path.join(state, 'fired')
    if os.path.exists(fired): return 0
    G = json.load(open(os.environ.get('NB_GRAPH', '/opt/neighbours/graph.json')))
    files = set(G['imports']) | set(G['imported_by'])
    t = edit_targets(ev.get('tool_name'), ev.get('tool_input') or {}, ev.get('cwd'), root, files)
    log = {'tool': ev.get('tool_name'), 'targets': t}
    if not t:
        return 0
    msg = note(G, t[0])
    open(fired, 'w').write(json.dumps({'file': t[0]}))
    # combined arm: the files listed here count as already listed for the 'each' notes that follow (shared state)
    sp = os.path.join(state, 'each.json')
    st = json.load(open(sp)) if os.path.exists(sp) else {'edited': [], 'listed': []}
    st['listed'] += [x for x in G['imported_by'].get(t[0], [])[:CAP] + G['imports'].get(t[0], [])[:CAP] if x != t[0] and x not in st['listed']]
    json.dump(st, open(sp, 'w'))
    log['file'] = t[0]; log['shown'] = bool(msg)
    with open(os.path.join(state, 'log.jsonl'), 'a') as fh: fh.write(json.dumps(log) + '\n')
    if not msg: return 0
    sys.stderr.write(msg + '\n')
    return 2                                  # PreToolUse exit 2: the edit is held back and the message goes to the agent

if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['build']: build(a[1], a[2])
    elif a[:2] == ['hook', 'each']: sys.exit(hook_each())
    elif a[:1] == ['hook']: sys.exit(hook())
    elif a[:1] == ['note']: print(note(json.load(open(a[2])), a[3]) or '(no neighbours)')
    else: print(__doc__); sys.exit(1)
