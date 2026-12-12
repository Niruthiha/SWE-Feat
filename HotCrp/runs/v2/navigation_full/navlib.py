#!/usr/bin/env python3
"""Call classifier and how-found helpers for the HotCRP navigation analysis.

Copied from analysis/navigation/build_navigation.py (the part before main()), with the helpers it used from
analysis/xbench/xb_extract.py inlined, and these HotCRP changes (each in DECISIONS.md):
  * repository root is /work (paths are normalised by stripping /work/); /work/.venv is not the repository;
  * `curl`, `./start.sh`, `sqlite3`, `pkill`/`kill` of the server: curl, start.sh and sqlite3 are run_code (the agent has
    no test suite; it checks behaviour by starting its server and sending requests); kill/pkill are other;
  * `find . -name "*.py"` (a name test that is only an extension glob) and Glob `**/*.py` list all files of a kind:
    list_dir, not find_files;
  * requirements*.txt is a configuration file, not documentation;
  * REPO_LIT accepts absolute paths (/work/...) inside scripts;
  * touched_paths also matches .sh/.sql/.html/.css/.toml/.cfg/.ini paths (HotCRP's code files).
Standard library only."""
import csv
import fnmatch
import json
import os
import re
import shlex
from collections import Counter, defaultdict

CHARS_PER_TOKEN = 4
ROOT = '/work'

# ---- inlined from analysis/xbench/xb_extract.py (unchanged unless marked)
TEST_RE = re.compile(r'(^|/)(tests?|testing|__tests__|spec|specs|testdata|test_data|fixtures?|__fixtures__|e2e|benchmarks?)/'
                     r'|(^|/)test_[^/]*\.py$|_test\.(py|go)$|\.(test|spec)\.[cm]?[jt]sx?$|(^|/)conftest\.py$|_tests?\.rs$')
TEST_BASH = re.compile(r'\b(pytest|py\.test|tox|nox|unittest|go\s+test|cargo\s+(test|nextest)|jest|vitest|mocha|ava|deno\s+test|bun\s+test'
                       r'|(npm|pnpm|yarn)\s+(run\s+)?test|npx\s+(jest|vitest|mocha)|node\s+--test|make\s+test|\./run_tests|run_script\.sh|uvu|tap\b)')
PROBE_BASH = re.compile(r'\b(python3?\s+-c|python3?\s+[\w./-]+\.py|node\s+-e|node\s+[\w./-]+\.m?js|go\s+(build|vet|run)|cargo\s+(build|check|run|clippy)|tsc\b|npx\s+tsc|deno\s+(check|run)|mypy|ruff|eslint|gofmt'
                        r'|curl\b|\bstart\.sh\b|sqlite3\b)')   # HotCRP: curl, start.sh, sqlite3 added
CODE_EXT = ('.py', '.sh', '.sql', '.js', '.ts', '.html', '.css', '.toml', '.cfg', '.ini')   # = runs/navigation.py CODE


def load_events(path):
    ev = []
    for l in open(path, errors='replace'):
        l = l.strip()
        if not l:
            continue
        try:
            ev.append(json.loads(l))
        except Exception:
            pass
    return ev


def result_text_pub(c):
    if isinstance(c, str):
        return c
    if isinstance(c, list):
        return '\n'.join(x.get('text', '') for x in c if isinstance(x, dict))
    return ''


def touched_paths(name, inp, cmd):
    """paths the call opens or edits: Read/Edit/Write file_path; in Bash every token that looks like a code-file path.
    HotCRP: the extension list is CODE_EXT (the benchmark version listed py/go/ts/js/rs)."""
    ps = []
    for k in ('file_path', 'path', 'notebook_path'):
        if name in ('Read', 'Edit', 'MultiEdit', 'Write', 'NotebookEdit') and inp.get(k):
            ps.append(inp[k])
    if name == 'Bash' and cmd:
        ps += re.findall(r'[\w./-]+\.(?:py|sh|sql|js|ts|html|css|toml|cfg|ini)\b', cmd)
    return ps


def match_gold(path, gold):
    path = path.replace('\\', '/')
    return [g for g in gold if path == g or path.endswith('/' + g) or path.endswith(g) and len(path) - len(g) <= 2]


DOC_RE = re.compile(r'(^|/)(README|CHANGELOG|CHANGES|HISTORY|CONTRIBUTING|NEWS|AUTHORS)[^/]*$|(^|/)(docs?|documentation|changelog\.d|man)/'
                    r'|\.(md|mdx|rst|adoc|txt)$', re.I)

TYPES = ['search_symbol', 'search_text', 'find_files', 'list_dir', 'read_whole', 'read_part', 'read_doc', 'read_test',
         'git_history', 'review_changes', 'run_tests', 'run_code', 'edit', 'create_file', 'subagent', 'plan', 'other']
# Primary type of a call that does several things: the first of these that applies.
PRIMARY_ORDER = ['edit', 'create_file', 'run_tests', 'run_code', 'subagent', 'search_symbol', 'search_text', 'find_files',
                 'read_whole', 'read_part', 'read_test', 'read_doc', 'git_history', 'list_dir', 'review_changes', 'plan', 'other']
GROUP = {'search_symbol': 'searching', 'search_text': 'searching', 'find_files': 'searching', 'list_dir': 'searching',
         'read_whole': 'reading', 'read_part': 'reading', 'read_doc': 'reading', 'read_test': 'reading',
         'git_history': 'git', 'review_changes': 'git', 'run_tests': 'running', 'run_code': 'running',
         'edit': 'editing', 'create_file': 'editing', 'subagent': 'subagent', 'plan': 'other', 'other': 'other'}

# ---------------------------------------------------------------- search pattern: symbol name or text?
KW = r'(?:pub\s+)?(?:async\s+)?(?:export\s+(?:default\s+)?)?(?:def|class|function|func|fn|struct|interface|type|const|let|var|impl|enum|trait|mod|module|macro_rules!|static|record|protocol)'
IDENT = r'[A-Za-z_$][\w$]*(?:(?:\.|::|->)[A-Za-z_$][\w$]*)*'
SYM_ALT = re.compile(rf'^(?:{KW}\s+)?(?:\*\s*)?{IDENT}(?:\s+(?:struct|interface))?$|^{KW}$')


