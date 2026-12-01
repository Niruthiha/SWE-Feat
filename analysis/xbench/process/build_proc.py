#!/usr/bin/env python3
"""build_proc.py -- per-run PROCESS measures from the round-0 (first unaided attempt) tool-call sequence of the main thread.

Why actions, not calls: in these runs almost every tool call is Bash (Read/Edit/Grep are rare), and one Bash call usually chains
several operations (`grep ...; sed -n 1,80p f; python - <<EOF (edit) EOF; go test ./x`). Each call is therefore split into
ACTIONS: heredoc bodies are cut out, the command is split on unquoted newline ; && || &, every segment is classified by its
leading command (pipelines by their first command). Kinds:
  search (content: grep/rg/git grep/Grep)   search_name (find/fd/git ls-files/Glob)   list (ls/tree/wc/stat)
  read (cat/sed -n/head/tail/nl/awk/Read)   edit (production file written: Edit/Write, sed -i, perl -i, python heredoc that
  writes, cat/tee/echo > file, patch/git apply)   test_write (a test file written)   edit_other (docs/config written)
  test (pytest/go test/cargo test/jest/... )   build (go build/vet, tsc, cargo check/clippy, mypy/ruff/flake8, py_compile,
  gofmt, eslint, npm run build/lint)   probe (python -c, python heredoc that does not write, ad-hoc script, node -e)
  e2e (running the program itself: python -m <pkg>, go run, cargo run, ./binary, npm start)   git   plan (TodoWrite)
  subagent (Agent/Task)   other
Phases: E = search/search_name/list/read, D = edit (production), V = test/build/probe/e2e/test_write.
Paths are resolved against the shell cwd (kept across calls) and the repo root from the init event (/app or /testbed).
Outputs: process_runs.csv (one row per run, 132), actions.jsonl (the parsed action sequence, for audit)."""
import os, re, json, shlex, math, sys
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
import numpy as np, pandas as pd

O = Path(__file__).resolve().parent; AD = O.parent / 'ana_dist'
A = Path.home() / 'features/xb_analysis'; W = Path('/mnt/c/Users/$USER/SWE-Feat'); H = Path.home() / 'features/SWE-Feat/deepswe/harness'
src = (A / 'xb_extract.py').read_text(); ns = {}
exec(src[:src.index('# ---------------- benchmark adapters')], ns)
prod, TEST_RE, load_events, first_round, match_gold, result_text = (ns[k] for k in ('prod', 'TEST_RE', 'load_events', 'first_round', 'match_gold', 'result_text'))
src2 = (AD / 'build_locdist.py').read_text(); ns2 = {'__file__': str(AD / 'build_locdist.py')}
exec(src2[:src2.index('# ---------------------------------------------------------------- import graphs')], ns2)
parse_diff, dirdist, mod2 = ns2['parse_diff'], ns2['dirdist'], ns2['mod2']
L = pd.read_csv(AD / 'runs_locdist.csv')
GD = json.loads((O / 'graph_dir.json').read_text()) if (O / 'graph_dir.json').exists() else {}
sbp = {}
for l in open(Path.home() / 'features/SWE-bench_Pro-os/helper_code/sweap_eval_full_v2.jsonl'):
    j = json.loads(l); sbp[j['instance_id']] = j['patch']

CODE_EXT = r'(?:py|pyi|go|ts|tsx|js|jsx|mjs|cjs|mts|cts|rs|java|rb|c|h|cc|cpp|hpp|vue|svelte)'
PATH_TOKEN = re.compile(r'^[\w@~$./{}*+-]*[\w*}]$')
FILE_IN_TEXT = re.compile(r'(?<![\w/.-])((?:[\w@.-]+/)*[\w@.-]+\.' + CODE_EXT + r')\b')
def is_test(p): return bool(TEST_RE.search(p)) or bool(re.search(r'(^|/)test[^/]*\.\w+$|_test\.\w+$|\.test\.\w+$', p))

# ------------------------------------------------------------------ shell parsing
HD_RE = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][\w]*)\1")
def strip_heredocs(cmd):
    lines = cmd.split('\n'); out = []; bodies = []; pending = []; i = 0
    while i < len(lines):
        ln = lines[i]
        tags = HD_RE.findall(ln)
        if tags:
            k0 = len(bodies)
            def rep(m, _c=[k0]):
                s = f' __HD{_c[0]}__ '; _c[0] += 1; return s
            out.append(HD_RE.sub(rep, ln)); i += 1
            for _, t in tags:
                b = []
                while i < len(lines) and lines[i].strip() != t: b.append(lines[i]); i += 1
                i += 1; bodies.append('\n'.join(b))
        else: out.append(ln); i += 1
    return '\n'.join(out), bodies

def split_segments(s):
    segs = []; cur = []; q = None; depth = 0; i = 0
    while i < len(s):
        c = s[i]
        if q:
            cur.append(c)
            if c == '\\' and q == '"' and i + 1 < len(s): cur.append(s[i + 1]); i += 2; continue
            if c == q: q = None
            i += 1; continue
        if c == '\\' and i + 1 < len(s):
            if s[i + 1] == '\n': i += 2; cur.append(' '); continue
            cur.append(c); cur.append(s[i + 1]); i += 2; continue
        if c in '\'"': q = c; cur.append(c); i += 1; continue
        if c == '$' and i + 1 < len(s) and s[i + 1] == '(': depth += 1; cur.append('$('); i += 2; continue
        if c == '(' : depth += 1; cur.append(c); i += 1; continue
        if c == ')' and depth: depth -= 1; cur.append(c); i += 1; continue
        if depth == 0:
            if c == '\n' or c == ';': segs.append(''.join(cur)); cur = []; i += 1; continue
            if s[i:i + 2] in ('&&', '||'): segs.append(''.join(cur)); cur = []; i += 2; continue
            if c == '&' and s[i - 1:i] not in ('>', '<') and s[i + 1:i + 2] not in ('>',): segs.append(''.join(cur)); cur = []; i += 1; continue
        cur.append(c); i += 1
    segs.append(''.join(cur))
    return [x.strip() for x in segs if x.strip() and not x.strip().startswith('#')]

def split_pipe(seg):
    parts = []; cur = []; q = None; depth = 0
    for i, c in enumerate(seg):
        if q:
            cur.append(c)
            if c == q: q = None
            continue
        if c in '\'"': q = c
        elif c == '(': depth += 1
        elif c == ')': depth = max(0, depth - 1)
        elif c == '|' and depth == 0 and seg[i - 1:i] != '|' and seg[i + 1:i + 2] != '|': parts.append(''.join(cur)); cur = []; continue
        cur.append(c)
    parts.append(''.join(cur)); return [p.strip() for p in parts if p.strip()]

