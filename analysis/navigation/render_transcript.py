#!/usr/bin/env python3
"""Render one run's round-0 transcript as line-numbered plain text, for reading by a blind coding session.

What is kept (in order of the stream-json file rounds/r00/transcript.jsonl):
  - the user prompt (from rounds/r00/prompt.txt; stream-json does not echo it), in full;
  - every assistant text message, in full;
  - every tool call with its full input (all fields, JSON-encoded where not a string);
  - every tool result, cut to CAP characters (default 3000), with a marker saying how much was cut;
  - a marker where the agent sent a "done" message (a `result` event) and the session went on.
Subagent calls and results are rendered too, marked [SUBAGENT].
What is left out: thinking (empty in the traces), token/cost events, rate-limit and retry events,
run id, benchmark name and the grader's verdict (the transcript never contains the verdict).

Each rendered line starts with its line number ("  123| "). Calls are numbered #1, #2, ... in the order they
appear in the file (main thread and subagent together); the mapping call number -> tool_use_id -> line is
written next to the text as <out>.map.json so coded evidence lines can be joined to the event log.

Usage: python3 render_transcript.py <run_dir> <out.txt> [cap]
"""
import json
import os
import sys

CAP = 3000


def result_text(c):
    if isinstance(c, str):
        return c
    if isinstance(c, list):
        out = []
        for x in c:
            if isinstance(x, dict):
                if x.get('type') == 'text':
                    out.append(x.get('text', ''))
                elif x.get('type') == 'image':
                    out.append('[image]')
                else:
                    out.append(x.get('text', '') or '')
        return '\n'.join(out)
    return ''


def fmt_input(name, inp):
    """Full tool input as readable lines."""
    lines = []
    if name == 'Bash':
        lines.append('command:')
        lines += ['    ' + l for l in (inp.get('command') or '').split('\n')]
        for k, v in inp.items():
            if k != 'command':
                lines.append(f'{k}: {v}')
        return lines
    for k, v in inp.items():
        if isinstance(v, str) and '\n' in v:
            lines.append(f'{k}:')
            lines += ['    ' + l for l in v.split('\n')]
        else:
            lines.append(f'{k}: {v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)}')
    return lines


def render(run_dir, cap=CAP):
    tdir = os.path.join(run_dir, 'rounds', 'r00')
    out = []          # rendered lines without numbers
    cmap = []         # (call_no, tool_use_id, call_line, result_line, agent)
    pending = {}

    def add(s):
        out.extend(s.split('\n'))

    prompt = open(os.path.join(tdir, 'prompt.txt'), encoding='utf-8', errors='replace').read().rstrip('\n')
    add('=== USER PROMPT (the task the agent was given) ===')
    add(prompt)
    add('=== END OF PROMPT ===')
    add('')
    n_call = 0
    n_result_events = 0
    for raw in open(os.path.join(tdir, 'transcript.jsonl'), encoding='utf-8', errors='replace'):
        raw = raw.strip()
        if not raw:
            continue
        try:
            e = json.loads(raw)
        except ValueError:
            continue
        t = e.get('type')
        sub = bool(e.get('parent_tool_use_id'))
        tag = '[SUBAGENT] ' if sub else ''
        if t == 'assistant':
            for c in e.get('message', {}).get('content', []) or []:
                if not isinstance(c, dict):
                    continue
                if c.get('type') == 'text' and c.get('text', '').strip():
                    add(f'--- {tag}AGENT MESSAGE ---')
                    add(c['text'].rstrip())
                elif c.get('type') == 'tool_use':
                    n_call += 1
                    add(f'--- {tag}TOOL CALL #{n_call}: {c.get("name")} ---')
                    line = len(out)  # the header line
                    out.extend(fmt_input(c.get('name'), c.get('input') or {}))
                    pending[c.get('id')] = n_call
                    cmap.append({'call': n_call, 'tool_use_id': c.get('id'), 'call_line': line,
                                 'result_line': None, 'agent': 'subagent' if sub else 'main'})
        elif t == 'user':
            m = e.get('message', {})
            cont = m.get('content') if isinstance(m, dict) else None
            if not isinstance(cont, list):
                continue
            for c in cont:
                if isinstance(c, dict) and c.get('type') == 'tool_result':
                    k = pending.get(c.get('tool_use_id'))
                    txt = result_text(c.get('content'))
                    err = ' (error)' if c.get('is_error') else ''
                    add(f'--- {tag}RESULT of #{k if k else "?"}{err} ---')
                    line = len(out)  # the header line
                    if len(txt) > cap:
                        txt = txt[:cap] + f'\n[... TRUNCATED: {len(txt) - cap} more characters of this result not shown ...]'
                    add(txt if txt.strip() else '(empty)')
                    if k:
                        cmap[k - 1]['result_line'] = line
                elif isinstance(c, dict) and c.get('type') == 'text' and not sub and c.get('text', '').strip():
                    # text the harness injected as a user turn (e.g. background-task notices)
                    add('--- MESSAGE TO AGENT ---')
                    add(c['text'].rstrip()[:cap])
        elif t == 'result':
            n_result_events += 1
            add('--- [the agent ended its turn here: it reported it was done] ---')
    numbered = [f'{i:5d}| {l}' for i, l in enumerate(out, 1)]
    return '\n'.join(numbered) + '\n', cmap, n_result_events


if __name__ == '__main__':
    run_dir, dst = sys.argv[1], sys.argv[2]
    cap = int(sys.argv[3]) if len(sys.argv) > 3 else CAP
    text, cmap, nres = render(run_dir, cap)
    os.makedirs(os.path.dirname(dst) or '.', exist_ok=True)
    open(dst, 'w', encoding='utf-8').write(text)
    json.dump({'cap': cap, 'calls': cmap, 'result_events': nres}, open(dst + '.map.json', 'w'), indent=0)
