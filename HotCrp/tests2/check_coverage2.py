"""Coverage check for a batch: everything a test of feature k checks, sends or relies on must be named in the specs
the agent can have seen up to k (SHARED.md + pilot specs + earlier batch specs + the spec of k).

For each test of feature k it requires, in SHARED.md + specs of features <= k:
  - every compared field, control field and invariant-assertion field (exact dotted path);
  - every request key sent (bodies, forms, queries, rows of JSON arrays);
  - every `field` named in a recorded error answer;
  - every operation called, as a "### METHOD /path" heading;
  - every search keyword used in a `q` parameter (the `word:` prefix, e.g. `dec:`, and upper-case operators such as OR, NOT);
  - every assignment action used (the `action` value of rows sent to /assign);
  - every string value sent for a settings key introduced by feature k (e.g. author_visibility "open").
Usage (repo root):  python3 HotCrp/tests2/check_coverage2.py batch01
"""
import json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
HC = HERE.parent
sys.path.insert(0, str(HERE))
import runner2 as R  # noqa: E402  (registry with batch fragments merged)

batch = sys.argv[1]
tests = json.load(open(HERE / batch / 'tests.json', encoding='utf-8'))
ORDER = [f['id'] for f in R.FEATS]


def spec_path(fid):
    if fid.startswith('F'):
        return HC / 'specs' / f'{fid}.md'
    b = next(f['batch'] for f in R.FEATS if f['id'] == fid)
    return HC / 'specs' / f'batch{b:02d}' / f'{fid}.md'


def keys_of(step):
    k = set((step.get('form') or {}).keys()) | set((step.get('query') or {}).keys())
    body = step.get('json')
    rows = body if isinstance(body, list) else [body] if isinstance(body, dict) else []
    for row in rows:
        if isinstance(row, dict):
            k |= set(row.keys())
    return k


def strings_for_keys(step, wanted):
    out = []
    body = step.get('json') if isinstance(step.get('json'), dict) else {}
    for src in (body, step.get('form') or {}):
        for key, v in src.items():
            if key in wanted and isinstance(v, str) and not v.startswith('${'):
                out.append(v)
    return out


missing, n = [], 0
for t in tests:
    k = t['feature']
    i = ORDER.index(k)
    text = (HC / 'specs' / 'SHARED.md').read_text(encoding='utf-8')
    for g in ORDER[:i + 1]:
        p = spec_path(g)
        if p.exists():
            text += '\n' + p.read_text(encoding='utf-8')
        elif g == k:
            missing.append(f'{k}: spec file {p.relative_to(HC)} missing')
    headings = set(re.findall(r'^###\s+`?([A-Z]+ /[^`\s]*)`?', text, re.M))
    steps = t['steps'] + [t['check']] + ([t['control']['request']] if t.get('control') else [])
    need = [('field', x) for x in t.get('compare', []) + (t.get('control') or {}).get('compare', [])]
    need += [('field', a['field']) for a in t.get('assert', [])]
    need += [('request key', x) for s in steps for x in keys_of(s)]
    for s in steps:
        op = R.op_feature(s['method'], s['path'].split('?')[0])[1]
        need.append(('operation', op))
        q = (s.get('query') or {}).get('q')
        if isinstance(q, str):
            need += [('search keyword', m + ':') for m in re.findall(r'(?<![\w#~])([a-z][a-z_-]*):', q)]
            need += [('search operator', m) for m in re.findall(r'\b(OR|AND|NOT|THEN|HIGHLIGHT)\b', q)]
        if s['path'].split('?')[0] == '/assign' and isinstance(s.get('json'), list):
            need += [('assignment action', r['action']) for r in s['json'] if isinstance(r, dict) and 'action' in r]
        mine = set(next(f for f in R.FEATS if f['id'] == k).get('in', []))
        need += [('setting value', v) for v in strings_for_keys(s, mine) if len(v) <= 40]
    exp = HERE / batch / 'expected' / f"{t['id']}.json"
    if exp.exists():
        e = json.load(open(exp, encoding='utf-8'))['expected']
        for a in (e, e.get('_control') or {}):
            for x in a.get('message_list[].field') or []:
                if x != '<absent>':
                    need.append(('error field', x))
    for kind, x in dict.fromkeys(need):
        n += 1
        if kind == 'operation':
            ok = x in headings
        elif kind == 'search keyword':          # a keyword is usually written with its argument, e.g. `au:TEXT`
            ok = re.search(r'(?<![\w.\[\]])' + re.escape(x), text) is not None
        else:
            ok = re.search(r'(?<![\w.\[\]])' + re.escape(x) + r'(?![\w\[])', text) is not None
        if not ok:
            missing.append(f'{k} ({t["id"]}): {kind} `{x}` not in SHARED.md or the specs up to {k}')
missing = list(dict.fromkeys(missing))
report = [f'{batch}: items checked: {n}', f'missing: {len(missing)}', ''] + missing
(HERE / batch / 'coverage_report.txt').write_text('\n'.join(report) + '\n', encoding='utf-8')
print('\n'.join(report[:2] + missing[:80]))
sys.exit(1 if missing else 0)
