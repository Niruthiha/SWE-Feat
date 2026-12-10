"""Flatten the raw agent transcripts of all 132 study runs into three CSVs.

Reads only files in this repo:
  <bench>/runs/<run>/rounds/rNN/transcript.jsonl   Claude Code stream-json, one file per round
  <bench>/runs/<run>/session/**/*.jsonl            the same session as saved by Claude Code (timestamps)
  <bench>/runs/<run>/rounds.tsv, task_meta.json, rounds/r00/prompt.txt
  analysis/xbench/xb_runs_merged.csv               the list of the 132 runs and their change-size columns

Writes (next to this script):
  runs.csv        one row per run
  rounds.csv      one row per round of a run (round 0 = first attempt)
  tool_calls.csv  one row per tool call, main agent and subagents

Standard library only:  python3 analysis/traces/build_traces_csv.py
"""
import csv, json, glob, os
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
BENCH_DIR = {'featurebench': 'featurebench', 'swebench_pro': 'swebench-pro', 'deepswe': 'deepswe'}
SHAPE = ['lang', 'g_units', 'g_files', 'g_dirs', 'g_lines', 'a_units', 'a_files', 'a_dirs', 'a_lines']
CMD_MAX, HEAD_MAX = 2000, 300


def one_line(s, n):
    s = s if isinstance(s, str) else json.dumps(s)
    return s.replace('\r', ' ').replace('\n', '\\n')[:n]


def result_text(c):
    if isinstance(c, str):
        return c
    if isinstance(c, list):
        return '\n'.join(x.get('text', '') for x in c if isinstance(x, dict))
    return ''


def timestamps(run_dir):
    """tool_use id -> [call time, result time] from the saved session files."""
    t = {}
    for f in glob.glob(str(run_dir / 'session' / '**' / '*.jsonl'), recursive=True):
        for line in open(f, encoding='utf-8', errors='replace'):
            try:
                e = json.loads(line)
            except ValueError:
                continue
            ts = e.get('timestamp')
            c = (e.get('message') or {}).get('content') if isinstance(e.get('message'), dict) else None
            if not ts or not isinstance(c, list):
                continue
            for b in c:
                if not isinstance(b, dict):
                    continue
                if b.get('type') == 'tool_use':
                    t.setdefault(b.get('id'), [None, None])[0] = ts
                elif b.get('type') == 'tool_result':
                    t.setdefault(b.get('tool_use_id'), [None, None])[1] = ts
    return t


def flatten_input(name, inp):
    path = inp.get('file_path') or inp.get('notebook_path') or inp.get('path') or ''
    pattern = inp.get('pattern') or inp.get('glob') or ''
    cmd = inp.get('command') or inp.get('prompt') or inp.get('query') or ''
    edit_old = len(inp.get('old_string') or '')
    edit_new = len(inp.get('new_string') or inp.get('content') or '')
    if name == 'MultiEdit':
        edit_old = sum(len(x.get('old_string', '')) for x in inp.get('edits', []))
        edit_new = sum(len(x.get('new_string', '')) for x in inp.get('edits', []))
    return dict(file_path=path, pattern=one_line(pattern, 500), command=one_line(cmd, CMD_MAX),
                description=one_line(inp.get('description', ''), 300),
                subagent_type=inp.get('subagent_type', ''),
                edit_old_chars=edit_old, edit_new_chars=edit_new,
                input_chars=len(json.dumps(inp)))


runs = list(csv.DictReader(open(ROOT / 'analysis/xbench/xb_runs_merged.csv', encoding='utf-8')))
run_rows, round_rows, call_rows = [], [], []

