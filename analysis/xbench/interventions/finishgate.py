#!/usr/bin/env python3
"""finishgate.py -- generic "finish gate" Stop hook (installed root-owned at /opt/finishgate, run as the agent user).

When the agent tries to stop, run the PROJECT'S OWN checks on the working tree -- the same commands the agent could run
itself -- and report only what is NEW compared with the untouched repository (recorded at install time):
  static : Go `go build ./...` + `go vet <changed pkgs>`; TypeScript `tsc --noEmit -p <project>`; Rust `cargo check --offline`;
           Python undefined names / unresolved internal imports (pyflakes + the where-else scan, source files only)
  tests  : the EXISTING tests of every changed module and of modules that import one (Go: changed packages + importers;
           TS: `vitest related`; Python: test files that import a changed module). Tests the agent wrote itself count too.
Nothing from the grader, gold patch, hidden tests or harness is read. Blocks the first stop once with a short list, then
lets the agent stop. Modes:  hook (stdin = hook JSON)  |  baseline (record the untouched state)  |  scan (print findings)
Config /opt/finishgate/conf.json: {"root": <repo dir>, "base": <base commit>, "python": <interpreter or null>}"""
import json, os, re, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
CONF = json.load(open(os.path.join(HERE, 'conf.json')))
ROOT, BASE = CONF['root'], CONF['base']
BUDGET = float(CONF.get('budget_s', 480)); T0 = time.time(); MAXLINES = 40
SKIP = re.compile(r'(^|/)(vendor|node_modules|third_party|_vendor|extern|dist|build|target)/')

def left(): return max(10.0, BUDGET - (time.time() - T0))
def sh(cmd, cwd=ROOT, t=None):
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=min(t or left(), left()),
                           shell=isinstance(cmd, str), executable='/bin/bash' if isinstance(cmd, str) else None)
        return r.returncode, r.stdout + r.stderr
    except subprocess.TimeoutExpired: return 124, ''
    except Exception as e: return 127, str(e)
def git(*a): return sh(['git', '-C', ROOT] + list(a))[1]
ALL = False
def changed():
    if ALL:   # baseline: treat every tracked source file as changed, so every check and every test runs once
        return sorted(f for f in git('ls-files').split() if not SKIP.search(f) and os.path.exists(os.path.join(ROOT, f)))
    fs = set(git('diff', '--name-only', BASE).split()) | set(git('ls-files', '-o', '--exclude-standard').split())
    return sorted(f for f in fs if not SKIP.search(f) and os.path.exists(os.path.join(ROOT, f)))

# ---------------- Go ----------------
def go(ch):
    out = []
    rc, o = sh('go build ./... 2>&1')
    out += ['build: ' + re.sub(r':\d+:\d+:', ':', l.strip()) for l in o.splitlines() if re.match(r'\S+\.go:\d+:\d+: ', l.strip())]
    pkgs = sorted({'./' + os.path.dirname(f) if os.path.dirname(f) else '.' for f in ch if f.endswith('.go')})
    if not pkgs: return out
    rc, o = sh(['go', 'list', '-f', '{{.ImportPath}} {{.Dir}}', './...']); dirs = {}
    for l in o.splitlines():
        p = l.split(' ', 1)
        if len(p) == 2: dirs[p[0]] = p[1]
    mine = {ip for ip, d in dirs.items() if any(os.path.abspath(os.path.join(ROOT, q)) == d for q in pkgs)}
    rc, o = sh(['go', 'list', '-f', '{{.ImportPath}} {{join .Imports " "}} {{join .TestImports " "}}', './...'])
    users = {l.split()[0] for l in o.splitlines() if l.split() and set(l.split()[1:]) & mine}
    test = sorted(mine | users)
    rc, o = sh(['go', 'vet'] + sorted(mine))
    out += ['vet: ' + re.sub(r':\d+:\d+:', ':', l.strip()) for l in o.splitlines() if re.match(r'\S+\.go:\d+:\d+: ', l.strip())]
    if test:
        rc, o = sh(['go', 'test', '-count=1', '-timeout', '%ds' % int(left() - 5)] + test)
        out += ['test failed: %s' % m for m in re.findall(r'--- FAIL: (\S+)', o)]
        out += ['test package failed: %s' % m for m in re.findall(r'^FAIL\s+(\S+)\s+\[(?:build failed|setup failed)\]', o, re.M)]
    return out

