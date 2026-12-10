"""Build the regression tables for the 132 cross-benchmark runs.

Joins existing CSVs (selection, renaming, per-run sums and log transforms) and
computes one new measure, the degree of scattering of the round-0 change, with the
published function from analysis/xbench/xb_extract.py. Writes:
  analysis/regression/runs_132.csv      one row per run (132)
  analysis/regression/files_needed.csv  one row per needed file (H3: which files get missed)

Sources:
  analysis/xbench/repos/runs_repos_merged.csv  places, distance, import hops, controls, effort
  analysis/xbench/xb_runs_merged.csv           final pass, rounds, subagent calls, final change
  analysis/traces/rounds.csv                   round-0 tokens, turns, all tool calls
  analysis/xbench/repos/perfile_with_cues.csv  per-file miss records with import hops

Standard library only. Run from the repo root, after analysis/traces/build_traces_csv.py:
  python3 analysis/regression/build_regression_csv.py
"""
import csv
import math
import os
from collections import Counter, defaultdict

OUT_RUNS = 'analysis/regression/runs_132.csv'
OUT_FILES = 'analysis/regression/files_needed.csv'


def load(path):
    with open(path, encoding='utf-8', newline='') as f:
        return {r['run']: r for r in csv.DictReader(f)}


def num(v):
    v = str('' if v is None else v).strip()
    if v in ('', 'nan', 'NaN', 'None'):
        return None
    return float(v)


def fmt(v):
    if v is None:
        return ''
    return int(v) if float(v).is_integer() else round(v, 6)


def log10_floor1(v):
    # Same transform as the published scripts: log10(max(v, 1)).
    return None if v is None else math.log10(max(v, 1.0))


def log10_pos(v):
    return None if v is None or v <= 0 else math.log10(v)


def same(x, y):
    return x == y or (x is not None and y is not None and abs(x - y) < 1e-6)


def first(*vals):
    for v in vals:
        if num(v) is not None:
            return v
    return ''


def connected_mean(mean, share):
    # The source mean averages pairwise hops with 7 standing for "no path within 6 hops", and
    # `share` is the share of pairs with no path. Removing the coded pairs:
    # mean_connected = (mean - 7 * share) / (1 - share). Blank when no pair is connected.
    m, s = num(mean), num(share)
    if m is None:
        return None, None
    if s is None:
        # The recomputed columns leave the share blank when the change has one code file
        # (no pairs); the mean is then 0 by construction.
        assert m == 0, 'hop mean without its no-path share'
        s = 0.0
    return (None if s >= 1 else (m - 7 * s) / (1 - s)), s


# ---- degree of scattering (DOS) of the agent's round-0 change
# DOS was published only for the final change (xb_runs_merged a_dos_dir). The round-0 value is computed
# here from rounds/r00/diff.patch with the definitions of analysis/xbench/xb_extract.py, executed
# verbatim (its production-code filter and shape()), so the two can't drift apart.
_src = open('analysis/xbench/xb_extract.py', encoding='utf-8').read()
_ns = {}
exec(_src[:_src.index('EXT_LANG = ')], _ns)
shape = _ns['shape']
run_dir = {r['run']: r['run_dir'] for r in csv.DictReader(open('analysis/traces/runs.csv', encoding='utf-8'))}


def patch_shape(path):
    with open(path, encoding='utf-8', errors='replace') as f:
        return shape(f.read())[1]


rep = load('analysis/xbench/repos/runs_repos_merged.csv')
xb = load('analysis/xbench/xb_runs_merged.csv')
r0 = {}
with open('analysis/traces/rounds.csv', encoding='utf-8', newline='') as f:
    for r in csv.DictReader(f):
        if r['round'] in ('0', '00'):
            r0[r['run']] = r
with open('analysis/xbench/repos/perfile_with_cues.csv', encoding='utf-8', newline='') as f:
    pf = list(csv.DictReader(f))
# Built by build_r0_process.py (time to first edit, compactions, peak context).
proc = load('analysis/regression/r0_process.csv')
assert set(proc) == set(rep)

assert len(rep) == len(xb) == len(r0) == 132, (len(rep), len(xb), len(r0))
assert set(rep) == set(xb) == set(r0)
assert {p['run'] for p in pf} <= set(rep)

# ---- consistency checks between sources
for k in rep:
    for a in ['tool_calls', 'r0_pass', 'cost_r0', 'g_files', 'g_dirs', 'g_lines']:
        assert same(num(rep[k][a]), num(xb[k][a])), (k, a)
    # xb's a_* describe the agent's FINAL change (after any retries); a0_* the first attempt.
    # They may differ only where the first attempt failed and was retried.
    if rep[k]['r0_pass'] == '1':
        for a, b in [('a0_files', 'a_files'), ('a0_dirs', 'a_dirs'), ('a0_lines', 'a_lines')]:
            assert same(num(rep[k][a]), num(xb[k][b])), (k, a)
    # Import hops: the *_recomputed columns (repos/ analysis) add SWE-bench Pro and must
    # equal the original build_locdist values wherever both exist.
    for a, b in [('a0_imp_mean', 'a0_imp_mean_recomputed'), ('g_imp_mean', 'ref_imp_mean_recomputed')]:
        if num(rep[k][a]) is not None and num(rep[k][b]) is not None:
            assert same(num(rep[k][a]), num(rep[k][b])), (k, a)
    # Published tool_calls (main agent, up to the first "done") can't exceed all calls in round 0.
    assert num(rep[k]['tool_calls']) + num(xb[k]['subagent_calls']) <= num(r0[k]['tool_calls']), k