REDIR_TOK = re.compile(r'^(\d?>>?|&>|<)(&\d|/dev/null)?$|^\d>/dev/null$|^\d>&\d$|^[)}]+$')
def toks(s):
    try: t = shlex.split(s, posix=True)
    except Exception: t = s.split()
    out = []; skip = False
    for x in t:
        if skip: skip = False; continue
        if x in ('>', '>>', '1>', '2>', '&>', '<'): skip = True; continue
        if REDIR_TOK.match(x): continue
        out.append(x.rstrip(')') if x.endswith(')') and '(' not in x else x)
    return out

WRAP = {'timeout', 'time', 'env', 'nice', 'sudo', 'command', 'exec', 'stdbuf', 'unbuffer'}
def lead(words):
    w = list(words)
    while w:
        if re.match(r'^[A-Za-z_]\w*=', w[0]): w = w[1:]; continue
        if w[0] in WRAP:
            w = w[1:]
            while w and (w[0].startswith('-') or re.match(r'^\d+[smh]?$', w[0])): w = w[1:]
            continue
        if w[0] in ('(', '{', '!', 'do', 'then', 'else', 'if', 'while', 'until', 'elif'): w = w[1:]; continue
        if w[0].startswith('(') and len(w[0]) > 1: w[0] = w[0][1:]; continue
        break
    return w

GREP_ARGOPT = {'-e', '-f', '-A', '-B', '-C', '-m', '--include', '--exclude', '--exclude-dir', '-g', '--glob', '-t', '--type', '-T',
               '--type-not', '-d', '-D', '--max-count', '--context', '--after-context', '--before-context', '-M', '--max-columns', '--color', '--colour'}
def parse_grep(w):
    """-> (patterns, paths, flags)"""
    pats = []; paths = []; i = 1; flags = set(); seen_pat = False
    if w[0] == 'git': i = 2
    while i < len(w):
        a = w[i]
        if a == '--': i += 1; break
        if a in ('-e', '--regexp'): pats.append(w[i + 1] if i + 1 < len(w) else ''); seen_pat = True; i += 2; continue
        if a.startswith('--regexp='): pats.append(a.split('=', 1)[1]); seen_pat = True; i += 1; continue
        if a in GREP_ARGOPT: i += 2; continue
        if a.startswith('-') and len(a) > 1:
            flags.add(a)
            if re.match(r'^-[A-Za-z]*[ABCm]$', a) and not re.match(r'^-[ABCm]\d', a): i += 2; continue
            i += 1; continue
        if not seen_pat: pats.append(a); seen_pat = True
        else: paths.append(a)
        i += 1
    while i < len(w):
        if not seen_pat: pats.append(w[i]); seen_pat = True
        else: paths.append(w[i])
        i += 1
    return pats, paths, flags

def file_args(w, skip_first_nonopt=False, argopts=('-n', '-c', '-e', '-f')):
    out = []; i = 1; skipped = not skip_first_nonopt
    while i < len(w):
        a = w[i]
        if a in argopts: i += 2; continue
        if a.startswith('-'): i += 1; continue
        if a in ('>', '>>', '<', '2>', '2>&1', '&>'): i += 2 if a not in ('2>&1',) else 1; continue
        if not skipped: skipped = True; i += 1; continue
        out.append(a); i += 1
    return [p for p in out if PATH_TOKEN.match(p) and ('/' in p or '.' in p)]

REDIR = re.compile(r'(?<![0-9&<>])(?:>>?|\btee\s+(?:-a\s+)?)\s*([^\s;&|<>()]+)')
WRITE_BODY = re.compile(r"open\([^)]*,\s*['\"][wa]b?\+?['\"]|\.write_text\(|\.write_bytes\(|shutil\.(copy|move)|os\.rename|\.writelines\(|fs\.writeFileSync|ioutil\.WriteFile|os\.WriteFile|>\s*[\w./]+")
BODY_PATH = re.compile(r"['\"]((?:/?[\w@.-]+/)*[\w@.-]+\.(?:" + CODE_EXT[3:-1] + r"|md|rst|txt|json|toml|ya?ml|cfg|ini))['\"]")
PY_IMPORT = re.compile(r'(?:^|[;\n]\s*|\s)(?:from\s+([\w.]+)\s+import|import\s+([\w.]+))')