def _clean_alt(a):
    a = a.strip()
    for x in ('\\b', '\\<', '\\>', '^', '$', '\\s*', '\\s+', '\\(', '\\)', '(', ')', '\\w*', '.*', '\\.', '[', ']', '"', "'", '\\'):
        pass
    a = re.sub(r'\\[bB<>]', '', a)
    a = re.sub(r'^\^\s*|\$$', '', a)
    a = re.sub(r'^(\\s[*+]|\s)+', '', a)
    a = a.replace('\\s+', ' ').replace('\\s*', ' ').replace('[[:space:]]+', ' ').replace('[[:space:]]*', ' ')
    a = re.sub(r'(\\\(|\(|\\\(\)|\.\*|\\w\*|\\w\+|:|\\?\{|\\?\[)\s*$', '', a)   # trailing "(" ".*" "{" etc
    a = re.sub(r'^\.\*', '', a)
    a = a.replace('\\.', '.').replace('\\$', '$')
    a = re.sub(r'\s+', ' ', a).strip()
    return a


def classify_pattern(p):
    """'symbol' if every alternative of the pattern is an identifier (optionally behind a definition keyword such as
    def/class/func/function/fn/struct/type/const), or a bare definition keyword (an outline search such as
    "def \\|class "); else 'text'. Also returns a strict flag: symbol AND at least one alternative has an
    identifier cue (underscore, inner capital, '.', '::', a digit after a letter, or a definition keyword),
    so plain words such as 'timeout' count as symbol only under the loose rule."""
    if p is None or not str(p).strip():
        return None, 0
    p = str(p)
    alts = re.split(r'\\\||\|', p)
    cls, strict = 'symbol', 0
    for a in alts:
        a2 = _clean_alt(a)
        if not a2:
            continue
        if not SYM_ALT.match(a2):
            return 'text', 0
        if (re.match(rf'^{KW}\b', a2) or '_' in a2 or re.search(r'[a-z][A-Z]', a2) or '.' in a2 or '::' in a2
                or re.search(r'[A-Za-z]\d', a2) or re.match(r'^[A-Z][a-z]+[A-Z]', a2)):
            strict = 1
    return cls, strict


# ---------------------------------------------------------------- shell command parsing
HEREDOC = re.compile(r"<<-?\s*(['\"]?)(\w+)\1")


def strip_heredocs(cmd):
    """Return (command without heredoc bodies, list of bodies)."""
    lines = cmd.split('\n')
    out, bodies, i = [], [], 0
    while i < len(lines):
        l = lines[i]
        out.append(l)
        m = HEREDOC.search(l)
        if m:
            tag, body = m.group(2), []
            i += 1
            while i < len(lines) and lines[i].strip() != tag:
                body.append(lines[i])
                i += 1
            bodies.append('\n'.join(body))
        i += 1
    return '\n'.join(out), bodies


def split_segments(cmd):
    """Split a shell command into simple commands. Returns [(text, piped_from_previous)]."""
    segs, cur, piped, i, q = [], '', False, 0, None
    while i < len(cmd):
        ch = cmd[i]
        if q:
            cur += ch
            if ch == '\\' and q == '"' and i + 1 < len(cmd):
                cur += cmd[i + 1]; i += 1
            elif ch == q:
                q = None
        elif ch in '\'"':
            q = ch; cur += ch
        elif ch == '\\' and i + 1 < len(cmd):
            cur += ch + cmd[i + 1]; i += 1
        elif cmd.startswith('&&', i) or cmd.startswith('||', i):
            segs.append((cur, piped)); cur, piped = '', False; i += 1
        elif ch == '|' and not cmd.startswith('|&', i):
            segs.append((cur, piped)); cur, piped = '', True
        elif ch in ';\n' or (ch == '&' and not cmd.startswith('&>', i) and (i == 0 or cmd[i - 1] not in '>2')):
            segs.append((cur, piped)); cur, piped = '', False
        else:
            cur += ch
        i += 1
    segs.append((cur, piped))
    return [(s.strip(), p) for s, p in segs if s.strip() and s.strip() not in ('(', ')', '{', '}', 'do', 'done', 'then', 'fi', 'else')]


def argv_of(seg):
    seg = seg.strip().lstrip('({').strip()
    seg = re.sub(r'^(?:for|while|if|then|do|else)\s+', '', seg)
    try:
        a = shlex.split(seg, comments=False)
    except ValueError:
        a = seg.split()
    while a and (re.match(r'^\w+=', a[0]) or a[0] in ('sudo', 'time', 'timeout', 'env', 'nice', 'command', 'exec', '!', 'xargs')
                 or (a[0].isdigit())):
        if a[0] == 'timeout' and len(a) > 1 and re.match(r'^[\d.]+[smh]?$', a[1]):
            a = a[2:]
        elif a[0] == 'xargs':
            a = a[1:]
            while a and a[0].startswith('-'):
                a = a[2:] if a[0] in ('-I', '-n', '-P', '-d', '-L') else a[1:]
        else:
            a = a[1:]
    return a


def redirect_targets(seg):
    return [m.group(2) for m in re.finditer(r'(^|[^\d&<])>>?\s*([^\s;&|<>]+)', seg) if m.group(2) not in ('/dev/null', '&1', '&2')]


def path_like(tokens):
    return [t for t in tokens if not t.startswith('-') and ('/' in t or re.search(r'\.\w{1,5}$', t)) and not re.match(r'^\d', t)]


