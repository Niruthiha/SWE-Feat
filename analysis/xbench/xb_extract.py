#!/usr/bin/env python3
"""xb_extract.py -- one row per agent run, SWE-bench Pro (61) + FeatureBench (21) + DeepSWE (50), identical definitions.

TASK SIDE (reference/gold patch, production code only = not test, not docs/config/data):
  g_files, g_dirs, g_lines (added+removed non-blank lines), g_dos_dir (1-HHI of lines over dirs), g_units (DeepSWE only:
  package units from deepswe_units.tsv), g_lang (dominant extension)
AGENT SIDE, final diff (same filter): a_files, a_dirs, a_lines, a_dos_dir, a_in_gold (agent files also in gold), a_extra
OUTCOMES: r0_pass (passed the first attempt), final_pass, rounds, cost_usd, wall_s
  SWE-Pro/FB: taken from analysis/cells.csv (the published table); DeepSWE: rounds.tsv/manifest (csstree capped at 20 rounds)
BEHAVIOUR (round 0 transcript only = first unaided attempt; main thread, subagent calls counted separately):
  tool categories: read, read_partial, search, list, edit, test_run, probe_build, git, other_bash, subagent, todo
  exploration before the first edit: calls_pre_edit, share_pre_edit, searches_pre_edit, files_read_pre_edit
  search_share = search / (search + read)          (grep-driven vs reading-driven navigation)
  gold_found_pre_edit / gold_found_by_end: share of gold files the agent opened (Read/view/cat) or edited
  nav_*: for each gold file, where its path was FIRST seen before the agent first touched it:
     prompt | search (in a search call's output) | following_code (in a file-read output) | listing (ls/tree/find output)
     | tests (test-run output) | other (any other tool output) | unseen_touched (touched without having seen the path:
     recall/guess) | not_found (never touched) -> shares over gold files
  edit_switch_rate: share of consecutive edits that move to a different file (interleaved vs file-by-file editing)
  test_before_edit: ran tests before the first edit
"""
import csv, json, os, re, sys, glob
from collections import Counter, defaultdict
from pathlib import Path

WIN = Path('/mnt/c/Users/$USER/SWE-Feat'); DS = Path.home() / 'features/SWE-Feat/deepswe/harness'
OUT = Path.home() / 'features/xb_analysis'

TEST_RE = re.compile(r'(^|/)(tests?|testing|__tests__|spec|specs|testdata|test_data|fixtures?|__fixtures__|e2e|benchmarks?)/'
                     r'|(^|/)test_[^/]*\.py$|_test\.(py|go)$|\.(test|spec)\.[cm]?[jt]sx?$|(^|/)conftest\.py$|_tests?\.rs$')
NONCODE = re.compile(r'\.(md|mdx|rst|txt|json|lock|snap|ya?ml|toml|cfg|ini|csv|svg|png|html?|css|scss|map)$|(^|/)docs?/|CHANGELOG|LICENSE')
# Production files whose NAME matches a test pattern. Audit 2026-11-30: of 82 diff files excluded by a filename rule alone
# (agent round-0 diffs and gold patches, all 132 runs), only this one is production code (mobly is a test framework;
# base_test.py defines BaseTestClass). The other 81 are real test files.
PROD_OVERRIDE = {'mobly/base_test.py'}
def prod(p): return p in PROD_OVERRIDE or (not TEST_RE.search(p) and not NONCODE.search(p))

def shape(patch_text):
    per = Counter(); cur = None
    for l in patch_text.splitlines():
        if l.startswith('diff --git'):
            m = re.match(r'diff --git a/(\S+) b/(\S+)', l); cur = m.group(2) if m else None
            if cur and not prod(cur): cur = None
        elif cur and l[:1] in '+-' and not l.startswith(('+++', '---')) and l[1:].strip():
            per[cur] += 1
        elif cur and l.startswith('rename to '):
            pass
    dirs = Counter()
    for f, n in per.items(): dirs[os.path.dirname(f)] += n
    tot = sum(per.values())
    return per, dict(files=len(per), dirs=len(dirs), lines=tot,
                     dos_dir=round(1 - sum((n / tot) ** 2 for n in dirs.values()), 3) if tot else 0.0,
                     focus=round(max(per.values()) / tot, 3) if tot else 1.0)

EXT_LANG = {'py': 'python', 'go': 'go', 'ts': 'ts', 'tsx': 'ts', 'js': 'js', 'jsx': 'js', 'mjs': 'js', 'cjs': 'js', 'rs': 'rust'}
def lang_of(per):
    c = Counter()
    for f, n in per.items(): c[EXT_LANG.get(f.rsplit('.', 1)[-1], 'other')] += n
    return c.most_common(1)[0][0] if c else 'other'

