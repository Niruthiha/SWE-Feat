"""General test runner for all features (pilot F-features + catalogue N-features), batch by batch.

Same rules as the frozen pilot runner (../tests/runner.py), generalised to an ordered registry of all features:
  features.json : ordered list of {id, name, kind, ops: ["METHOD /path", ...] (operations the feature
                  introduces), out: [response fields its spec names], in: [request keys it introduces]}
  batchNN/tests.json, batchNN/expected/<id>.json : tests and recorded reference answers of a batch

Construction rules for a test of feature k:
  - every set-up step is credited to a feature <= k (latest of: its operation's owner, the owners of the keys it sends);
  - the check is credited to a feature <= k;
  - the test is linked to k: EITHER the check is credited to k (k's operation or k's keys),
    OR some set-up step is credited to k -- then the paired check (run without those steps) must give a
    different answer (or, for a "cannot see" test, the control's answer must differ);
  - compared fields are named by specs of features <= k.
Filters: set-up succeeds (2xx, ok:true, unless "expect_fail"); deterministic over two runs from a reset; paired check.
Two groups (reported separately):
  recorded  (default): the answer is recorded from the reference; a rebuild must give the same answer.
  invariant: "assert" lists conditions on the answer (counts, no conflicted assignee, ...), written by the test
             author, not recorded. Kept only if every condition holds on the reference in both runs; a rebuild
             must satisfy the same conditions. Used where HotCRP's exact output is arbitrary (e.g. autoassign).
Compared answer: HTTP status, ok, listed fields, and for error answers the message_list[].field names.

Run in WSL from the repo root:
  python3 HotCrp/tests2/runner2.py batch01            run batch01's tests on the reference, record expected/
  python3 HotCrp/tests2/runner2.py pilot              re-run the 68 pilot tests and compare with their frozen answers
"""
import csv, json, os, re, subprocess, sys, urllib.parse, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
HC = HERE.parent
REF = HC / 'reference'
BASE = os.environ.get('HOTCRP_URL', 'http://127.0.0.1:8080')
USERS = {u['email']: u for u in json.load(open(REF / 'state' / 'users.json', encoding='utf-8'))}

FEATS = json.load(open(HERE / 'features.json', encoding='utf-8'))
# each batch registers the response fields ("out"), request keys ("in") and extra operations of its own features in
# batchNN/features_batch.json, so batches never edit the shared registry
_by_id = {f['id']: f for f in FEATS}
for _frag in sorted(HERE.glob('batch*/features_batch.json')):
    for _e in json.load(open(_frag, encoding='utf-8')):
        _f = _by_id[_e['id']]
        for _k in ('out', 'in', 'ops', 'actions', 'keywords', 'scopes', 'autoassigners', 'values', 'content_types'):
            if _k in _e:
                _f[_k] = list(dict.fromkeys(_f.get(_k, []) + _e[_k]))
ORDER = {f['id']: i for i, f in enumerate(FEATS)}
KIND = {f['id']: f['kind'] for f in FEATS}
OUT = {f['id']: f.get('out', []) for f in FEATS}
KEY_FEATURE = {}
for f in FEATS:
    for k in f.get('in', []):
        KEY_FEATURE.setdefault(k, f['id'])          # a key belongs to the first feature that introduces it
VALUE_FEATURE = {}                                   # ('action', name) / ('keyword', 'dec:') -> first feature
for f in FEATS:
    for a in f.get('actions', []):
        VALUE_FEATURE.setdefault(('action', a), f['id'])
    for kw in f.get('keywords', []):
        VALUE_FEATURE.setdefault(('keyword', kw), f['id'])
    for sc in f.get('scopes', []):                    # search scopes: values of the `t` parameter
        VALUE_FEATURE.setdefault(('scope', sc), f['id'])
    for aa in f.get('autoassigners', []):             # automatic-assignment methods: the `autoassigner` value
        VALUE_FEATURE.setdefault(('autoassigner', aa), f['id'])
    for ct in f.get('content_types', []):             # "METHOD /path content/type": a raw body of that type
        VALUE_FEATURE.setdefault(('content_type', ct), f['id'])
PARAM_VALUES = []                                    # "METHOD /path param=REGEX": a parameter value of that form
for f in FEATS:
    for pv in f.get('values', []):
        _op, _rx = pv.rsplit(' ', 1)
        _par, _re = _rx.split('=', 1)
        PARAM_VALUES.append((_op, _par, re.compile(_re), f['id'], pv))
        VALUE_FEATURE.setdefault(('value', pv), f['id'])