def grep_pattern_and_targets(argv):
    """argv[0] is grep/rg/...; return (pattern, targets, include_globs)."""
    pat, targets, globs, i = None, [], [], 1
    takes_arg = {'-e', '--regexp', '-f', '-A', '-B', '-C', '-m', '--max-count', '--include', '--exclude', '--exclude-dir',
                 '-g', '--glob', '-t', '--type', '-T', '--type-not', '--context', '--after-context', '--before-context', '-d', '-D', '--color', '-M', '--max-columns'}
    while i < len(argv):
        a = argv[i]
        if a in ('-e', '--regexp') and i + 1 < len(argv):
            pat = argv[i + 1] if pat is None else pat + '|' + argv[i + 1]; i += 2; continue
        if a.startswith('--include=') or a.startswith('--glob='):
            globs.append(a.split('=', 1)[1]); i += 1; continue
        if a in ('--include', '-g', '--glob') and i + 1 < len(argv):
            globs.append(argv[i + 1]); i += 2; continue
        if a in takes_arg:
            i += 2; continue
        if a.startswith('-') and a != '-':
            i += 1; continue
        if pat is None:
            pat = a
        else:
            targets.append(a)
        i += 1
    return pat, targets, globs


def target_kind(paths):
    """'code' / 'test' / 'doc' for a list of read targets (first match in that order of priority)."""
    kinds = set()
    for p in paths:
        if TEST_RE.search(p):
            kinds.add('test')
        elif DOC_RE.search(p) and not re.match(r'requirements[^/]*\.txt$', os.path.basename(p)):   # HotCRP: config, not docs
            kinds.add('doc')
        else:
            kinds.add('code')
    return kinds


def read_types(paths, partial):
    kinds = target_kind(paths) if paths else {'code'}
    t = set()
    if 'code' in kinds:
        t.add('read_part' if partial else 'read_whole')
    if 'test' in kinds:
        t.add('read_test')
    if 'doc' in kinds:
        t.add('read_doc')
    return t


SCRATCH_RE = re.compile(r'^(/tmp|/dev|/var|/root|~|/proc|\$TMPDIR|/usr|/go/pkg|/opt)(/|$)')
WRITE_RE = re.compile(r"open\([^)]*['\"][wa]b?\+?['\"]|\.write_text\(|\.write_bytes\(|writeFileSync|fs\.writeFile|shutil\.(copy|move)")
VAR_OPEN_W = re.compile(r"open\(\s*[A-Za-z_][\w\[\]'\".]*\s*,\s*['\"][wa]|\b[A-Za-z_]\w*\.write_text\(|Path\(\s*[A-Za-z_]\w*\s*\)\.write_text\(|writeFileSync\(\s*[A-Za-z_]")
LIT_OPEN_W = re.compile(r"open\(\s*f?['\"]([^'\"]+)['\"]\s*,\s*['\"][wa]")
REPO_LIT = re.compile(r"['\"](/?[\w.-]+(?:/[\w.-]+)*\.(?:py|go|ts|tsx|js|jsx|mjs|cjs|rs|md|rst|txt|json|toml|cfg|ya?ml|html|css|scss|pot|jinja|1))['\"]")
TOOLCHAIN_QUERY = re.compile(r'^(go\s+(env|list|version|mod\s+(download|graph|why))|cargo\s+(metadata|tree|--version)|npm\s+(ls|view|config)|pip3?\s+(show|list|download|--version)|python3?\s+(--version|-V)|node\s+(--version|-v))\b')


LOG_RE = re.compile(r'\.(output|log|out|err)$|/tasks/|(^|/)(log|out|output|err|nohup\.out|pid|server\.pid)$|\.pid$')   # HotCRP: server logs and pid files


def is_logfile(p, ctx=None):
    """A background command's or server's output file, or a pid file (round-1 hand-check fix: also extension-less names
    such as /tmp/t/log, and any file that an earlier background command in the step redirected its output to)."""
    return bool(LOG_RE.search(p or '')) or (ctx is not None and os.path.basename(p or '') in ctx.get('bg_out', set()) and outside_repo(p or '/tmp/x'))


def parse_funcs(text):
    """Shell functions defined in text: {name: kind}, kind read / write / run / other. Brace-matched bodies."""
    out = {}
    for m in re.finditer(r'(?:^|[;\s&|{(])(?:function\s+)?([A-Za-z_]\w*)\s*\(\)\s*\{', text):
        i, depth = m.end(), 1
        while i < len(text) and depth:
            depth += {'{': 1, '}': -1}.get(text[i], 0); i += 1
        b = text[m.end():i - 1]
        out[m.group(1)] = b
    return out


def func_kinds(bodies):
    """Kind of each function (read / write / run / other); a function that calls a 'run' function is 'run'."""
    def kind(b):
        return 'read' if re.search(r'\bsed\s+-n|\bcat\b|\bhead\b|\bawk\b', b) and not re.search(r'\bcurl\b|python', b) else \
            ('write' if re.search(r'sed\s+-i|open\(', b) else ('run' if re.search(r'\bcurl\b|python|\bnode\b|sqlite3|start\.sh', b) else 'other'))
    k = {n: kind(b) for n, b in bodies.items()}
    for _ in range(3):
        for n, b in bodies.items():
            if k[n] == 'other' and any(k.get(m) == 'run' for m in re.findall(r'[A-Za-z_]\w*', b) if m != n):
                k[n] = 'run'
    return k


def strip_funcs(text):
    out, pos = [], 0
    for m in re.finditer(r'(?:^|(?<=[;\s&|{(]))(?:function\s+)?([A-Za-z_]\w*)\s*\(\)\s*\{', text):
        if m.start() < pos:
            continue
        i, depth = m.end(), 1
        while i < len(text) and depth:
            depth += {'{': 1, '}': -1}.get(text[i], 0); i += 1
        out.append(text[pos:m.start()]); out.append(' '); pos = i
    out.append(text[pos:])
    return ''.join(out)


def resolve_dir(cur, d):
    d = (d or '').strip('"\'')
    if not d or d == '~':
        return cur
    return d if d.startswith('/') else os.path.normpath(os.path.join(cur, d))


def outside_repo(p):
    return bool(SCRATCH_RE.match(p or ''))