# ---------------- TypeScript / JavaScript ----------------
def up(d, name):
    while True:
        if os.path.exists(os.path.join(ROOT, d, name)): return d
        if d in ('', '.'): return None
        d = os.path.dirname(d)
def nbin(d, b):
    while True:
        p = os.path.join(ROOT, d, 'node_modules', '.bin', b)
        if os.path.exists(p): return p
        if d in ('', '.'): return None
        d = os.path.dirname(d)
def ts(ch):
    out = []; src = [f for f in ch if re.search(r'\.(m|c)?[tj]sx?$', f)]
    projs = sorted({up(os.path.dirname(f), 'tsconfig.json') for f in src} - {None})
    for p in projs:
        tsc = nbin(p, 'tsc')
        if not tsc: continue
        rc, o = sh([tsc, '--noEmit', '-p', os.path.join(ROOT, p, 'tsconfig.json')], cwd=os.path.join(ROOT, p))
        for l in o.splitlines():
            m = re.match(r'(\S+?)\(\d+,\d+\): error (TS\d+): (.*)', l.strip())
            if m: out.append('tsc: %s: %s %s' % (os.path.normpath(os.path.join(p, m.group(1))), m.group(2), m.group(3)[:200]))
    pk = sorted({up(os.path.dirname(f), 'package.json') for f in src} - {None})
    for p in pk:
        vt = nbin(p, 'vitest')
        if not vt: continue
        mine = [os.path.relpath(os.path.join(ROOT, f), os.path.join(ROOT, p)) for f in src if (up(os.path.dirname(f), 'package.json') == p)]
        bad = vitest(vt, p, ['related', '--run'] + mine)
        if bad:   # confirm: re-run only the failing files, one at a time, keep what fails again (parallel runs are flaky)
            files = sorted({f for f, _ in bad}); again = []
            for f in files:
                again += vitest(vt, p, ['run', '--no-file-parallelism', os.path.relpath(os.path.join(ROOT, f), os.path.join(ROOT, p))])
            bad = [x for x in bad if x in again]
        out += ['test failed: %s > %s' % (f, n) if n else 'test file failed to run: %s' % f for f, n in bad]
    return out
def vitest(vt, p, args):
    rj = '/tmp/.finishgate-vitest.json'
    try: os.remove(rj)
    except OSError: pass
    sh([vt] + args + ['--reporter=json', '--outputFile=' + rj], cwd=os.path.join(ROOT, p))
    try: res = json.load(open(rj))
    except Exception: return []
    bad = []
    for tf in res.get('testResults', []):
        f = os.path.relpath(tf.get('name', ''), ROOT); ar = tf.get('assertionResults', [])
        bad += [(f, a.get('fullName') or a.get('title')) for a in ar if a.get('status') == 'failed']
        if tf.get('status') == 'failed' and not any(a.get('status') == 'failed' for a in ar): bad.append((f, None))
    return bad

# ---------------- Rust ----------------
def rust(ch):
    if not any(f.endswith('.rs') for f in ch): return []
    rc, o = sh('cargo check --offline --all-targets --message-format short 2>&1')
    return ['cargo: ' + re.sub(r':\d+:\d+:', ':', l.strip()) for l in o.splitlines() if re.match(r'\S+\.rs:\d+:\d+: error', l.strip())]

