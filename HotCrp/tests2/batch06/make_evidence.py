"""Write evidence/<feature>.md for the specification writers: for every kept test of the batch, the set-up steps,
the checked request and the recorded reference answer (and control), headed by the feature's out/in lists.
Modelled on the pilot evidence format. Run (repo root, WSL):  python3 HotCrp/tests2/batch06/make_evidence.py
Text bodies (offline review forms, N058) are shown as TEXT (content type) followed by the body as a JSON string.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
HC = HERE.parent.parent
T = json.load(open(HERE / 'tests.json', encoding='utf-8'))
FB = {e['id']: e for e in json.load(open(HERE / 'features_batch.json', encoding='utf-8'))}
REG = {f['id']: f for f in json.load(open(HERE.parent / 'features.json', encoding='utf-8'))}
users = {u['email']: u for u in json.load(open(HC / 'reference' / 'state' / 'fixture' / 'users.json', encoding='utf-8'))}
exp = {}
for t in T:
    p = HERE / 'expected' / f"{t['id']}.json"
    if p.exists():
        exp[t['id']] = json.load(open(p, encoding='utf-8'))['expected']


def who(e):
    if e is None:
        return '(no token)'
    u = users[e]
    r = ','.join(u['roles']) or 'no role'
    return f"{u['given_name']} {u['family_name']} <{e}> [{r}, id {u['id']}]"


def req(s):
    q = '&'.join(f'{k}={v}' for k, v in (s.get('query') or {}).items())
    body = ''
    if 'json' in s:
        body = ' JSON ' + json.dumps(s['json'], ensure_ascii=False)
    if 'form' in s:
        body = ' FORM ' + json.dumps(s['form'], ensure_ascii=False)
    if 'raw' in s:
        body = f" TEXT ({s.get('content_type', 'text/plain')}) " + json.dumps(s['raw'], ensure_ascii=False)
    note = '   (may fail; its answer is not checked)' if s.get('expect_fail') else ''
    return f"{s['method']} {s['path']}{'?' + q if q else ''}{body}   as {who(s.get('as'))}{note}"


(HERE / 'evidence').mkdir(exist_ok=True)
for fid, fb in FB.items():
    f = REG[fid]
    kept = [t for t in T if t['feature'] == fid and t['id'] in exp]
    out = [f"# Evidence for {fid} · {f['name']} ({f['kind']})", '',
           'Recorded from the running reference system. "<absent>" means the field was not in the answer.',
           'Only the listed fields were recorded; real answers contain more fields. For failures, the `field` names of',
           '`message_list` entries are recorded ("<absent>" = an entry without `field`); message wording is never checked.',
           'Every test starts from the users-only state. `${rid}`, `${r1}` … stand for review numbers and `${v1}` for a version tag, each saved from an earlier answer (`review.rid`, `review.version`); neither is ever compared.', '',
           f"Operations this spec owns: {f.get('ops', []) + fb.get('ops', [])}",
           f"Response fields this spec must name: {fb.get('out', [])}",
           f"Request keys this spec introduces: {fb.get('in', [])}",
           f"Actions this spec introduces (assignment actions sent to /assign, search actions sent to /searchaction): {fb.get('actions', [])}",
           f"Search keywords this spec introduces: {fb.get('keywords', [])}"]
    if fb.get('autoassigners'):
        out.append(f"Automatic-assignment methods (values of `autoassigner` sent to /autoassign) this spec introduces: {fb['autoassigners']}")
    if fb.get('values'):
        out.append(f"Parameter values (METHOD /path param=REGEX, matched against query or form parameters) this spec introduces: {fb['values']}")
    if fb.get('content_types'):
        out.append(f"Request body content types (METHOD /path content-type of a raw body) this spec introduces: {fb['content_types']}")
    if fb.get('scopes'):
        out.append(f"Search scopes (values of `t`) this spec introduces: {fb['scopes']}")
    out.append('')
    for t in kept:
        out.append(f"## {t['id']}: {t['purpose']}")
        i, steps = 0, t['steps']
        while i < len(steps):
            j = i
            while j + 1 < len(steps) and steps[j + 1] == steps[i]:
                j += 1
            rep = f'   (×{j - i + 1})' if j > i else ''
            out.append(f"- set-up {i + 1}{'–' + str(j + 1) if j > i else ''}: {req(steps[i])}{rep}")
            i = j + 1
        out.append(f"- **request**: {req(t['check'])}")
        if t.get('group') == 'invariant':
            out.append('- **invariant test** (the exact answer is not recorded; every assertion must hold): '
                       + '; '.join(f"`{a['field']}` {a['op']} {json.dumps(a.get('value'), ensure_ascii=False) if 'value' in a else ''}".rstrip()
                                   for a in t['assert']))
        e = exp[t['id']]
        out.append(f"- **answer**: {json.dumps({k: v for k, v in e.items() if k != '_control'}, ensure_ascii=False)}")
        if t.get('control'):
            out.append(f"- control: {req(t['control']['request'])} → {json.dumps(e.get('_control'), ensure_ascii=False)}")
        out.append('')
    (HERE / 'evidence' / f'{fid}.md').write_text('\n'.join(out), encoding='utf-8')
    print(fid, len(kept), 'kept tests')
print('evidence written')
