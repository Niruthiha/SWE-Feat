#!/usr/bin/env python3
"""Render one HotCRP step's transcript as line-numbered plain text, for reading by a blind coding session.

Adapted from analysis/navigation/render_transcript.py (same rules), for the HotCRP step folders
runs/v2/<design>/<NNN-Fid>/ (transcript.jsonl, prompt.txt). What is kept, in the order of transcript.jsonl:
  - the user prompt (prompt.txt; stream-json does not echo it), in full;
  - every assistant text message, in full;
  - every tool call with its full input;
  - every tool result, cut to CAP characters (default 3000), with a marker saying how much was cut;
  - every context compaction: a marker line, then the summary the agent continued from (the user-turn text that
    follows a `compact_boundary` event), in full up to 15,000 characters;
  - a marker where the agent sent a "done" message (a `result` event).
Subagent calls and results are marked [SUBAGENT] (no HotCRP step used one).
Left out: thinking (empty in the traces), token/cost/rate-limit/status events, design name, step id, grade.
The folder path, design and step are never written into the text.

Each rendered line starts with its line number ("  123| "). Calls are numbered #1, #2, ... in file order; the map
call number -> tool_use_id -> line is written next to the text as <out>.map.json.

Usage: python3 render_transcript.py <step_dir> <out.txt> [cap]
"""
import json
import os
import sys

CAP = 3000
SUMMARY_CAP = 15000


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


def render(step_dir, cap=CAP):
    out, cmap, pending = [], [], {}

    def add(s):
        out.extend(s.split('\n'))

    prompt = open(os.path.join(step_dir, 'prompt.txt'), encoding='utf-8', errors='replace').read().rstrip('\n')
    add('=== USER PROMPT (the task the agent was given) ===')
    add(prompt)
    add('=== END OF PROMPT ===')
    add('')
    n_call, n_result_events, n_compact, after_compact = 0, 0, 0, False
    for raw in open(os.path.join(step_dir, 'transcript.jsonl'), encoding='utf-8', errors='replace'):
        raw = raw.strip()
        if not raw:
            continue
        try:
            e = json.loads(raw)
        except ValueError:
            continue
        t = e.get('type')
        if t == 'system' and e.get('subtype') == 'compact_boundary':
            n_compact += 1
            after_compact = True
            add(f'--- [CONTEXT COMPACTED ({n_compact}): the conversation so far was replaced by a summary; '
                'the agent continued from the summary below] ---')
            continue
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
                    line = len(out)
                    out.extend(fmt_input(c.get('name'), c.get('input') or {}))
                    pending[c.get('id')] = n_call
                    cmap.append({'call': n_call, 'tool_use_id': c.get('id'), 'call_line': line,
                                 'result_line': None, 'agent': 'subagent' if sub else 'main', 'compactions_before': n_compact})
        elif t == 'user':
            m = e.get('message', {})
            cont = m.get('content') if isinstance(m, dict) else None
            if isinstance(cont, str) and after_compact and not sub:
                cont = [{'type': 'text', 'text': cont}]
            if not isinstance(cont, list):
                continue
            for c in cont:
                if isinstance(c, dict) and c.get('type') == 'tool_result':
                    k = pending.get(c.get('tool_use_id'))
                    txt = result_text(c.get('content'))
                    err = ' (error)' if c.get('is_error') else ''
                    add(f'--- {tag}RESULT of #{k if k else "?"}{err} ---')
                    line = len(out)
                    if len(txt) > cap:
                        txt = txt[:cap] + f'\n[... TRUNCATED: {len(txt) - cap} more characters of this result not shown ...]'
                    add(txt if txt.strip() else '(empty)')
                    if k:
                        cmap[k - 1]['result_line'] = line
                elif isinstance(c, dict) and c.get('type') == 'text' and not sub and c.get('text', '').strip():
                    if after_compact:
                        add('--- SUMMARY THE AGENT CONTINUED FROM ---')
                        s = c['text'].rstrip()
                        if len(s) > SUMMARY_CAP:
                            s = s[:SUMMARY_CAP] + f'\n[... TRUNCATED: {len(s) - SUMMARY_CAP} more characters of the summary not shown ...]'
                        add(s)
                        add('--- END OF SUMMARY ---')
                        after_compact = False
                    else:
                        add('--- MESSAGE TO AGENT ---')
                        add(c['text'].rstrip()[:cap])
        elif t == 'result':
            n_result_events += 1
            add('--- [the agent ended its turn here: it reported it was done] ---')
    numbered = [f'{i:5d}| {l}' for i, l in enumerate(out, 1)]
    return '\n'.join(numbered) + '\n', cmap, n_result_events, n_compact


if __name__ == '__main__':
    step_dir, dst = sys.argv[1], sys.argv[2]
    cap = int(sys.argv[3]) if len(sys.argv) > 3 else CAP
    text, cmap, nres, ncomp = render(step_dir, cap)
    os.makedirs(os.path.dirname(dst) or '.', exist_ok=True)
    open(dst, 'w', encoding='utf-8').write(text)
    json.dump({'cap': cap, 'calls': cmap, 'result_events': nres, 'compactions': ncomp}, open(dst + '.map.json', 'w'), indent=0)
