#!/usr/bin/env python3
"""Pick 10 runs (seed 20261214) for the hand-check of events.csv and needed_found.csv, and write one input file per run
for an independent checking session: rules + this run's event rows + needed-file rows + the rendered transcript.
usage (repo root): python3 analysis/navigation/handcheck/prep_handcheck.py <render_dir> <out_dir>"""
import csv, random, sys, os
render, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
runs = sorted(r['run'] for r in csv.DictReader(open('analysis/navigation/run_navigation.csv')))
pick = sorted(random.Random(20261214).sample(runs, 10))
open('analysis/navigation/handcheck/sample_handcheck.txt', 'w').write('\n'.join(pick) + '\n')
E = [r for r in csv.DictReader(open('analysis/navigation/events.csv'))]
N = [r for r in csv.DictReader(open('analysis/navigation/needed_found.csv'))]
rules = open('analysis/navigation/handcheck/rules_for_checker.md').read()
for k in pick:
    ev = [r for r in E if r['run'] == k]
    m2o = {r['main_seq']: r['order'] for r in ev if r['main_seq']}
    lines = ['## Event table (call = the #number in the session)', 'call | agent | after_first_done | type | flags | before_first_edit | targets | pattern']
    for r in ev:
        fl = ','.join(c[2:] for c in r if c.startswith('f_') and r[c] == '1')
        lines.append(f"#{r['order']} | {r['agent']} | {r['after_first_done']} | {r['type']} | {fl} | {r['before_first_edit']} | {r['targets'][:200]} | {r['pattern'][:120]}")
    lines += ['', '## Needed-files table', 'file | first_open_call | found_label | call that showed it']
    for r in [x for x in N if x['run'] == k]:
        lines.append(f"{r['file']} | {'#' + m2o.get(r['first_open_seq'], '?') if r['first_open_seq'] else '-'} | {r['found_label']} | {'#' + m2o.get(r['found_event_seq'], '?') if r['found_event_seq'] else '-'}")
    body = rules + '\n\n' + '\n'.join(lines) + '\n\n## Session\n' + open(os.path.join(render, k + '.txt'), encoding='utf-8').read()
    open(os.path.join(out, f'input_check_{k}.txt'), 'w', encoding='utf-8').write(body)
print('\n'.join(pick))
