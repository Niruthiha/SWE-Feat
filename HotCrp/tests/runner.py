"""Run the pilot tests against a server (default: the HotCRP reference) and apply the filters.

For each test (see pilot_tests.py for the format):
  1. Construction rules (static):
     - every set-up step is credited to a feature <= k (operation and keys sent, see registry.py);
     - local/base test: the checked request calls an operation of feature k;
       cross-cutting test: the checked request calls an operation of a feature <= k, and some set-up step
       is credited to feature k;
     - compared fields are named by the specs of features <= k.
  2. Set-up must succeed (HTTP 2xx and ok:true), unless a step says "expect_fail".
  3. Determinism: run twice, each from a fresh reset; the compared answer must be identical.
  4. Paired check (tests with feature-k set-up steps): run again without those steps; the compared answer
     (or, for a "cannot see" test with a control request by a user who IS allowed to see, the control's answer)
     must differ. NA when a removed step defines a variable a later step needs.
The compared answer = HTTP status, "ok", the listed fields, and for error answers the fields named in the
error list (message_list[].field). Message wording is never compared. A kept test's answer is recorded in
expected/<id>.json; results go to results.csv.

Run in WSL from the repo root:  python3 HotCrp/tests/runner.py [--only F03] [--no-reset]
"""
import csv, json, os, re, subprocess, sys, urllib.parse, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from registry import ORDER, KIND, OUT, KEY_FEATURE  # noqa: E402

REF = HERE.parent / 'reference'
BASE = os.environ.get('HOTCRP_URL', 'http://127.0.0.1:8080')
USERS = {u['email']: u for u in json.load(open(REF / 'state' / 'users.json', encoding='utf-8'))}

# operation -> feature, from the grouping (pilot features only count)
OPS = []
for r in csv.DictReader(open(HERE.parent / 'features' / 'operation_to_feature.csv', encoding='utf-8')):
    rx = '^' + re.sub(r'\\\{[a-z]+\\\}', r'[^/]+', re.escape(r['path'])) + '$'
    OPS.append((r['method'], re.compile(rx), r['feature'], f"{r['method']} {r['path']}"))


def op_feature(method, path):
    for m, rx, f, name in OPS:
        if m == method and rx.match(path):
            return f, name
    return None, f'{method} {path}'


def subst(x, env):
    if isinstance(x, str):
        return re.sub(r'\$\{(\w+)\}', lambda m: str(env[m.group(1)]), x)
    if isinstance(x, list):
        return [subst(v, env) for v in x]
    if isinstance(x, dict):
        return {k: subst(v, env) for k, v in x.items()}
    return x


def sent_keys(step):
    keys = set((step.get('form') or {}).keys())
    body = step.get('json')
    if isinstance(body, dict):
        keys |= set(body.keys())
    return keys - {'p', 'q', 'email', 'r', 'c', 'pid', 'action', 'user', 't'}


def step_feature(step):
    f, name = op_feature(step['method'], step['path'].split('?')[0])
    feats = [f] + [KEY_FEATURE[k] for k in sent_keys(step) if k in KEY_FEATURE]
    unknown = sorted(k for k in sent_keys(step) if k not in KEY_FEATURE)
    feats = [x for x in feats if x in ORDER]
    return (max(feats, key=ORDER.get) if feats else None), name, unknown


def call(step, env):
    path = subst(step['path'], env)
    q = subst(step.get('query') or {}, env)
    url = BASE + '/api' + path + ('?' + urllib.parse.urlencode(q) if q else '')
    headers = {}
    if step.get('as'):
        headers['Authorization'] = 'Bearer ' + USERS[step['as']]['token']
    data = None
    if 'json' in step:
        data = json.dumps(subst(step['json'], env)).encode()
        headers['Content-Type'] = 'application/json'
    elif 'form' in step:
        data = urllib.parse.urlencode(subst(step['form'], env)).encode()
        headers['Content-Type'] = 'application/x-www-form-urlencoded'
    req = urllib.request.Request(url, data=data, method=step['method'], headers=headers)
    try:
        r = urllib.request.urlopen(req, timeout=60)
        code, txt = r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        code, txt = e.code, e.read().decode()
    try:
        return code, json.loads(txt)
    except ValueError:
        return code, {'_raw': txt[:300]}


def get(obj, path):
    """Dotted path with [] mapping over lists; missing -> '<absent>'."""
    parts = path.split('.')

    def walk(o, ps):
        if not ps:
            return o
        p = ps[0]
        if p.endswith('[]'):
            o = o.get(p[:-2]) if isinstance(o, dict) else None
            if not isinstance(o, list):
                return '<absent>'
            return [walk(x, ps[1:]) for x in o]
        if isinstance(o, dict) and p in o:
            return walk(o[p], ps[1:])
        return '<absent>'
    return walk(obj, parts)


def reset():
    subprocess.run(['bash', str(REF / 'reset.sh')], check=True, capture_output=True)


def run_once(t, skip=frozenset()):
    env, notes = {}, []
    for i, s in enumerate(t['steps']):
        if i in skip:
            continue
        try:
            code, res = call(s, env)
        except KeyError as e:
            return None, f'missing variable {e}'
        ok = 200 <= code < 300 and res.get('ok') is True
        if not ok and not s.get('expect_fail'):
            msgs = [m.get('message', '') for m in res.get('message_list', [])][:2]
            notes.append(f'set-up step {i} failed: {code} {msgs}')
        for var, p in (s.get('save') or {}).items():
            v = get(res, p)
            if v == '<absent>':
                notes.append(f'step {i}: could not save {var} from {p}')
            else:
                env[var] = v
    try:
        code, res = call(t['check'], env)
    except KeyError as e:
        return None, f'missing variable {e}'
    ans = answer(code, res, t['compare'])
    if t.get('control'):
        try:
            c2, r2 = call(t['control']['request'], env)
        except KeyError as e:
            return None, f'missing variable {e}'
        ans['_control'] = answer(c2, r2, t['control']['compare'])
    return ans, '; '.join(notes)