OPS = []
for f in FEATS:
    for op in f.get('ops', []):
        m, p = op.split(' ', 1)
        rx = '^' + re.sub(r'\\\{[a-z]+\\\}', r'[^/]+', re.escape(p)) + '$'
        OPS.append((m, re.compile(rx), f['id'], op))
NEUTRAL = {'p', 'q', 'email', 'r', 'c', 'pid', 'action', 'user', 't', 'u'}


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
    keys = set((step.get('form') or {}).keys()) | set((step.get('query') or {}).keys())
    body = step.get('json')
    if isinstance(body, dict):
        keys |= set(body.keys())
        for par, v in body.items():                   # nested keys `parent[].child`: keys inside the objects of a list
            if isinstance(v, list):
                keys |= {f'{par}[].{c}' for r in v if isinstance(r, dict) for c in r}
    elif isinstance(body, list):
        for row in body:
            if isinstance(row, dict):
                keys |= set(row.keys())
    return {k for k in keys - NEUTRAL if '[]' not in k or k in KEY_FEATURE}   # unregistered nested keys are not keys


def step_values(step):
    """Values that identify a feature: assignment actions (rows sent to /assign) and search keywords in `q`
    (`word:` prefixes and `#` for tag search), search actions sent to /searchaction, and scope values of `t`."""
    vals = []
    body = step.get('json')
    if step['path'].split('?')[0] == '/assign' and isinstance(body, list):
        vals += [('action', r['action']) for r in body if isinstance(r, dict) and isinstance(r.get('action'), str)]
    if step['path'].split('?')[0] == '/searchaction':  # the search action named by the `action` parameter
        a = (step.get('form') or {}).get('action') or (step.get('query') or {}).get('action')
        if isinstance(a, str):
            vals.append(('action', a))
    if step['path'].split('?')[0] == '/autoassign':    # the automatic-assignment method named by `autoassigner`
        body = step.get('json') if isinstance(step.get('json'), dict) else {}
        aa = (step.get('form') or {}).get('autoassigner') or (step.get('query') or {}).get('autoassigner') or body.get('autoassigner')
        if isinstance(aa, str):
            vals.append(('autoassigner', aa))
    op = op_feature(step['method'], step['path'].split('?')[0])[1]
    if 'raw' in step:                                  # a raw body: its content type
        vals.append(('content_type', f"{op} {step.get('content_type', 'text/plain')}"))
    params = {**(step.get('form') or {}), **(step.get('query') or {})}
    for pop, par, rx, _f, pv in PARAM_VALUES:          # registered parameter values, e.g. `r=B` on GET /{p}/review
        if pop == op and isinstance(params.get(par), str) and rx.search(params[par]):
            vals.append(('value', pv))
    sc = (step.get('query') or {}).get('t')
    if isinstance(sc, str) and sc not in ('s', 'a'):  # F07's scopes (submitted papers, own papers) need no credit
        vals.append(('scope', sc))
    q = (step.get('query') or {}).get('q')
    if isinstance(q, str):
        vals += [('keyword', m + ':') for m in re.findall(r'(?<![\w#~])([a-z][a-z_-]*):', q)]
        if re.search(r'(^|[\s(])-?#', q):
            vals.append(('keyword', '#'))
    return vals


def credit_parts(step):
    """(operation owner, features of the keys sent, features of the values used, unknown keys, unknown values, op name)"""
    f, name = op_feature(step['method'], step['path'].split('?')[0])
    keys = sent_keys(step)
    vals = step_values(step)
    kf = {KEY_FEATURE[k] for k in keys if k in KEY_FEATURE}
    vf = {VALUE_FEATURE[v] for v in vals if v in VALUE_FEATURE}
    return (f, kf, vf, sorted(k for k in keys if k not in KEY_FEATURE),
            sorted(f'{a}={b}' for a, b in vals if (a, b) not in VALUE_FEATURE and a not in ('content_type', 'value')), name)


def step_feature(step):
    f, kf, vf, unk_k, unk_v, name = credit_parts(step)
    feats = [x for x in [f, *kf, *vf] if x in ORDER]
    return (max(feats, key=ORDER.get) if feats else None), name, unk_k + unk_v


