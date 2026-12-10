"""Build one regression-ready table for the 132 cross-benchmark runs.

Joins existing per-run CSVs on `run` (no new measurement, only selection,
renaming and log transforms) and writes analysis/regression/runs_132.csv.

Sources:
  analysis/xbench/repos/runs_repos_merged.csv  places, distance, controls, effort
  analysis/xbench/xb_runs_merged.csv           outcomes, subagent calls
  analysis/traces/rounds.csv                   round-0 tokens and turns

Standard library only. Run from the repo root:
  python3 analysis/regression/build_regression_csv.py
"""
import csv
import math
import os

OUT = 'analysis/regression/runs_132.csv'


def load(path):
    with open(path, encoding='utf-8', newline='') as f:
        return {r['run']: r for r in csv.DictReader(f)}


def num(v):
    v = (v or '').strip()
    if v in ('', 'nan', 'NaN', 'None'):
        return None
    return float(v)


def log10_floor1(v):
    # Same transform as the published robustness script: log10(max(v, 1)).
    return None if v is None else math.log10(max(v, 1.0))


def log10_pos(v):
    return None if v is None or v <= 0 else math.log10(v)


rep = load('analysis/xbench/repos/runs_repos_merged.csv')
xb = load('analysis/xbench/xb_runs_merged.csv')
r0 = {}
with open('analysis/traces/rounds.csv', encoding='utf-8', newline='') as f:
    for r in csv.DictReader(f):
        if r['round'] in ('0', '00'):
            r0[r['run']] = r

assert len(rep) == len(xb) == len(r0) == 132, (len(rep), len(xb), len(r0))
assert set(rep) == set(xb) == set(r0)

def same(x, y):
    return x == y or (x is not None and y is not None and abs(x - y) < 1e-6)


# Columns that appear in both sources must agree before we pick one.
for k in rep:
    for a in ['tool_calls', 'r0_pass', 'cost_r0', 'g_files', 'g_dirs', 'g_lines']:
        assert same(num(rep[k][a]), num(xb[k][a])), (k, a)
    # xb's a_* describe the agent's FINAL change (after any retries); a0_* the first attempt.
    # They may differ only where the first attempt failed and was retried.
    if rep[k]['r0_pass'] == '1':
        for a, b in [('a0_files', 'a_files'), ('a0_dirs', 'a_dirs'), ('a0_lines', 'a_lines')]:
            assert same(num(rep[k][a]), num(xb[k][b])), (k, a)

rows = []
for k in sorted(rep, key=lambda k: (rep[k]['bench'], k)):
    p, x, t = rep[k], xb[k], r0[k]
    a0_dirs = num(p['a0_dirs'])
    row = {
        # identifiers
        'bench': p['bench'], 'run': k, 'task': p['task'], 'repo': p['repo'], 'lang': p['lang'],
        # outcomes (round 0 = first attempt, unless named otherwise)
        'r0_pass': p['r0_pass'],
        'final_pass': x['final_pass'],
        'rounds': x['rounds'],
        'tool_calls': p['tool_calls'],
        'subagent_calls': x['subagent_calls'],
        'n_search': p['n_search'],
        'n_read': p['n_read'],
        'files_read': p['files_read'],
        'cost_r0': p['cost_r0'],
        'wall_r0': p['wall_r0'],
        'r0_num_turns': t['num_turns'],
        'r0_input_tokens': t['input_tokens'],
        'r0_output_tokens': t['output_tokens'],
        'r0_cache_read_tokens': t['cache_read_tokens'],
        'r0_thinking_tokens': t['thinking_tokens'],
        # exposure: shape of the agent's round-0 change
        'a0_units': p['a0_units'],
        'a0_files': p['a0_files'],
        'a0_dirs': p['a0_dirs'],
        'a0_dist_mean': p['a0_dist_mean'],
        'a0_imp_mean': p['a0_imp_mean'],
        'localized': '' if a0_dirs is None else int(a0_dirs == 1),
        # exposure: shape of the reference (benchmark) change
        'g_units': p['g_units'],
        'g_files': p['g_files'],
        'g_dirs': p['g_dirs'],
        'g_dist_mean': p['g_dist_mean'],
        'g_imp_mean': p['g_imp_mean'],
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
    # log10 versions of the right-skewed columns
    for c in ['a0_lines', 'g_lines', 'prompt_words', 'prompt_chars', 'tool_calls',
              'a0_units', 'a0_files', 'g_units', 'g_files', 'files_read', 'n_search']:
        v = log10_floor1(num(row[c]))
        row['log10_' + c] = '' if v is None else round(v, 6)
    for c in ['cost_r0', 'wall_r0']:
        v = log10_pos(num(row[c]))
        row['log10_' + c] = '' if v is None else round(v, 6)
    rows.append(row)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, 'w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)

print(f'wrote {OUT}: {len(rows)} rows, {len(rows[0])} columns')
for c in rows[0]:
    blanks = [r['bench'] for r in rows if str(r[c]).strip() in ('', 'nan', 'NaN', 'None')]
    if blanks:
        from collections import Counter
        print(f'  blank {c}: {dict(Counter(blanks))}')
