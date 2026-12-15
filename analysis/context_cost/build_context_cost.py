#!/usr/bin/env python3
"""Where the bill comes from, and when the context was compacted: 132 benchmark runs (round 0) and 444 HotCRP steps.

Run in WSL from the repo root:  ~/navenv/bin/python analysis/context_cost/build_context_cost.py
Reads the transcripts, the saved sessions, and the two published event logs (for each call's activity type).
Writes run_activity.csv, run_context.csv, compactions.csv. See README.md for the method and the columns.
"""
import csv, glob, json, os, re, sys, tarfile
from collections import defaultdict, Counter
csv.field_size_limit(10**9)
sys.path.insert(0, 'HotCrp/runs/v2/navigation_full')
from navlib import CODE_EXT
OUT = 'analysis/context_cost'
CPT = 4
# list prices in US dollars per token, recovered from the reported run costs (README.md); cache writes are $8 per million for
# the 1-hour cache and $5 for the 5-minute cache (subagents), so each run's own average write price is used
P_IN, P_READ, P_OUT = 4e-6, 0.2e-6, 20e-6
ACT = {'search_symbol': 'search', 'search_text': 'search', 'find_files': 'list', 'list_dir': 'list', 'read_whole': 'read_whole',
       'read_part': 'read_part', 'read_doc': 'read_doc_test', 'read_test': 'read_doc_test', 'run_tests': 'run_tests',
       'run_code': 'run_code', 'edit': 'edit', 'create_file': 'edit', 'git_history': 'git', 'review_changes': 'git',
       'subagent': 'other_calls', 'plan': 'other_calls', 'other': 'other_calls'}
CATS = ['start', 'search', 'list', 'read_whole', 'read_part', 'read_doc_test', 'run_tests', 'run_code', 'edit', 'git', 'other_calls',
        'thinking', 'agent_text', 'compaction_summary', 'other_messages']
READF = ['f_read_whole', 'f_read_part', 'f_read_doc', 'f_read_test']


def lines(fh):
    for l in fh:
        try:
            yield json.loads(l)
        except ValueError:
            pass


def rlen(c):
    if isinstance(c, str):
        return len(c)
    return sum(len(x.get('text', '')) for x in c or [] if isinstance(x, dict))


def final_usage(handles):
    """message id -> (output tokens, thinking tokens), final values from the saved session files"""
    d = {}
    for fh in handles:
        for e in lines(fh):
            if e.get('type') == 'assistant':
                u = e['message'].get('usage') or {}
                d[e['message'].get('id')] = (u.get('output_tokens') or 0, (u.get('output_tokens_details') or {}).get('thinking_tokens') or 0)
    return d


