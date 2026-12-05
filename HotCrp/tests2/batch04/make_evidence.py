"""Write evidence/<feature>.md for the specification writers: for every kept test of the batch, the set-up steps,
the checked request and the recorded reference answer (and control), headed by the feature's out/in lists.
Modelled on the pilot evidence format. Run (repo root, WSL):  python3 HotCrp/tests2/batch04/make_evidence.py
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
           'Every test starts from the users-only state; `${pid}`, `${p2}`, ... stand for the paper numbers saved from earlier steps.', '',
           f"Operations this spec owns: {f.get('ops', []) + fb.get('ops', [])}",
           f"Response fields this spec must name: {fb.get('out', [])}",
           f"Request keys this spec introduces: {fb.get('in', [])}",
           f"Actions this spec introduces (assignment actions sent to /assign, search actions sent to /searchaction): {fb.get('actions', [])}",
           f"Search keywords this spec introduces: {fb.get('keywords', [])}"]
    if fb.get('scopes'):
        out.append(f"Search scopes (values of `t`) this spec introduces: {fb['scopes']}")
    out.append('')
    for t in kept:
        out.append(f"## {t['id']}: {t['purpose']}")
        for i, s in enumerate(t['steps']):
            out.append(f'- set-up {i + 1}: {req(s)}')
        out.append(f"- **request**: {req(t['check'])}")
        e = exp[t['id']]
        out.append(f"- **answer**: {json.dumps({k: v for k, v in e.items() if k != '_control'}, ensure_ascii=False)}")
        if t.get('control'):
            out.append(f"- control: {req(t['control']['request'])} → {json.dumps(e.get('_control'), ensure_ascii=False)}")
        out.append('')
    (HERE / 'evidence' / f'{fid}.md').write_text('\n'.join(out), encoding='utf-8')
    print(fid, len(kept), 'kept tests')
print('evidence written')
