"""Did the agent have what it needed in its context, and how much was noise?  (CAFE(S): efficiency)

One row per run (132), first attempt (round 0), main agent, up to its first "done" message
(the same cut as the published analysis).

Needed set  = production files changed by the benchmark's reference (gold) patch, using the published
              production filter (xb_extract.prod: no tests, docs, config or data). Files the reference patch
              CREATES are reported but left out of coverage: they did not exist for the agent to read.
Read        = a Read call on the file, or a Bash read command (cat/head/tail/sed -n/...) naming it
              (xb_extract.categorize 'read' + touched_paths).
Edited      = files in the agent's round-0 diff (rounds/r00/diff.patch) plus files targeted by Edit/Write calls.

Measures
  coverage_pre_edit   share of needed (pre-existing) files read before the agent's first edit
  coverage_round0     the same, by the end of round 0
  seen_pre_edit       looser: needed files whose path or content appeared before the first edit in any way
                      (read, a search-hit line, or named in a command)
  relevance_all       share of all tool-output characters in round 0 that came from needed files
                      (reads attributed to the file read; search-hit lines to the file each line names;
                      everything else -- tests, builds, listings, errors -- counts as non-file output)
  relevance_files     the same, counting only file content (reads + search hits) in the denominator
  wasted_reads        files read that were never edited and are not needed (upper bound: reading an
                      API to understand it is not waste, but cannot be told apart here)
  rereads_unchanged   reads of a file the agent had already read and had not edited since
  rereads_after_edit  reads of a file after the agent edited it (checking its own change)
Characters stand in for tokens (about 4 characters per token).

The gold patches are NOT in the public repo. This script reads them from the local analysis folders,
as analysis/xbench/xb_extract.py does, and writes only per-run counts and shares (no file names, no
patch content) to CAFE/context_coverage.csv. Run inside WSL from the repo root:
    python3 CAFE/context_coverage.py
"""
import csv, json, re
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parent.parent
HOME = Path.home()
SBP_GOLD = HOME / 'features/SWE-bench_Pro-os/helper_code/sweap_eval_full_v2.jsonl'
FB_GOLD = HOME / 'features/xb_analysis/fb_gold'
DS_TASKS = HOME / 'features/SWE-Feat/deepswe/harness/tasks'

# Reuse the published definitions: production filter, call categories, paths a call touches.
src = (ROOT / 'analysis/xbench/xb_extract.py').read_text(encoding='utf-8')
ns = {'re': re, 'json': json, 'os': __import__('os')}
exec(src[src.index('TEST_RE = '):src.index('def shape(')], ns)                      # TEST_RE, NONCODE, prod
exec(src[src.index('# ---------------- transcript parsing'):src.index('def match_gold')], ns)
prod, categorize, touched_paths, result_text = ns['prod'], ns['categorize'], ns['touched_paths'], ns['result_text']

DIFF_FILE = re.compile(r'^diff --git a/(\S+) b/(\S+)')
HIT = re.compile(r'^(?:\./)?([\w@.+-]+(?:/[\w@.+-]+)*\.[A-Za-z0-9]+)[:-]')   # "path:line:..." or "path-line-..."
LONE_PATH = re.compile(r'^(?:\./)?([\w@.+-]+(?:/[\w@.+-]+)+\.[A-Za-z0-9]+)\s*$')  # grep -l / find output


def patch_files(text):
    """{path: is_new} for every file in a unified diff."""
    files, cur = {}, None
    for line in text.splitlines():
        m = DIFF_FILE.match(line)
        if m:
            cur = m.group(2)
            files[cur] = False
        elif cur and line.startswith('--- /dev/null'):
            files[cur] = True
    return files


def load_gold():
    sbp = {}
    for line in open(SBP_GOLD, encoding='utf-8'):
        j = json.loads(line)
        sbp[j['instance_id']] = j['patch']
    return sbp


def gold_patch(r, sbp):
    if r['bench'] == 'swebench_pro':
        iid = r['instance_id']
        return sbp.get(iid) or sbp.get('instance_' + iid) or sbp.get(iid.replace('instance_', '', 1)) or ''
    if r['bench'] == 'featurebench':
        p = FB_GOLD / f"{r['instance_id']}.patch"
        return p.read_text(encoding='utf-8', errors='replace') if p.exists() else ''
    p = DS_TASKS / r['task'] / 'gold.patch'
    return p.read_text(encoding='utf-8', errors='replace') if p.exists() else ''


def norm(p, cwd):
    p = p.strip().strip('"\'')
    for pre in (cwd.rstrip('/') + '/', '/testbed/', '/app/', '/workspace/', '/repo/', './'):
        if pre != '/' and p.startswith(pre):
            p = p[len(pre):]
    return p.lstrip('/')


def same(seen, ref):
    """A path the agent used matches a repo-relative reference path (the published match_gold rule)."""
    return seen == ref or seen.endswith('/' + ref)