def analyse(path, fin, evs, key):
    """evs: event-log rows of the run in transcript order. Returns per-category numbers and context facts."""
    threads, order, res = {}, 0, []
    call_cat, call_mix, call_ev = {}, {}, {}
    nmain = 0
    for e in lines(open(path, encoding='utf8')):
        t = e.get('type')
        th = threads.setdefault(e.get('parent_tool_use_id') or 'main', [])
        if t == 'system' and e.get('subtype') == 'compact_boundary':
            md = e.get('compact_metadata') or {}
            th.append(dict(compact=True, pre=md.get('pre_tokens'), post=md.get('post_tokens'), trigger=md.get('trigger'),
                           calls_before=nmain, after_done=len(res) > 0))
        elif t == 'result':
            res.append(e)
        elif t == 'assistant':
            m = e['message']
            u = m.get('usage') or {}
            ctx = (u.get('input_tokens') or 0) + (u.get('cache_read_input_tokens') or 0) + (u.get('cache_creation_input_tokens') or 0)
            if m.get('model') == '<synthetic>' or ctx == 0:
                continue
            if not th or th[-1].get('compact') or th[-1]['id'] != m['id']:
                th.append(dict(id=m['id'], ctx=ctx, cr=u.get('cache_read_input_tokens') or 0, text=0, calls=[], results=[], msgs=0, hasth=False))
            r = th[-1]
            for b in m['content']:
                if b['type'] == 'text':
                    r['text'] += len(b['text'])
                elif b['type'] == 'tool_use':
                    ev = evs[order]
                    assert ev['tool'] == b['name'], (path, order)
                    order += 1
                    nmain += not e.get('parent_tool_use_id')
                    r['calls'].append((b['id'], len(json.dumps(b['input'], ensure_ascii=False))))
                    call_cat[b['id']] = ACT[ev['type']]
                    call_ev[b['id']] = ev
                    fl = sorted({ACT[k[2:]] for k in ev if k.startswith('f_') and ev[k] == '1'} - {'other_calls'})
                    call_mix[b['id']] = fl or [ACT[ev['type']]]
                else:
                    r['hasth'] = True
        elif t == 'user' and th and not th[-1].get('compact'):
            c = e['message'].get('content')
            for b in (c if isinstance(c, list) else [dict(type='text', text=c)]):
                if b.get('type') == 'tool_result':
                    th[-1]['results'].append((b['tool_use_id'], rlen(b.get('content'))))
                elif b.get('type') == 'text':
                    th[-1]['msgs'] += len(b['text'])
    assert order == len(evs), (path, order, len(evs))
    mu = Counter()
    for k, v in (res[-1]['modelUsage'].items() if res else []):
        for a in ('inputTokens', 'outputTokens', 'cacheReadInputTokens', 'cacheCreationInputTokens', 'thinkingTokens'):
            mu[a] += v.get(a) or 0
    think_total = mu['thinkingTokens']
    reqs_all = [r for th in threads.values() for r in th if not r.get('compact')]
    exact = all(r['id'] in fin for r in reqs_all)
    # output and thinking per request
    if exact:
        for r in reqs_all:
            r['out'], r['think'] = fin[r['id']]
    else:  # no saved session: thinking = growth of the context that the visible characters do not explain, scaled to the reported total
        for th in threads.values():
            for a, b in zip(th, th[1:] + [None]):
                if a.get('compact'):
                    continue
                vis = (a['text'] + sum(n for _, n in a['calls'])) * VIS
                ret = (sum(n for _, n in a['results']) + a['msgs']) * RET
                g = (b['ctx'] - a['ctx']) if b and not b.get('compact') else vis + ret
                a['vis'], a['raw'] = vis, max(0, g - vis - ret)
        s = sum(r['raw'] for r in reqs_all) or 1
        for r in reqs_all:
            r['think'] = think_total * r['raw'] / s
            r['out'] = r['vis'] + r['think']
    # one row per request: its thinking and visible output, what it did, and what the results before it were
    for tname, th in threads.items():
        prev, n = None, 0
        for r in th:
            if r.get('compact'):
                prev = 'compaction'
                continue
            n += 1
            evs_r = [call_ev[c] for c, _ in r['calls']]
            pe = [call_ev[c] for c, _ in prev['results'] if c in call_ev] if isinstance(prev, dict) else []
            TURNS.append(dict(key, thread='main' if tname == 'main' else 'sub', turn=n, ctx=r['ctx'], think=round(r['think']),
                              visible=round(max(0, r['out'] - r['think'])), exact=int(exact),
                              does=';'.join(e['type'] for e in evs_r) or 'text_only',
                              before_first_edit=evs_r[0]['before_first_edit'] if evs_r else '',
                              after_first_done=evs_r[0]['after_first_done'] if evs_r else '',
                              edit_targets=';'.join(e['targets'] for e in evs_r if e['type'] in ('edit', 'create_file')),
                              after=('start' if prev is None else 'compaction' if prev == 'compaction' else ';'.join(e['type'] for e in pe) or 'text_only'),
                              after_error=int(any(e['is_error'] == '1' for e in pe)),
                              after_result_chars=sum(n2 for _, n2 in prev['results']) if isinstance(prev, dict) else 0))
            prev = r
    P = {c: Counter() for c in CATS}
    chk = Counter()
    for th in threads.values():
        seg, req_no = [], 0                # items in context order: (category, tokens, estimate at 4 chars per token, mix or None)
        sysprefix = None
        for i, r in enumerate(th):
            if r.get('compact'):
                seg = None
                continue
            req_no += 1
            nxt = th[i + 1] if i + 1 < len(th) else None
            if not seg:
                if sysprefix is None:      # first request: system prompt, tool definitions, task prompt
                    sysprefix = r['cr']
                    seg = [('start', r['ctx'], None, None)]
                    P['start']['added'] += r['ctx']
                else:                      # first request after a compaction
                    st = min(sysprefix or r['cr'], r['ctx'])
                    seg = [('start', st, None, None), ('compaction_summary', r['ctx'] - st, None, None)]
                    P['compaction_summary']['added'] += r['ctx'] - st
            # the request reads everything now in the context: the first `cr` tokens from the cache, the rest is new
            left = r['cr']
            for c, tok, est, mix in seg:
                rd = min(left, tok)
                left -= rd
                P[c]['carried'] += tok
                P[c]['cache_read'] += rd
                P[c]['written'] += tok - rd
                if est is not None:
                    P[c]['est_carried'] += est
                if mix:
                    for m in mix:
                        P[m]['carried_mix'] += tok / len(mix)
                else:
                    P[c]['carried_mix'] += tok
            chk['carried'] += sum(x[1] for x in seg)
            chk['ctx'] += r['ctx']
            chk['cr_requests'] += r['cr']
            if nxt and nxt.get('compact'):  # the compaction call re-reads the cached prefix once more
                left = r['cr']
                chk['cr_compaction_est'] += r['cr']
                for c, tok, est, mix in seg:
                    rd = min(left, tok)
                    left -= rd
                    P[c]['cache_read'] += rd
            # what this request adds
            vis = max(0, r['out'] - r['think'])
            chars = r['text'] + sum(n for _, n in r['calls']) or 1
            new = [('thinking', r['think'], None, None)]
            P['thinking']['generated'] += r['think']
            if r['text'] or not r['calls']:
                new.append(('agent_text', vis * r['text'] / chars if r['calls'] else vis, r['text'] / CPT, None))
            for cid, n in r['calls']:
                new.append((call_cat[cid], vis * n / chars, n / CPT, call_mix[cid]))
            for c, tok, _, _ in new[1:]:
                P[c]['generated'] += tok
            if nxt is None:
                grow = r['out']
            elif nxt.get('compact'):
                grow = (nxt['pre'] or 0) - r['ctx']
            else:
                grow = nxt['ctx'] - r['ctx']
            ret = grow - r['out']
            rc = sum(n for _, n in r['results']) + r['msgs']
            if ret < 0:
                if nxt and not nxt.get('compact'):
                    chk['neg'] += 1
                    f = max(0, grow) / r['out'] if r['out'] else 0
                    new = [(c, tok * f, est, mix) for c, tok, est, mix in new]
                ret = 0
            if ret and rc:
                if r['msgs']:
                    new.append(('other_messages', ret * r['msgs'] / rc, r['msgs'] / CPT, None))
                for cid, n in r['results']:
                    new.append((call_cat[cid], ret * n / rc, n / CPT, call_mix[cid]))
                    P[call_cat[cid]]['returned'] += ret * n / rc
                    chk['ret_tok'] += ret * n / rc
                    chk['ret_ch'] += n
            elif ret and r['results']:       # results with no text: framing tokens only
                for cid, n in r['results']:
                    new.append((call_cat[cid], ret / len(r['results']), 0, call_mix[cid]))
                    P[call_cat[cid]]['returned'] += ret / len(r['results'])
            elif ret:
                new.append(('other_messages', ret, 0, None))
            chk['vis_tok'] += vis
            chk['vis_ch'] += chars
            for c, tok, _, _ in new:
                P[c]['added'] += tok
            seg += new
    cost = res[-1]['total_cost_usd']
    cw = mu['cacheCreationInputTokens']
    pw = (cost - mu['inputTokens'] * P_IN - mu['cacheReadInputTokens'] * P_READ - mu['outputTokens'] * P_OUT) / cw
    for c in CATS:
        P[c]['usd_read'] = P[c]['cache_read'] * P_READ
        P[c]['usd_write'] = P[c]['written'] * pw
        P[c]['usd_generate'] = P[c]['generated'] * P_OUT
    if any(r.get('compact') for th in threads.values() for r in th):
        # the calls that write the summaries are billed but not shown as turns: their output and input are what is left over
        P['compaction_summary']['generated'] += mu['outputTokens'] - sum(P[c]['generated'] for c in CATS)
        P['compaction_summary']['usd_generate'] += cost - sum(P[c][k] for c in CATS for k in ('usd_read', 'usd_write', 'usd_generate'))
    main = threads['main']
    reqs = [r for r in main if not r.get('compact')]
    info = dict(key, exact_turn_tokens=int(exact), turns=len(reqs_all), main_turns=len(reqs), tool_calls_all=order,
                compactions=sum(1 for r in main if r.get('compact')), peak_context=max(r['ctx'] for r in reqs),
                billed_cache_read=mu['cacheReadInputTokens'], billed_cache_write=mu['cacheCreationInputTokens'],
                billed_input=mu['inputTokens'], billed_output=mu['outputTokens'], thinking_tokens=think_total,
                cost_usd=cost, cache_write_price=round(pw * 1e6, 3),
                cost_attributed=round(sum(P[c][k] for c in CATS for k in ('usd_read', 'usd_write', 'usd_generate')), 4), carried_total=round(chk['carried']),
                cache_read_rebuilt=round(chk['cr_requests'] + chk['cr_compaction_est']),
                est_carried_tools_text=round(sum(P[c]['est_carried'] for c in CATS)), negative_growth_turns=chk['neg'])
    comps, n = [], 0
    for i, r in enumerate(main):
        if r.get('compact'):
            comps.append(dict(key, compaction=len(comps) + 1, after_turn=n, turns_in_run=len(reqs), after_call=r['calls_before'], calls_in_run=order,
                              position=round(n / len(reqs), 3), trigger=r['trigger'], context_before=r['pre'], context_after=r['post'],
                              after_first_done=int(r['after_done'])))
        else:
            n += 1
    return P, info, comps, chk