# ---------------- transcript parsing ----------------
SEARCH_BASH = re.compile(r'(^|[\s;&|(`])(grep|egrep|rg|ag|ack|fd|git\s+grep|git\s+ls-files|find)\b')
LIST_BASH = re.compile(r'(^|[\s;&|(`])(ls|tree|du)\b')
READ_BASH = re.compile(r'(^|[\s;&|(`])(cat|head|tail|less|more|bat|nl|sed\s+-n|awk\s+.NR)\b')
EDIT_BASH = re.compile(r'sed\s+-i|perl\s+-\w*i|\bpatch\b\s+-p|git\s+apply|>\s*[\w./-]+\.(py|go|ts|tsx|js|jsx|mjs|rs)\b|tee\s+[\w./-]+\.(py|go|ts|js|rs)|open\([^)]*[\'"]w[\'"]')
TEST_BASH = re.compile(r'\b(pytest|py\.test|tox|nox|unittest|go\s+test|cargo\s+(test|nextest)|jest|vitest|mocha|ava|deno\s+test|bun\s+test'
                       r'|(npm|pnpm|yarn)\s+(run\s+)?test|npx\s+(jest|vitest|mocha)|node\s+--test|make\s+test|\./run_tests|run_script\.sh|uvu|tap\b)')
PROBE_BASH = re.compile(r'\b(python3?\s+-c|python3?\s+[\w./-]+\.py|node\s+-e|node\s+[\w./-]+\.m?js|go\s+(build|vet|run)|cargo\s+(build|check|run|clippy)|tsc\b|npx\s+tsc|deno\s+(check|run)|mypy|ruff|eslint|gofmt)')
GIT_BASH = re.compile(r'\bgit\s+(diff|log|show|blame|status|stash)')

def load_events(path):
    ev = []
    for l in open(path, errors='replace'):
        l = l.strip()
        if not l: continue
        try: ev.append(json.loads(l))
        except Exception: pass
    return ev

def first_round(ev):
    out = []
    for e in ev:
        out.append(e)
        if e.get('type') == 'result': break
    return out

def result_text(c):
    if isinstance(c, str): return c
    if isinstance(c, list): return '\n'.join(x.get('text', '') for x in c if isinstance(x, dict))
    return ''

def categorize(name, inp):
    cats = set(); cmd = ''
    if name == 'Read':
        cats.add('read');  (inp.get('offset') or inp.get('limit')) and cats.add('read_partial')
    elif name in ('Grep', 'Glob'): cats.add('search')
    elif name == 'LS': cats.add('list')
    elif name in ('Edit', 'MultiEdit', 'Write', 'NotebookEdit'): cats.add('edit')
    elif name in ('Task', 'Agent'): cats.add('subagent')
    elif name == 'TodoWrite': cats.add('todo')
    elif name == 'Bash':
        cmd = inp.get('command', '') or ''
        if TEST_BASH.search(cmd): cats.add('test_run')
        if EDIT_BASH.search(cmd): cats.add('edit')
        if SEARCH_BASH.search(cmd): cats.add('search')
        if LIST_BASH.search(cmd): cats.add('list')
        if READ_BASH.search(cmd) and not cats & {'edit'}: cats.add('read')
        if PROBE_BASH.search(cmd) and 'test_run' not in cats: cats.add('probe_build')
        if GIT_BASH.search(cmd): cats.add('git')
        if not cats: cats.add('other_bash')
    else: cats.add('other')
    return cats, cmd

def touched_paths(name, inp, cmd):
    """paths the call opens or edits (used for 'touched'). Read/Edit/Write file_path; Bash cat/sed/edit targets."""
    ps = []
    for k in ('file_path', 'path', 'notebook_path'):
        if name in ('Read', 'Edit', 'MultiEdit', 'Write', 'NotebookEdit') and inp.get(k): ps.append(inp[k])
    if name == 'Bash' and cmd:
        ps += re.findall(r'[\w./-]+\.(?:py|go|ts|tsx|js|jsx|mjs|cjs|rs)\b', cmd)
    return ps

def match_gold(path, gold):
    path = path.replace('\\', '/')
    return [g for g in gold if path == g or path.endswith('/' + g) or path.endswith(g) and len(path) - len(g) <= 2]

