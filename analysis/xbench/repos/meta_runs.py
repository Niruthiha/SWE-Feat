#!/usr/bin/env python3
"""meta_runs.py -- one row per run: repo (owner/name), base commit, instance id, prompt / transcript / gold locations.
Read-only on inputs; writes run_meta.csv next to this script."""
import json
from pathlib import Path
import pandas as pd
O = Path(__file__).resolve().parent; A = Path.home() / 'features/xb_analysis'
W = Path('/mnt/c/Users/$USER/SWE-Feat'); H = Path.home() / 'features/SWE-Feat/deepswe/harness'
X = pd.read_csv(A / 'xb_runs_merged.csv')
sbp = {}
for l in open(Path.home() / 'features/SWE-bench_Pro-os/helper_code/sweap_eval_full_v2.jsonl'):
    j = json.loads(l); sbp[j['instance_id']] = dict(repo=j['repo'], base_commit=j['base_commit'])
units = pd.read_csv(Path.home() / 'features/SWE-Feat/deepswe/lists/deepswe_units.tsv', sep='\t').set_index('task')
rm = json.load(open(A / 'ds_repo_map.json'))
rows = []
for r in X.itertuples():
    if r.bench == 'deepswe':
        rd = H / 'runs' / r.run; meta = json.load(open(H / 'tasks' / r.task / 'meta.json'))
        rows.append(dict(bench=r.bench, run=r.run, task=r.task, iid=r.task, repo=units.loc[r.task, 'repo'], base_commit=meta['base_commit'],
                         prompt=str(H / 'tasks' / r.task / 'prompt.txt'), transcript=str(rd / 'rounds/r00/transcript.jsonl'),
                         gold=str(H / 'tasks' / r.task / 'gold.patch'), local_repo=rm.get(r.task, '')))
    else:
        sub = {'swebench_pro': 'swebench-pro', 'featurebench': 'featurebench'}[r.bench]
        rd = W / sub / 'runs' / r.run
        iid = json.load(open(rd / 'metrics.json'))['instance_id']
        tr = rd / 'attempt1.transcript.jsonl' if (rd / 'attempt1.transcript.jsonl').exists() else rd / 'transcript.jsonl'
        if r.bench == 'swebench_pro':
            m = sbp.get(iid) or sbp.get('instance_' + iid)
            rows.append(dict(bench=r.bench, run=r.run, task=r.task, iid=iid, repo=m['repo'], base_commit=m['base_commit'],
                             prompt=str(rd / 'task.md'), transcript=str(tr), gold='sbp', local_repo=''))
        else:
            m = json.load(open(W / 'featurebench/tasks' / iid / 'meta.json'))
            rows.append(dict(bench=r.bench, run=r.run, task=r.task, iid=iid, repo=m['repo'], base_commit=m['base_commit'],
                             prompt=str(W / 'featurebench/tasks' / iid / 'prompt_goalrw.txt'), transcript=str(tr),
                             gold=str(A / 'fb_gold' / f'{iid}.patch'), local_repo=''))
M = pd.DataFrame(rows); M.to_csv(O / 'run_meta.csv', index=False)
print(M.groupby('bench').agg(runs=('run', 'size'), repos=('repo', 'nunique'), commits=('base_commit', 'nunique')))
for b, g in M.groupby('bench'): print(b, g.repo.value_counts().to_dict())