def answer(code, res, fields):
    """Compared answer: status, ok, the spec-named fields; for error answers also the fields named in error."""
    ans = {'_status': code, 'ok': res.get('ok', '<absent>')}
    ans.update({f: get(res, f) for f in fields})
    if code >= 400 or res.get('ok') is False:
        ans['message_list[].field'] = get(res, 'message_list[].field')
    return ans


def construction(t):
    k = t['feature']
    errs = []
    credited = []
    for i, s in enumerate(t['steps']):
        f, name, unknown = step_feature(s)
        credited.append(f)
        if unknown:
            errs.append(f'step {i} sends keys no pilot spec names: {unknown}')
        if f is None:
            errs.append(f'step {i} {name}: operation not in a pilot feature')
        elif ORDER[f] > ORDER[k]:
            errs.append(f'step {i} {name} is credited to later feature {f}')
    ckf, _, cunknown = step_feature(t['check'])
    if cunknown:
        errs.append(f'check sends keys no pilot spec names: {cunknown}')
    if ckf is not None and ORDER[ckf] > ORDER[k]:
        errs.append(f'check sends keys of later feature {ckf}')
    cf, cname = op_feature(t['check']['method'], t['check']['path'].split('?')[0])
    if cf is None or cf not in ORDER:
        errs.append(f'check {cname}: operation not in a pilot feature')
    elif KIND[k] in ('local', 'base') and cf != k:
        errs.append(f'local test: check {cname} belongs to {cf}, not {k}')
    elif KIND[k] == 'cross-cutting' and ORDER[cf] > ORDER[k]:
        errs.append(f'check {cname} belongs to later feature {cf}')
    if KIND[k] == 'cross-cutting' and cf != k and k not in credited:
        errs.append('cross-cutting test: no set-up step is credited to the feature')
    allowed = {f for g, fs in OUT.items() if ORDER.get(g, 99) <= ORDER[k] for f in fs}
    bad = [f for f in t['compare'] + (t.get('control') or {}).get('compare', []) if f not in allowed]
    if t.get('control'):
        ctf, ctname = op_feature(t['control']['request']['method'], t['control']['request']['path'].split('?')[0])
        if ctf is None or ctf not in ORDER or ORDER[ctf] > ORDER[k]:
            errs.append(f'control {ctname} is not an operation of a feature <= {k}')
    if bad:
        errs.append(f'compares fields not named by specs <= {k}: {bad}')
    return errs, [i for i, f in enumerate(credited) if f == k]


def main():
    only = sys.argv[sys.argv.index('--only') + 1] if '--only' in sys.argv else None
    tests = json.load(open(HERE / 'pilot_tests.json', encoding='utf-8'))
    if only:
        tests = [t for t in tests if t['feature'] == only]
    (HERE / 'expected').mkdir(exist_ok=True)
    rows = []
    for t in tests:
        errs, k_steps = construction(t)
        row = dict(test=t['id'], feature=t['feature'], kind=KIND[t['feature']], purpose=t.get('purpose', ''),
                   construction='ok' if not errs else ' | '.join(errs), setup='', deterministic='',
                   paired='', kept=0, answer='')
        if errs:
            rows.append(row)
            continue
        reset()
        a1, n1 = run_once(t)
        reset()
        a2, n2 = run_once(t)
        row['setup'] = 'ok' if a1 is not None and not n1 else (n1 or 'failed')
        row['deterministic'] = int(a1 == a2 and a1 is not None)
        if a1 is not None and a1 != a2:
            row['deterministic'] = 'differs: ' + ', '.join(f for f in a1 if a1.get(f) != (a2 or {}).get(f))
        if k_steps:
            reset()
            a3, n3 = run_once(t, skip=frozenset(k_steps))
            if a3 is None:
                row['paired'] = 'NA (' + n3 + ')'
            elif t.get('control'):          # "cannot see" test: the allowed user's answer must change
                row['paired'] = int(a3.get('_control') != a1.get('_control'))
            else:
                row['paired'] = int(a3 != a1)
        else:
            row['paired'] = 'NA (no feature-k set-up)'
        row['kept'] = int(row['construction'] == 'ok' and row['setup'] == 'ok' and row['deterministic'] == 1
                          and row['paired'] != 0)
        row['answer'] = json.dumps(a1, ensure_ascii=False)[:300]
        if row['kept']:
            json.dump(dict(test=t['id'], feature=t['feature'], expected=a1), open(HERE / 'expected' / f"{t['id']}.json", 'w'),
                      indent=1, ensure_ascii=False)
        rows.append(row)
        print(f"{t['id']:8s} kept={row['kept']} det={row['deterministic']} paired={row['paired']} setup={row['setup'][:80]}", flush=True)
    out = HERE / ('results.csv' if not only else f'results_{only}.csv')
    with open(out, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    kept = sum(r['kept'] for r in rows)
    print(f'{kept} of {len(rows)} tests kept -> {out.name}')


if __name__ == '__main__':
    main()