def strip_keys(step, k):
    """The same request without the request keys owned by feature k (for the key-paired check)."""
    s2 = json.loads(json.dumps(step))
    for part in ('form', 'query'):
        if isinstance(s2.get(part), dict):
            s2[part] = {a: b for a, b in s2[part].items() if KEY_FEATURE.get(a) != k}
    body = s2.get('json')
    if isinstance(body, dict):
        s2['json'] = {a: ([{c: d for c, d in r.items() if KEY_FEATURE.get(f'{a}[].{c}') != k} if isinstance(r, dict) else r
                           for r in b] if isinstance(b, list) else b)
                      for a, b in body.items() if KEY_FEATURE.get(a) != k}
    elif isinstance(body, list):
        s2['json'] = [{a: b for a, b in r.items() if KEY_FEATURE.get(a) != k} if isinstance(r, dict) else r for r in body]
    return s2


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
    elif 'raw' in step:                                   # raw body, e.g. text/csv or a file upload
        data = subst(step['raw'], env).encode()
        headers['Content-Type'] = step.get('content_type', 'text/plain')
    req = urllib.request.Request(url, data=data, method=step['method'], headers=headers)
    try:
        r = urllib.request.urlopen(req, timeout=60)
        code, txt = r.status, r.read().decode(errors='replace')
    except urllib.error.HTTPError as e:
        code, txt = e.code, e.read().decode(errors='replace')
    try:
        parsed = json.loads(txt)
    except ValueError:
        return code, {'_raw': txt[:2000]}
    # an answer that is a JSON array (e.g. multi-paper downloads) is wrapped so fields can address it as `_list[]...`
    return code, parsed if isinstance(parsed, dict) else {'_list': parsed}


def get(obj, path):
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
    return walk(obj, path.split('.'))


def answer(code, res, fields):
    ans = {'_status': code, 'ok': res.get('ok', '<absent>')}
    ans.update({f: get(res, f) for f in fields})
    if code >= 400 or res.get('ok') is False:
        ans['message_list[].field'] = get(res, 'message_list[].field')
    return ans


def check_assert(a, res, env):
    """Invariant assertion on the checked answer: {"field": path, "op": ..., "value": ...}.
    ops: eq, ne, len_eq, len_le, len_ge, contains, not_contains, all_in (every element in value),
         disjoint (no element in value), unique (no repeated elements), sum_le / sum_eq (numbers)."""
    v = get(res, a['field'])
    x = subst(a.get('value'), env)
    flat = lambda z: [y for e in z for y in (e if isinstance(e, list) else [e])] if isinstance(z, list) else z
    try:
        op = a['op']
        if op == 'eq': return v == x
        if op == 'ne': return v != x
        if op == 'len_eq': return isinstance(v, list) and len(v) == x
        if op == 'len_le': return isinstance(v, list) and len(v) <= x
        if op == 'len_ge': return isinstance(v, list) and len(v) >= x
        if op == 'contains': return isinstance(v, list) and x in flat(v)
        if op == 'not_contains': return isinstance(v, list) and x not in flat(v)
        if op == 'all_in': return isinstance(v, list) and all(e in x for e in flat(v))
        if op == 'disjoint': return isinstance(v, list) and not set(map(str, flat(v))) & set(map(str, x))
        if op == 'unique': return isinstance(v, list) and len(flat(v)) == len(set(map(str, flat(v))))
        if op == 'sum_le': return isinstance(v, list) and sum(flat(v)) <= x
        if op == 'sum_eq': return isinstance(v, list) and sum(flat(v)) == x
    except Exception:
        return False
    return False


def reset():
    subprocess.run(['bash', str(REF / 'reset.sh')], check=True, capture_output=True)


def lock_reference():
    """One user of the reference at a time (batch authoring, pilot re-runs, probes): exclusive file lock."""
    import fcntl
    fh = open(REF / 'state' / '.reference.lock', 'w')
    fcntl.flock(fh, fcntl.LOCK_EX)
    return fh