dos = {}
for k in rep:
    d = run_dir[k]
    if rep[k]['bench'] == 'deepswe':
        # As xb_extract.py: DeepSWE's final change is the last round's patch; the run the user
        # stopped (csstree) is capped at round 19.
        with open(os.path.join(d, 'rounds.tsv'), encoding='utf-8') as f:
            rt = [ln.split('\t')[0] for ln in f.read().splitlines()[1:]]
        if os.path.exists(os.path.join(d, 'STOPPED_BY_USER.txt')):
            rt = [x for x in rt if int(x) <= 19]
        fin = patch_shape(os.path.join(d, 'rounds', f'r{int(rt[-1]):02d}', 'diff.patch'))
    else:
        fin = patch_shape(os.path.join(d, 'diff.patch'))
    r0s = patch_shape(os.path.join(d, 'rounds', 'r00', 'diff.patch'))
    # The same function on the final patch must reproduce the published final-change values,
    assert (fin['dos_dir'], fin['focus'], fin['files'], fin['dirs'], fin['lines']) == (
        num(xb[k]['a_dos_dir']), num(xb[k]['a_focus']), num(xb[k]['a_files']),
        num(xb[k]['a_dirs']), num(xb[k]['a_lines'])), (k, 'final', fin)
    # and on the round-0 patch the round-0 files, folders and lines already in the table.
    assert (r0s['files'], r0s['dirs'], r0s['lines']) == (
        num(rep[k]['a0_files']), num(rep[k]['a0_dirs']), num(rep[k]['a0_lines'])), (k, 'r0', r0s)
    dos[k] = r0s

# ---- per-file table (H3) and per-run miss counts
files = []
miss = defaultdict(Counter)
n_new = 0
for p in pf:
    # Files the agent had to create are left out: a file that doesn't exist yet can't be
    # found by searching, and its import distance means nothing.
    if p['new_file'] != '0':
        n_new += 1
        continue
    # Hops are searched up to 6; 7 is the code for "no import path within 6 hops", not a
    # distance. It becomes a yes/no variable and the hop count is left blank.
    h = num(first(p['imp_hops'], p['imp_hops_recomputed']))
    assert h is None or h in (1, 2, 3, 4, 5, 6, 7), (p['run'], p['file'], h)
    no_path = None if h is None else int(h == 7)
    files.append({
        'bench': p['bench'], 'run': p['run'], 'task': p['task'], 'repo': p['repo'], 'lang': p['lang'],
        'file': p['file'],
        'missed': p['missed'], 'never': p['never'], 'status': p['status'], 'in_r0': p['in_r0'],
        'no_import_path': fmt(no_path),
        'imp_hops': '' if h is None or no_path else fmt(h),
        'dir_dist': p['dir_dist'], 'same_dir': p['same_dir'], 'same_mod': p['same_mod'],
        'lines': p['lines'], 'log10_lines': fmt(log10_floor1(num(p['lines']))),
        'sym_cue': p['sym_cue'], 'seed_in_gold': p['seed_in_gold'],
    })
    c = miss[p['run']]
    c['n'] += 1
    c['missed'] += int(p['missed'])
    c['never'] += int(p['never'])
assert n_new == 96, n_new

