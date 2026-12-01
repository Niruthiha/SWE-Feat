#!/usr/bin/env python3
"""behav_extra.py -- edit file-switch rate recomputed from the round-0 transcript.
The xb_runs_merged.csv column edit_switch_rate only sees Edit/MultiEdit/Write calls and is degenerate (0/1 in almost all runs,
SWE-bench Pro all 0) because many edits go through Bash (python heredocs, sed -i). Here every edit-category call counts; its
target = the production files of the reference or round-0 diff it names (Bash-relative paths resolved against the shell cwd).
  edit_calls2       edit calls with an identifiable production target
  edit_switch2      share of consecutive such calls whose target set differs from the previous one
  edit_files_seq    distinct target files in edit order"""
import os, re, json
from pathlib import Path
import pandas as pd
O = Path(__file__).resolve().parent
src = (O / 'build_locdist.py').read_text()
ns = {'__file__': str(O / 'build_locdist.py')}
exec(src[:src.index('# ---------------------------------------------------------------- main')], ns)
parse_diff, first_round, load_events, categorize, touched_paths, match_gold = (ns[k] for k in ('parse_diff', 'first_round', 'load_events', 'categorize', 'touched_paths', 'match_gold'))
A, W, H, X = ns['A'], ns['W'], ns['H'], ns['X']
sbp = {}
for l in open(Path.home() / 'features/SWE-bench_Pro-os/helper_code/sweap_eval_full_v2.jsonl'):
    j = json.loads(l); sbp[j['instance_id']] = j['patch']
rows = []
for r in X.itertuples():
    if r.bench == 'deepswe':
        rd = H / 'runs' / r.run; gp = (H / 'tasks' / r.task / 'gold.patch').read_text(errors='replace'); tr = rd / 'rounds/r00/transcript.jsonl'
    else:
        rd = W / {'swebench_pro': 'swebench-pro', 'featurebench': 'featurebench'}[r.bench] / 'runs' / r.run
        iid = json.load(open(rd / 'metrics.json'))['instance_id']
        tr = rd / 'attempt1.transcript.jsonl' if (rd / 'attempt1.transcript.jsonl').exists() else rd / 'transcript.jsonl'
        gp = (sbp.get(iid) or sbp.get('instance_' + iid) or '') if r.bench == 'swebench_pro' else (A / 'fb_gold' / f'{iid}.patch').read_text(errors='replace')
    cand = sorted(set(parse_diff(gp)) | set(parse_diff((rd / 'rounds/r00/diff.patch').read_text(errors='replace'))))
    ev = first_round(load_events(tr)); cwd = ''; seq = []
    for e in ev:
        if e.get('type') != 'assistant' or e.get('parent_tool_use_id'): continue
        for c in e.get('message', {}).get('content', []) or []:
            if not (isinstance(c, dict) and c.get('type') == 'tool_use'): continue
            n = c.get('name'); inp = c.get('input') or {}; cats, cmd = categorize(n, inp)
            ps = [p.replace('\\', '/') for p in touched_paths(n, inp, cmd)]
            if n == 'Bash' and cmd:
                here = cwd
                for d in re.findall(r'(?:^|[;&|(]\s*|\n\s*)cd\s+([^\s;&|)]+)', cmd):
                    d = d.strip('"\''); here = d if d.startswith('/') else os.path.normpath(os.path.join(here or '/', d))
                ps = [p if p.startswith('/') else os.path.normpath(os.path.join(here, p)) if here else p for p in ps]; cwd = here
            if 'edit' in cats:
                t = frozenset(g for p in ps for g in match_gold(p, cand))
                if t: seq.append(t)
    sw = sum(a != b for a, b in zip(seq, seq[1:]))
    order = []
    for t in seq:
        for f in sorted(t):
            if f not in order: order.append(f)
    rows.append(dict(run=r.run, edit_calls2=len(seq), edit_switch2=sw / (len(seq) - 1) if len(seq) > 1 else 0.0, edit_files_seq=len(order)))
pd.DataFrame(rows).to_csv(O / 'behav_extra.csv', index=False)
D = pd.DataFrame(rows).merge(X[['run', 'bench', 'edit_switch_rate']], on='run')
print(D.groupby('bench')[['edit_calls2', 'edit_switch2', 'edit_switch_rate']].describe().T.round(2).to_string())
