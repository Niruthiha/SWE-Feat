#!/usr/bin/env python3
"""Pick 10 steps for the hand-check of events.csv and needed_found.csv (seed 20261217): 2 extension steps per design
(8) and 2 build-phase steps drawn from all 404; write one input per step for an independent checking session:
rules + the step's event rows + needed-file rows + the rendered transcript. Each input gets a neutral id (c01..c10).
usage (repo root, WSL): python3 HotCrp/runs/v2/navigation_full/handcheck/prep_handcheck.py <render_dir> <out_dir> [rules_file]"""
import csv, random, sys, os, subprocess
P = 'HotCrp/runs/v2/navigation_full/'
render, out = sys.argv[1], sys.argv[2]
rules_f = sys.argv[3] if len(sys.argv) > 3 else P + 'handcheck/rules_for_checker.md'
os.makedirs(out, exist_ok=True)
S = list(csv.DictReader(open(P + 'step_navigation.csv')))
rng = random.Random(20261217)
pick = []
for d in ['default', 'modular_plain', 'parnas_plain', 'modular_reuse_plain']:
    pick += rng.sample(sorted(r['step'] for r in S if r['design'] == d and r['phase'] == 'extension'), 2)
pick += rng.sample(sorted(r['step'] for r in S if r['phase'] == 'build'), 2)
ids = {s: f'c{i:02d}' for i, s in enumerate(pick, 1)}
with open(P + 'handcheck/sample_handcheck.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['id', 'step']); w.writerows((ids[s], s) for s in pick)
dirs = {r['step']: r['dir'] for r in csv.DictReader(open(P + 'steps.csv'))}
E = list(csv.DictReader(open(P + 'events.csv')))
N = list(csv.DictReader(open(P + 'needed_found.csv')))
rules = open(rules_f).read()
for k in pick:
    rp = os.path.join(render, k + '.txt')
    if not os.path.exists(rp):
        subprocess.run(['python3', P + 'render_transcript.py', dirs[k], rp], check=True)
    ev = [r for r in E if r['step'] == k]
    m2o = {r['main_seq']: r['order'] for r in ev if r['main_seq']}
    lines = ['## Event table (call = the #number in the session)', 'call | agent | after_first_done | type | flags | before_first_edit | targets | pattern']
    for r in ev:
        fl = ','.join(c[2:] for c in r if c.startswith('f_') and r[c] == '1')
        lines.append(f"#{r['order']} | {r['agent']} | {r['after_first_done']} | {r['type']} | {fl} | {r['before_first_edit']} | {r['targets'][:200]} | {r['pattern'][:120]}")
    lines += ['', '## Needed-files table', 'file | first_edited | first_open_call | first_read_call | found_label | call that first showed it | found_label_last | call that last showed it']
    for r in [x for x in N if x['step'] == k]:
        c = lambda s: '#' + m2o.get(s, '?') if s else '-'
        lines.append(f"{r['file']} | {r['is_first_edited']} | {c(r['first_open_seq'])} | {c(r.get('first_read_seq', ''))} | {r['found_label']} | {c(r['found_event_seq'])} | {r['found_label_last']} | {c(r['last_sighting_seq'])}")
    if not [x for x in N if x['step'] == k]:
        lines.append('(no needed files in this step)')
    body = rules + '\n\n' + '\n'.join(lines) + '\n\n## Session\n' + open(rp, encoding='utf-8').read()
    open(os.path.join(out, ids[k] + '.in.txt'), 'w', encoding='utf-8', newline='\n').write(body)
print('\n'.join(f'{ids[s]} {s}' for s in pick))
