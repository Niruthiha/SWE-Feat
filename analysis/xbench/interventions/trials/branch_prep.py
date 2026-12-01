#!/usr/bin/env python3
"""branch_prep.py <source run dir> <out dir> -- extract a FAILED round 0 so another arm can branch from it.
Writes: r00.diff.patch (the agent's working-tree diff), session_id, final_message.txt (the agent's own last message),
session/<sid>.jsonl cut just before the first retry message (+ the tool-result files that part references).
Reads only what the agent itself produced in that run (its diff, transcript and session store); nothing from grading."""
import json, pathlib, shutil, sys
src, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
rows = [l.split('\t') for l in (src / 'rounds.tsv').read_text().splitlines()[1:]]
assert rows and rows[0][0] == '0' and rows[0][2] == 'FAIL', 'source round 0 did not fail'
r0 = src / 'rounds/r00'
shutil.copy(r0 / 'diff.patch', out / 'r00.diff.patch')
sid, final = None, ''
for l in open(r0 / 'transcript.jsonl', errors='replace'):
    try: e = json.loads(l)
    except ValueError: continue
    if e.get('type') == 'system' and e.get('subtype') == 'init' and not sid: sid = e.get('session_id')
    if e.get('type') == 'result' and e.get('result'): final = e['result']
assert sid, 'no session id'
(out / 'session_id').write_text(sid); (out / 'final_message.txt').write_text(final)
sess = next(src.glob('session/*/%s.jsonl' % sid))
lines = sess.read_text(errors='replace').splitlines(True); cut = len(lines)
for i, l in enumerate(lines):
    try: e = json.loads(l)
    except ValueError: continue
    if e.get('type') in ('queue-operation', 'user') and 'not done correctly' in l: cut = i; break
keep = ''.join(lines[:cut]); d = out / 'session'; d.mkdir(exist_ok=True)
(d / ('%s.jsonl' % sid)).write_text(keep)
td = sess.parent / sid / 'tool-results'; n = 0
if td.is_dir():
    for f in td.iterdir():
        if f.name in keep:
            t = d / sid / 'tool-results'; t.mkdir(parents=True, exist_ok=True); shutil.copy(f, t / f.name); n += 1
print('branch_prep: sid=%s kept %d of %d session lines, %d tool-result files, final message %d chars' % (sid, cut, len(lines), n, len(final)))