for r in runs:
    bench, run = r['bench'], r['run']
    rd = ROOT / BENCH_DIR[bench] / 'runs' / run
    meta = json.load(open(rd / 'task_meta.json', encoding='utf-8')) if (rd / 'task_meta.json').exists() else {}
    rtsv = list(csv.DictReader(open(rd / 'rounds.tsv', encoding='utf-8'), delimiter='\t'))
    ts = timestamps(rd)
    prompt = rd / 'rounds' / 'r00' / 'prompt.txt'
    run_calls = 0
    for rr in rtsv:
        k = int(rr['round'])
        tf = rd / 'rounds' / f'r{k:02d}' / 'transcript.jsonl'
        res, pending, seq, n_asst, n_res, seq_first = {}, {}, 0, 0, 0, None
        # A round can hold several `result` events (the agent said it was done, then a background task
        # woke it up). Turns, durations and tokens in each event cover only its own segment, so they are
        # summed; total_cost_usd is already a running total, so the last event's value is kept.
        SUM_RES = ('num_turns', 'duration_ms', 'duration_api_ms')
        SUM_USE = ('input_tokens', 'output_tokens', 'cache_read_input_tokens', 'cache_creation_input_tokens')
        tot = dict.fromkeys(SUM_RES + SUM_USE + ('thinking_tokens',))
        def add(key, v):
            if isinstance(v, (int, float)):
                tot[key] = (tot[key] or 0) + v
        if tf.exists():
            for line in open(tf, encoding='utf-8', errors='replace'):
                try:
                    e = json.loads(line)
                except ValueError:
                    continue
                typ = e.get('type')
                if typ == 'result':
                    res = e
                    n_res += 1
                    for key in SUM_RES:
                        add(key, e.get(key))
                    eu = e.get('usage') or {}
                    for key in SUM_USE:
                        add(key, eu.get(key))
                    add('thinking_tokens', (eu.get('output_tokens_details') or {}).get('thinking_tokens'))
                    if seq_first is None:
                        seq_first = seq
                    continue
                msg = e.get('message')
                c = msg.get('content') if isinstance(msg, dict) else None
                if not isinstance(c, list):
                    continue
                if typ == 'assistant':
                    n_asst += 1
                for b in c:
                    if not isinstance(b, dict):
                        continue
                    if typ == 'assistant' and b.get('type') == 'tool_use':
                        seq += 1
                        inp = b.get('input') or {}
                        tt = ts.get(b.get('id'), [None, None])
                        row = dict(bench=bench, run=run, round=k, seq=seq, tool_use_id=b.get('id', ''),
                                   agent='subagent' if e.get('parent_tool_use_id') else 'main',
                                   parent_tool_use_id=e.get('parent_tool_use_id') or '',
                                   tool=b.get('name', ''), **flatten_input(b.get('name', ''), inp),
                                   after_first_result=int(n_res > 0),
                                   t_call=tt[0] or '', t_result=tt[1] or '',
                                   is_error='', result_chars='', result_head='')
                        pending[b.get('id')] = row
                        call_rows.append(row)
                    elif typ == 'user' and b.get('type') == 'tool_result':
                        row = pending.get(b.get('tool_use_id'))
                        if row is not None:
                            txt = result_text(b.get('content'))
                            row.update(is_error=int(bool(b.get('is_error'))), result_chars=len(txt),
                                       result_head=one_line(txt, HEAD_MAX))
        def tv(key):
            return '' if tot[key] is None else tot[key]
        round_rows.append(dict(
            bench=bench, run=run, round=k, kind=rr.get('kind', ''), accept=rr.get('accept', ''),
            f2p=rr.get('f2p', ''), p2p=rr.get('p2p', ''), accept_committed=rr.get('accept_committed', ''),
            cum_usd=rr.get('cum_usd', ''), wall_ms=rr.get('wall_ms', ''),
            transcript=str(tf.relative_to(ROOT)).replace(os.sep, '/') if tf.exists() else '',
            tool_calls=seq, tool_calls_before_first_result=seq if seq_first is None else seq_first,
            result_events=n_res, assistant_messages=n_asst, num_turns=tv('num_turns'),
            cost_usd=res.get('total_cost_usd', ''), duration_ms=tv('duration_ms'),
            duration_api_ms=tv('duration_api_ms'),
            input_tokens=tv('input_tokens'), output_tokens=tv('output_tokens'),
            cache_read_tokens=tv('cache_read_input_tokens'),
            cache_write_tokens=tv('cache_creation_input_tokens'),
            thinking_tokens=tv('thinking_tokens'),
            stop_reason=res.get('stop_reason', ''), result_subtype=res.get('subtype', '')))
        run_calls += seq
    run_rows.append(dict(
        bench=bench, run=run, task=r['task'], instance_id=meta.get('instance_id', ''),
        repo=meta.get('repo', ''), base_commit=meta.get('base_commit', ''),
        **{c: r.get(c, '') for c in SHAPE},
        prompt_chars=len(prompt.read_text(encoding='utf-8', errors='replace')) if prompt.exists() else '',
        n_rounds=len(rtsv), r0_accept=rtsv[0]['accept'] if rtsv else '',
        final_accept=rtsv[-1]['accept'] if rtsv else '',
        total_usd=rtsv[-1].get('cum_usd', '') if rtsv else '', tool_calls_all_rounds=run_calls,
        run_dir=str(rd.relative_to(ROOT)).replace(os.sep, '/')))


def write(name, rows):
    with open(HERE / name, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f'{name}: {len(rows)} rows')


write('runs.csv', run_rows)
write('rounds.csv', round_rows)
write('tool_calls.csv', call_rows)