def behaviour(ev, gold, prompt):
    ev = first_round(ev)
    calls = []                   # (idx, name, inp, cats, cmd, result_text)
    res = {}
    for e in ev:
        if e.get('type') == 'user':
            for c in (e.get('message', {}).get('content') or []):
                if isinstance(c, dict) and c.get('type') == 'tool_result': res[c.get('tool_use_id')] = result_text(c.get('content'))
    sub = 0
    for e in ev:
        if e.get('type') != 'assistant': continue
        if e.get('parent_tool_use_id'): sub += sum(1 for c in e['message'].get('content', []) if isinstance(c, dict) and c.get('type') == 'tool_use'); continue
        for c in e.get('message', {}).get('content', []) or []:
            if isinstance(c, dict) and c.get('type') == 'tool_use':
                inp = c.get('input') or {}; cats, cmd = categorize(c.get('name'), inp)
                calls.append((len(calls), c.get('name'), inp, cats, cmd, res.get(c.get('id'), '')))
    n = len(calls); cnt = Counter()
    for c in calls:
        for k in c[3]: cnt[k] += 1
    fe = next((c[0] for c in calls if 'edit' in c[3]), n)
    pre = calls[:fe]
    files_read = set(); files_read_pre = set(); edit_seq = []
    for c in calls:
        tp = touched_paths(c[1], c[2], c[4])
        if 'read' in c[3]:
            for p in tp: files_read.add(p); c[0] < fe and files_read_pre.add(p)
        if 'edit' in c[3] and c[1] in ('Edit', 'MultiEdit', 'Write'):
            edit_seq.append(c[2].get('file_path', ''))
    sw = sum(1 for a, b in zip(edit_seq, edit_seq[1:]) if a != b)
    # gold localisation
    first_touch = {}
    for c in calls:
        for p in touched_paths(c[1], c[2], c[4]):
            for g in match_gold(p, gold):
                first_touch.setdefault(g, c[0])
    nav = Counter(); found_pre = 0
    for g in gold:
        if g not in first_touch: nav['not_found'] += 1; continue
        t = first_touch[g]; found_pre += t < fe
        src = None
        if g in prompt or ('/' in g and os.path.basename(g) in prompt and len(os.path.basename(g)) > 6): src = 'prompt'
        else:
            base = os.path.basename(g)
            for c in calls[:t]:
                out = c[5] or ''
                hit = g in out or (('list' in c[3]) and base in out and os.path.basename(os.path.dirname(g)) in (c[4] + json.dumps(c[2])))
                if not hit: continue
                cs = c[3]
                src = ('search' if 'search' in cs else 'listing' if 'list' in cs else 'tests' if 'test_run' in cs
                       else 'following_code' if 'read' in cs else 'other')
                break
        nav[src or 'unseen_touched'] += 1
    G = len(gold) or 1
    d = dict(tool_calls=n, subagent_calls=sub,
             **{f'n_{k}': cnt[k] for k in ('read', 'read_partial', 'search', 'list', 'edit', 'test_run', 'probe_build', 'git', 'other_bash', 'subagent', 'todo')},
             files_read=len(files_read), calls_pre_edit=fe, share_pre_edit=round(fe / n, 3) if n else 0,
             searches_pre_edit=sum('search' in c[3] for c in pre), files_read_pre_edit=len(files_read_pre),
             search_share=round(cnt['search'] / (cnt['search'] + cnt['read']), 3) if cnt['search'] + cnt['read'] else 0,
             edit_switch_rate=round(sw / (len(edit_seq) - 1), 3) if len(edit_seq) > 1 else 0,
             test_before_edit=int(any('test_run' in c[3] for c in pre)),
             gold_found_pre_edit=round(found_pre / G, 3), gold_found_by_end=round(len(first_touch) / G, 3))
    for k in ('prompt', 'search', 'following_code', 'listing', 'tests', 'other', 'unseen_touched', 'not_found'):
        d['nav_' + k] = round(nav[k] / G, 3)
    return d

# ---------------- benchmark adapters ----------------
def r0_effort(run_id, bench):
    base = {'swebench_pro': WIN / 'swebench-pro/runs', 'featurebench': WIN / 'featurebench/runs', 'deepswe': DS / 'runs'}[bench]
    p = base / run_id / 'rounds.tsv'
    try:
        L = [x.split('\t') for x in p.read_text().splitlines()]; h, row = L[0], L[1]
        cu = next(k for k in ('cum_usd', 'usd', 'cost_usd', 'cum_cost') if k in h)
        wk = next((k for k in ('wall_ms', 'wall') if k in h), None)
        return dict(cost_r0=float(row[h.index(cu)]), wall_r0=round(float(row[h.index(wk)]) / 1000, 1) if wk else '')
    except Exception as e:
        return dict(cost_r0='', wall_r0='')

rows = []
cells = {r['cell']: r for r in csv.DictReader(open(WIN / 'analysis/cells.csv'))}
sbp_gold = {}
for l in open(Path.home() / 'features/SWE-bench_Pro-os/helper_code/sweap_eval_full_v2.jsonl'):
    j = json.loads(l); sbp_gold[j['instance_id']] = j['patch']

