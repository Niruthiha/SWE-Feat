#!/usr/bin/env python3
"""whereelse_check.py -- "where else" Stop hook for the FeatureBench WHEREELSE arm (installed root-owned at /opt/whereelse).

When the agent tries to stop, scan the working tree /testbed (production code only; test files are never read) for
places that a change usually also needs and that agents tend to find late:
  1. unresolved internal imports: `from <internal module> import name` (anywhere in non-test code) where the target
     module neither defines nor re-exports `name`  -> missing export / helper / definition
  2. undefined names in the .py files the agent changed (pyflakes, if installed in the image; otherwise skipped)
If anything is found and this is not already a continuation forced by this hook, block the stop ONCE with a short list;
otherwise allow the stop. Never reads tests, the gold patch or any harness file. Output: Claude Code hook JSON on stdout.
Also usable offline:  whereelse_check.py scan /testbed   (prints findings, no hook protocol)."""
import ast, json, os, subprocess, sys
ROOT = '/testbed'; MAX = 25
TESTY = ('/tests/', '/test/', '/testing/', 'conftest.py')
def is_test(rel):
    b = os.path.basename(rel)
    return b.startswith('test_') or b.endswith('_test.py') or any(t in '/' + rel for t in TESTY)
def git(*a):
    return subprocess.run(['git', '-C', ROOT] + list(a), capture_output=True, text=True).stdout
def py_files():
    out = git('ls-files', '-co', '--exclude-standard', '*.py').splitlines()
    return [f for f in out if not is_test(f) and os.path.exists(os.path.join(ROOT, f))]
def modmap(files):
    m = {}
    for f in files:
        parts = f[:-3].split('/')
        if parts[-1] == '__init__': parts = parts[:-1]
        if parts: m['.'.join(parts)] = f
        if parts and parts[0] in ('src', 'lib') and len(parts) > 1: m.setdefault('.'.join(parts[1:]), f)
    return m
EXPORTS = {}
def exports(path):
    if path in EXPORTS: return EXPORTS[path]
    names, star = set(), False
    try: tree = ast.parse(open(os.path.join(ROOT, path), errors='replace').read())
    except Exception: EXPORTS[path] = (None, True); return EXPORTS[path]
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)): names.add(n.name)
        elif isinstance(n, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            for t in (n.targets if isinstance(n, ast.Assign) else [n.target]):
                for x in ast.walk(t):
                    if isinstance(x, ast.Name): names.add(x.id)
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            for a in n.names:
                if a.name == '*': star = True
                else: names.add((a.asname or a.name).split('.')[0])
        elif isinstance(n, (ast.If, ast.Try, ast.With)):       # conditional definitions / imports: be permissive
            for x in ast.walk(n):
                if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)): names.add(x.name)
                elif isinstance(x, (ast.Import, ast.ImportFrom)):
                    for a in x.names: names.add((a.asname or a.name).split('.')[0])
                elif isinstance(x, ast.Name) and isinstance(x.ctx, ast.Store): names.add(x.id)
    if any(isinstance(n, ast.FunctionDef) and n.name == '__getattr__' for n in tree.body): star = True   # module __getattr__: can't tell
    EXPORTS[path] = (names, star); return EXPORTS[path]
def unresolved_imports():
    files = py_files(); mm = modmap(files); hits = []
    for f in files:
        try: tree = ast.parse(open(os.path.join(ROOT, f), errors='replace').read())
        except SyntaxError as e: hits.append(f'{f}: syntax error line {e.lineno}'); continue
        except Exception: continue
        pkg = '.'.join(f[:-3].split('/')[:-1]) if not f.endswith('__init__.py') else '.'.join(f.split('/')[:-1])
        for n in ast.walk(tree):
            if not isinstance(n, ast.ImportFrom) or not n.module and not n.level: continue
            mod = n.module or ''
            if n.level:
                base = pkg.split('.')[:len(pkg.split('.')) - (n.level - 1)] if pkg else []
                mod = '.'.join([p for p in base if p] + ([mod] if mod else []))
            if mod not in mm: continue                        # external or unresolvable: not ours to judge
            names, star = exports(mm[mod])
            if names is None or star: continue
            for a in n.names:
                if a.name == '*' or a.name in names: continue
                if (mod + '.' + a.name) in mm: continue          # submodule import
                hits.append(f"{f}:{n.lineno}: imports `{a.name}` from `{mod}`, which does not define or re-export it")
    return hits
def undefined_in_changed():
    changed = [l[3:].strip() for l in git('status', '--porcelain').splitlines() if l[3:].strip().endswith('.py')]
    changed = [c for c in changed if not is_test(c) and os.path.exists(os.path.join(ROOT, c))]
    if not changed: return []
    for py in ('/opt/miniconda3/envs/testbed/bin/python', sys.executable):
        r = subprocess.run([py, '-m', 'pyflakes'] + changed, cwd=ROOT, capture_output=True, text=True)
        if 'No module named pyflakes' in r.stderr: continue
        return [l for l in r.stdout.splitlines() if 'undefined name' in l]
    return []
def findings():
    out = unresolved_imports() + undefined_in_changed()
    seen, uniq = set(), []
    for x in out:
        if x not in seen: seen.add(x); uniq.append(x)
    return uniq
if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == 'scan':
        ROOT = sys.argv[2]; f = findings(); print(f'{len(f)} findings'); print('\n'.join(f[:60])); sys.exit(0)
    try: payload = json.load(sys.stdin)
    except Exception: payload = {}
    if payload.get('stop_hook_active'):        # already continued once because of this hook: let it stop
        print(json.dumps({})); sys.exit(0)
    f = findings()
    if not f: print(json.dumps({})); sys.exit(0)
    msg = ('[where-else check] A static scan of the repository (source files only; no tests were consulted) found places '
           'that may still need changes:\n' + '\n'.join('- ' + x for x in f[:MAX]) +
           (f'\n- ... and {len(f) - MAX} more' if len(f) > MAX else '') +
           '\nPlease check these before finishing. If they are intended or unrelated to your change, you may stop.')
    print(json.dumps({'decision': 'block', 'reason': msg}))