def clean_targets(ts):
    """Keep only tokens that look like paths (drop sed/awk programs, redirections, unexpanded variables)."""
    out = []
    for t in ts:
        t = (t or '').strip().strip('"\'')
        if not t or ' ' in t or t.startswith(('s/', '/^', '^', '{', '-', '>', '<', '&', '|', '!')) or re.match(r'^\d*>', t) \
                or '$' in t or t in ('/dev/null', 'X', '.', 'ls-files', '{}', ';', '\\;') or re.search(r'[{}\\;]', t) or re.match(r'^\d+(,\d+)?p?$', t) \
                or re.match(r'^/.*/[pd]?$', t) and not re.search(r'\.\w+/?$', t) and t.count('/') <= 2:
            continue
        if re.match(r'^[\w.~/@*+,%=:-]+$', t):
            out.append(t)
    return out


def expand_vars(cmd):
    """Expand simple shell variables: for-loop lists (for f in a b c; do ... $f) and plain assignments (F=path)."""
    env = {}
    for m in re.finditer(r'\bfor\s+(\w+)\s+in\s+([^;\n]+?)\s*;?\s*(?:\n\s*)?do\b', cmd):
        if '$(' in m.group(2) or '`' in m.group(2):
            continue     # loop over a command's output: values unknown
        words = [w for w in re.split(r'\s+', m.group(2).strip()) if w]
        if words:
            env[m.group(1)] = words
    for m in re.finditer(r'(?:^|[;&|\s])([A-Za-z_]\w*)=([^\s;&|()$`]+)', cmd):
        env.setdefault(m.group(1), [m.group(2).strip('"\'')])
    if not env:
        return cmd

    def rep(m):
        tok = m.group(0)
        for v, words in env.items():
            if re.search(r'\$\{?' + v + r'\}?(?!\w)', tok):
                return ' '.join(re.sub(r'\$\{?' + v + r'\}?(?!\w)', w, tok) for w in words)
        return tok
    return re.sub(r'[^\s;&|()<>]*\$\{?\w+\}?[^\s;&|()<>]*', rep, cmd)