def rereads(evs, comps):
    """for each compaction: reads between it and the next one, and which of them name a repository file read before it"""
    read_in, searches = defaultdict(set), defaultdict(set)
    out = [Counter() for _ in comps]
    files = [set() for _ in comps]
    for e in evs:
        if e['after_first_done'] != '0' or e['agent'] != 'main':
            continue
        ph = int(e['compactions_before'])
        if ph:
            out[ph - 1]['calls_until_next'] += 1
        if any(e[f] == '1' for f in READF):
            fs = [x for x in e['repo_targets'].split(';') if x.endswith(CODE_EXT)]
            if ph and fs:
                out[ph - 1]['reads'] += 1
                old = [f for f in fs if any(p < ph for p in read_in[f])]
                if old:
                    out[ph - 1]['rereads'] += 1
                    out[ph - 1]['rtok'] += int(e['result_tokens_est'])
                    files[ph - 1] |= set(old)
            for f in fs:
                read_in[f].add(ph)
    for c, o, f in zip(comps, out, files):
        c.update(calls_until_next=o['calls_until_next'], reads_after=o['reads'], rereads_after=o['rereads'], files_reread=len(f),
                 reread_any=int(o['rereads'] > 0), reread_tokens_est=o['rtok'])


jobs = []
E = defaultdict(list)
for r in csv.DictReader(open('analysis/navigation/events.csv', encoding='utf-8')):
    E[r['bench'], r['run']].append(r)