def classify_segment(seg, bodies):
    """-> list of (kind, info dict)"""
    parts = split_pipe(seg)
    w = lead(toks(parts[0])) if parts else []
    if not w: return [('other', {})]
    c0 = os.path.basename(w[0]); rest = ' '.join(w[1:])
    hd = [int(x) for x in re.findall(r'__HD(\d+)__', seg)]
    body = '\n'.join(bodies[k] for k in hd if k < len(bodies))
    redir = [t for t in REDIR.findall(seg) if not t.startswith(('/dev/', '&')) and '__HD' not in t]
    info = {'cmd': c0}
    tail = ' | '.join(parts[1:])
    partial_pipe = bool(re.search(r'\b(head|tail|sed\s+-n)\b', tail))
    if c0 == 'cd': return [('cd', {'dir': w[1] if len(w) > 1 else '~'})]
    if c0 in ('grep', 'egrep', 'fgrep', 'rg', 'ag', 'ack', 'ugrep') or (c0 == 'git' and len(w) > 1 and w[1] == 'grep'):
        pats, paths, flags = parse_grep(w)
        info.update(pats=pats, paths=paths, tool=c0 if c0 != 'git' else 'git grep',
                    ere=c0 in ('egrep', 'rg', 'ag', 'ugrep') or bool({'-E', '-P'} & flags) or any('E' in f or 'P' in f for f in flags if not f.startswith('--')),
                    recursive=c0 in ('rg', 'ag', 'ack', 'git') or any(re.match(r'^-[A-Za-z]*[rR]', f) for f in flags) or '--recursive' in flags,
                    filelist=any(re.match(r'^-[A-Za-z]*[lL]', f) for f in flags) or '--files-with-matches' in flags,
                    ctx=any(re.match(r'^-[A-Za-z]*[ABC]', f) for f in flags) or '-A' in seg or '-B' in seg or '-C' in seg)
        return [('search', info)]
    if c0 in ('find', 'fd', 'fdfind', 'locate') or (c0 == 'git' and len(w) > 1 and w[1] == 'ls-files'):
        if re.search(r'-exec\s+(sed\s+-i|perl\s+-\w*i)', seg): return [('edit', {'paths': []})]
        if re.search(r'-exec\s+grep|xargs\s+(-\S+\s+)*grep', seg):
            g = re.search(r'(?:-exec|xargs(?:\s+-\S+)*)\s+(grep.*?)(?:\{\}|\\;|$)', seg)
            pats, _, _ = parse_grep(toks(g.group(1))) if g else ([], [], set())
            info.update(pats=pats, paths=[x for x in w[1:2] if not x.startswith('-')], tool='find-grep', recursive=True, ere=False, filelist=True, ctx=False)
            return [('search', info)]
        nm = re.findall(r'-(?:i?name|i?path|regex)\s+(\S+)', seg)
        roots = []
        for a in w[1 if c0 != 'git' else 2:]:
            if a.startswith('-') or a in ('(', '!'): break
            roots.append(a)
        info.update(pats=[x.strip('\'"') for x in nm], paths=roots)
        return [('search_name', info)]
    if c0 in ('ls', 'tree', 'du', 'wc', 'stat', 'file', 'realpath', 'readlink', 'dirname', 'basename', 'pwd'):
        return [('list', {'paths': file_args(w)})]
    if c0 in ('sed', 'perl') and (re.search(r'(^|\s)-\w*i', rest) or '--in-place' in rest):
        return [('edit', {'paths': file_args(w, skip_first_nonopt=not re.search(r'\s-e\s', ' ' + rest), argopts=('-e', '-f'))})]
    if c0 == 'cat' and (redir or (hd and re.search(r'>\s*\S', parts[0]))):
        return [('write', {'paths': redir})]
    if c0 in ('cat', 'head', 'tail', 'nl', 'less', 'more', 'bat', 'batcat', 'sed', 'awk', 'cut', 'xxd', 'od', 'strings', 'jq', 'column', 'sort', 'uniq'):
        if c0 in ('sed', 'awk', 'jq'):
            fa = file_args(w, skip_first_nonopt=True, argopts=('-e', '-f', '-F', '-v'))
        else: fa = file_args(w)
        if not fa: return [('other', {})]
        part = c0 in ('head', 'tail') or (c0 == 'sed' and '-n' in w) or (c0 == 'awk' and 'NR' in rest) or partial_pipe
        return [('read', {'paths': fa, 'partial': part})]
    if c0 in ('tee',): return [('write', {'paths': file_args(w)})]
    if c0 in ('echo', 'printf') and redir: return [('write', {'paths': redir})]
    if c0 in ('patch',) or (c0 == 'git' and len(w) > 1 and w[1] == 'apply'):
        ps = re.findall(r'^\+\+\+ (?:b/)?(\S+)', body, re.M) + re.findall(r'^diff --git a/\S+ b/(\S+)', body, re.M)
        return [('edit', {'paths': ps})]
    if c0 == 'git':
        sub = w[1] if len(w) > 1 else ''
        if sub == 'show' and ':' in rest: return [('read', {'paths': [x.split(':', 1)[1] for x in w[2:] if ':' in x], 'partial': partial_pipe})]
        return [('git', {'sub': sub})]
    if re.match(r'^python[\d.]*$', c0) or c0 in ('uv', 'pipenv', 'poetry'):
        if c0 in ('uv', 'pipenv', 'poetry'):
            w = w[w.index('python'):] if 'python' in w else w[1:]
            if not w: return [('other', {})]
        args = w[1:]
        if args[:1] == ['-m'] and len(args) > 1:
            m = args[1]
            if m in ('pytest', 'unittest', 'nose', 'nose2', 'tox', 'doctest'): return [('test', {'args': args[2:], 'runner': m})]
            if m in ('py_compile', 'compileall', 'mypy', 'pyflakes', 'flake8', 'ruff', 'black', 'pylint', 'isort', 'pyright', 'pycodestyle'):
                return [('build', {'tool': m, 'args': args[2:]})]
            if m in ('pip', 'venv', 'ensurepip', 'site', 'json.tool', 'http.server', 'pydoc'): return [('other', {})]
            if m in ('timeit', 'cProfile', 'trace'): return [('probe', {'imports': []})]
            return [('e2e', {'module': m})]
        if args[:1] == ['-c']:
            code = args[1] if len(args) > 1 else ''
            if WRITE_BODY.search(code): return [('heredoc_write', {'body': code})]
            return [('probe', {'imports': [a or b for a, b in PY_IMPORT.findall(code)], 'code': code[:200]})]
        if body or (args[:1] == ['-']):
            if WRITE_BODY.search(body): return [('heredoc_write', {'body': body})]
            return [('probe', {'imports': [a or b for a, b in PY_IMPORT.findall(body)]})]
        scr = next((a for a in args if not a.startswith('-')), '')
        if scr.endswith('.py'):
            if is_test(scr) or 'test' in os.path.basename(scr): return [('test', {'args': [scr], 'runner': 'script'})]
            return [('probe', {'script': scr, 'imports': []})]
        return [('probe', {'imports': []})]
    if c0 in ('pytest', 'py.test', 'tox', 'nox', 'nosetests'): return [('test', {'args': w[1:], 'runner': c0})]
    if c0 == 'go':
        sub = w[1] if len(w) > 1 else ''
        if sub == 'test': return [('test', {'args': w[2:], 'runner': 'go'})]
        if sub in ('build', 'vet', 'fmt', 'generate'): return [('build', {'tool': 'go ' + sub, 'args': w[2:]})]
        if sub == 'run': return [('e2e', {'module': ' '.join(w[2:4])})]
        return [('other', {})]
    if c0 in ('gofmt', 'goimports', 'golangci-lint', 'staticcheck', 'tsc', 'eslint', 'mypy', 'ruff', 'flake8', 'black', 'pylint',
              'pyright', 'prettier', 'biome', 'clippy-driver', 'rustfmt', 'shellcheck', 'isort'):
        return [('build', {'tool': c0, 'args': w[1:]})]
    if c0 == 'cargo':
        sub = w[1] if len(w) > 1 else ''
        if sub in ('test', 'nextest'): return [('test', {'args': w[2:], 'runner': 'cargo'})]
        if sub in ('build', 'check', 'clippy', 'fmt', 'doc'): return [('build', {'tool': 'cargo ' + sub, 'args': w[2:]})]
        if sub == 'run': return [('e2e', {'module': 'cargo run'})]
        return [('other', {})]
    if c0 in ('npm', 'pnpm', 'yarn', 'npx', 'bun', 'bunx', 'deno', 'node', 'tsx', 'ts-node', 'jest', 'vitest', 'mocha', 'ava'):
        a = ' '.join(w[1:])
        if c0 in ('jest', 'vitest', 'mocha', 'ava') or re.search(r'\b(test|jest|vitest|mocha|ava|uvu|tap)\b', a) or '--test' in w:
            return [('test', {'args': [x for x in w[1:] if not x.startswith('-') and x not in ('run', 'test', 'exec', 'jest', 'vitest', 'mocha', 'npx', 'run')], 'runner': c0})]
        if re.search(r'\b(tsc|build|lint|typecheck|type-check|eslint|check|prettier|biome|compile)\b', a) or '--check' in w:
            return [('build', {'tool': c0, 'args': w[1:]})]
        if c0 in ('node', 'tsx', 'ts-node', 'deno', 'bun') and ('-e' in w or '--eval' in w or '-p' in w or body):
            return [('probe', {'imports': []})]
        if c0 in ('node', 'tsx', 'ts-node'):
            scr = next((x for x in w[1:] if not x.startswith('-')), '')
            if 'test' in scr: return [('test', {'args': [scr], 'runner': c0})]
            return [('probe', {'script': scr, 'imports': []}) if scr.startswith('/tmp') or not scr else ('e2e', {'module': scr})]
        if re.search(r'\b(start|dev|exec|run)\b', a): return [('e2e', {'module': a[:60]})]
        return [('other', {})]
    if c0 == 'make':
        return [('test', {'args': w[1:], 'runner': 'make'})] if 'test' in rest else [('build', {'tool': 'make', 'args': w[1:]})]
    if c0 in ('bash', 'sh', 'zsh'):
        scr = next((x for x in w[1:] if not x.startswith('-')), '')
        if '-c' in w: return classify_segment(w[w.index('-c') + 1], bodies) if w.index('-c') + 1 < len(w) else [('other', {})]
        if 'test' in scr: return [('test', {'args': [scr], 'runner': 'sh'})]
        return [('probe', {'script': scr, 'imports': []})] if scr else [('other', {})]
    if w[0].startswith(('./', '/')) and not w[0].startswith(('/usr', '/bin')):
        if 'test' in os.path.basename(w[0]): return [('test', {'args': [w[0]], 'runner': 'bin'})]
        return [('e2e', {'module': w[0]})]
    if c0 in ('xargs',):
        if 'grep' in w:
            pats, paths, flags = parse_grep(w[w.index('grep'):])
            return [('search', {'pats': pats, 'paths': [], 'tool': 'xargs-grep', 'ere': '-E' in flags, 'recursive': False, 'filelist': True, 'ctx': False})]
        if 'sed' in w and '-i' in w: return [('edit', {'paths': []})]
        return [('other', {})]
    if redir: return [('write', {'paths': redir})]
    return [('other', {'cmd': c0})]