def classify_bash(cmd, new_files, seen_files, ctx=None, depth=0, cwd='/work'):
    """Return (set of types, targets, patterns, symbol-strict flags) for one Bash command.
    ctx (per run) remembers scratch scripts that write files or read files, and shell functions, so that later
    `python /tmp/fill.py repo/file.py` counts as an edit and `bash /tmp/show.sh file 1 40` as a read."""
    ctx = ctx if ctx is not None else {'writers': {}, 'readers': set()}
    types, targets, patterns, sym_strict = set(), [], [], []
    body_cmd, bodies = strip_heredocs(cmd)
    body_all = '\n'.join(bodies)
    body_cmd = re.sub(r'(?m)^\s*#.*$', '', body_cmd)     # full-line shell comments (round-2 fix)
    # shell functions defined in this command (or in a script written earlier in the step and sourced): name() { ... }
    # HotCRP round-1 fix: brace-matched bodies; functions remembered for the rest of the step (ctx['funcs'])
    ctx.setdefault('func_bodies', {}).update(parse_funcs(body_cmd))
    for b0 in bodies:
        ctx['func_bodies'].update(parse_funcs(b0))
    funcs = ctx['funcs'] = func_kinds(ctx['func_bodies'])
    body_cmd = strip_funcs(body_cmd)
    body_cmd = expand_vars(body_cmd)     # after the functions are cut out (round-1 fix: ${T:-x} in a body broke them)
    for m in re.finditer(r'>\s*([^\s;&|<>]+)[^\n;]*&\s*($|\n|;)', body_cmd):   # background command's output file
        ctx.setdefault('bg_out', set()).add(os.path.basename(m.group(1)))
    # command substitutions $(...) and `...` are commands too
    if depth < 2:
        for sub in re.findall(r'\$\(([^()]*)\)', body_cmd) + re.findall(r'`([^`]*)`', body_cmd):
            if sub.strip():
                t2, tg2, p2, s2 = classify_bash(sub, new_files, seen_files, ctx, depth + 1, cwd)
                types |= t2 - {'other', 'run_code'}; targets += tg2; patterns += p2; sym_strict += s2
    body_cmd = re.sub(r'\$\(([^()]*)\)', ' X ', body_cmd)
    segs = split_segments(body_cmd)
    # give each segment that opens a heredoc its own body (bodies come in order)
    seg_body, bi = {}, 0
    for k0, (sg, _) in enumerate(segs):
        if HEREDOC.search(sg) and bi < len(bodies):
            seg_body[k0] = bodies[bi]; bi += 1
    cur = cwd or '/work'
    in_scratch = not (cur == '/work' or cur.startswith('/work/'))   # HotCRP: the shell's folder persists between calls
    for k, (seg, piped) in enumerate(segs):
        if re.match(r'^(for|select)\s+\w+\s+in\b', seg.strip()) or seg.strip() in ('do', 'done', 'then', 'fi', 'else', 'esac'):
            continue          # loop header: housekeeping (round-1 fix)
        argv = argv_of(seg)
        if not argv:
            continue
        c0 = os.path.basename(argv[0])
        if argv[0] == 'cd':
            d = argv[1] if len(argv) > 1 else ''
            cur = resolve_dir(cur, d)
            in_scratch = not (cur == '/work' or cur.startswith('/work/'))
            continue
        nxt_filters = []
        j = k + 1
        while j < len(segs) and segs[j][1]:
            a2 = argv_of(segs[j][0]); nxt_filters.append(os.path.basename(a2[0]) if a2 else ''); j += 1
        partial_by_pipe = any(f in ('head', 'tail', 'sed', 'awk', 'grep', 'rg', 'cut', 'less', 'more') for f in nxt_filters)
        reds = redirect_targets(seg)
        wtargets = reds + (path_like(argv[1:]) if c0 == 'tee' else [])
        for w in clean_targets(wtargets):
            if outside_repo(w) or (in_scratch and not w.startswith('/')):
                types.add('run_code')           # scratch file outside the repo: part of running a scratch script
                if WRITE_RE.search(body_all) or re.search(r'sed\s+-i', body_all):
                    ctx['writers'][os.path.basename(w)] = [l.replace('/app/', '').replace('/testbed/', '') for l in REPO_LIT.findall(body_all)
                                                           if not outside_repo(l) or l.startswith(('/app/', '/testbed/'))]
                elif re.search(r'\bsed\s+-n|\bcat\b|\bhead\b', body_all):
                    ctx['readers'].add(os.path.basename(w))
            elif re.search(r'\.\w+$', w):
                wa = resolve_dir(cur, w)
                wr = wa[len('/work/'):] if wa.startswith('/work/') else w
                types.add('create_file' if (w in new_files or wr in new_files) and w not in seen_files and wr not in seen_files else 'edit')
                targets.append(w)
        if c0 in funcs:
            args = clean_targets(argv[1:])
            if funcs[c0] == 'read' and args:
                types |= read_types(args, True); targets += args
            elif funcs[c0] == 'write' and args:
                types.add('edit'); targets += args
            else:
                types.add('run_code' if funcs[c0] in ('run', 'read', 'write') else 'other')
            continue
        if c0 == 'git' and len(argv) > 1:
            sub = argv[1]
            if sub == 'grep':
                pat, tg, _ = grep_pattern_and_targets(argv[1:])
                cls, st = classify_pattern(pat)
                types |= {'search_' + (cls or 'text'), '_multisearch'}; patterns.append(pat or ''); sym_strict.append(st); targets += tg
            elif sub == 'ls-files':
                types.add('find_files' if path_like(argv[2:]) or '*' in seg or nxt_filters[:1] == ['grep'] else 'list_dir')
                targets += clean_targets([a for a in argv[2:] if not a.startswith('-')])
            elif sub in ('blame', 'show') or (sub == 'log' and (path_like(argv[2:]) or '--' in argv or any(
                    a in ('-p', '--patch', '--stat', '--follow', '--name-only', '--name-status') or a.startswith(('-S', '-G', '-L', '--grep'))
                    for a in argv[2:]))):
                types.add('git_history'); targets += path_like(argv[2:])   # reading the history of code
            elif sub in ('log', 'shortlog', 'reflog', 'branch', 'rev-parse'):
                types.add('other')    # orientation: which branch / last commit (e.g. git log --oneline -3)
            elif sub in ('diff', 'status'):
                types.add('review_changes')
            elif sub in ('apply', 'am'):
                types.add('edit')
            elif sub in ('checkout', 'restore', 'stash') and ('--' in argv or sub == 'restore'):
                types.add('edit')
            else:
                types.add('other')
            continue
        if c0 in ('grep', 'egrep', 'fgrep', 'rg', 'ag', 'ack', 'zgrep'):
            pat, tg, _ = grep_pattern_and_targets(argv)
            if piped and not tg and not any(x in seg for x in (' -r', ' -R', '--recursive')) and c0 not in ('rg', 'ag', 'ack'):
                continue    # a filter on the previous command's output, not a search of the code
            tg = clean_targets(tg)
            if pat == '' or pat in ('.', '^'):
                types.add('find_files'); targets += tg; continue   # grep -rl "" lists every file
            opts = ''.join(a[1:] for a in argv[1:] if a.startswith('-') and not a.startswith('--'))
            multi = c0 in ('rg', 'ag', 'ack') or bool(re.search(r'[rRlLH]', opts)) or '--recursive' in seg or len(tg) != 1 \
                or '*' in (tg[0] if tg else '') or not re.search(r'\.\w+$', tg[0] if tg else '')
            cls, st = classify_pattern(pat)
            types.add('search_' + (cls or 'text')); patterns.append(pat or ''); sym_strict.append(st); targets += tg
            if multi:
                types.add('_multisearch')
            continue
        if argv[0] in ('find', 'fd', 'fdfind'):
            name_pats = [argv[i2 + 1] for i2, x in enumerate(argv[:-1]) if x in ('-name', '-iname', '-path', '-ipath', '-regex', '-iregex', '-wholename')
                         and not (i2 > 0 and argv[i2 - 1] in ('-not', '!'))          # exclusions are not name tests
                         and not (i2 + 2 < len(argv) and argv[i2 + 2] == '-prune')]
            only_ext = name_pats and all(re.fullmatch(r'\*\.?[\w*]*|\*/\.?\w+/?\*?|\.\*\\?\.\w+', q) or q in ('*', '.*') or '.venv' in q or '__pycache__' in q
                                         or 'node_modules' in q for q in name_pats)
            if argv[0] == 'find' and only_ext:
                types.add('list_dir')     # HotCRP: find . -name "*.py" lists every file of a kind (DECISIONS.md)
            elif argv[0] != 'find' or name_pats:
                types.add('find_files')
            else:
                types.add('list_dir')
            if '-exec' in argv:
                ex = argv[argv.index('-exec') + 1:]
                if ex and os.path.basename(ex[0]) in ('grep', 'egrep', 'rg'):
                    pat, tg, _ = grep_pattern_and_targets(ex)
                    cls, st = classify_pattern(pat)
                    types |= {'search_' + (cls or 'text'), '_multisearch'}; patterns.append(pat or ''); sym_strict.append(st)
            targets += clean_targets([a for a in argv[1:2] if not a.startswith('-')])
            continue
        if c0 in ('ls', 'tree', 'du', 'exa', 'eza', 'dir'):
            types.add('list_dir'); targets += clean_targets([a for a in argv[1:] if not a.startswith('-')])
            continue
        if c0 in ('cat', 'bat', 'less', 'more', 'nl', 'head', 'tail', 'view', 'batcat'):
            if piped:
                continue   # a filter on the previous output
            if reds and c0 == 'cat':
                continue   # cat > file: handled as a write above
            ps = [a for a in argv[1:] if not a.startswith('-') and not re.match(r'^\d+$', a)]
            if c0 in ('head', 'tail'):
                ps = [a for i2, a in enumerate(argv[1:], 1) if not a.startswith('-') and not (argv[i2 - 1] in ('-n', '-c'))]
            ps = clean_targets(ps)
            if not ps:
                continue
            if all(is_logfile(p, ctx) for p in ps):
                types.add('other'); continue     # reading a background command's output file, not code
            ps = [p for p in ps if not outside_repo(p)] or ps
            part = c0 in ('head', 'tail') or partial_by_pipe
            types |= read_types(ps, part); targets += ps
            continue
        if c0 == 'sed':
            rest, scripts, files, i = argv[1:], [], [], 0
            inplace = any(a.startswith('-i') or a.startswith('--in-place') for a in rest)
            quiet = any(re.match(r'^-\w*n', a) for a in rest if not a.startswith('--'))
            while i < len(rest):
                a = rest[i]
                if a in ('-e', '--expression'):
                    scripts.append(rest[i + 1] if i + 1 < len(rest) else ''); i += 2; continue
                if a.startswith('-'):
                    i += 1; continue
                if not scripts:
                    scripts.append(a)
                else:
                    files.append(a)
                i += 1
            files = clean_targets(files)
            if inplace:
                if not files and piped:
                    types.add('edit'); continue      # ... | xargs sed -i: edits the files the pipe supplies
                if files and all(outside_repo(f) or (in_scratch and not f.startswith('/')) for f in files):
                    types.add('run_code')
                elif files:
                    types.add('edit'); targets += files
                continue
            if quiet:
                if piped and not files:
                    continue
                if files and all(is_logfile(p, ctx) for p in files):
                    types.add('other'); continue
                types |= read_types(files, True); targets += files
            elif not piped:
                types.add('other')
            continue
        if c0 in ('awk', 'gawk'):
            if piped:
                continue
            rest, prog, files, i = argv[1:], None, [], 0
            while i < len(rest):
                a = rest[i]
                if a in ('-v', '-F', '-f'):
                    i += 2; continue
                if a.startswith('-'):
                    i += 1; continue
                if prog is None:
                    prog = a
                else:
                    files.append(a)
                i += 1
            files = clean_targets(files)
            if files:
                types |= read_types(files, True); targets += files
            else:
                types.add('other')
            continue
        if c0 in ('perl',) and any(re.match(r'^-\w*i', a) for a in argv[1:]):
            types.add('edit'); targets += clean_targets(path_like(argv[2:])); continue
        if c0 == 'patch':
            types.add('edit'); continue
        if TOOLCHAIN_QUERY.match(' '.join([c0] + argv[1:3])):
            types.add('other'); continue        # go env, go list -m, pip show ...: looking up a setting, not running code
        if TEST_BASH.search(seg):
            types.add('run_tests')
            continue
        # a scratch script written earlier in the run that writes or reads the files it is given
        script = next((os.path.basename(a) for a in argv[:2] if os.path.basename(a) in set(ctx['writers']) | ctx['readers']), None)
        if script:
            args = [a for a in clean_targets(argv[1:]) if os.path.basename(a) != script and not outside_repo(a) and re.search(r'\.\w+$', a)]
            if script in ctx['writers'] and (args or ctx['writers'][script]):
                types.add('edit'); targets += args or ctx['writers'][script]; continue
            if script in ctx['readers'] and args:
                types |= read_types(args, True); targets += args; continue
        if c0 in ('python', 'python3', 'python2', 'node', 'deno', 'bun', 'ruby', 'php', 'go', 'cargo', 'tsc', 'npx', 'npm',
                  'pnpm', 'yarn', 'mypy', 'ruff', 'flake8', 'pylint', 'pyflakes', 'eslint', 'gofmt', 'make', 'bash', 'sh', 'uv', 'pip', 'pip3',
                  'rustc', 'javac', 'java', 'mvn', 'gradle', 'jq', 'prettier', 'black', 'isort', 'composer', 'vendor/bin/phpunit') \
                or PROBE_BASH.search(seg) or ('/' in argv[0] and not outside_repo(argv[0])) or argv[0].startswith('./'):
            if c0 in ('pip', 'pip3', 'npm', 'pnpm', 'yarn', 'uv') and len(argv) > 1 and argv[1] in ('install', 'add', 'i', 'ci', 'sync', 'show', 'list', 'view'):
                types.add('other'); continue
            code = seg + '\n' + seg_body.get(k, '')
            if WRITE_RE.search(code):
                lit_w = LIT_OPEN_W.findall(code)
                repo_lits = [l for l in REPO_LIT.findall(code) if not outside_repo(l)]
                lit_w = [l for l in lit_w if not (in_scratch and not l.startswith('/'))]          # HotCRP round-1 fix
                repo_lits = [l for l in repo_lits if not (in_scratch and not l.startswith('/'))]
                if [l for l in lit_w if not outside_repo(l)] or (VAR_OPEN_W.search(code) and repo_lits):
                    types.add('edit')
                    targets += [l for l in dict.fromkeys(repo_lits + [l for l in lit_w if not outside_repo(l)])]
                    continue
            types.add('run_code')
            continue
        if c0 == 'wc' and not piped and any('*' in a or a.endswith('/') for a in argv[1:]):
            types.add('list_dir'); targets += clean_targets([a for a in argv[1:] if not a.startswith('-')])   # wc over a glob lists files
            continue
        if c0 in ('wc', 'file', 'stat', 'readlink', 'realpath', 'which', 'type', 'echo', 'printf', 'pwd', 'true', 'false',
                  'mkdir', 'touch', 'cp', 'mv', 'rm', 'chmod', 'export', 'source', '.', 'set', 'sort', 'uniq', 'basename',
                  'dirname', 'diff', 'cmp', 'sleep', 'kill', 'ps', 'env', 'date', 'id', 'whoami', 'uname', 'test', '[', 'xxd', 'od',
                  'md5sum', 'sha256sum', 'tr', 'cut', 'column', 'jobs', 'wait', 'exit', 'trap', 'unset', 'local', 'return', 'declare', 'shopt'):
            if c0 in ('cp', 'mv') and not piped and len(argv) > 2 and not outside_repo(argv[-1]) and not in_scratch and re.search(r'\.\w+$', argv[-1]):
                types.add('edit')
            elif c0 == 'diff' and not piped:
                types.add('review_changes')
            elif not piped and c0 not in ('pwd', 'true', 'false', 'export', 'set', 'source', '.', 'unset', 'local',
                                          'declare', 'shopt', 'echo', 'printf', 'sleep', 'exit', 'return', 'trap', 'wait', 'jobs'):
                types.add('other')    # shell housekeeping (cd, echo, export ...) is not an activity
            continue
        if not piped:
            types.add('other')
    if not types - {'_multisearch'}:
        types.add('other')
    return types, targets, patterns, sym_strict


