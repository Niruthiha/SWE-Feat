import json, os, sys, csv, glob
B = '$SCRATCH/beh_B'
H = os.path.expanduser('~/features')
os.makedirs(B + '/digests', exist_ok=True)

def find(bench, run):
    c = []
    if bench == 'featurebench':
        c = [H + '/fbrun/featurebench/harness/runs/' + run, H + '/fbrun/featurebench/runs/' + run, H + '/SWE-Feat/featurebench/runs/' + run]
    elif bench == 'swebench_pro':
        c = [H + '/SWE-Feat/swebench-pro/runs/' + run, H + '/fbrun/swebench-pro/runs/' + run]
    else:
        c = [H + '/SWE-Feat/deepswe/harness/runs/' + run, H + '/fbrun/deepswe/runs/' + run]
    for d in c:
        if os.path.exists(d + '/rounds/r00/transcript.jsonl'):
            return d
    return None

def short(s, n):
    s = str(s)
    return s if len(s) <= n else s[:n] + f' ...[+{len(s)-n}]'

def fmt_input(name, inp):
    if name in ('Edit', 'MultiEdit'):
        if 'edits' in inp:
            return inp.get('file_path', '') + ' | ' + ' || '.join('OLD:' + short(e.get('old_string', ''), 120) + ' NEW:' + short(e.get('new_string', ''), 250) for e in inp['edits'])
        return inp.get('file_path', '') + ' | OLD:' + short(inp.get('old_string', ''), 150) + ' | NEW:' + short(inp.get('new_string', ''), 350)
    if name == 'Write':
        return inp.get('file_path', '') + ' | ' + short(inp.get('content', ''), 300)
    if name == 'Read':
        return inp.get('file_path', '') + (f" off={inp.get('offset')} lim={inp.get('limit')}" if inp.get('offset') or inp.get('limit') else '')
    if name == 'Bash':
        return short(inp.get('command', ''), 500)
    if name == 'TodoWrite':
        return ' ; '.join(f"[{t.get('status','')[:4]}] {t.get('content','')}" for t in inp.get('todos', []))
    return short(json.dumps(inp), 400)

ok = []
for row in csv.DictReader(open(B + '/pairs.csv', encoding='utf-8-sig')):
    d = find(row['bench'], row['run'])
    out = f"{B}/digests/{row['pair']}_{row['role']}.txt"
    if not d:
        print('MISSING', row['run']); continue
    T = d + '/rounds/r00/transcript.jsonl'
    P = d + '/rounds/r00/prompt.txt'
    lines = []
    lines.append(f"RUN {row['run']} bench={row['bench']} role={row['role']} units={row['a0_units']} lines={row['a0_lines']}")
    lines.append('DIR ' + d)
    if os.path.exists(P):
        lines.append('=== PROMPT ===\n' + short(open(P, errors='replace').read(), 6000))
    lines.append('=== TRACE ===')
    step = 0; ids = {}
    for l in open(T, errors='replace'):
        try: m = json.loads(l)
        except Exception: continue
        if m.get('parent_tool_use_id'): sub = '  (sub) '
        else: sub = ''
        msg = m.get('message')
        if not isinstance(msg, dict): continue
        c = msg.get('content')
        if isinstance(c, str):
            if m.get('type') == 'user' and step == 0: continue
            lines.append(sub + 'TXT(' + m.get('type', '') + '): ' + short(c, 800)); continue
        for x in c or []:
            t = x.get('type')
            if t == 'text' and x.get('text', '').strip():
                lines.append(f"{sub}#{step} SAY: " + short(x['text'].strip(), 1500))
            elif t == 'thinking' and x.get('thinking', '').strip():
                lines.append(f"{sub}#{step} THINK: " + short(x['thinking'].strip(), 1500))
            elif t == 'tool_use':
                step += 1; ids[x['id']] = x['name']
                lines.append(f"{sub}#{step} {x['name']}: " + fmt_input(x['name'], x.get('input', {})))
            elif t == 'tool_result':
                cc = x.get('content')
                if isinstance(cc, list): cc = ' '.join(y.get('text', '') for y in cc if isinstance(y, dict))
                nm = ids.get(x.get('tool_use_id'), '')
                n = 120 if nm in ('Read', 'Edit', 'Write', 'TodoWrite') else 700
                if nm == 'Bash':
                    cc = str(cc)
                    if len(cc) > 900: cc = cc[:350] + ' ... ' + cc[-500:]
                lines.append(f"{sub}   -> " + ('ERR ' if x.get('is_error') else '') + short(cc, n).replace('\n', ' | '))
    open(out, 'w').write('\n'.join(lines))
    ok.append((out.split('/')[-1], step, os.path.getsize(out)))
for o in ok: print(*o)