R132 = list(csv.DictReader(open('analysis/regression/runs_132.csv', encoding='utf-8')))
for r in R132:
    d = {'featurebench': 'featurebench', 'swebench_pro': 'swebench-pro', 'deepswe': 'deepswe'}[r['bench']] + '/runs/' + r['run']
    jobs.append((dict(study='benchmark', group=r['bench'], phase='round 0', run=r['run'], passed=r['r0_pass']), d + '/rounds/r00/transcript.jsonl',
                 ('files', sorted(glob.glob(d + '/session/**/*.jsonl', recursive=True))), E[r['bench'], r['run']]))
HE = defaultdict(list)
for r in csv.DictReader(open('HotCrp/runs/v2/navigation_full/events.csv', encoding='utf-8')):
    HE[r['step']].append(r)
for s in csv.DictReader(open('HotCrp/runs/v2/navigation_full/steps.csv', encoding='utf-8')):
    jobs.append((dict(study='hotcrp', group=s['design'], phase=s['phase'], run=s['step'], passed=s['passed']), s['dir'] + '/transcript.jsonl',
                 ('tar', s['dir'] + '/session.tar'), HE[s['step']]))


def load(src):
    if src[0] == 'files':
        return final_usage([open(p, encoding='utf8') for p in src[1]])
    with tarfile.open(src[1]) as t:
        return final_usage([t.extractfile(m) for m in t.getmembers() if m.isfile() and m.name.endswith('.jsonl')])


