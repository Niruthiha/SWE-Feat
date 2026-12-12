#!/usr/bin/env python3
"""Part B: measured navigation. Builds three tables from the round-0 transcripts of the 132 runs.

  events.csv          one row per tool call in round 0 (main thread and subagents, all segments)
  needed_found.csv    one row per needed existing file (752, from analysis/regression/files_needed.csv):
                      how the agent first came across it
  run_navigation.csv  one row per run: navigation measures

Standard library only. Run from the repo root:  python3 analysis/navigation/build_navigation.py
Column meanings and every rule are in analysis/navigation/README.md and DECISIONS.md.

Main rules (details in DECISIONS.md):
  * Span. Per-run measures use main-thread calls up to the agent's first "done" (first `result` event), the span
    of the published tool_calls. events.csv also lists subagent calls and calls after the first "done", flagged.
  * First edit. The published definition (categorize() in analysis/xbench/xb_extract.py, run unchanged); the
    script asserts that it reproduces calls_pre_edit of all 132 runs.
  * "Opened" a needed file = the published first touch (touched_paths()/match_gold() in xb_extract.py): the first
    main-thread call whose input names the file (Read/Edit/Write path, or the path in a shell command). The script
    asserts that this reproduces `status` (pre_edit/late/never) of files_needed.csv for every file.
  * Types: one primary type per call plus 0/1 flags for every type the call contains (precedence in PRIMARY_ORDER).
  * Tokens returned: result characters / 4 (no tokenizer for this model is available offline; ~4 characters per
    token is the usual rule for English and code). Reasoning tokens: the thinking token count the transcript's
    `result` event reports (output_tokens_details.thinking_tokens), not an estimate; see DECISIONS.md.
"""
import csv
import json
import os
import re
import shlex
from collections import Counter, defaultdict

OUTDIR = 'analysis/navigation'
CHARS_PER_TOKEN = 4

_src = open('analysis/xbench/xb_extract.py', encoding='utf-8').read()
_ns = {}
exec(_src[:_src.index('def behaviour(')], _ns)
load_events, first_round, categorize = _ns['load_events'], _ns['first_round'], _ns['categorize']
touched_paths, match_gold, result_text_pub = _ns['touched_paths'], _ns['match_gold'], _ns['result_text']
TEST_RE, prod = _ns['TEST_RE'], _ns['prod']
TEST_BASH, PROBE_BASH = _ns['TEST_BASH'], _ns['PROBE_BASH']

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
    a = re.sub(r'(\\\(|\(|\\\(\)|\.\*|\\w\*|\\w\+|:|\\?\{|\[)\s*$', '', a)   # trailing "(" ".*" "{" etc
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
        elif DOC_RE.search(p):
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
REPO_LIT = re.compile(r"['\"]([\w.-]+(?:/[\w.-]+)*\.(?:py|go|ts|tsx|js|jsx|mjs|cjs|rs|md|rst|txt|json|toml|cfg|ya?ml|html|css|scss|pot|jinja|1))['\"]")
TOOLCHAIN_QUERY = re.compile(r'^(go\s+(env|list|version|mod\s+(download|graph|why))|cargo\s+(metadata|tree|--version)|npm\s+(ls|view|config)|pip3?\s+(show|list|download|--version)|python3?\s+(--version|-V)|node\s+(--version|-v))\b')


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