def classify_call(name, inp, new_files, seen_files, ctx=None, cwd='/work'):
    """Types, targets, patterns for one tool call."""
    ctx = ctx if ctx is not None else {'writers': {}, 'readers': set()}
    if name == 'Read':
        p = inp.get('file_path', '')
        if is_logfile(p, ctx):
            return {'other'}, [p], [], []
        return read_types([p], bool(inp.get('offset') or inp.get('limit'))), [p], [], []
    if name == 'Grep':
        cls, st = classify_pattern(inp.get('pattern'))
        return {'search_' + (cls or 'text'), '_multisearch'}, [inp.get('path', '')] if inp.get('path') else [], [inp.get('pattern', '')], [st]
    if name == 'Glob':
        if re.fullmatch(r'(\*\*/)?\*(\.\w+)?', inp.get('pattern', '') or ''):
            return {'list_dir'}, [inp.get('path', '')] if inp.get('path') else [], [inp.get('pattern', '')], []
        return {'find_files'}, [inp.get('path', '')] if inp.get('path') else [], [inp.get('pattern', '')], []
    if name == 'LS':
        return {'list_dir'}, [inp.get('path', '')], [], []
    if name in ('Edit', 'MultiEdit', 'NotebookEdit'):
        return {'edit'}, [inp.get('file_path') or inp.get('notebook_path') or ''], [], []
    if name == 'Write':
        p = inp.get('file_path', '')
        if outside_repo(p):
            c = inp.get('content', '') or ''
            ctx.setdefault('func_bodies', {}).update(parse_funcs(c))
            if WRITE_RE.search(c) or re.search(r'sed\s+-i', c):
                ctx['writers'][os.path.basename(p)] = [l.replace('/app/', '').replace('/testbed/', '') for l in REPO_LIT.findall(c)
                                                       if not outside_repo(l) or l.startswith(('/app/', '/testbed/'))]
            elif re.search(r'\bsed\s+-n|\bcat\b|\bhead\b', c):
                ctx['readers'].add(os.path.basename(p))
            return {'run_code'}, [p], [], []
        new = (p in new_files or any(p.endswith('/' + n) for n in new_files)) and p not in seen_files
        return {'create_file' if new else 'edit'}, [p], [], []
    if name in ('Task', 'Agent'):
        return {'subagent'}, [], [], []
    if name in ('TodoWrite', 'TaskCreate', 'TaskUpdate'):
        return {'plan'}, [], [], []
    if name == 'Bash':
        return classify_bash(inp.get('command', '') or '', new_files, seen_files, ctx, 0, cwd)
    return {'other'}, [], [], []


