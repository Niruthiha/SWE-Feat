#!/usr/bin/env python3
"""Write session inputs and a jobs file for one batch of blind sessions.
usage: make_jobs.py <kind> <steps_csv_or_list> <prompt_file> <rendered_dir> <session_root> <jobs_out> <id_map_out> [schema] [seed]
Every session gets a neutral folder name (<kind letter><2 digits>, numbered in a shuffled order), because the session
sees its own working-folder path: step ids (which contain the design name) must not appear in it.
Input = prompt file + rendered transcript."""
import csv, os, random, sys
kind, src, prompt, rend, root, jobs, idmap = sys.argv[1:8]
schema = sys.argv[8] if len(sys.argv) > 8 and sys.argv[8] != '-' else ''
seed = int(sys.argv[9]) if len(sys.argv) > 9 else 1
steps = [r['step'] for r in csv.DictReader(open(src))]
random.Random(seed).shuffle(steps)
P = open(prompt, encoding='utf-8').read().rstrip('\n') + '\n\n'
rows = []
with open(jobs, 'w', newline='\n') as jf:
    for i, s in enumerate(steps, 1):
        sid = f'{kind}{i:02d}'
        d = os.path.join(root, sid)
        os.makedirs(d, exist_ok=True)
        inp = os.path.join(root, sid + '.in.txt')
        open(inp, 'w', encoding='utf-8', newline='\n').write(P + open(os.path.join(rend, s + '.txt'), encoding='utf-8').read())
        win = lambda p: p.replace('/mnt/c/', '/c/')
        jf.write(f'{win(d)} {win(inp)} {win(schema) if schema else ""}\n')
        rows.append((sid, s))
with open(idmap, 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['session', 'step']); w.writerows(rows)
print(len(rows), 'jobs')
