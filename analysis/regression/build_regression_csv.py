"""Build the regression tables for the 132 cross-benchmark runs.

Joins existing CSVs (no new measurement, only selection, renaming, per-run sums
and log transforms) and writes:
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


rep = load('analysis/xbench/repos/runs_repos_merged.csv')
xb = load('analysis/xbench/xb_runs_merged.csv')
r0 = {}
with open('analysis/traces/rounds.csv', encoding='utf-8', newline='') as f:
    for r in csv.DictReader(f):
        if r['round'] in ('0', '00'):
            r0[r['run']] = r
with open('analysis/xbench/repos/perfile_with_cues.csv', encoding='utf-8', newline='') as f:
    pf = list(csv.DictReader(f))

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

# ---- per-file table (H3) and per-run miss counts
files = []
miss = defaultdict(Counter)
for p in pf:
    hops = first(p['imp_hops'], p['imp_hops_recomputed'])
    h = num(hops)
    files.append({
        'bench': p['bench'], 'run': p['run'], 'task': p['task'], 'repo': p['repo'], 'lang': p['lang'],
        'file': p['file'],
        'missed': p['missed'], 'never': p['never'], 'status': p['status'], 'in_r0': p['in_r0'],
        'new_file': p['new_file'],
        'imp_hops': hops,
        'imp_hops_c7': '' if h is None else fmt(min(h, 7.0)),
        'dir_dist': p['dir_dist'], 'same_dir': p['same_dir'], 'same_mod': p['same_mod'],
        'lines': p['lines'], 'log10_lines': fmt(log10_floor1(num(p['lines']))),
        'sym_cue': p['sym_cue'], 'seed_in_gold': p['seed_in_gold'],
    })
    if p['new_file'] == '0':
        c = miss[p['run']]
        c['n'] += 1
        c['missed'] += int(p['missed'])
        c['never'] += int(p['never'])

# ---- per-run table
rows = []
for k in sorted(rep, key=lambda k: (rep[k]['bench'], k)):
    p, x, t = rep[k], xb[k], r0[k]
    a0_dirs = num(p['a0_dirs'])
    sub = num(x['subagent_calls'])
    m = miss.get(k)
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
        'wall_r0': p['wall_r0'],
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
        'a0_imp_mean': first(p['a0_imp_mean'], p['a0_imp_mean_recomputed']),
        'localized': '' if a0_dirs is None else int(a0_dirs == 1),
        # exposure: shape of the reference (benchmark) change. Not clean in SWE-bench Pro: its
        # reference commits are tangled with unrelated work, so g_usable = 0 there.
        'g_usable': int(p['bench'] != 'swebench_pro'),
        'g_units': p['g_units'],
        'g_files': p['g_files'],
        'g_dirs': p['g_dirs'],
        'g_dist_mean': p['g_dist_mean'],
        'g_imp_mean': first(p['g_imp_mean'], p['ref_imp_mean_recomputed']),
        # missed needed files (existing reference files other than the first-edited one)
        'needed_files_n': '' if m is None else m['n'],
        'missed_n': '' if m is None else m['missed'],
        'never_n': '' if m is None else m['never'],
        'missed_share': '' if m is None else round(m['missed'] / m['n'], 6),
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
    for c in ['cost_r0', 'wall_r0']:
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