VIS = RET = None
TURNS = []
fins = [load(j[2]) for j in jobs]
results, ratio = [None] * len(jobs), Counter()
has = [bool(f) for f in fins]
for ok in (True, False):       # runs with a saved session first: they give the tokens-per-character rates for the 2 without one
    for i, (key, path, _, evs) in enumerate(jobs):
        if has[i] == ok:
            results[i] = analyse(path, fins[i], evs, key)
            for k in ('ret_tok', 'ret_ch', 'vis_tok', 'vis_ch'):
                ratio[k] += results[i][3][k]
    VIS, RET = ratio['vis_tok'] / ratio['vis_ch'], ratio['ret_tok'] / ratio['ret_ch']
    if ok:
        print('tokens per character: written by the agent %.3f, returned by tools %.3f (4 characters per token = 0.25)' % (VIS, RET))

fields = ['added', 'generated', 'returned', 'carried', 'cache_read', 'written', 'carried_mix', 'est_carried']
usd = ['usd_read', 'usd_write', 'usd_generate']
with open(OUT + '/run_activity.csv', 'w', newline='', encoding='utf-8') as fh:
    w = csv.writer(fh)
    w.writerow(['study', 'group', 'phase', 'run', 'activity'] + fields + usd)
    for P, info, _, _ in results:
        for c in CATS:
            if any(P[c].values()):
                w.writerow([info['study'], info['group'], info['phase'], info['run'], c] + [round(P[c][f]) for f in fields] + [round(P[c][f], 6) for f in usd])
allc = []
for (key, path, _, evs), (P, info, comps, _) in zip(jobs, results):
    if comps:
        rereads(evs, comps)
    info.update(compaction_turns=' '.join(str(c['after_turn']) for c in comps),
                reads_after_compaction=sum(c['reads_after'] for c in comps) if comps else '',
                rereads_after_compaction=sum(c['rereads_after'] for c in comps) if comps else '',
                reread_after_compaction=int(any(c['reread_any'] for c in comps)) if comps else '')
    allc += comps
for name, rows in (('run_context', [r[1] for r in results]), ('compactions', allc)):
    with open(f'{OUT}/{name}.csv', 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

TURNS.sort(key=lambda t: (t['study'], t['group'], t['phase'], t['run'], t['thread'], t['turn']))
with open(OUT + '/turns.csv', 'w', newline='', encoding='utf-8') as fh:
    w = csv.DictWriter(fh, fieldnames=list(TURNS[0]))
    w.writeheader()
    w.writerows(TURNS)

# checks
sc = {r['step']: r for r in csv.DictReader(open('HotCrp/runs/v2/navigation_full/step_navigation.csv', encoding='utf-8'))}
a = b = x = y = diff = 0
for _, info, comps, _ in results:
    if info['study'] == 'hotcrp':
        s = sc[info['run']]
        diff += int(s['compactions_in_transcript']) != sum(1 for c in comps if not c['after_first_done'])
        a += int(s['reads_after_compaction']); b += int(s['rereads_after_compaction'])
        x += sum(c['reads_after'] for c in comps); y += sum(c['rereads_after'] for c in comps)
print('compaction counts that differ from step_navigation.csv:', diff)
print('reads / re-reads after a compaction: step_navigation.csv', a, b, '| here', x, y)
print('turns where the context grew by less than the agent wrote:', sum(r[1]['negative_growth_turns'] for r in results), 'of', sum(r[1]['turns'] for r in results))
print('runs without per-turn tokens:', [r[1]['run'] for r in results if not r[1]['exact_turn_tokens']])