# ---------------- Python ----------------
def python(ch):
    out = []; py = CONF.get('python') or sys.executable
    sys.path.insert(0, HERE)
    try:
        import whereelse_check as we
        we.ROOT = ROOT; out += ['static: ' + re.sub(r':\d+:(\d+:)?', ':', x) for x in we.undefined_all() + we.unresolved_imports()]
    except Exception as e: out.append('static check could not run: %s' % e)
    mods = set()
    for f in ch:
        if not f.endswith('.py') or '/test' in '/' + f or os.path.basename(f).startswith('test_'): continue
        parts = f[:-3].split('/')
        if parts[-1] == '__init__': parts = parts[:-1]
        if parts and parts[0] in ('src', 'lib'): parts = parts[1:]
        if parts: mods.add('.'.join(parts))
    if not mods: return out
    tests = [t for t in git('ls-files', '-co', '--exclude-standard', '*.py').split()
             if (os.path.basename(t).startswith('test_') or t.endswith('_test.py')) and os.path.exists(os.path.join(ROOT, t))]
    pat = re.compile(r'^\s*(from\s+(%s)\b|import\s+(%s)\b|from\s+(%s)\s+import\s+(%s)\b)' % (
        '|'.join(map(re.escape, mods)), '|'.join(map(re.escape, mods)),
        '|'.join(re.escape(m.rsplit('.', 1)[0]) for m in mods if '.' in m) or '$^',
        '|'.join(re.escape(m.rsplit('.', 1)[1]) for m in mods if '.' in m) or '$^'), re.M)
    sel = [t for t in tests if pat.search(open(os.path.join(ROOT, t), errors='replace').read())]
    if sel:
        rc, o = sh([py, '-m', 'pytest', '-q', '-p', 'no:cacheprovider', '-o', 'addopts=', '--no-header', '-rf'] + sel)
        bad = re.findall(r'^FAILED (\S+)', o, re.M)
        if bad and not ALL:   # confirm once in isolation (flaky tests must not send the agent chasing)
            rc, o2 = sh([py, '-m', 'pytest', '-q', '-p', 'no:cacheprovider', '-o', 'addopts=', '--no-header', '-rf'] + bad)
            bad = [b for b in bad if b in re.findall(r'^FAILED (\S+)', o2, re.M)]
        out += ['test failed: %s' % m for m in bad]
        out += ['test file failed to collect: %s' % m for m in re.findall(r'^ERROR (\S+)', o, re.M)]
    return out

def findings():
    ch = changed(); out = []
    if os.path.exists(os.path.join(ROOT, 'go.mod')): out += go(ch)
    if any(re.search(r'\.(m|c)?[tj]sx?$', f) for f in ch): out += ts(ch)
    if os.path.exists(os.path.join(ROOT, 'Cargo.toml')): out += rust(ch)
    if any(f.endswith('.py') for f in ch) or CONF.get('python'): out += python(ch)
    seen = []
    for x in out:
        if x not in seen: seen.append(x)
    return seen

if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'hook'
    if mode == 'baseline':     # untouched tree, every check over the whole project, generous time budget
        ALL = True; BUDGET = float(CONF.get('baseline_budget_s', 1800)); print(json.dumps(findings())); sys.exit(0)
    if mode == 'scan':
        f = findings(); print('%d findings (%.0fs)' % (len(f), time.time() - T0)); print('\n'.join(f)); sys.exit(0)
    try: payload = json.load(sys.stdin)
    except Exception: payload = {}
    if payload.get('stop_hook_active'): print('{}'); sys.exit(0)
    try: base = set(json.load(open(os.path.join(HERE, 'baseline.json'))))
    except Exception: base = set()
    # static errors (undefined names, type/build errors) count whenever they sit in a top-level area the agent changed, even if
    # they pre-date the change (code this feature uses must run); test failures count only if they are new.
    tops = {f.split('/')[0] if '/' in f else '' for f in changed()}
    def static_in_scope(x):
        m = re.match(r'(static|build|vet|tsc|cargo): (?:\./)?(\S+?):', x)
        if not m: return False
        path = m.group(2); top = path.split('/')[0] if '/' in path else ''
        return '' in tops or top in tops
    new = [x for x in findings() if x not in base or static_in_scope(x)]
    if not new: print('{}'); sys.exit(0)
    NL = chr(10)
    msg = ('[finish check] The project\'s own checks were run on your working tree (its build/type checker over the parts of '
           'the code you changed, and the existing tests of the modules you changed and of modules that import them; nothing '
           'hidden was consulted). Static errors are listed even if they pre-date your change, because code this feature uses '
           'must run; test failures are listed only if the test passed before your change:' + NL + NL.join('- ' + x for x in new[:MAXLINES]) +
           (NL + '- ... and %d more' % (len(new) - MAXLINES) if len(new) > MAXLINES else '') + NL +
           'Fix what they reveal about your change. If one is a false positive, say why in one line and stop.')
    print(json.dumps({'decision': 'block', 'reason': msg}))