def add(bench, run_id, task, gold_patch, final_diff, transcript, prompt, out, extra=None):
    gper, gs = shape(gold_patch); aper, as_ = shape(final_diff)
    gold = sorted(gper)
    r = dict(bench=bench, run=run_id, task=task, lang=lang_of(gper),
             g_files=gs['files'], g_dirs=gs['dirs'], g_lines=gs['lines'], g_dos_dir=gs['dos_dir'], g_focus=gs['focus'],
             a_files=as_['files'], a_dirs=as_['dirs'], a_lines=as_['lines'], a_dos_dir=as_['dos_dir'], a_focus=as_['focus'],
             a_in_gold=len(set(aper) & set(gper)), a_extra=len(set(aper) - set(gper)), **out)
    r.update(extra or {})
    r.update(r0_effort(run_id, bench))
    r.update(behaviour(load_events(transcript), gold, prompt))
    rows.append(r)

for b, root in (('swebench_pro', WIN / 'swebench-pro/runs'), ('featurebench', WIN / 'featurebench/runs')):
    for rd in sorted(p for p in root.iterdir() if p.is_dir()):
        c = cells.get(rd.name)
        if not c: print('not in cells.csv:', rd.name, file=sys.stderr); continue
        m = json.load(open(rd / 'metrics.json')); iid = m['instance_id']
        if b == 'swebench_pro': gp = sbp_gold.get(iid) or sbp_gold.get('instance_' + iid) or ''
        else: gp = (OUT / 'fb_gold' / f'{iid}.patch').read_text() if (OUT / 'fb_gold' / f'{iid}.patch').exists() else ''
        if not gp: print('no gold', b, iid, file=sys.stderr); continue
        tr = rd / 'attempt1.transcript.jsonl' if (rd / 'attempt1.transcript.jsonl').exists() else rd / 'transcript.jsonl'
        out = dict(r0_pass=int(c['r0_pass'] in ('1', 'True', 'true', 'PASS')), final_pass=int(c['accept_final'] in ('1', 'PASS', 'True', 'true')),
                   rounds=int(c['rounds']), cost_usd=float(c['cost_usd']), wall_s=float(c['wall_s']))
        # the prompt the agent actually received: SWE-Pro task.md == prompt.txt (verified byte-identical); FeatureBench task.md is the
        # ORIGINAL dataset statement (interface descriptions with paths) -- the agent got the goal-only rewrite prompt_goalrw.txt
        if b == 'featurebench':
            pr = next(p for p in (WIN / 'featurebench/tasks').iterdir() if p.name == iid) / 'prompt_goalrw.txt'
        else:
            pr = rd / 'task.md'
        add(b, rd.name, c['task'], gp, (rd / 'diff.patch').read_text(errors='replace'), tr, pr.read_text(errors='replace'), out)

units = {l.split('\t')[0]: l.rstrip('\n').split('\t') for l in open(DS / '../lists/deepswe_units.tsv')}
uh = units.pop('task') if 'task' in units else None
for st in ('pilot-state.tsv', 'full-state.tsv'):
    for l in open(DS / 'runs' / st):
        f = l.rstrip('\n').split('\t')
        if len(f) < 3 or not f[1].startswith('cell_exit') or not f[2]: continue
        t, rd = f[0], Path(f[2])
        if not rd.is_absolute(): rd = DS / rd
        rt = [x.split('\t') for x in (rd / 'rounds.tsv').read_text().splitlines()]; h, rt = rt[0], rt[1:]
        if 'stopped_by_user' in f[1]: rt = [x for x in rt if int(x[0]) <= 19]
        last = dict(zip(h, rt[-1])); first = dict(zip(h, rt[0]))
        auth = (rd / 'auth.txt').read_text().strip() if (rd / 'auth.txt').exists() else 'subscription'
        out = dict(r0_pass=int(first['accept'] == 'PASS'), final_pass=int(last['accept'] == 'PASS'), rounds=len(rt),
                   cost_usd=float(last['cum_usd']), wall_s=round(sum(int(x[h.index('wall_ms')]) for x in rt) / 1000, 1))
        lr = rd / 'rounds' / f'r{int(rt[-1][0]):02d}'
        extra = dict(final_pass_committed=int(last.get('accept_committed', last['accept']) == 'PASS'), auth=auth,
                     phase='pilot' if st.startswith('pilot') else 'main',
                     g_units=int(dict(zip(uh, units[t]))['n_units']) if uh and t in units and 'n_units' in uh else '')
        add('deepswe', rd.name, t, (DS / 'tasks' / t / 'gold.patch').read_text(errors='replace'),
            (lr / 'diff.patch').read_text(errors='replace'), rd / 'rounds/r00/transcript.jsonl',
            (DS / 'tasks' / t / 'prompt.txt').read_text(errors='replace'), out, extra)

keys = []
for r in rows:
    for k in r:
        if k not in keys: keys.append(k)
with open(OUT / 'xb_runs.csv', 'w', newline='') as fo:
    w = csv.DictWriter(fo, keys); w.writeheader(); [w.writerow(r) for r in rows]
print('rows', Counter(r['bench'] for r in rows))