# ------------------------------------------------------------------ path normalisation
class Paths:
    def __init__(self, root): self.root = root.rstrip('/'); self.cwd = self.root
    def cd(self, d):
        d = d.strip('\'"')
        if d in ('~', '-', ''): return
        d = d.replace('$HOME', '/root')
        self.cwd = os.path.normpath(d if d.startswith('/') else os.path.join(self.cwd, d))
    def norm(self, p, cwd=None):
        """-> ('repo', rel) | ('ext', abs) | ('tmp', abs)"""
        p = p.strip('\'"').replace('\\', '/')
        if p.startswith('a/') or p.startswith('b/'): pass
        if '$' in p: return ('ext', p)
        ab = os.path.normpath(p if p.startswith('/') else os.path.join(cwd or self.cwd, p))
        if ab == self.root: return ('repo', '.')
        if ab.startswith(self.root + '/'): return ('repo', ab[len(self.root) + 1:])
        if ab.startswith('/tmp') or ab.startswith('/root') or ab.startswith('/home'): return ('tmp', ab)
        return ('ext', ab)

# ------------------------------------------------------------------ search pattern kinds
DEFKW = {'def', 'class', 'func', 'function', 'fn', 'type', 'interface', 'struct', 'const', 'let', 'var', 'export', 'impl', 'enum', 'trait', 'pub', 'async', 'static', 'mod', 'use', 'import', 'from'}
def pat_kind(p, ere):
    if p is None or p == '': return 'none'
    alt = '\\|' in p or (ere and '|' in p)
    if alt: return 'alt'
    s = p
    if re.search(r'\.\*|\.\+|\\[bswdSWB<>]|\[[^\]]*\]|\(\?|\\\(|^\^|\$$|\[\[:|\\{|[^\\]\+$|\w\?', s): return 'regex'
    s = re.sub(r'\\(.)', r'\1', s).strip()
    t = s.split()
    if len(t) == 2 and t[0] in DEFKW: t = t[1:]
    if len(t) == 1:
        x = t[0].rstrip('({:,;=').lstrip('.@&*')
        if not x: return 'code'
        if re.fullmatch(r'[A-Za-z_$][\w$]*(?:(?:\.|::|->)[A-Za-z_$][\w$]*)*', x):
            if '_' in x or re.search(r'[a-z][A-Z]|[A-Z]', x) or re.search(r'\.|::|->', x) or t[0].endswith(('(', '{')) or len(t) < len(s.split()):
                return 'ident'
            return 'word'
        return 'code'
    if all(re.fullmatch(r'[A-Za-z][a-z-]*', y) for y in t): return 'phrase'
    return 'code'

def pat_tokens(p): return {x.lower() for x in re.findall(r'[A-Za-z_]\w{3,}', re.sub(r'\\[bswdBSW]', ' ', p or ''))}

def stem_tokens(path):
    b = os.path.basename(path).split('.')[0]
    b = re.sub(r'([a-z])([A-Z])', r'\1_\2', b).lower()
    return {x for x in re.split(r'[_\-.]+', b) if len(x) >= 4} - STOPSTEM
STOPSTEM = {'init', 'index', 'main', 'test', 'tests', 'utils', 'util', 'base', 'core', 'common', 'types', 'helpers', 'helper', 'module', 'conftest', 'setup', 'spec', 'mod', 'lib'}

# ------------------------------------------------------------------ per run
def prompt_text(b, rd, task):
    try:
        if b == 'deepswe': return (H / 'tasks' / task / 'prompt.txt').read_text(errors='replace')
        if b == 'swebench_pro': return (rd / 'task.md').read_text(errors='replace')
        iid = json.load(open(rd / 'metrics.json'))['instance_id']
        return (W / 'featurebench/tasks' / iid / 'prompt_goalrw.txt').read_text(errors='replace')
    except Exception: return ''

