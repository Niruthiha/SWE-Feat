"""Per-run process measures of the first attempt (round 0) that no published table had:
time to first edit, context compactions and peak context size.

  time_to_first_edit_s   seconds from the round-0 prompt to the agent's first edit call.
                         "Edit" and the call order are those of the published calls_pre_edit:
                         analysis/xbench/xb_extract.py (first_round, categorize), run unchanged;
                         the script checks that it reproduces calls_pre_edit in every run.
                         Times come from the saved session (session/**/*.jsonl): the prompt is the
                         earliest event of the session file that holds round 0, the edit is the
                         timestamp of its tool call.
  share_time_pre_edit    time_to_first_edit_s / round-0 wall time, so runs of different length compare.
  compactions            context compactions in round 0 (compact_boundary events in the transcript
                         or the saved session).
  peak_context_tokens    the largest context one main-thread request carried in round 0
                         (input + cache read + cache write tokens of an assistant message).

Standard library only. Run from the repo root:
  python3 analysis/regression/build_r0_process.py
Writes analysis/regression/r0_process.csv, which build_regression_csv.py joins in.
"""
import csv
import glob
import json
import os
from datetime import datetime

OUT = 'analysis/regression/r0_process.csv'

_src = open('analysis/xbench/xb_extract.py', encoding='utf-8').read()
_ns = {}
exec(_src[:_src.index('def touched_paths(')], _ns)
load_events, first_round, categorize = _ns['load_events'], _ns['first_round'], _ns['categorize']

runs = list(csv.DictReader(open('analysis/traces/runs.csv', encoding='utf-8')))
xb = {r['run']: r for r in csv.DictReader(open('analysis/xbench/xb_runs_merged.csv', encoding='utf-8'))}
wall = {r['run']: r['wall_r0'] for r in csv.DictReader(open('analysis/xbench/repos/runs_repos_merged.csv', encoding='utf-8'))}


def ts(s):
    return datetime.fromisoformat(s.replace('Z', '+00:00'))


def is_compaction(e):
    return e.get('subtype') == 'compact_boundary' or bool(e.get('isCompactSummary')) or 'compactMetadata' in e


rows = []
for r in runs:
    k, d = r['run'], r['run_dir']
    ev_all = load_events(os.path.join(d, 'rounds', 'r00', 'transcript.jsonl'))
    ev = first_round(ev_all)

    # Main-thread calls in order, exactly as xb_extract.behaviour() lists them.
    calls = []
    peak = 0
    for e in ev:
        if e.get('type') != 'assistant' or e.get('parent_tool_use_id'):
            continue
        u = e.get('message', {}).get('usage') or {}
        peak = max(peak, sum(u.get(x) or 0 for x in
                             ('input_tokens', 'cache_read_input_tokens', 'cache_creation_input_tokens')))
        for c in e.get('message', {}).get('content', []) or []:
            if isinstance(c, dict) and c.get('type') == 'tool_use':
                cats, _ = categorize(c.get('name'), c.get('input') or {})
                calls.append((c.get('id'), cats))
    fe = next((i for i, (_, cats) in enumerate(calls) if 'edit' in cats), len(calls))
    assert fe == int(xb[k]['calls_pre_edit']), (k, fe, xb[k]['calls_pre_edit'])

    compactions = sum(is_compaction(e) for e in ev_all)

    # Session file holding round 0 = the one that contains round 0's first tool call.
    t_prompt = t_edit = None
    sess_files = glob.glob(os.path.join(d, 'session', '**', '*.jsonl'), recursive=True)
    first_id = calls[0][0] if calls else None
    edit_id = calls[fe][0] if fe < len(calls) else None
    for f in sess_files:
        times, call_t, comp_f = [], {}, 0
        for line in open(f, encoding='utf-8', errors='replace'):
            try:
                e = json.loads(line)
            except ValueError:
                continue
            comp_f += is_compaction(e)
            if not e.get('timestamp'):
                continue
            times.append(e['timestamp'])
            m = e.get('message')
            for c in (m.get('content') if isinstance(m, dict) and isinstance(m.get('content'), list) else []):
                if isinstance(c, dict) and c.get('type') == 'tool_use':
                    call_t[c.get('id')] = e['timestamp']
        if first_id in call_t:
            t_prompt = min(times, key=ts)
            t_edit = call_t.get(edit_id)
            compactions += comp_f

    tfe = None
    if t_prompt and t_edit:
        tfe = (ts(t_edit) - ts(t_prompt)).total_seconds()
        assert tfe >= 0, (k, tfe)
    w = float(wall[k]) if wall[k] else None
    rows.append({
        'run': k,
        'calls_pre_edit': fe,
        'made_an_edit': int(fe < len(calls)),
        'time_to_first_edit_s': '' if tfe is None else round(tfe, 1),
        'share_time_pre_edit': '' if tfe is None or not w else round(min(tfe / w, 1.0), 4),
        'compactions': compactions,
        'peak_context_tokens': peak,
        'session_found': int(t_prompt is not None),
    })

with open(OUT, 'w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print(f'wrote {OUT}: {len(rows)} rows')
print('no edit in round 0:', sum(1 for r in rows if not r['made_an_edit']))
print('session missing:', [r['run'] for r in rows if not r['session_found']])
print('time missing although an edit was made:',
      [r['run'] for r in rows if r['made_an_edit'] and r['time_to_first_edit_s'] == ''])
print('runs with compactions:', sum(1 for r in rows if r['compactions']))
print('max peak context tokens:', max(r['peak_context_tokens'] for r in rows))
