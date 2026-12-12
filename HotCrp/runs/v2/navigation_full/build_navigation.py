#!/usr/bin/env python3
"""Part B for the HotCRP runs: measured navigation. Builds three tables from the step transcripts.

  events.csv            one row per tool call (all 444 steps; main thread; calls after the first "done" flagged)
  needed_found.csv      one row per needed file (a file that existed before the step and that the step changed):
                        how the agent first came across it, how it located it last before opening it, location measures
  step_navigation.csv   one row per step: navigation, compaction, effort and pass/fail measures

Adapted from analysis/navigation/build_navigation.py (classifier in navlib.py). Run in WSL from the repo root:
    python3 HotCrp/runs/v2/navigation_full/build_navigation.py
Needs steps.csv (steps.py). Standard library only. Column meanings: README.md; every rule: DECISIONS.md.

Main rules:
  * Span: main-thread calls up to the agent's first "done" (first `result` event); checked against measures.json
    tool_calls (the script prints any step that disagrees).
  * First edit: the first call that writes a file in the repository (my classifier's `edit` or `create_file` type with
    a repository target). There is no published definition for HotCRP; runs/navigation.py uses a cruder rule
    (first word of the command); both are compared in stats.
  * Needed files: code files (runs/navigation.py's CODE extensions) present in the snapshot before the step (step k-1's
    code_snapshot.tar; for step 101 of the plain designs, the base design's step 100) whose content differs in the
    step's own snapshot. New files are excluded. Defined from the agent's own change.
  * First-edited file (seed): the repository file the first-edit call writes (a changed or new file where possible).
  * "Opened" = the benchmark's published touch: the first main-thread call whose input names the file, relative paths
    resolved against the shell's current folder (starting at /work).
  * Location (per needed file, relative to the seed): same folder, folder steps, undirected Python import hops (cap 6;
    none within 6 = no_import_path) over the union of the import edges in the before and after snapshots, sym_cue
    (the prompt names a specific identifier defined in the file; the benchmark rule), file size in lines.
"""
import ast
import csv
import difflib
import io
import os
import re
import sys
import tarfile
from collections import Counter, defaultdict, deque

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import navlib as N  # noqa: E402

D = 'HotCrp/runs/v2/navigation_full'
ROOT = '/work'
CPT = N.CHARS_PER_TOKEN
READS = {'read_whole', 'read_part', 'read_doc', 'read_test'}
SEARCHES = {'search_symbol', 'search_text', 'find_files'}

# ---------------------------------------------------------------- snapshots
_SNAP = {}


def snapshot(step_dir):
    """{relative path: text} of the code files in a step's code_snapshot.tar (cached)."""
    if not step_dir:
        return {}
    if step_dir in _SNAP:
        return _SNAP[step_dir]
    out = {}
    with tarfile.open(os.path.join(step_dir, 'code_snapshot.tar')) as t:
        for m in t.getmembers():
            nm = m.name[2:] if m.name.startswith('./') else m.name
            if m.isfile() and nm.endswith(N.CODE_EXT) and not nm.startswith(('.venv/', 'venv/')) and '/__pycache__/' not in nm:
                out[nm] = t.extractfile(m).read().decode('utf-8', errors='replace')
    if len(_SNAP) > 6:
        _SNAP.pop(next(iter(_SNAP)))
    _SNAP[step_dir] = out
    return out


_NAMES = {}


def snapshot_names(step_dir):
    """All file paths in a snapshot (not only code files)."""
    if not step_dir:
        return set()
    if step_dir not in _NAMES:
        with tarfile.open(os.path.join(step_dir, 'code_snapshot.tar')) as t:
            _NAMES[step_dir] = {(m.name[2:] if m.name.startswith('./') else m.name) for m in t.getmembers() if m.isfile()}
    return _NAMES[step_dir]


SELF_LOG = re.compile(r'^(/agent-home|~)/\.claude/|^/agent-home/')