def classify_bash(cmd, new_files, seen_files, ctx=None, depth=0):
    """Return (set of types, targets, patterns, symbol-strict flags) for one Bash command.
    ctx (per run) remembers scratch scripts that write files or read files, and shell functions, so that later
    `python /tmp/fill.py repo/file.py` counts as an edit and `bash /tmp/show.sh file 1 40` as a read."""
    ctx = ctx if ctx is not None else {'writers': {}, 'readers': set()}
    types, targets, patterns, sym_strict = set(), [], [], []
    body_cmd, bodies = strip_heredocs(cmd)
    body_all = '\n'.join(bodies)
    body_cmd = expand_vars(body_cmd)
    # shell functions defined in this command: name() { ... }
    funcs = {}
    for m in re.finditer(r'(\w+)\s*\(\)\s*\{([^}]*)\}', body_cmd):
        b = m.group(2)
        funcs[m.group(1)] = 'read' if re.search(r'\bsed\s+-n|\bcat\b|\bhead\b|\bawk\b', b) else \
            ('write' if re.search(r'sed\s+-i|open\(', b) else 'run')
    body_cmd = re.sub(r'(\w+)\s*\(\)\s*\{[^}]*\}', ' ', body_cmd)
    # command substitutions $(...) and `...` are commands too
    if depth < 2:
        for sub in re.findall(r'\$\(([^()]*)\)', body_cmd) + re.findall(r'`([^`]*)`', body_cmd):
            if sub.strip():
                t2, tg2, p2, s2 = classify_bash(sub, new_files, seen_files, ctx, depth + 1)
                types |= t2 - {'other', 'run_code'}; targets += tg2; patterns += p2; sym_strict += s2
    body_cmd = re.sub(r'\$\(([^()]*)\)', ' X ', body_cmd)
    segs = split_segments(body_cmd)
    # give each segment that opens a heredoc its own body (bodies come in order)
    seg_body, bi = {}, 0
    for k0, (sg, _) in enumerate(segs):
        if HEREDOC.search(sg) and bi < len(bodies):
            seg_body[k0] = bodies[bi]; bi += 1
    in_scratch = False      # after `cd /tmp/...` relative paths are scratch paths
    for k, (seg, piped) in enumerate(segs):
        argv = argv_of(seg)
        if not argv:
            continue
        c0 = os.path.basename(argv[0])
        if argv[0] == 'cd':
            d = argv[1] if len(argv) > 1 else ''
            in_scratch = outside_repo(d) or (in_scratch and not d.startswith('/'))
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
                types.add('create_file' if (w in new_files or os.path.basename(w) in new_files) and w not in seen_files else 'edit')
                targets.append(w)
        if c0 in funcs:
            args = clean_targets(argv[1:])
            if funcs[c0] == 'read' and args:
                types |= read_types(args, True); targets += args
            elif funcs[c0] == 'write' and args:
                types.add('edit'); targets += args
            else:
                types.add('run_code')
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
            if argv[0] != 'find' or any(x in argv for x in ('-name', '-iname', '-path', '-ipath', '-regex', '-iregex', '-wholename')):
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
            if all(re.search(r'\.(output|log|out)$|/tasks/', p) for p in ps):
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
                if files and all(re.search(r'\.(output|log|out)$|/tasks/', p) for p in files):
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


def classify_call(name, inp, new_files, seen_files, ctx=None):
    """Types, targets, patterns for one tool call."""
    ctx = ctx if ctx is not None else {'writers': {}, 'readers': set()}
    if name == 'Read':
        p = inp.get('file_path', '')
        if re.search(r'\.(output|log|out)$|/tasks/', p):
            return {'other'}, [p], [], []
        return read_types([p], bool(inp.get('offset') or inp.get('limit'))), [p], [], []
    if name == 'Grep':
        cls, st = classify_pattern(inp.get('pattern'))
        return {'search_' + (cls or 'text'), '_multisearch'}, [inp.get('path', '')] if inp.get('path') else [], [inp.get('pattern', '')], [st]
    if name == 'Glob':
        return {'find_files'}, [inp.get('path', '')] if inp.get('path') else [], [inp.get('pattern', '')], []
    if name == 'LS':
        return {'list_dir'}, [inp.get('path', '')], [], []
    if name in ('Edit', 'MultiEdit', 'NotebookEdit'):
        return {'edit'}, [inp.get('file_path') or inp.get('notebook_path') or ''], [], []
    if name == 'Write':
        p = inp.get('file_path', '')
        if outside_repo(p):
            c = inp.get('content', '') or ''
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
        return classify_bash(inp.get('command', '') or '', new_files, seen_files, ctx)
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


def listing_shows(g, out, listed_dirs, recursive):
    """A listing result shows g if its basename is an entry and a listed directory is g's folder
    (or an ancestor of it, for recursive listings: ls -R, tree, find)."""
    gb, gd = os.path.basename(g), os.path.dirname(g)
    if not re.search(r'(^|[\s/│├└─`|])' + re.escape(gb) + r'(\s|$|\*|@)', out, re.M):
        return False
    for d in listed_dirs or ['.']:
        d = d.rstrip('/')
        d = re.sub(r'^(\./|/app/|/testbed/|/repo/|/workspace/|/src/app/)', '', d + '/').rstrip('/') if d not in ('.', '') else ''
        if d.startswith('/'):
            d = d.lstrip('/')
        if d == gd or (d and gd.endswith('/' + d)) or (d and d.endswith('/' + gd)):
            return True
        if recursive and (d == '' or gd.startswith(d + '/') or ('/' + d + '/') in ('/' + gd + '/')):
            return True
    return False