# ---- per-run table
rows = []
for k in sorted(rep, key=lambda k: (rep[k]['bench'], k)):
    p, x, t = rep[k], xb[k], r0[k]
    a0_dirs = num(p['a0_dirs'])
    sub = num(x['subagent_calls'])
    m = miss.get(k)
    if m is None and p['seed'].strip():
        # The agent's first edited file is known, but the reference change has no other existing
        # file: nothing could be missed, so the counts are 0 (the share stays blank, 0 of 0).
        # Runs with no recorded first edit stay blank: misses could not be measured there.
        m = Counter(n=0, missed=0, never=0)
    a_imp, a_nop = connected_mean(first(p['a0_imp_mean'], p['a0_imp_mean_recomputed']),
                                  first(p['a0_imp_disc'], p['a0_imp_disc_recomputed']))
    g_imp, g_nop = connected_mean(first(p['g_imp_mean'], p['ref_imp_mean_recomputed']),
                                  first(p['g_imp_disc'], p['ref_pairs_unconnected_share']))
    row = {
        # identifiers
        'bench': p['bench'], 'run': k, 'task': p['task'], 'repo': p['repo'], 'lang': p['lang'],
        # flags for sensitivity checks
        'used_subagent': int(sub > 0),
        'multi_segment': int(num(t['result_events']) > 1),
        # outcomes (round 0 = first attempt, unless named otherwise)
        'r0_pass': p['r0_pass'],
        'final_pass': x['final_pass'],
        'rounds': x['rounds'],
        'tool_calls': p['tool_calls'],
        'subagent_calls': x['subagent_calls'],
        'tool_calls_with_subagents': fmt(num(p['tool_calls']) + sub),
        'tool_calls_all_segments': t['tool_calls'],
        'n_search': p['n_search'],
        'n_read': p['n_read'],
        'files_read': p['files_read'],
        'cost_r0': p['cost_r0'],
        'cost_total': x['cost_usd'],
        'wall_r0': p['wall_r0'],
        # process of the first attempt
        'calls_pre_edit': p['calls_pre_edit'],
        'share_pre_edit': p['share_pre_edit'],
        'time_to_first_edit_s': proc[k]['time_to_first_edit_s'],
        'share_time_pre_edit': proc[k]['share_time_pre_edit'],
        'rereads': p['rereads'],
        'reread_share': p['reread_share'],
        'compactions': proc[k]['compactions'],
        'peak_context_tokens': proc[k]['peak_context_tokens'],
        'r0_num_turns': t['num_turns'],
        'r0_input_tokens': t['input_tokens'],
        'r0_output_tokens': t['output_tokens'],
        'r0_cache_read_tokens': t['cache_read_tokens'],
        'r0_cache_write_tokens': t['cache_write_tokens'],
        # exposure: shape of the agent's round-0 change
        'a0_units': p['a0_units'],
        'a0_files': p['a0_files'],
        'a0_dirs': p['a0_dirs'],
        'a0_dist_mean': p['a0_dist_mean'],
        'a0_imp_mean': fmt(a_imp),
        'a0_no_path_share': fmt(a_nop),
        'a0_dos_dir': dos[k]['dos_dir'],
        'a0_focus': dos[k]['focus'],
        'localized': '' if a0_dirs is None else int(a0_dirs == 1),
        # exposure: shape of the reference (benchmark) change. Not clean in SWE-bench Pro: its
        # reference commits are tangled with unrelated work, so g_usable = 0 there.
        'g_usable': int(p['bench'] != 'swebench_pro'),
        'g_units': p['g_units'],
        'g_files': p['g_files'],
        'g_dirs': p['g_dirs'],
        'g_dos_dir': x['g_dos_dir'],
        'g_focus': x['g_focus'],
        'g_dist_mean': p['g_dist_mean'],
        'g_imp_mean': fmt(g_imp),
        'g_no_path_share': fmt(g_nop),
        # missed needed files (existing reference files other than the first-edited one)
        'needed_files_n': '' if m is None else m['n'],
        'missed_n': '' if m is None else m['missed'],
        'never_n': '' if m is None else m['never'],
        'missed_share': '' if m is None or m['n'] == 0 else round(m['missed'] / m['n'], 6),
        # shape of the agent's FINAL change (after retries; equals a0_* when r0_pass == 1)
        'final_files': x['a_files'],
        'final_dirs': x['a_dirs'],
        'final_lines': x['a_lines'],
        # controls
        'a0_lines': p['a0_lines'],
        'g_lines': p['g_lines'],
        'prompt_chars': p['prompt_chars'],
        'prompt_words': p['prompt_words'],
        'log_loc': p['log_loc'],
        'depth_mean': p['depth_mean'],
        'g_density': p['g_density'],
        'src_files': p['src_files'],
    }
    for c in ['a0_lines', 'g_lines', 'prompt_words', 'prompt_chars', 'tool_calls',
              'tool_calls_with_subagents', 'a0_units', 'a0_files', 'g_units', 'g_files',
              'files_read', 'n_search']:
        row['log10_' + c] = fmt(log10_floor1(num(row[c])))
    for c in ['cost_r0', 'cost_total', 'wall_r0', 'time_to_first_edit_s']:
        row['log10_' + c] = fmt(log10_pos(num(row[c])))
    rows.append(row)

os.makedirs(os.path.dirname(OUT_RUNS), exist_ok=True)
for path, data in [(OUT_RUNS, rows), (OUT_FILES, files)]:
    with open(path, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(data[0]))
        w.writeheader()
        w.writerows(data)
    print(f'wrote {path}: {len(data)} rows, {len(data[0])} columns')
    for c in data[0]:
        blanks = [r['bench'] for r in data if str(r[c]).strip() in ('', 'nan', 'NaN', 'None')]
        if blanks:
            print(f'  blank {c}: {dict(Counter(blanks))}')
print('runs using subagents:', [(r['task'], r['subagent_calls']) for r in rows if r['used_subagent']])
print('runs with several result events:', sum(r['multi_segment'] for r in rows))