def primary(types):
    for t in PRIMARY_ORDER:
        if t in types:
            return t
    return 'other'


# ---------------------------------------------------------------- imports: does file text import the needed file?
def py_module_names(g):
    parts = g[:-3].split('/') if g.endswith('.py') else None
    if not parts:
        return []
    if parts[-1] == '__init__':
        parts = parts[:-1]
    names = set()
    for s in range(len(parts)):
        if parts[s] in ('src', 'lib') and s == 0:
            continue
        names.add('.'.join(parts[s:]))
    return [n for n in names if n]


def imports_file(reader_path, text, g, lang):
    """True if `text` (the content of a file at reader_path) has an import statement that names the module of g."""
    if not text:
        return False
    text = re.sub(r'^\s*\d+(?:\u2192|\t|:|-)', '', text, flags=re.M)   # HotCRP round-1 fix: Read tool / grep -n / cat -n prefixes
    rdir = os.path.dirname(reader_path.replace('\\', '/'))
    gd, gb = os.path.dirname(g), os.path.basename(g)
    stem = re.sub(r'\.(py|go|ts|tsx|js|jsx|mjs|cjs|rs)$', '', gb)
    if g.endswith('.py'):
        full = g[:-3].replace('/', '.')
        if full.endswith('.__init__'):
            full = full[:-9]
        mods = [m for m in py_module_names(g)]
        # absolute imports with at least the last two module components (or the top-level module itself)
        tail2 = '.'.join(full.split('.')[-2:]) if full.count('.') >= 1 else full
        for m in re.finditer(r'^\s*(?:from\s+([\w.]+)\s+import\s+([^\n#]+)|import\s+([\w., ]+))', text, re.M):
            frm, names, imp = m.group(1), m.group(2), m.group(3)
            cands = []
            if frm:
                if frm.startswith('.'):
                    lvl = len(frm) - len(frm.lstrip('.'))
                    base = rdir.split('/')
                    base = base[:len(base) - (lvl - 1)] if lvl > 1 else base
                    rest = frm.lstrip('.')
                    absmod = '.'.join([x for x in base if x] + ([rest] if rest else []))
                    cands.append(absmod)
                    cands += [absmod + '.' + n.strip().split(' ')[0] for n in re.sub(r'[()\\]', ' ', names).split(',') if n.strip()]
                else:
                    cands.append(frm)
                    cands += [frm + '.' + n.strip().split(' ')[0] for n in re.sub(r'[()\\]', ' ', names).split(',') if n.strip()]
            if imp:
                cands += [x.strip().split(' ')[0] for x in imp.split(',')]
            for c in cands:
                for mname in mods:
                    if '.' in mname or mname == full:
                        if c == mname or c.endswith('.' + mname) or (mname.endswith('.' + c) is False and c == tail2):
                            if len(mname.split('.')) >= 2 or c == mname:
                                return True
        return False
    if g.endswith('.go'):
        if not gd:
            return False
        for m in re.finditer(r'"([\w.\-/]+)"', text):
            s = m.group(1)
            if s.endswith('/' + gd) or s == gd:
                return True
        return False
    if re.search(r'\.(ts|tsx|js|jsx|mjs|cjs)$', g):
        for m in re.finditer(r'(?:from\s+|require\(\s*|import\(\s*|import\s+)[\'"]([^\'"]+)[\'"]', text):
            s = m.group(1)
            if s.startswith('.'):
                res = os.path.normpath(os.path.join(rdir, s)).replace('\\', '/')
                cand = re.sub(r'\.(ts|tsx|js|jsx|mjs|cjs)$', '', res)
                gno = re.sub(r'\.(ts|tsx|js|jsx|mjs|cjs)$', '', g)
                if cand.endswith(gno) or (gno.endswith('/index') and cand.endswith(gno[:-6])):
                    return True
            else:
                gno = re.sub(r'\.(ts|tsx|js|jsx|mjs|cjs)$', '', g)
                tail = '/'.join(gno.split('/')[-2:])
                if s.endswith(tail) or (gno.endswith('/index') and s.endswith('/'.join(gno.split('/')[-3:-1]))):
                    return True
        return False
    if g.endswith('.rs'):
        if stem in ('mod', 'lib', 'main'):
            stem = os.path.basename(gd)
        if re.search(rf'^\s*(?:pub(?:\([\w:]+\))?\s+)?mod\s+{re.escape(stem)}\s*;', text, re.M) and \
                (rdir.endswith(gd) or os.path.dirname(gd) == rdir or gd == rdir):
            return True
        if re.search(rf'\buse\s+(?:crate|super|self)?(?:::\w+)*::{re.escape(stem)}\b', text):
            return True
        return False
    return False


