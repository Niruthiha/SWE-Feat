#!/usr/bin/env python3
"""Promote valid session outputs and log cost of every attempt.
usage: collect_sessions.py <sessions_dir> <cost_log.csv> [schema]
For each session folder: if out.json is missing, the newest valid attempt (out.tmp, fail_attempt*.json) becomes out.json.
Writes one row per attempt file (folder, file, cost_usd, valid) to the cost log."""
import json, os, sys, glob, csv
D, LOG = sys.argv[1], sys.argv[2]
need_struct = len(sys.argv) > 3
def valid(j):
    if j.get('is_error') or j.get('subtype') != 'success': return False
    return bool(j.get('structured_output')) if need_struct else bool((j.get('result') or '').strip())
rows, missing = [], []
for d in sorted(glob.glob(os.path.join(D, '*'))):
    if not os.path.isdir(d): continue
    files = sorted(glob.glob(os.path.join(d, 'fail_attempt*.json'))) + [os.path.join(d, f) for f in ('out.tmp', 'out.json') if os.path.exists(os.path.join(d, f))]
    seen_ids, best = set(), None
    for f in files:
        try: j = json.load(open(f, encoding='utf-8'))
        except Exception: rows.append((os.path.basename(d), os.path.basename(f), 0, 0)); continue
        sid = j.get('session_id')
        if sid in seen_ids: continue          # out.tmp is often a copy of the last fail_attempt
        seen_ids.add(sid)
        v = valid(j); rows.append((os.path.basename(d), os.path.basename(f), j.get('total_cost_usd') or 0, int(v)))
        if v: best = (f, j)
    if not os.path.exists(os.path.join(d, 'out.json')):
        if best: json.dump(best[1], open(os.path.join(d, 'out.json'), 'w', encoding='utf-8'))
        else: missing.append(os.path.basename(d))
with open(LOG, 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['session', 'file', 'cost_usd', 'valid']); w.writerows(rows)
print('attempts', len(rows), 'cost', round(sum(r[2] for r in rows), 2), 'missing', missing)