def run_once(t, skip=frozenset()):
    env, notes = {}, []
    for i, s in enumerate(t['steps']):
        if i in skip:
            continue
        try:
            code, res = call(s, env)
        except KeyError as e:
            if skip:      # paired run: a step that needs a value only a skipped step saved is skipped as well
                continue
            return None, f'missing variable {e}'
        if not (200 <= code < 300 and res.get('ok') is True) and not s.get('expect_fail'):
            msgs = [m.get('message', '') for m in res.get('message_list', [])][:2] if isinstance(res.get('message_list'), list) else []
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
    if t.get('group') == 'invariant':
        # invariant test: the answer is the outcome of each assertion, not the field values
        ans = {'_status': code, 'ok': res.get('ok', '<absent>'), '_assert': [check_assert(a, res, env) for a in t['assert']]}
    else:
        ans = answer(code, res, t['compare'])
    if t.get('control'):
        try:
            c2, r2 = call(t['control']['request'], env)
        except KeyError as e:
            return None, f'missing variable {e}'
        ans['_control'] = answer(c2, r2, t['control']['compare'])
    return ans, '; '.join(notes)


def construction(t):
    k = t['feature']
    errs, credited = [], []
    if k not in ORDER:
        return [f'unknown feature {k}'], []
    for i, s in enumerate(t['steps']):
        f, name, unknown = step_feature(s)
        credited.append(f)
        if unknown:
            errs.append(f'step {i} sends keys no spec names: {unknown}')
        if f is None:
            errs.append(f'step {i} {name}: operation not owned by any feature')
        elif ORDER[f] > ORDER[k]:
            errs.append(f'step {i} {name} is credited to later feature {f}')
    cf, cname, cunknown = step_feature(t['check'])
    c_op, c_kf, c_vf = credit_parts(t['check'])[:3]
    if cunknown:
        errs.append(f'check sends keys or values no spec names: {cunknown}')
    if cf is None:
        errs.append(f'check {cname}: operation not owned by any feature')
    elif ORDER[cf] > ORDER[k]:
        errs.append(f'check {cname} is credited to later feature {cf}')
    if cf != k and k not in credited:
        errs.append('not linked to the feature: neither the check nor any set-up step is credited to it')
    if t.get('control'):
        ctf, ctname, _ = step_feature(t['control']['request'])
        if ctf is None or ORDER[ctf] > ORDER[k]:
            errs.append(f'control {ctname} is not credited to a feature <= {k}')
    allowed = {x for g, fs in OUT.items() if ORDER[g] <= ORDER[k] for x in fs}
    fields = t.get('compare', []) + (t.get('control') or {}).get('compare', []) + [a['field'] for a in t.get('assert', [])]
    if t.get('group') == 'invariant' and not t.get('assert'):
        errs.append('invariant test without assertions')
    if t.get('group') == 'invariant' and not any(a.get('op') in ('eq', 'len_eq', 'len_ge', 'contains', 'sum_eq') for a in t.get('assert', [])):
        errs.append('invariant test needs at least one assertion that cannot pass on an empty answer (eq, len_eq, len_ge, contains, sum_eq)')
    bad = [x for x in fields if x not in allowed]
    if bad:
        errs.append(f'compares fields not named by specs <= {k}: {bad}')
    # link mode: 'direct' = the check uses k's own operation or k's own action/keyword (as in the pilot);
    # 'keys' = the check is credited to k only through k's request keys (needs the key-paired check);
    # 'setup' = only set-up steps are credited to k (needs the paired check)
    mode = 'direct' if (c_op == k or k in c_vf) else 'keys' if (cf == k and k in c_kf) else 'setup'
    return errs, [i for i, f in enumerate(credited) if f == k], mode