# ---------------------------------------------------------------- surfacing: did a result show the path?
def path_in_text(g, out, cwd_rel=''):
    if not out:
        return False
    if re.search(r'(^|[^\w.-])' + re.escape(g) + r'($|[^\w-])', out, re.M):
        return True
    if cwd_rel and g.startswith(cwd_rel.rstrip('/') + '/'):
        rel = g[len(cwd_rel.rstrip('/')) + 1:]
        if re.search(r'(^|[\s./:"\'])' + re.escape(rel) + r'($|[^\w-])', out, re.M):
            return True
    return False


def _norm_dir(d):
    d = d.rstrip('/')
    d = re.sub(r'^(\./|/work/|/app/|/testbed/|/repo/|/workspace/|/src/app/)', '', d + '/').rstrip('/') if d not in ('.', '', '/work') else ''
    return d.lstrip('/')


def listing_shows(g, out, listed_dirs, recursive):
    """A listing result shows g if its basename is an entry and a listed directory is g's folder
    (or an ancestor of it, for recursive listings: ls -R, tree, find).
    HotCRP round-1 fixes: when `ls` lists several folders it prints a "folder:" heading before each one's entries; an
    entry then counts only under the heading of g's own folder. A folder glob (ls app/*/) matches g's folder by fnmatch."""
    gb, gd = os.path.basename(g), os.path.dirname(g)
    ent = re.compile(r'(^|[\s/│├└─`|])' + re.escape(gb) + r'(\s|$|\*|@)', re.M)
    if not ent.search(out):
        return False
    heads = list(re.finditer(r'^([\w./*-]+):\s*$', out, re.M))
    if heads:
        for i, h in enumerate(heads):
            hd = _norm_dir(h.group(1))
            sect = out[h.end(): heads[i + 1].start() if i + 1 < len(heads) else len(out)]
            if ent.search(sect) and (hd == gd or (hd and gd.endswith('/' + hd)) or (hd == '' and gd == '')):
                return True
        out = out[:heads[0].start()]
        if not ent.search(out):
            return False
    for d in listed_dirs or ['.']:
        d = _norm_dir(d)
        if '*' in d:
            if fnmatch.fnmatch(gd, d) or (recursive and fnmatch.fnmatch(gd, d + '/*')):
                return True
            continue
        if d == gd or (d and gd.endswith('/' + d)) or (d and d.endswith('/' + gd)):
            return True
        if recursive and (d == '' or gd.startswith(d + '/') or ('/' + d + '/') in ('/' + gd + '/')):
            return True
    return False
    for d in listed_dirs or ['.']:
        d = d.rstrip('/')
        d = re.sub(r'^(\./|/work/|/app/|/testbed/|/repo/|/workspace/|/src/app/)', '', d + '/').rstrip('/') if d not in ('.', '') else ''
        if d.startswith('/'):
            d = d.lstrip('/')
        if '*' in d and (fnmatch.fnmatch(gd, d.rstrip('/*') if d.endswith('/*') and not recursive else d) or fnmatch.fnmatch(gd, d.rstrip('/'))):
            return True       # HotCRP: a glob of folders (ls app/*/)
        if d == gd or (d and gd.endswith('/' + d)) or (d and d.endswith('/' + gd)):
            return True
        if recursive and (d == '' or gd.startswith(d + '/') or ('/' + d + '/') in ('/' + gd + '/')):
            return True
    return False




READ_CMDS = {'cat', 'head', 'tail', 'sed', 'awk', 'nl', 'less', 'more', 'bat', 'view'}


def reads_file(name, inp, g, cwd_rel=''):
    """Does this call READ file g (a read command whose argument is g), not just name it? (round-2 fix for first_read_seq)"""
    if name in ('Read', 'View', 'str_replace_based_edit_tool') or (name == 'Edit' and False):
        p = (inp.get('file_path') or inp.get('path') or '')
        return p.endswith('/' + g) or p == g or (bool(cwd_rel) and p == g[len(cwd_rel) + 1:])
    if name != 'Bash':
        return False
    body, _ = strip_heredocs(inp.get('command', '') or '')
    gb = os.path.basename(g)
    tail2 = '/'.join(g.split('/')[-2:])
    for seg, _p in split_segments(body):
        argv = argv_of(seg)
        if not argv or os.path.basename(argv[0]) not in READ_CMDS:
            continue
        if argv[0] == 'sed' and not any(a.startswith('-n') for a in argv[1:]) and '-i' in argv:
            continue
        for a in argv[1:]:
            a = a.strip('\'"')
            if a.startswith('-'):
                continue
            if a == g or a.endswith('/' + g) or a.endswith('/' + tail2) or a == tail2 or \
                    (a == gb and (cwd_rel == os.path.dirname(g))) or (cwd_rel and a == g[len(cwd_rel) + 1:]):
                return True
    return False