def run_paths(b, run, task):
    if b == 'deepswe':
        rd = H / 'runs' / run; return rd, rd / 'rounds/r00/transcript.jsonl', (H / 'tasks' / task / 'gold.patch').read_text(errors='replace')
    rd = W / {'swebench_pro': 'swebench-pro', 'featurebench': 'featurebench'}[b] / 'runs' / run
    iid = json.load(open(rd / 'metrics.json'))['instance_id']
    tr = rd / 'attempt1.transcript.jsonl' if (rd / 'attempt1.transcript.jsonl').exists() else rd / 'transcript.jsonl'
    gp = (sbp.get(iid) or sbp.get('instance_' + iid) or '') if b == 'swebench_pro' else (A / 'fb_gold' / f'{iid}.patch').read_text(errors='replace')
    return rd, tr, gp

PHASE = {'search': 'E', 'search_name': 'E', 'list': 'E', 'read': 'E', 'edit': 'D', 'test': 'V', 'build': 'V', 'probe': 'V', 'e2e': 'V', 'test_write': 'V'}

def nanmean(x): x = [v for v in x if v is not None and not (isinstance(v, float) and math.isnan(v))]; return float(np.mean(x)) if x else np.nan

def process(b, run, task):
    rd, tr, gp = run_paths(b, run, task)
    a0 = parse_diff((rd / 'rounds/r00/diff.patch').read_text(errors='replace')); G = parse_diff(gp)
    a0f = sorted(a0); gf = sorted(G); cand = sorted(set(a0f) | set(gf))
    prompt = prompt_text(b, rd, task)
    ev = first_round(load_events(tr))
    root = next((e.get('cwd') for e in ev if e.get('type') == 'system' and e.get('subtype') == 'init' and e.get('cwd')), '/app')
    P = Paths(root)
    res = {}
    for e in ev:
        if e.get('type') == 'user':
            for c in (e.get('message', {}).get('content') or []):
                if isinstance(c, dict) and c.get('type') == 'tool_result': res[c.get('tool_use_id')] = result_text(c.get('content'))
    calls = []; texts = []   # texts: (call index at the time, text)
    for e in ev:
        if e.get('type') != 'assistant' or e.get('parent_tool_use_id'): continue
        for c in e.get('message', {}).get('content', []) or []:
            if not isinstance(c, dict): continue
            if c.get('type') == 'text' and c.get('text'): texts.append((len(calls), c['text']))
            if c.get('type') == 'tool_use': calls.append((c.get('name'), c.get('input') or {}, res.get(c.get('id'), '')))
    # ---------------- actions
    acts = []   # dict(ci, kind, files=[repo rel], ext=[...], info)
    def add(ci, kind, info, paths=(), cwd=None):
        rp, ex = [], []
        for p in paths:
            k, v = P.norm(p, cwd)
            (rp if k == 'repo' else ex).append(v)
        acts.append(dict(ci=ci, kind=kind, files=rp, ext=ex, info=info, cwd=cwd or P.cwd))
    for ci, (n, inp, out) in enumerate(calls):
        if n == 'Bash':
            cmd = inp.get('command', '') or ''
            s, bodies = strip_heredocs(cmd)
            vars_ = {}
            for seg in split_segments(s):
                m = re.fullmatch(r'(?:export\s+)?([A-Za-z_]\w*)=(.*)', seg)
                if m:
                    v = m.group(2).strip()
                    vars_[m.group(1)] = v[1:-1] if len(v) > 1 and v[0] == v[-1] and v[0] in '\'"' else v
                    continue
                m = re.match(r'^\$\{?([A-Za-z_]\w*)\}?(.*)$', seg, re.S)
                if m and m.group(1) in vars_: seg = vars_[m.group(1)] + m.group(2)
                for kind, info in classify_segment(seg, bodies):
                    if kind == 'cd': P.cd(info['dir']); continue
                    cw = P.cwd
                    if kind == 'heredoc_write':
                        body = info['body']; ps = BODY_PATH.findall(body)
                        # order of first appearance in the body
                        seen = []; [seen.append(x) for x in ps if x not in seen]
                        add(ci, 'write', {'src': 'heredoc'}, seen, cw); continue
                    if kind in ('search', 'search_name'):
                        add(ci, kind, info, info.get('paths', []), cw); acts[-1]['out'] = out; continue
                    if kind == 'read': add(ci, kind, info, info.get('paths', []), cw); continue
                    if kind in ('edit', 'write', 'list'): add(ci, kind, info, info.get('paths', []), cw); continue
                    if kind == 'test': add(ci, kind, info, [a for a in info.get('args', []) if not a.startswith('-') and ('/' in a or '.' in a or a.startswith('test'))], cw); continue
                    add(ci, kind, info, [], cw)
            # Claude Code: a cd that ends outside the working directory does not carry over to the next call
            if not (P.cwd == P.root or P.cwd.startswith(P.root + '/')): P.cwd = P.root
        elif n == 'Read':
            add(ci, 'read', {'partial': bool(inp.get('offset') or inp.get('limit'))}, [inp.get('file_path', '')])
        elif n in ('Edit', 'MultiEdit', 'Write', 'NotebookEdit'):
            add(ci, 'write', {'src': n}, [inp.get('file_path') or inp.get('notebook_path') or ''])
        elif n == 'Grep':
            add(ci, 'search', {'pats': [inp.get('pattern', '')], 'paths': [inp['path']] if inp.get('path') else [], 'tool': 'Grep', 'ere': True,
                               'recursive': True, 'filelist': inp.get('output_mode', 'files_with_matches') == 'files_with_matches', 'ctx': False},
                [inp['path']] if inp.get('path') else []); acts[-1]['out'] = out
        elif n == 'Glob': add(ci, 'search_name', {'pats': [inp.get('pattern', '')], 'paths': [inp['path']] if inp.get('path') else []}, [inp['path']] if inp.get('path') else [])
        elif n == 'LS': add(ci, 'list', {}, [inp.get('path', '')])
        elif n == 'TodoWrite': add(ci, 'plan', {'todos': inp.get('todos', [])})
        elif n in ('Task', 'Agent'): add(ci, 'subagent', {})
        else: add(ci, 'other', {'tool': n})
    # resolve writes into edit / test_write / edit_other / script
    final = []
    for a in acts:
        if a['kind'] in ('write', 'edit'):
            groups = defaultdict(list)
            for f in a['files']:
                m = match_gold(f, cand)
                f2 = max(m, key=len) if m else f
                k = 'test_write' if is_test(f2) else ('edit' if prod(f2) else 'edit_other')
                if k == 'edit' and not m and not re.search(r'\.' + CODE_EXT + '$', f2): k = 'edit_other'
                groups[k].append(f2)
            if not groups:
                if (a['kind'] == 'edit' or a['info'].get('src') == 'heredoc') and not a['ext']:
                    groups['edit'] = []   # untargeted in-place edit (sed -i over a glob, patch without headers)
                else:
                    final.append({**a, 'kind': 'script_write'}); continue
            for k, fs in groups.items(): final.append({**a, 'kind': k, 'files': fs})
        else: final.append(a)
    acts = final
    N = len(acts); NC = len(calls)
    ph = [PHASE.get(a['kind'], '') for a in acts]
    eidx = [i for i, p in enumerate(ph) if p == 'D']
    # probes / program runs before the first production edit are exploration (trying the API), not verification
    fe0 = eidx[0] if eidx else len(acts)
    for i in range(fe0):
        if acts[i]['kind'] in ('probe', 'e2e'): ph[i] = 'E'
    r_pre_probe = sum(1 for i in range(fe0) if acts[i]['kind'] in ('probe', 'e2e'))
    a0set = set(a0f); a0prod = [f for f in a0f if prod(f)]
    r = dict(bench=b, run=run, task=task, n_calls=NC, n_actions=N, actions_per_call=N / NC if NC else np.nan)
    kc = Counter(a['kind'] for a in acts)
    for k in ('search', 'search_name', 'list', 'read', 'edit', 'test_write', 'edit_other', 'test', 'build', 'probe', 'e2e', 'git', 'plan', 'subagent', 'script_write', 'other'):
        r['k_' + k] = kc[k]
    # ---------------- 1 phase structure
    fe = eidx[0] if eidx else N; le = eidx[-1] if eidx else -1
    r['share_pre_edit_act'] = fe / N if N else np.nan
    r['pre_edit_probes'] = r_pre_probe
    r['share_pre_edit_call'] = (acts[fe]['ci'] / NC) if eidx and NC else np.nan
    seq = [p for p in ph if p]
    col = [p for i, p in enumerate(seq) if i == 0 or p != seq[i - 1]]
    cyc = 0; dirty = False
    for p in col:
        if p == 'D': dirty = True
        elif p == 'V' and dirty: cyc += 1; dirty = False
    r['edit_verify_cycles'] = cyc
    r['explore_blocks_after_edit'] = sum(1 for i, p in enumerate(col) if p == 'E' and 'D' in col[:i])
    r['edit_blocks'] = col.count('D')
    vb = [i for i, p in enumerate(ph) if p == 'V']
    r['verif_before_last_edit_share'] = (sum(1 for i in vb if i < le) / len(vb)) if vb and eidx else np.nan
    r['verif_interleaved'] = int(any(fe < i < le for i in vb)) if eidx else np.nan
    longest = 0; cur = 0
    for p in seq:
        if p == 'D': cur += 1; longest = max(longest, cur)
        elif p in ('E', 'V'): cur = 0
    r['longest_edit_run'] = longest
    r['longest_edit_run_share'] = longest / len(eidx) if eidx else np.nan
    # passes per a0 prod file: maximal runs of edit actions touching the file, broken by an edit action that does not touch it or by V
    passes = Counter(); last_touch = {}
    stream = [(i, a) for i, a in enumerate(acts) if ph[i] in ('D', 'V')]
    prev = {}
    for i, a in stream:
        if ph[i] == 'V': prev = {}; continue
        tg = set(f for f in a['files'] if f in a0set)
        for f in tg:
            if not prev.get(f): passes[f] += 1
        prev = {f: True for f in tg}
    pf = [passes[f] for f in a0prod if passes[f] > 0]
    r['passes_per_file_mean'] = float(np.mean(pf)) if pf else np.nan
    r['passes_per_file_max'] = max(pf) if pf else np.nan
    r['share_files_multi_pass'] = float(np.mean([x > 1 for x in pf])) if pf else np.nan
    r['edit_actions_per_file'] = len(eidx) / len(pf) if pf else np.nan
    # ---------------- 2 edit order
    order = []
    for i in eidx:
        for f in acts[i]['files']:
            if f in a0set and prod(f) and f not in order: order.append(f)
    r['n_order_files'] = len(order); pos = {f: k for k, f in enumerate(order)}
    g = GD.get(run)
    for lab, pairs in (('direct', [(x, y) for x, y in (g or {}).get('direct', [])]),
                       ('reach', [(x, y) for x, y, h in (g or {}).get('reach', [])])):
        if not g: r[f'bottomup_{lab}'] = np.nan; r[f'bottomup_{lab}_n'] = np.nan; r[f'bottomup_{lab}_old'] = np.nan; continue
        ps = set(pairs); uni = [(x, y) for x, y in ps if (y, x) not in ps and x in pos and y in pos]
        r[f'bottomup_{lab}_n'] = len(uni)
        r[f'bottomup_{lab}'] = float(np.mean([pos[y] < pos[x] for x, y in uni])) if uni else np.nan
        old = [(x, y) for x, y in uni if not (a0.get(y, {}).get('new'))]
        r[f'bottomup_{lab}_old'] = float(np.mean([pos[y] < pos[x] for x, y in old])) if old else np.nan
    if len(order) >= 3:
        cons = [dirdist(x, y) for x, y in zip(order, order[1:])]
        allp = [dirdist(x, y) for x, y in combinations(order, 2)]
        r['edit_locality_ratio'] = float(np.mean(cons) / np.mean(allp)) if np.mean(allp) > 0 else np.nan
    else: r['edit_locality_ratio'] = np.nan
    dseq = []
    for i in eidx:
        ds = sorted({os.path.dirname(f) for f in acts[i]['files'] if f in a0set})
        if ds: dseq.append(tuple(ds))
    moves = [(x, y) for x, y in zip(dseq, dseq[1:]) if x != y]
    seen = set(); returns = 0
    for k, d in enumerate(dseq):
        if k and d != dseq[k - 1] and set(d) & seen: returns += 1
        seen |= set(d)
    r['dir_moves'] = len(moves); r['dir_returns'] = returns
    r['dir_return_share'] = returns / len(moves) if moves else np.nan
    # first read order vs first edit order
    first_read = {}
    for i, a in enumerate(acts):
        if a['kind'] in ('read', 'search') :
            for f in a['files']:
                for m in match_gold(f, a0f): first_read.setdefault(m, i)
    both = [f for f in order if f in first_read and first_read[f] < next(i for i in eidx if f in acts[i]['files'])]
    if len(both) >= 2:
        pr = list(combinations(both, 2))
        r['read_edit_concord'] = float(np.mean([(first_read[x] < first_read[y]) == (pos[x] < pos[y]) for x, y in pr]))
    else: r['read_edit_concord'] = np.nan
    r['edited_read_before_share'] = len(both) / len(order) if order else np.nan
    # ---------------- 3 search
    S = [a for a in acts if a['kind'] == 'search']; SN = [a for a in acts if a['kind'] == 'search_name']
    pk = Counter(); scope = Counter(); prompt_l = prompt.lower(); in_prompt = []
    prev_pats = []; rep = 0; refine = 0
    for a in S:
        info = a['info']; pats = info.get('pats') or ['']
        kinds = [pat_kind(p, info.get('ere')) for p in pats]
        k = 'alt' if len(pats) > 1 else kinds[0]
        pk[k] += 1
        # scope
        paths = info.get('paths', []); norm = [P.norm(p, a['cwd']) for p in paths]
        if not paths:
            k2 = 'wide' if (a['cwd'] == P.root or info.get('tool') in ('Grep',)) else ('scoped' if a['cwd'].startswith(P.root + '/') else 'external')
            if info.get('tool') == 'xargs-grep': k2 = 'scoped'
        elif any(kk == 'ext' or kk == 'tmp' for kk, v in norm) and not any(kk == 'repo' for kk, v in norm): k2 = 'external'
        elif any(kk == 'repo' and v == '.' for kk, v in norm): k2 = 'wide'
        elif all(kk == 'repo' and re.search(r'\.\w{1,5}$', v) and '*' not in v for kk, v in norm): k2 = 'file'
        else: k2 = 'scoped'
        scope[k2] += 1
        tk = set().union(*[pat_tokens(p) for p in pats])
        if tk: in_prompt.append(float(np.mean([t in prompt_l for t in tk])))
        key = tuple(pats)
        if any(key == q for q in prev_pats[-5:]): rep += 1
        elif any(tk & set().union(*[pat_tokens(x) for x in q]) for q in prev_pats[-3:] if q): refine += 1
        prev_pats.append(key)
    ns_ = len(S)
    for k in ('ident', 'word', 'phrase', 'code', 'regex', 'alt'): r['spat_' + k] = pk[k] / ns_ if ns_ else np.nan
    r['spat_concept'] = (pk['word'] + pk['phrase']) / ns_ if ns_ else np.nan
    r['spat_pattern'] = (pk['regex'] + pk['alt']) / ns_ if ns_ else np.nan
    for k in ('wide', 'scoped', 'file', 'external'): r['sscope_' + k] = scope[k] / ns_ if ns_ else np.nan
    r['search_name_share'] = len(SN) / (ns_ + len(SN)) if ns_ + len(SN) else np.nan
    r['search_repeat_share'] = rep / ns_ if ns_ else np.nan
    r['search_refine_share'] = refine / ns_ if ns_ else np.nan
    r['search_terms_in_prompt'] = float(np.mean(in_prompt)) if in_prompt else np.nan
    r['search_filelist_share'] = float(np.mean([bool(a['info'].get('filelist')) for a in S])) if S else np.nan
    r['search_ctx_share'] = float(np.mean([bool(a['info'].get('ctx')) for a in S])) if S else np.nan
    # search -> read conversion (per call that contains a content search with repo hits)
    read_by_call = defaultdict(set)
    for a in acts:
        if a['kind'] in ('read',) or PHASE.get(a['kind']) == 'D': read_by_call[a['ci']] |= set(a['files'])
    conv = []; seen_calls = set()
    for a in S:
        if a['ci'] in seen_calls: continue
        seen_calls.add(a['ci'])
        hits = set()
        for ln in (a.get('out') or '').splitlines()[:400]:
            m = re.match(r'^([^\s:]+\.\w{1,5})(?::\d+[:-]|-\d+-|$)', ln)
            if m:
                k, v = P.norm(m.group(1), a['cwd'])
                if k == 'repo': hits.add(v)
        if not hits: continue
        nxt = set().union(*[read_by_call[c] for c in range(a['ci'] + 1, a['ci'] + 4)]) if True else set()
        conv.append(int(bool({h for h in hits if any(match_gold(x, [h]) or x == h for x in nxt)})))
    r['search_to_read'] = float(np.mean(conv)) if conv else np.nan
    r['search_calls_with_hits'] = len(conv)
    # ---------------- 4 reading
    R = [a for a in acts if a['kind'] == 'read']
    rf = []; seen_r = set(); rr = 0
    for a in R:
        fs = set(a['files'])
        if fs & seen_r: rr += 1
        seen_r |= fs
    repo_read = {f for f in seen_r if f != '.'}
    ext_read = {f for a in R for f in a['ext']}
    r['files_read_repo'] = len(repo_read); r['files_read_ext'] = len(ext_read)
    r['ext_read_share'] = len(ext_read) / (len(ext_read) + len(repo_read)) if ext_read or repo_read else np.nan
    r['reads_partial_share'] = float(np.mean([bool(a['info'].get('partial')) for a in R])) if R else np.nan
    r['reread_share2'] = rr / len(R) if R else np.nan
    units = max(1, int(L.loc[L.run == run, 'a0_units'].iloc[0]))
    r['files_read_per_place'] = len(repo_read) / units
    tests_read = {f for f in repo_read if is_test(f)}
    r['test_files_read'] = len(tests_read); r['test_read_share'] = len(tests_read) / len(repo_read) if repo_read else np.nan
    changed = set(a0f) | set(gf)
    def is_changed(f): return bool(match_gold(f, sorted(changed)))
    other = {f for f in repo_read if not is_changed(f) and prod(f) and re.search(r'\.' + CODE_EXT + '$', f)}
    a0dirs = {os.path.dirname(f) for f in a0prod}; a0stems = set().union(*[stem_tokens(f) for f in a0prod]) if a0prod else set()
    sib = {f for f in other if os.path.dirname(f) in a0dirs}
    ana = {f for f in other if f not in sib and stem_tokens(f) & a0stems}
    r['sibling_reads'] = len(sib); r['analog_reads'] = len(ana)
    r['sibling_analog_share'] = (len(sib) + len(ana)) / len(other) if other else np.nan
    r['unchanged_prod_read'] = len(other)
    r['changed_read_share'] = len(repo_read - other - tests_read) / len(repo_read) if repo_read else np.nan
    # ---------------- 5 planning
    r['todo_calls'] = kc['plan']; r['subagent_calls'] = kc['subagent']
    fe_ci = acts[fe]['ci'] if eidx else NC
    pre_text = '\n'.join(t for ci, t in texts if ci <= fe_ci)
    ment = {m for m in FILE_IN_TEXT.findall(pre_text)}
    for a in acts:
        if a['kind'] == 'plan':
            for t in a['info'].get('todos', []): ment |= set(FILE_IN_TEXT.findall(json.dumps(t)))
    r['pre_edit_text_chars'] = len(pre_text)
    r['plan_files_mentioned'] = len(ment)
    if ment and a0prod:
        hit_m = [m for m in ment if any(f == m or f.endswith('/' + m) or os.path.basename(f) == os.path.basename(m) for f in a0prod)]
        hit_f = [f for f in a0prod if any(f == m or f.endswith('/' + m) or os.path.basename(f) == os.path.basename(m) for m in ment)]
        r['plan_precision'] = len(hit_m) / len(ment); r['plan_recall'] = len(hit_f) / len(a0prod)
    else: r['plan_precision'] = np.nan; r['plan_recall'] = 0.0 if a0prod else np.nan
    r['pre_edit_list_plan'] = int(bool(re.search(r'(^|\n)\s*(\d+[.)]|[-*])\s+\S', pre_text)))
    # ---------------- 6 verification
    written_tests = set()
    tkind = Counter(); vtargets = []; first_test = None; first_v = None
    for i, a in enumerate(acts):
        if a['kind'] == 'test_write': written_tests |= set(a['files'])
        if ph[i] == 'V' and first_v is None: first_v = i
        if a['kind'] == 'test':
            if first_test is None: first_test = i
            args = a['files']
            if any(any(match_gold(x, [t]) or x == t or t.startswith(x.rstrip('/') + '/') for t in written_tests) for x in args) and written_tests:
                tkind['new'] += 1
            elif args or [x for x in a['info'].get('args', []) if x.startswith('./') and '...' not in x or re.match(r'^[\w/]+$', x) and '/' in x]:
                tkind['targeted'] += 1
            else: tkind['suite'] += 1
            for x in a['info'].get('args', []):
                if x.startswith('-'): continue
                k, v = P.norm(x.split('::')[0].replace('...', '').rstrip('/') or '.', a['cwd'])
                if k == 'repo': vtargets.append(('path', v))
            if not a['info'].get('args') or all(x.startswith('-') for x in a['info'].get('args', [])):
                vtargets.append(('suite', '.'))
        if a['kind'] in ('probe', 'e2e'):
            for m in a['info'].get('imports', []) or []: vtargets.append(('mod', m.replace('.', '/')))
            if a['kind'] == 'e2e' and a['info'].get('module'): vtargets.append(('mod', str(a['info']['module']).replace('.', '/')))
        if a['kind'] == 'build':
            vtargets.append(('build', '.'))
    nt = sum(tkind.values())
    for k in ('new', 'targeted', 'suite'): r['test_' + k] = tkind[k]
    r['test_share_targeted'] = (tkind['targeted'] + tkind['new']) / nt if nt else np.nan
    r['wrote_tests'] = int(bool(written_tests))
    r['n_verif'] = sum(1 for p in ph if p == 'V')
    r['verif_adhoc_share'] = (kc['probe'] + kc['e2e']) / r['n_verif'] if r['n_verif'] else np.nan
    r['verif_build_share'] = kc['build'] / r['n_verif'] if r['n_verif'] else np.nan
    r['verif_test_share'] = kc['test'] / r['n_verif'] if r['n_verif'] else np.nan
    r['any_test'] = int(nt > 0); r['any_e2e'] = int(kc['e2e'] > 0); r['any_build'] = int(kc['build'] > 0)
    r['first_test_pos'] = first_test / N if first_test is not None else np.nan
    r['first_verif_pos'] = first_v / N if first_v is not None else np.nan
    r['first_verif_after_first_edit'] = (first_v > fe) if (first_v is not None and eidx) else np.nan
    r['verif_after_last_edit'] = sum(1 for i in vb if i > le) if eidx else np.nan
    # coverage: share of changed production files (agent r0) that some targeted verification points at
    def covered(f):
        d = os.path.dirname(f); stem = os.path.basename(f).split('.')[0]; parent = os.path.basename(d)
        for k, v in vtargets:
            if k in ('suite',): continue
            if k == 'build': continue
            vv = v if v != '.' else ''
            vd = vv if not re.search(r'\.\w{1,5}$', vv) else os.path.dirname(vv)
            vd_clean = re.sub(r'(^|/)(tests?|testing|__tests__|spec|specs|unit|integration|functional)(?=/|$)', '', vd).strip('/')
            if vd and (d == vd or d.startswith(vd + '/') or (vd_clean and (d == vd_clean or d.endswith('/' + vd_clean) or d.startswith(vd_clean + '/')))): return True
            toks_v = set(re.split(r'[/_.\-]+', vv.lower()))
            if stem.lower() not in STOPSTEM | {'__init__'} and len(stem) >= 3 and (stem.lower() in toks_v or ('test_' + stem.lower()) in vv.lower()): return True
            if k == 'mod' and (vv and (f.startswith(vv) or vv.endswith(os.path.splitext(f)[0]))): return True
        return False
    cov = [covered(f) for f in a0prod]
    r['verif_cover_targeted'] = float(np.mean(cov)) if cov else np.nan
    r['ran_full_suite'] = int(any(k == 'suite' for k, v in vtargets))
    vm = set()
    for k, v in vtargets:
        if k in ('path', 'mod') and v not in ('', '.'):
            vd = v if not re.search(r'\.\w{1,5}$', v) else os.path.dirname(v)
            vd = re.sub(r'(^|/)(tests?|testing|__tests__|spec|specs|unit|integration|functional)(?=/|$)', '', vd).strip('/')
            vm.add('/'.join(vd.split('/')[:2]) or '<root>')
    a0mods = {mod2(f) for f in a0prod}
    r['verif_mods'] = len(vm); r['verif_mods_ratio'] = len(vm) / len(a0mods) if a0mods else np.nan
    r['git_diff_review'] = sum(1 for a in acts if a['kind'] == 'git' and a['info'].get('sub') in ('diff', 'status', 'show'))
    return r, acts

rows = []
with open(O / 'actions.jsonl', 'w') as fo:
    for x in L.itertuples():
        try: r, acts = process(x.bench, x.run, x.task)
        except Exception as e:
            import traceback; traceback.print_exc(); print('FAIL', x.run, e); continue
        rows.append(r)
        fo.write(json.dumps({'run': x.run, 'acts': [dict(ci=a['ci'], k=a['kind'], f=a['files'][:6], x=a['ext'][:3],
                 i={kk: (vv if not isinstance(vv, str) else vv[:120]) for kk, vv in a['info'].items() if kk in ('pats', 'paths', 'partial', 'tool', 'args', 'module', 'imports', 'sub', 'src', 'cmd')}) for a in acts]}) + '\n')
D = pd.DataFrame(rows)
D.to_csv(O / 'process_runs_raw.csv', index=False)
print(D.groupby('bench').size())
pd.set_option('display.width', 250); pd.set_option('display.max_rows', 300)
print(D.groupby('bench').median(numeric_only=True).T.round(3).to_string())