def run_batch(name):
    bd = HERE / name
    tests = json.load(open(bd / 'tests.json', encoding='utf-8'))
    # a frozen batch is never rewritten: record into _check/ and compare with the frozen answers instead
    frozen = (HC / f'FROZEN_{name}.json').exists()
    out_dir = bd / ('_check' if frozen else 'expected')
    out_dir.mkdir(exist_ok=True)
    for old in out_dir.glob('*.json'):
        old.unlink()
    rows = []
    for t in tests:
        c = construction(t)
        errs, k_steps, mode = (c[0], c[1], c[2]) if len(c) == 3 else (c[0], [], 'setup')
        row = dict(test=t['id'], feature=t['feature'], group=t.get('group', 'recorded'), kind=KIND.get(t['feature'], '?'), purpose=t.get('purpose', ''),
                   construction='ok' if not errs else ' | '.join(errs), setup='', deterministic='', paired='', kept=0, answer='')
        if errs:
            rows.append(row)
            print(f"{t['id']:9s} CONSTRUCTION: {row['construction'][:150]}", flush=True)
            continue
        reset(); a1, n1 = run_once(t)
        reset(); a2, n2 = run_once(t)
        row['setup'] = 'ok' if a1 is not None and not n1 else (n1 or 'failed')
        row['deterministic'] = int(a1 == a2 and a1 is not None)
        if a1 is not None and a1 != a2:
            row['deterministic'] = 'differs: ' + ', '.join(f for f in a1 if a1.get(f) != (a2 or {}).get(f))
        if k_steps:
            reset(); a3, n3 = run_once(t, skip=frozenset(k_steps))
            if a3 is None:
                row['paired'] = 'NA (' + n3 + ')'
            elif t.get('control'):
                row['paired'] = int(a3.get('_control') != a1.get('_control'))
            else:
                row['paired'] = int(a3 != a1)
        else:
            row['paired'] = 'NA (no feature-k set-up)'
        # key-paired check: a check credited to k only through k's keys must answer differently without them
        row['key_paired'] = ''
        if mode == 'keys' and a1 is not None:
            t2 = dict(t, check=strip_keys(t['check'], t['feature']))
            if t.get('control'):
                t2['control'] = dict(t['control'], request=strip_keys(t['control']['request'], t['feature']))
            reset(); a4, n4 = run_once(t2)
            row['key_paired'] = int(a4 != a1) if a4 is not None else 'NA (' + n4 + ')'
        row['link'] = mode
        # linked: direct; or keys with a key-paired difference; or a paired difference from k's set-up (NA is not enough)
        linked = mode == 'direct' or row['key_paired'] == 1 or row['paired'] == 1
        holds = t.get('group') != 'invariant' or (a1 is not None and all(a1.get('_assert', [])))
        row['kept'] = int(row['setup'] == 'ok' and row['deterministic'] == 1 and row['paired'] != 0 and linked and holds)
        if not holds:
            row['construction'] = 'invariant does not hold on the reference: ' + json.dumps(a1.get('_assert') if a1 else None)
        if not linked:
            row['construction'] = (f"not linked to {t['feature']}: link={mode}, key_paired={row['key_paired']}, paired={row['paired']}"
                                   " (the answer does not depend on the feature's keys or set-up)")
        row['answer'] = json.dumps(a1, ensure_ascii=False)[:400]
        if row['kept']:
            json.dump(dict(test=t['id'], feature=t['feature'], expected=a1), open(out_dir / f"{t['id']}.json", 'w', encoding='utf-8'),
                      indent=1, ensure_ascii=False)
        rows.append(row)
        print(f"{t['id']:9s} kept={row['kept']} det={row['deterministic']} paired={row['paired']} setup={row['setup'][:100]}", flush=True)
    if frozen:
        same = sum(1 for p in (bd / 'expected').glob('*.json') if (out_dir / p.name).exists()
                   and json.load(open(p, encoding='utf-8')) == json.load(open(out_dir / p.name, encoding='utf-8')))
        n_exp = len(list((bd / 'expected').glob('*.json')))
        print(f'{name} is FROZEN: nothing rewritten; {same} of {n_exp} frozen answers reproduced (re-recorded in {name}/_check/)')
        return
    with open(bd / 'results.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for g in ('recorded', 'invariant'):
        gr = [r for r in rows if r['group'] == g]
        if gr:
            print(f'{g}: {sum(r["kept"] for r in gr)} of {len(gr)} kept')
    print(f'{sum(r["kept"] for r in rows)} of {len(rows)} tests kept -> {name}/results.csv')


def run_pilot():
    """Consistency check: runner2 must reproduce the frozen pilot answers."""
    tests = json.load(open(HC / 'tests' / 'pilot_tests.json', encoding='utf-8'))
    same = 0
    for t in tests:
        exp = json.load(open(HC / 'tests' / 'expected' / f"{t['id']}.json", encoding='utf-8'))['expected']
        reset(); got, _ = run_once(t)
        errs = construction(t)[0]
        ok = got == exp and not errs
        same += ok
        if not ok:
            print('DIFF', t['id'], errs or '', json.dumps(got)[:150])
    print(f'pilot: {same} of {len(tests)} reproduced exactly with runner2')


if __name__ == '__main__':
    _lock = lock_reference()
    run_pilot() if sys.argv[1] == 'pilot' else run_batch(sys.argv[1])