# ---------------------------------------------------------------- import graph (from analysis/xbench/places_distance/build_locdist.py)
def py_specs(text):
    out = []
    try:
        for node in ast.walk(ast.parse(text)):
            if isinstance(node, ast.Import):
                out += [(0, a.name, []) for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                out.append((node.level or 0, node.module or '', [a.name for a in node.names]))
        return out
    except Exception:
        pass
    for l in text.splitlines():
        m = re.match(r'^\s*from\s+(\.*[\w.]*)\s+import\s+\(?([\w\s,*]+)', l)
        if m:
            mod = m.group(1); lev = len(mod) - len(mod.lstrip('.'))
            out.append((lev, mod.lstrip('.'), [x.strip().split(' ')[0] for x in m.group(2).split(',') if x.strip()]))
            continue
        m = re.match(r'^\s*import\s+([\w.]+(?:\s*,\s*[\w.]+)*)', l)
        if m:
            out += [(0, x.strip(), []) for x in m.group(1).split(',')]
    return out


def modmap(files):
    mod = {}
    for p in files:
        parts = p[:-3].split('/')
        if parts[-1] == '__init__':
            parts = parts[:-1]
        if parts:
            mod['.'.join(parts)] = p
    return mod


def resolve_py(mod, f, specs):
    pkg = '.'.join(f.split('/')[:-1])
    out = set()
    for lev, m, names in specs:
        bm = m
        if lev:
            up = pkg.split('.')[:max(0, len(pkg.split('.')) - lev + 1)] if pkg else []
            bm = '.'.join([x for x in up if x] + ([m] if m else []))
        for nm in [bm] + [bm + '.' + a for a in names if a != '*']:
            while nm and nm not in mod:
                nm = nm.rsplit('.', 1)[0] if '.' in nm else ''
            if nm and mod[nm] != f:
                out.add(mod[nm])
    return out


def import_adj(*snaps):
    """Undirected adjacency over the Python files of all given snapshots (union of their import edges)."""
    adj = defaultdict(set)
    for snap in snaps:
        files = [p for p in snap if p.endswith('.py')]
        mod = modmap(files)
        for f in files:
            for t in resolve_py(mod, f, py_specs(snap[f])):
                if t != f:
                    adj[f].add(t); adj[t].add(f)
    return adj


def bfs(adj, s, cap=6):
    dist = {s: 0}; dq = deque([s])
    while dq:
        u = dq.popleft()
        if dist[u] >= cap:
            continue
        for v in adj.get(u, ()):
            if v not in dist:
                dist[v] = dist[u] + 1; dq.append(v)
    return dist


def dirdist(a, b):
    da, db = a.split('/')[:-1], b.split('/')[:-1]
    k = 0
    while k < min(len(da), len(db)) and da[k] == db[k]:
        k += 1
    return len(da) - k + len(db) - k


# ---------------------------------------------------------------- symbol cue (analysis/xbench/repos/start_points.py rules)
BT = re.compile(r'`([^`\n]{1,200})`')
IDTOK = re.compile(r'[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*')
STOP = {'self', 'None', 'True', 'False', 'null', 'true', 'false', 'this', 'return', 'import', 'from', 'class', 'def', 'func', 'const'}
DEFRE = [re.compile(r'^\s*(?:async\s+)?(?:def|class)\s+([A-Za-z_]\w*)', re.M), re.compile(r'^([A-Za-z_]\w*)\s*(?::[^=\n]*)?=(?!=)', re.M)]


def code_like(t):
    return ('_' in t.strip('_') or re.search(r'[a-z][A-Z]', t) or re.search(r'[A-Z][a-z]+[A-Z]', t) or '.' in t)


def prompt_ids(text):
    ids = set(); bt = BT.findall(text)
    for span in bt:
        for t in IDTOK.findall(span):
            if len(t) >= 3 and t not in STOP:
                ids.add(t)
    for t in IDTOK.findall(BT.sub(' ', text)):
        if len(t) >= 4 and code_like(t) and not re.fullmatch(r'[a-z]+\.[a-z]{2,4}', t) and t not in STOP:
            ids.add(t)
    out = set()
    for t in ids:
        out.add(t)
        for c in t.split('.'):
            if len(c) >= 3 and c not in STOP and (code_like(c) or t in ''.join(bt)):
                out.add(c)
    return {t.split('.')[-1] for t in out}


def defs_of(text):
    s = set()
    for rx in DEFRE:
        s.update(rx.findall(text))
    return s


# ---------------------------------------------------------------- helpers
def rel(p, cwd=ROOT):
    """Repository-relative path of a token (resolved against cwd), or None if outside /work."""
    p = (p or '').strip().strip('"\'').replace('\\', '/')
    if not p:
        return None
    a = p if p.startswith('/') else os.path.normpath(os.path.join(cwd or ROOT, p))
    if a == ROOT:
        return '.'
    if a.startswith(ROOT + '/'):
        r = a[len(ROOT) + 1:]
        return None if r.startswith(('.venv/', 'venv/')) else r
    return None


def changed_lines(a, b):
    return sum(1 for l in difflib.unified_diff(a.splitlines(), b.splitlines(), lineterm='', n=0)
               if l[:1] in '+-' and not l.startswith(('+++', '---')))


def main():
    steps = list(csv.DictReader(open(os.path.join(D, 'steps.csv'), encoding='utf-8')))
    only = set(sys.argv[1:])
    ev_rows, nf_rows, st_rows, mism = [], [], [], []
    for S in steps:
        if only and S['step'] not in only:
            continue
        d, step = S['dir'], S['step']
        prompt = open(os.path.join(d, 'prompt.txt'), encoding='utf-8', errors='replace').read()
        ev_all = N.load_events(os.path.join(d, 'transcript.jsonl'))
        before, after = snapshot(S['prev_dir']), snapshot(d)
        needed = sorted(f for f in before if f in after and before[f] != after[f])
        new_files = {f for f in after if f not in before}
        deleted = {f for f in before if f not in after}
        before_names = snapshot_names(S['prev_dir'])
        new_names = new_files | {ROOT + '/' + f for f in new_files}
        res, res_err = {}, {}
        for e in ev_all:
            if e.get('type') == 'user':
                for c in (e.get('message', {}).get('content') or []):
                    if isinstance(c, dict) and c.get('type') == 'tool_result':
                        res[c.get('tool_use_id')] = N.result_text_pub(c.get('content'))
                        res_err[c.get('tool_use_id')] = int(bool(c.get('is_error')))
        calls, seg, phase, thinking, out_tok, text_chars, comp_meta = [], 0, 0, 0, 0, 0, []
        for e in ev_all:
            if e.get('type') == 'system' and e.get('subtype') == 'compact_boundary':
                if seg == 0:
                    phase += 1
                    comp_meta.append(((e.get('compact_metadata') or {}).get('pre_tokens'), len([c for c in calls if not c['sub']])))
                continue
            if e.get('type') == 'result':
                seg += 1
                u = e.get('usage') or {}
                if seg == 1:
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
                    calls.append(dict(id=c.get('id'), name=c.get('name'), inp=c.get('input') or {}, sub=sub, after=int(seg > 0),
                                      phase=phase))
        main_ = [c for c in calls if not c['sub'] and not c['after']]
        for i, c in enumerate(main_):
            c['mseq'] = i + 1
        if str(len(main_)) != str(S['tool_calls']):
            mism.append((step, len(main_), S['tool_calls']))
        # classify; track the shell's folder across calls (Claude Code keeps it between Bash calls)
        seen_files, ctx, cwd = set(), {'writers': {}, 'readers': set()}, ROOT
        for c in calls:
            types, targets, pats, ss = N.classify_call(c['name'], c['inp'], new_names, seen_files, ctx, cwd)
            c['multisearch'] = '_multisearch' in types
            types = types - {'_multisearch'}
            targets = N.clean_targets(targets) if c['name'] == 'Bash' else targets
            cmd = c['inp'].get('command', '') or '' if c['name'] == 'Bash' else ''
            here = cwd
            if cmd:
                for d0 in re.findall(r'(?:^|[;&|(]\s*|\n\s*)cd\s+([^\s;&|)]+)', cmd):
                    d0 = d0.strip('"\'')
                    here = d0 if d0.startswith('/') else os.path.normpath(os.path.join(here, d0))
            c['cwd_start'], c['shell_cwd'] = cwd, here
            if not c['sub']:
                cwd = here
            # round-1 hand-check fixes: reads of the agent's own session files and memory folder (/agent-home/.claude/...)
            # are not code or documentation reads; nor is `cat *.md` in the repository, which never has a .md file at the
            # start of a step (the harness deletes notes)
            self_t = [t for t in targets if t and SELF_LOG.match(t)]
            c['self_log'] = int(bool(types & READS) and bool(self_t))
            c['doc_attempt'] = 0
            if c['self_log']:
                other_t = [t for t in targets if t and not SELF_LOG.match(t)]
                if not any(N.DOC_RE.search(t) for t in other_t):
                    types = types - {'read_doc'}
                if not other_t:
                    types = types - READS
                types = types | {'other'}
            if 'read_doc' in types:
                docs = [t for t in targets if t and N.DOC_RE.search(t) and not SELF_LOG.match(t)]
                exist = [t for t in docs if not ('*' in t or '?' in t) and (rel(t, here) in before_names or N.outside_repo(t))]
                if docs and not exist:
                    types = (types - {'read_doc'}) | {'other'}
                    c['doc_attempt'] = 1
            c['types'], c['targets'], c['patterns'], c['sym_strict'] = types, targets, pats, ss
            c['ptype'] = N.primary(types)
            c['rtargets'] = [r for r in (rel(t, c['shell_cwd']) for t in targets) if r]
            for t in targets:
                seen_files.add(t)
            c['out'] = res.get(c['id'], '')
            c['err'] = res_err.get(c['id'], 0)
            ps = [p.replace('\\', '/') for p in N.touched_paths(c['name'], c['inp'], cmd)]
            c['touched'] = [p if p.startswith('/') else os.path.normpath(os.path.join(c['shell_cwd'], p)) for p in ps]
        # first edit: first main call that writes a repository file
        def writes_repo(c):
            if not c['types'] & {'edit', 'create_file'}:
                return False
            if not c['targets']:
                return True
            return any(r and r != '.' for r in c['rtargets'])
        fe = next((i for i, c in enumerate(main_) if writes_repo(c)), len(main_))
        seed = None
        if fe < len(main_):
            cands = [r for r in main_[fe]['rtargets'] if r in after or r in before]
            pref = [r for r in cands if r in needed or r in new_files]
            seed = (pref or cands or [None])[0]
        # published touch -> first opening of each needed file
        ft = {}
        for c in main_:
            for p in c['touched']:
                for g in N.match_gold(p, needed):
                    ft.setdefault(g, c['mseq'] - 1)
        opened_before = []
        for c in main_:
            for p in c['touched']:
                r = rel(p, c['shell_cwd'])
                if r:
                    opened_before.append((c['mseq'] - 1, r))
        # location
        adj = import_adj(before, after)
        dseed = bfs(adj, seed) if seed and seed.endswith('.py') else None
        pids = prompt_ids(prompt)
        defs_by_file = {p: defs_of(t) for p, t in before.items() if p.endswith('.py')}
        dcount = Counter(x for s in defs_by_file.values() for x in s)
        specific = {t for t in pids if 0 < dcount.get(t, 0) <= 3}

        def surfaced(c, g):
            out, ty = c['out'], c['types']
            hit_imp = False
            if ty & READS and c['targets']:
                hit_imp = any(N.imports_file(rel(tp, c['shell_cwd']) or tp, out, g, 'python') for tp in c['targets'][:2])
            rc = rel(c['shell_cwd'], ROOT)
            rc = '' if rc in (None, '.') else rc
            hit_path = N.path_in_text(g, out, rc) if out else False
            if not hit_path and ty & {'list_dir', 'find_files'}:
                rec = c['name'] == 'Glob' or bool(re.search(r'\bls\s+-\w*R|\btree\b|\bfind\b|\bdu\b', c['inp'].get('command', '') or ''))   # grep -r prints full paths (round-2 fix)
                dirs = [rel(x, c['shell_cwd']) or x for x in c['targets']] if c['targets'] else [rc or '.']
                hit_path = N.listing_shows(g, out, dirs, rec)
            if not (hit_path or hit_imp):
                return None
            if 'search_symbol' in ty and hit_path and c['multisearch']:
                return 'symbol_search'
            if 'search_text' in ty and hit_path and c['multisearch']:
                return 'text_search'
            if 'find_files' in ty and hit_path:
                return 'filename_search'
            if 'list_dir' in ty and hit_path:
                return 'directory_listing'
            if ty & {'run_tests', 'run_code'} or (c['err'] and hit_path and not ty & READS):
                return 'test_or_error_output'
            if hit_imp:
                return 'import_from_read_file'
            if ty & READS:
                return 'named_in_read_file'
            if 'subagent' in ty:
                return 'subagent_report'
            if 'git_history' in ty or 'review_changes' in ty:
                return 'git_output'
            return 'other_output'

        n_label = Counter()
        for g in needed:
            t = ft.get(g)
            status = 'never' if t is None else ('pre_edit' if t < fe else 'late')
            label, last_label, ev_seq, ev_type, last_seq = None, None, '', '', ''
            if g in prompt or ('/'.join(g.split('/')[-2:]) in prompt and g.count('/') >= 1):
                label = last_label = 'named_in_prompt'
            limit = t if t is not None else len(main_)
            if label is None:
                for c in main_[:limit]:
                    lb = surfaced(c, g)
                    if lb:
                        label, ev_seq, ev_type = lb, c['mseq'], c['ptype']
                        break
                if label is not None and t is not None:
                    for c in reversed(main_[:limit]):
                        lb = surfaced(c, g)
                        if lb:
                            last_label, last_seq = lb, c['mseq']
                            break
            gd = os.path.dirname(g)
            same_dir_before = int(t is not None and any(i0 < t and os.path.dirname(p) == gd and p != g for i0, p in opened_before))
            if label is None:
                label = 'never_opened' if t is None else ('same_folder_as_open_file' if same_dir_before else 'named_without_prior_sighting')
                last_label = label if t is not None else ''
            shown_by = ''
            if t is None and label != 'named_in_prompt':
                shown_by, label, last_label = (label if label != 'never_opened' else ''), 'never_opened', ''
            alt = next((c['mseq'] for c in main_ if g in c['rtargets']), None)
            fr = next((c['mseq'] for c in main_ if c['types'] & READS and
                       N.reads_file(c['name'], c['inp'], g, (rel(c['shell_cwd'], ROOT) or '').strip('.'))), None)
            is_seed = int(g == seed)
            n_label[label] += int(not is_seed)
            hops = '' if not (dseed is not None and g.endswith('.py')) else dseed.get(g, 7)
            nf_rows.append(dict(
                design=S['design'], phase=S['phase'], k=S['k'], step=step, file=g, is_first_edited=is_seed,
                first_edited_file=seed or '', status=status, missed=int(status != 'pre_edit'), found_label=label,
                found_label_last=last_label or '', never_opened_but_shown_by=shown_by,
                found_event_seq=ev_seq, found_event_type=ev_type, last_sighting_seq=last_seq,
                first_open_seq='' if t is None else t + 1, first_named_expanded_seq='' if alt is None else alt,
                first_read_seq='' if fr is None else fr, read_before_first_edit=int(fr is not None and fr - 1 < fe),
                calls_to_open='' if t is None else t + 1,
                result_tokens_to_open='' if t is None else round(sum(len(c['out']) for c in main_[:t]) / CPT),
                calls_sighting_to_open='' if (t is None or not ev_seq) else t + 1 - ev_seq,
                opened_after_compaction='' if t is None else int(main_[t]['phase'] > 0),
                same_dir_open_before=same_dir_before,
                same_dir='' if not seed else int(os.path.dirname(g) == os.path.dirname(seed)),
                dir_dist='' if not seed else dirdist(seed, g),
                imp_hops='' if hops == '' or hops == 7 else hops,
                no_import_path='' if hops == '' else int(hops == 7),
                sym_cue=int(bool(defs_by_file.get(g, set()) & specific)),
                sym_cue_strict=int(any(code_like(x) for x in defs_by_file.get(g, set()) & specific)),
                sym_cue_ids=';'.join(sorted(defs_by_file.get(g, set()) & specific))[:200],
                file_lines=before[g].count('\n'), lines_changed=changed_lines(before[g], after[g]),
                passed=S['passed'], cost_usd=S['cost_usd']))

        # events rows
        tok_by_group, tok_in_by_group = Counter(), Counter()
        for i, c in enumerate(calls):
            hits = sorted({g for p in c['touched'] for g in N.match_gold(p, needed)})
            row = dict(design=S['design'], phase=S['phase'], k=S['k'], step=step, order=i + 1, main_seq=c.get('mseq', ''),
                       agent='subagent' if c['sub'] else 'main', after_first_done=c['after'], compactions_before=c['phase'],
                       tool=c['name'], type=c['ptype'],
                       before_first_edit=int(c.get('mseq', 10 ** 9) - 1 < fe) if not c['sub'] and not c['after'] else '',
                       targets=';'.join(dict.fromkeys(x for x in c['targets'] if x))[:400],
                       repo_targets=';'.join(dict.fromkeys(c['rtargets']))[:400],
                       pattern=' || '.join(p or '' for p in c['patterns'])[:200],
                       symbol_strict=max(c['sym_strict']) if c['sym_strict'] else '',
                       command=(c['inp'].get('command', '') or '')[:300].replace('\n', '\\n') if c['name'] == 'Bash' else '',
                       result_chars=len(c['out']), result_tokens_est=round(len(c['out']) / CPT),
                       input_chars=len(N.json.dumps(c['inp'], ensure_ascii=False)), is_error=c['err'],
                       needed_files_named=';'.join(hits), self_log_read=c['self_log'], doc_read_attempt=c['doc_attempt'])
            for ty in N.TYPES:
                row['f_' + ty] = int(ty in c['types'])
            ev_rows.append(row)
            if not c['sub'] and not c['after']:
                tok_by_group[N.GROUP[c['ptype']]] += len(c['out']) / CPT
                tok_in_by_group[N.GROUP[c['ptype']]] += row['input_chars'] / CPT

        # per-step measures
        pre = main_[:fe]
        tcount = Counter(c['ptype'] for c in main_)
        tpre = Counter(c['ptype'] for c in pre)
        fpre = Counter(t for c in pre for t in c['types'])
        fall = Counter(t for c in main_ for t in c['types'])
        code_before = set(before)
        dist_pre = list(dict.fromkeys(r for c in pre if c['types'] & READS for r in c['rtargets'] if r in code_before))
        own = set(needed) | new_files
        prec_own = sum(p in own for p in dist_pre) / len(dist_pre) if dist_pre else None
        cov_set = [g for g in needed if g != seed]
        first_need = min([v for v in ft.values()], default=None)
        # reads per file (repository code files), re-reads, and re-reads after a compaction
        read_targets, phase_of_reads = [], defaultdict(set)
        rr_after_comp_calls, rr_after_comp_tok, rr_after_comp_files, reads_after_comp = 0, 0, set(), 0
        for c in main_:
            if c['types'] & READS:
                fs = list(dict.fromkeys(r for r in c['rtargets'] if r in code_before or r in after))
                read_targets += fs
                if c['phase'] > 0 and fs:
                    reads_after_comp += 1
                    earlier = [f for f in fs if any(p < c['phase'] for p in phase_of_reads[f])]
                    if earlier:
                        rr_after_comp_calls += 1
                        rr_after_comp_tok += len(c['out']) / CPT
                        rr_after_comp_files |= set(earlier)
                for f in fs:
                    phase_of_reads[f].add(c['phase'])
        rc = Counter(read_targets)
        rereads = sum(v - 1 for v in rc.values())
        # searches repeated after a compaction (same pattern used in an earlier phase)
        pats_by_phase = defaultdict(set)
        rep_search_after_comp = 0
        for c in main_:
            if c['types'] & SEARCHES and c['patterns']:
                if c['phase'] > 0 and any(p in pats_by_phase[q] for p in c['patterns'] for q in range(c['phase'])):
                    rep_search_after_comp += 1
                for p in c['patterns']:
                    pats_by_phase[c['phase']].add(p)
        first_comp_seq = comp_meta[0][1] if comp_meta else None
        calls_after_comp = sum(1 for c in main_ if c['phase'] > 0)
        # jump-to-definition chains (benchmark rule, DECISIONS.md)
        chains, sym_follow, n_sym = 0, 0, 0
        for i, c in enumerate(main_):
            if 'search_symbol' not in c['types'] or not c['patterns']:
                continue
            n_sym += 1
            idents = set(re.findall(r'[A-Za-z_][\w]{2,}', ' '.join(c['patterns']))) - {'def', 'class', 'func', 'function', 'type', 'const', 'struct', 'interface', 'let', 'var', 'impl', 'enum', 'trait', 'export', 'async', 'pub'}
            hit = {rel(h, c['shell_cwd']) for h in re.findall(r'([\w./-]+\.py)', c['out'])} - {None}
            opened = None
            for j in range(i + 1, min(i + 4, len(main_))):
                cj = main_[j]
                if cj['types'] & {'read_whole', 'read_part', 'read_test'} and set(cj['rtargets']) & hit:
                    opened = j; break
            if opened is None:
                continue
            sym_follow += 1
            for j in range(opened + 1, min(opened + 6, len(main_))):
                cj = main_[j]
                if cj['types'] & {'search_symbol', 'search_text'} and any(idn in ' '.join(cj['patterns']) for idn in idents) and \
                        not set(cj['rtargets']) <= set(main_[opened]['rtargets']):
                    chains += 1; break
        nf_here = [x for x in nf_rows if x['step'] == step and not x['is_first_edited']]
        row = dict(design=S['design'], family=S['family'], phase=S['phase'], k=S['k'], feature=S['feature'], step=step,
                   passed=S['passed'], new_failed=S['new_failed'], regressions=S['regressions'],
                   cost_usd=S['cost_usd'], tool_calls=S['tool_calls'], output_tokens=S['output_tokens'],
                   compactions=S['compactions'], compactions_in_transcript=len(comp_meta), peak_context=S['peak_context'],
                   code_files_before=len(before), code_lines_before=sum(t.count('\n') for t in before.values()),
                   code_tokens_est=S['code_tokens_est'],
                   calls=len(main_), calls_pre_edit=fe, made_edit=int(fe < len(main_)),
                   first_edit_type=main_[fe]['ptype'] if fe < len(main_) else '', first_edited_file=seed or '',
                   first_edited_is_new=int(bool(seed) and seed in new_files),
                   first_existing_file_edited=next((r for c in main_[fe:] if writes_repo(c) for r in c['rtargets'] if r in needed), ''),
                   self_log_reads=sum(c['self_log'] for c in main_), doc_read_attempts=sum(c['doc_attempt'] for c in main_),
                   files_changed=len(needed), files_new=len(new_files), files_deleted=len(deleted),
                   **{'n_' + t: tcount[t] for t in N.TYPES},
                   **{'pre_' + t: tpre[t] for t in N.TYPES},
                   **{'calls_with_' + t: fall[t] for t in N.TYPES},
                   **{'pre_calls_with_' + t: fpre[t] for t in N.TYPES},
                   pre_calls_with_any_read=sum(1 for c in pre if c['types'] & READS),
                   pre_calls_with_any_search=sum(1 for c in pre if c['types'] & SEARCHES),
                   share_symbol_of_search=round(fall['search_symbol'] / (fall['search_symbol'] + fall['search_text']), 3) if fall['search_symbol'] + fall['search_text'] else '',
                   share_part_of_code_reads=round(fall['read_part'] / (fall['read_part'] + fall['read_whole']), 3) if fall['read_part'] + fall['read_whole'] else '',
                   files_read_pre=len(dist_pre), files_read_all=len(rc),
                   precision_own='' if prec_own is None else round(prec_own, 3),
                   needed_n=len(cov_set),
                   coverage_pre_edit=round(sum(1 for g in cov_set if g in ft and ft[g] < fe) / len(cov_set), 3) if cov_set else '',
                   calls_to_first_needed_file='' if first_need is None else first_need + 1,
                   tokens_to_first_needed_file='' if first_need is None else round(sum(len(c['out']) for c in main_[:first_need]) / CPT),
                   rereads=rereads, reread_share=round(rereads / len(read_targets), 3) if read_targets else '',
                   doc_reads_pre=fpre['read_doc'], test_reads_pre=fpre['read_test'],
                   sym_searches=n_sym, sym_search_then_open=sym_follow, def_chains=chains,
                   first_compaction_at_call='' if first_comp_seq is None else first_comp_seq,
                   compaction_before_first_edit=int(first_comp_seq is not None and first_comp_seq < fe),
                   calls_after_compaction=calls_after_comp, reads_after_compaction=reads_after_comp,
                   rereads_after_compaction=rr_after_comp_calls, reread_files_after_compaction=len(rr_after_comp_files),
                   reread_tokens_after_compaction=round(rr_after_comp_tok),
                   repeat_searches_after_compaction=rep_search_after_comp,
                   **{'found_' + lb: n_label[lb] for lb in FOUND_LABELS},
                   **{'last_' + lb: sum(1 for x in nf_here if x['found_label_last'] == lb) for lb in FOUND_LABELS[:-1]},
                   tok_result_reading=round(tok_by_group['reading']), tok_result_searching=round(tok_by_group['searching']),
                   tok_result_running=round(tok_by_group['running']), tok_result_editing=round(tok_by_group['editing']),
                   tok_result_git=round(tok_by_group['git']), tok_result_other=round(tok_by_group['other'] + tok_by_group['subagent']),
                   tok_input_editing=round(tok_in_by_group['editing']), tok_input_running=round(tok_in_by_group['running']),
                   tok_input_other=round(sum(v for g2, v in tok_in_by_group.items() if g2 not in ('editing', 'running'))),
                   tok_visible_text=round(text_chars / CPT), thinking_tokens_reported=thinking, output_tokens_reported=out_tok)
        st_rows.append(row)

    def write(name, rows):
        with open(os.path.join(D, name), 'w', encoding='utf-8', newline='') as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader(); w.writerows(rows)
        print('wrote', name, len(rows))
    write('events.csv', ev_rows)
    write('needed_found.csv', nf_rows)
    write('step_navigation.csv', st_rows)
    print('steps whose call count differs from measures.json tool_calls:', len(mism), mism[:10])


FOUND_LABELS = ['named_in_prompt', 'symbol_search', 'text_search', 'filename_search', 'directory_listing', 'import_from_read_file',
                'named_in_read_file', 'same_folder_as_open_file', 'test_or_error_output', 'git_output', 'subagent_report',
                'other_output', 'named_without_prior_sighting', 'never_opened']

if __name__ == '__main__':
    main()