def analyse(transcript, needed_old, needed_new, diff_files):
    cwd, calls, results = '/testbed', [], {}
    for line in open(transcript, encoding='utf-8', errors='replace'):
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get('type') == 'system' and e.get('subtype') == 'init':
            cwd = e.get('cwd') or cwd
        if e.get('type') == 'result':
            break
        msg = e.get('message')
        c = msg.get('content') if isinstance(msg, dict) else None
        if not isinstance(c, list):
            continue
        for b in c:
            if not isinstance(b, dict):
                continue
            if e.get('type') == 'user' and b.get('type') == 'tool_result':
                results[b.get('tool_use_id')] = result_text(b.get('content'))
            elif e.get('type') == 'assistant' and not e.get('parent_tool_use_id') and b.get('type') == 'tool_use':
                name, inp = b.get('name'), b.get('input') or {}
                cats, cmd = categorize(name, inp)
                paths = [norm(p, cwd) for p in touched_paths(name, inp, cmd)]
                calls.append((b.get('id'), name, cats, paths))

    def is_needed(p):
        return any(same(p, g) for g in needed_old + needed_new)

    first_edit = next((i for i, c in enumerate(calls) if 'edit' in c[2]), len(calls))
    read_at = defaultdict(list)                 # file -> call indices where it was read
    seen_at = defaultdict(list)                 # file -> call indices where its path or content appeared (read, search hit, named)
    edit_at = defaultdict(list)                 # file -> call indices where it was edited
    ch_needed = ch_files = ch_all = 0
    for i, (cid, name, cats, paths) in enumerate(calls):
        out = results.get(cid, '')
        ch_all += len(out)
        for p in paths:
            seen_at[p].append(i)
        if 'edit' in cats:
            targets = paths if name in ('Edit', 'MultiEdit', 'Write', 'NotebookEdit') else [p for p in paths if p]
            for p in targets:
                edit_at[p].append(i)
        if 'read' in cats and paths:
            for p in set(paths):
                read_at[p].append(i)
            share = len(out) / len(set(paths))
            ch_files += len(out)
            ch_needed += share * sum(1 for p in set(paths) if is_needed(p))
        elif 'search' in cats and out:
            for line in out.splitlines():
                m = HIT.match(line) or LONE_PATH.match(line)
                if m:
                    p = norm(m.group(1), cwd)
                    seen_at[p].append(i)
                    ch_files += len(line) + 1
                    if is_needed(p):
                        ch_needed += len(line) + 1

    def read_before(g, limit, where=None):
        return any(same(p, g) and min(ix) < limit for p, ix in (where or read_at).items())

    n_old = len(needed_old)
    cov_pre = sum(read_before(g, first_edit) for g in needed_old)
    cov_all = sum(read_before(g, len(calls)) for g in needed_old)
    seen_pre = sum(read_before(g, first_edit, seen_at) for g in needed_old)
    edited = set(edit_at) | set(diff_files)
    wasted = [p for p in read_at if not any(same(p, e) for e in edited) and not is_needed(p)]
    re_unch = re_after = 0
    for p, ix in read_at.items():
        eds = [j for e, js in edit_at.items() if same(p, e) for j in js]
        for k in range(1, len(ix)):
            if any(ix[k - 1] < j < ix[k] for j in eds) or any(j < ix[k] for j in eds):
                re_after += 1
            else:
                re_unch += 1
    return dict(
        tool_calls=len(calls), calls_before_first_edit=first_edit,
        needed_files=n_old, needed_new_files=len(needed_new),
        coverage_pre_edit=round(cov_pre / n_old, 3) if n_old else '',
        coverage_round0=round(cov_all / n_old, 3) if n_old else '',
        needed_read_pre_edit=cov_pre, needed_read_round0=cov_all,
        seen_pre_edit=round(seen_pre / n_old, 3) if n_old else "",
        output_chars_all=ch_all, output_chars_files=round(ch_files), output_chars_needed=round(ch_needed),
        relevance_all=round(ch_needed / ch_all, 3) if ch_all else '',
        relevance_files=round(ch_needed / ch_files, 3) if ch_files else '',
        files_read=len(read_at), wasted_reads=len(wasted),
        wasted_share=round(len(wasted) / len(read_at), 3) if read_at else '',
        rereads_unchanged=re_unch, rereads_after_edit=re_after)


sbp = load_gold()
rows, missing = [], []
for r in csv.DictReader(open(ROOT / 'analysis/traces/runs.csv', encoding='utf-8')):
    gp = gold_patch(r, sbp)
    if not gp:
        missing.append(r['run'])
        continue
    g = {p: new for p, new in patch_files(gp).items() if prod(p)}
    r0 = ROOT / r['run_dir'] / 'rounds' / 'r00'
    diff = (r0 / 'diff.patch').read_text(encoding='utf-8', errors='replace') if (r0 / 'diff.patch').exists() else ''
    row = dict(bench=r['bench'], run=r['run'], task=r['task'], lang=r['lang'],
               r0_pass=int(r['r0_accept'] == 'PASS'), a_lines=r['a_lines'], a_dirs=r['a_dirs'], g_files=r['g_files'])
    row.update(analyse(r0 / 'transcript.jsonl', [p for p, n in g.items() if not n], [p for p, n in g.items() if n],
                       list(patch_files(diff))))
    rows.append(row)

out = Path(__file__).resolve().parent / 'context_coverage.csv'
with open(out, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print(f'{out.name}: {len(rows)} runs; no gold patch for {len(missing)}: {missing[:5]}')