# ---------------------------------------------------------------- main
def r00_new_files(run_dir):
    new = set()
    try:
        txt = open(os.path.join(run_dir, 'rounds', 'r00', 'diff.patch'), encoding='utf-8', errors='replace').read()
    except OSError:
        return new, set()
    changed, cur = set(), None
    for l in txt.splitlines():
        m = re.match(r'diff --git a/(\S+) b/(\S+)', l)
        if m:
            cur = m.group(2); changed.add(cur)
        elif l.startswith('new file mode') and cur:
            new.add(cur)
    return new, changed


def main():
    runs = list(csv.DictReader(open('analysis/traces/runs.csv', encoding='utf-8')))
    R132 = {r['run']: r for r in csv.DictReader(open('analysis/regression/runs_132.csv', encoding='utf-8'))}
    tc = {r['tool_use_id']: r for r in csv.DictReader(open('analysis/traces/tool_calls.csv', encoding='utf-8')) if r['round'] == '0'}
    rounds = {r['run']: r for r in csv.DictReader(open('analysis/traces/rounds.csv', encoding='utf-8')) if r['round'] == '0'}
    need = defaultdict(list)
    for r in csv.DictReader(open('analysis/regression/files_needed.csv', encoding='utf-8')):
        need[r['run']].append(r)

    ev_rows, nf_rows, run_rows = [], [], []
    mism_status = []
    for r in runs:
        k, d, bench = r['run'], r['run_dir'], r['bench']
        prompt = open(os.path.join(d, 'rounds', 'r00', 'prompt.txt'), encoding='utf-8', errors='replace').read()
        ev_all = load_events(os.path.join(d, 'rounds', 'r00', 'transcript.jsonl'))
        new_files, r0_changed = r00_new_files(d)
        root = next((e.get('cwd') for e in ev_all if e.get('type') == 'system' and e.get('subtype') == 'init'), '/app') or '/app'
        r0_prod = {p for p in r0_changed if prod(p)}
        res, res_err = {}, {}
        for e in ev_all:
            if e.get('type') == 'user':
                for c in (e.get('message', {}).get('content') or []):
                    if isinstance(c, dict) and c.get('type') == 'tool_result':
                        res[c.get('tool_use_id')] = result_text_pub(c.get('content'))
                        res_err[c.get('tool_use_id')] = int(bool(c.get('is_error')))
        # ordered calls over the whole r00 file
        calls, seg, thinking, out_tok, text_chars = [], 0, 0, 0, 0
        for e in ev_all:
            if e.get('type') == 'result':
                seg += 1
                u = e.get('usage') or {}
                thinking += ((u.get('output_tokens_details') or {}).get('thinking_tokens') or 0)
                out_tok += u.get('output_tokens') or 0
                continue
            if e.get('type') != 'assistant':
                continue
            sub = bool(e.get('parent_tool_use_id'))
            for c in e.get('message', {}).get('content', []) or []:
                if not isinstance(c, dict):
                    continue
                if c.get('type') == 'text' and not sub and seg == 0:
                    text_chars += len(c.get('text', ''))
                if c.get('type') == 'tool_use':
                    calls.append(dict(id=c.get('id'), name=c.get('name'), inp=c.get('input') or {}, sub=sub, after=int(seg > 0)))
        main = [c for c in calls if not c['sub'] and not c['after']]
        for i, c in enumerate(main):
            c['mseq'] = i + 1
            c['pub_cats'], c['pub_cmd'] = categorize(c['name'], c['inp'])
        fe = next((i for i, c in enumerate(main) if 'edit' in c['pub_cats']), len(main))
        assert fe == int(R132[k]['calls_pre_edit']), (k, fe, R132[k]['calls_pre_edit'])

        # classify every call
        seen_files = set()
        ctx = {'writers': {}, 'readers': set()}
        for c in calls:
            types, targets, pats, ss = classify_call(c['name'], c['inp'], new_files, seen_files, ctx)
            c['multisearch'] = '_multisearch' in types
            types = types - {'_multisearch'}
            targets = clean_targets(targets) if c['name'] == 'Bash' else targets
            if c['name'] == 'Bash' and not types - {'other'} and 'edit' in categorize('Bash', c['inp'])[0]:
                types = {'edit'}
            c['types'], c['targets'], c['patterns'], c['sym_strict'] = types, targets, pats, ss
            c['ptype'] = primary(types)
            for t in targets:
                seen_files.add(t)
            c['out'] = res.get(c['id'], '')
            c['err'] = res_err.get(c['id'], 0)
            m = re.match(r'\s*cd\s+([^\s;&|]+)', c['inp'].get('command', '') or '') if c['name'] == 'Bash' else None
            c['cwd'] = m.group(1) if m else ''
        # gold-existing set for this run: needed files + the first-edited file when it is in the reference change
        nrows = need.get(k, [])
        needed = [x['file'] for x in nrows]
        # published first touch (analysis/xbench/places_distance/build_locdist.py transcript_info(), same logic):
        # touched_paths() of each main call, relative paths resolved against the shell's cd, matched to needed files
        cwd = ''
        for c in main:
            ps = [p.replace('\\', '/') for p in touched_paths(c['name'], c['inp'], c['pub_cmd'])]
            if c['name'] == 'Bash' and c['pub_cmd']:
                here = cwd
                for d0 in re.findall(r'(?:^|[;&|(]\s*|\n\s*)cd\s+([^\s;&|)]+)', c['pub_cmd']):
                    d0 = d0.strip('"\'')
                    here = d0 if d0.startswith('/') else os.path.normpath(os.path.join(here or '/', d0))
                ps = [p if p.startswith('/') else os.path.normpath(os.path.join(here, p)) if here else p for p in ps]
                cwd = here
            c['touched'] = ps
            c['shell_cwd'] = cwd
        ft = {}
        cand = sorted(set(needed) | r0_changed)
        seed = None
        for c in main:
            for p in c['touched']:
                for g in match_gold(p, needed):
                    ft.setdefault(g, c['mseq'] - 1)
                if seed is None and 'edit' in c['pub_cats']:
                    m = match_gold(p, cand)
                    if m:
                        seed = max(m, key=len)
        gold_exist = set(needed)
        seed_in_gold = int(nrows[0]['seed_in_gold']) if nrows else None
        # files opened (read-type) by each main call, normalised to repo-relative where possible
        read_calls = []
        opened_files_before = []   # list of (mseq0, path)
        for c in main:
            if c['types'] & {'read_whole', 'read_part', 'read_doc', 'read_test'}:
                read_calls.append(c)
            for p in c['touched'] + c['targets']:
                opened_files_before.append((c['mseq'] - 1, p))

        # ---- how each needed file was found
        lang = r['lang']
        for x in nrows:
            g = x['file']
            t = ft.get(g)
            status = 'never' if t is None else ('pre_edit' if t < fe else 'late')
            if status != x['status']:
                mism_status.append((k, g, status, x['status']))
            label, ev_seq, ev_type = None, '', ''
            if g in prompt or ('/'.join(g.split('/')[-2:]) in prompt and g.count('/') >= 1):
                label = 'named_in_prompt'
            limit = t if t is not None else len(main)
            if label is None:
                for c in main[:limit]:
                    out, ty = c['out'], c['types']
                    hit_imp = False
                    if ty & {'read_whole', 'read_part', 'read_test', 'read_doc'} and c['targets']:
                        hit_imp = any(imports_file(tp, out, g, lang) for tp in c['targets'][:1]) or \
                            (len(c['targets']) > 1 and imports_file(c['targets'][0], out, g, lang))
                    rel_cwd = os.path.relpath(c['shell_cwd'], root) if c.get('shell_cwd', '').startswith(root) else ''
                    rel_cwd = '' if rel_cwd == '.' else rel_cwd
                    hit_path = path_in_text(g, out, rel_cwd) if out else False
                    if not hit_path and ty & {'list_dir', 'find_files'}:
                        rec = c['name'] == 'Glob' or 'find_files' in ty or bool(re.search(r'\bls\s+-\w*R|\btree\b|\bfind\b|\bdu\b', c['inp'].get('command', '') or ''))
                        dirs = c['targets'] if c['targets'] else ([rel_cwd] if rel_cwd else ['.'])
                        dirs = [x if x.startswith('/') or not rel_cwd else os.path.normpath(os.path.join(rel_cwd, x)) for x in dirs]
                        hit_path = listing_shows(g, out, dirs, rec)
                    if not (hit_path or hit_imp):
                        continue
                    ev_seq, ev_type = c['mseq'], c['ptype']
                    if 'search_symbol' in ty and hit_path and c['multisearch']:
                        label = 'symbol_search'
                    elif 'search_text' in ty and hit_path and c['multisearch']:
                        label = 'text_search'
                    elif 'find_files' in ty and hit_path:
                        label = 'filename_search'
                    elif 'list_dir' in ty and hit_path:
                        label = 'directory_listing'
                    elif ty & {'run_tests', 'run_code'} or (c['err'] and hit_path and not ty & {'read_whole', 'read_part', 'read_test', 'read_doc'}):
                        label = 'test_or_error_output'
                    elif hit_imp:
                        label = 'import_from_read_file'
                    elif ty & {'read_whole', 'read_part', 'read_test', 'read_doc'}:
                        label = 'named_in_read_file'
                    elif 'subagent' in ty:
                        label = 'subagent_report'
                    elif 'git_history' in ty or 'review_changes' in ty:
                        label = 'git_output'
                    else:
                        label = 'other_output'
                    break
            same_dir_before = 0
            if t is not None:
                gd = os.path.dirname(g)
                same_dir_before = int(any(i0 < t and os.path.dirname(p.replace('\\', '/')).endswith(gd) and gd and
                                          not p.replace('\\', '/').endswith(g) for i0, p in opened_files_before))
            if label is None:
                if t is None:
                    label = 'never_opened'
                elif same_dir_before:
                    label = 'same_folder_as_open_file'
                else:
                    label = 'named_without_prior_sighting'
            # first call naming the file under this script's own parser (expands $f loops, F=path, shell functions,
            # scratch-script arguments): a check on the published touch, which does not expand variables
            alt = next((c['mseq'] for c in main if any(match_gold(t.replace('/app/', '').replace('/testbed/', ''), [g])
                                                       for t in c['targets'] if t)), None)
            sighted_label = ''
            if t is None and label != 'named_in_prompt':
                sighted_label, label = (label if label != 'never_opened' else ''), 'never_opened'
            nf_rows.append(dict(bench=bench, run=k, file=g, status=status, missed=x['missed'], found_label=label,
                                never_opened_but_shown_by=sighted_label,
                                found_event_seq=ev_seq, found_event_type=ev_type,
                                first_open_seq='' if t is None else t + 1,
                                first_named_expanded_seq='' if alt is None else alt,
                                calls_to_open='' if t is None else t + 1,
                                result_tokens_to_open='' if t is None else round(sum(len(c['out']) for c in main[:t]) / CHARS_PER_TOKEN),
                                calls_sighting_to_open='' if (t is None or not ev_seq) else t + 1 - ev_seq,
                                same_dir_open_before=same_dir_before,
                                no_import_path=x['no_import_path'], imp_hops=x['imp_hops'], dir_dist=x['dir_dist'],
                                same_dir=x['same_dir'], lines=x['lines'], sym_cue=x['sym_cue'], repo=R132[k]['repo'], lang=lang))

        # ---- events rows
        tok_by_group, tok_in_by_group = Counter(), Counter()
        for i, c in enumerate(calls):
            t = tc.get(c['id'], {})
            hits = sorted({g for p in touched_paths(c['name'], c['inp'], categorize(c['name'], c['inp'])[1]) for g in match_gold(p, needed)})
            row = dict(bench=bench, run=k, order=i + 1, main_seq=c.get('mseq', ''), agent='subagent' if c['sub'] else 'main',
                       after_first_done=c['after'], t_call=t.get('t_call', ''), tool=c['name'], type=c['ptype'],
                       before_first_edit=int(c.get('mseq', 10 ** 9) - 1 < fe) if not c['sub'] and not c['after'] else '',
                       targets=';'.join(dict.fromkeys(x for x in c['targets'] if x))[:400],
                       pattern=' || '.join(p or '' for p in c['patterns'])[:200],
                       symbol_strict=max(c['sym_strict']) if c['sym_strict'] else '',
                       command=(c['inp'].get('command', '') or '')[:300].replace('\n', '\\n') if c['name'] == 'Bash' else '',
                       result_chars=len(c['out']), result_tokens_est=round(len(c['out']) / CHARS_PER_TOKEN),
                       input_chars=len(json.dumps(c['inp'], ensure_ascii=False)), is_error=c['err'],
                       needed_files_named=';'.join(hits))
            for ty in TYPES:
                row['f_' + ty] = int(ty in c['types'])
            ev_rows.append(row)
            if not c['sub'] and not c['after']:
                tok_by_group[GROUP[c['ptype']]] += len(c['out']) / CHARS_PER_TOKEN
                tok_in_by_group[GROUP[c['ptype']]] += row['input_chars'] / CHARS_PER_TOKEN

        # ---- per-run measures (main thread, up to first done)
        pre = main[:fe]
        tcount = Counter(c['ptype'] for c in main)
        tpre = Counter(c['ptype'] for c in pre)
        fpre = Counter(t for c in pre for t in c['types'])      # calls that CONTAIN each type (flags)
        fall = Counter(t for c in main for t in c['types'])
        def norm(p):
            p = p.replace('\\', '/')
            return re.sub(r'^(\./|/app/|/testbed/|/repo/|/workspace/)', '', p)
        files_read_pre = []
        for c in pre:
            if c['types'] & {'read_whole', 'read_part', 'read_doc', 'read_test'}:
                files_read_pre += [norm(p) for p in c['targets'] if p]
        dist_pre = list(dict.fromkeys(files_read_pre))
        def in_set(p, S):
            return any(p == s or p.endswith('/' + s) or s.endswith('/' + p) for s in S)
        gold_set = set(needed) | ({norm(seed)} if seed and seed_in_gold == 1 else set())
        prec_gold = sum(in_set(p, gold_set) for p in dist_pre) / len(dist_pre) if dist_pre and gold_set else None
        prec_own = sum(in_set(p, r0_prod) for p in dist_pre) / len(dist_pre) if dist_pre and r0_prod else None
        # reads per file over the whole span
        read_targets = []
        for c in main:
            if c['types'] & {'read_whole', 'read_part', 'read_doc', 'read_test'}:
                read_targets += list(dict.fromkeys(norm(p) for p in c['targets'] if p))
        rc = Counter(read_targets)
        rereads = sum(v - 1 for v in rc.values())
        # first needed (reference) file opened: needed files or the seed when it is in the reference change
        first_need = min([v for v in ft.values()] + ([fe] if seed_in_gold == 1 and fe < len(main) else []), default=None)
        # jump-to-definition chains
        chains, sym_follow, n_sym = 0, 0, 0
        for i, c in enumerate(main):
            if 'search_symbol' not in c['types'] or not c['patterns']:
                continue
            n_sym += 1
            idents = set(re.findall(r'[A-Za-z_][\w]{2,}', ' '.join(c['patterns']))) - {'def', 'class', 'func', 'function', 'type', 'const', 'struct', 'interface', 'let', 'var', 'impl', 'enum', 'trait', 'export', 'async', 'pub'}
            hit_files = set(re.findall(r'([\w./-]+\.(?:py|go|ts|tsx|js|jsx|mjs|rs|php|rb|java))', c['out']))
            hit_files = {norm(h) for h in hit_files}
            opened = None
            for j in range(i + 1, min(i + 4, len(main))):
                cj = main[j]
                if cj['types'] & {'read_whole', 'read_part', 'read_test'} and any(in_set(norm(p), hit_files) for p in cj['targets'] if p):
                    opened = j; break
            if opened is None:
                continue
            sym_follow += 1
            for j in range(opened + 1, min(opened + 6, len(main))):
                cj = main[j]
                if cj['types'] & {'search_symbol', 'search_text'} and any(idn in ' '.join(cj['patterns']) for idn in idents) and \
                        not set(cj['targets']) <= set(main[opened]['targets']):
                    chains += 1; break
        nr = Counter(x['found_label'] for x in nf_rows if x['run'] == k)
        rd = rounds.get(k, {})
        rr = R132[k]
        row = dict(bench=bench, run=k, repo=R132[k]['repo'], lang=r['lang'], r0_pass=rr['r0_pass'], localized=rr['localized'],
                   a0_dos_dir=rr['a0_dos_dir'], a0_dirs=rr['a0_dirs'], a0_units=rr['a0_units'], a0_lines=rr['a0_lines'],
                   cost_r0=rr['cost_r0'], tool_calls=rr['tool_calls'], prompt_chars=rr['prompt_chars'],
                   calls=len(main), calls_pre_edit=fe, made_edit=int(fe < len(main)),
                   **{'n_' + t: tcount[t] for t in TYPES},
                   **{'pre_' + t: tpre[t] for t in TYPES},
                   **{'calls_with_' + t: fall[t] for t in TYPES},
                   **{'pre_calls_with_' + t: fpre[t] for t in TYPES},
                   pre_calls_with_any_read=sum(1 for c in pre if c['types'] & {'read_whole', 'read_part', 'read_doc', 'read_test'}),
                   pre_calls_with_any_search=sum(1 for c in pre if c['types'] & {'search_symbol', 'search_text', 'find_files'}),
                   n_search_pre=tpre['search_symbol'] + tpre['search_text'] + tpre['find_files'],
                   n_read_pre=tpre['read_whole'] + tpre['read_part'] + tpre['read_doc'] + tpre['read_test'],
                   share_symbol_of_search=round(fall['search_symbol'] / (fall['search_symbol'] + fall['search_text']), 3) if fall['search_symbol'] + fall['search_text'] else '',
                   share_part_of_code_reads=round(fall['read_part'] / (fall['read_part'] + fall['read_whole']), 3) if fall['read_part'] + fall['read_whole'] else '',
                   files_read_pre=len(dist_pre),
                   precision_gold=round(prec_gold, 3) if prec_gold is not None else '',
                   precision_own=round(prec_own, 3) if prec_own is not None else '',
                   needed_n=len(needed), coverage_pre_edit=round(sum(1 for g in needed if g in ft and ft[g] < fe) / len(needed), 3) if needed else '',
                   calls_to_first_ref_file='' if first_need is None else first_need + 1,
                   tokens_to_first_ref_file='' if first_need is None else round(sum(len(c['out']) for c in main[:first_need]) / CHARS_PER_TOKEN),
                   rereads=rereads, reread_share=round(rereads / len(read_targets), 3) if read_targets else '',
                   doc_reads_pre=tpre['read_doc'], test_reads_pre=tpre['read_test'],
                   sym_searches=n_sym, sym_search_then_open=sym_follow, def_chains=chains,
                   **{'found_' + lb: nr[lb] for lb in FOUND_LABELS},
                   tok_result_reading=round(tok_by_group['reading']), tok_result_searching=round(tok_by_group['searching']),
                   tok_result_running=round(tok_by_group['running']), tok_result_editing=round(tok_by_group['editing']),
                   tok_result_git=round(tok_by_group['git']), tok_result_other=round(tok_by_group['other'] + tok_by_group['subagent']),
                   tok_input_editing=round(tok_in_by_group['editing']), tok_input_running=round(tok_in_by_group['running']),
                   tok_input_other=round(sum(v for g2, v in tok_in_by_group.items() if g2 not in ('editing', 'running'))),
                   tok_visible_text=round(text_chars / CHARS_PER_TOKEN),
                   thinking_tokens_reported=thinking, output_tokens_reported=out_tok,
                   thinking_est_by_subtraction=round(out_tok - (text_chars + sum(tok_in_by_group.values()) * CHARS_PER_TOKEN) / CHARS_PER_TOKEN),
                   r0_input_tokens_total=int(rd.get('input_tokens') or 0) + int(rd.get('cache_read_tokens') or 0) + int(rd.get('cache_write_tokens') or 0))
        run_rows.append(row)

    def write(name, rows):
        with open(os.path.join(OUTDIR, name), 'w', encoding='utf-8', newline='') as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader(); w.writerows(rows)
        print('wrote', name, len(rows))
    write('events.csv', ev_rows)
    write('needed_found.csv', nf_rows)
    write('run_navigation.csv', run_rows)
    print('status mismatches vs files_needed.csv:', len(mism_status), mism_status[:5])
    assert not mism_status, mism_status[:5]


FOUND_LABELS = ['named_in_prompt', 'symbol_search', 'text_search', 'filename_search', 'directory_listing', 'import_from_read_file',
                'named_in_read_file', 'same_folder_as_open_file', 'test_or_error_output', 'git_output', 'subagent_report',
                'other_output', 'named_without_prior_sighting', 'never_opened']

if __name__ == '__main__':
    main()
