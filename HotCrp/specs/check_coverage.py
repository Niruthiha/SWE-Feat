"""Coverage check: everything a test at step k checks or sends must appear in the specs up to k.

For each pilot feature k (in order), the specs SHARED.md + F(1..k).md must mention:
  - every field a test of feature k compares (and its control compares), as the exact dotted path;
  - every request key a test of feature k sends (set-up steps, checked request, control);
  - every `field` name that appears in an error answer recorded for a test of feature k;
  - every operation (METHOD /path template) a test of feature k calls, as a "### METHOD /path" heading.
Run in WSL or Windows from the repo root:  python3 HotCrp/specs/check_coverage.py
Writes HotCrp/specs/coverage_report.txt; exit code 1 if anything is missing.
"""
import csv, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TESTS = HERE.parent / 'tests'
sys.path.insert(0, str(TESTS))
from registry import PILOT  # noqa: E402

ORDER = [f for f, _, _ in PILOT]
tests = json.load(open(TESTS / 'pilot_tests.json', encoding='utf-8'))
OPS = []
for r in csv.DictReader(open(HERE.parent / 'features' / 'operation_to_feature.csv', encoding='utf-8')):
    rx = '^' + re.sub(r'\\\{[a-z]+\\\}', r'[^/]+', re.escape(r['path'])) + '$'
    OPS.append((r['method'], re.compile(rx), r['path']))


def op_name(step):
    path = step['path'].split('?')[0]
    for m, rx, tpl in OPS:
        if m == step['method'] and rx.match(path):
            return f'{m} {tpl}'
    return f"{step['method']} {path}"


def keys(step):
    k = set((step.get('form') or {}).keys())
    body = step.get('json')
    if isinstance(body, dict):
        k |= set(body.keys())
    elif isinstance(body, list):
        for row in body:
            k |= set(row.keys())
    k |= set((step.get('query') or {}).keys())
    return k


missing, checked = [], 0
for i, f in enumerate(ORDER):
    text = (HERE / 'SHARED.md').read_text(encoding='utf-8')
    for g in ORDER[:i + 1]:
        p = HERE / f'{g}.md'
        if not p.exists():
            missing.append(f'{f}: spec file {g}.md missing')
            continue
        text += '\n' + p.read_text(encoding='utf-8')
    headings = set(re.findall(r'^###\s+`?([A-Z]+ /[^`\s]*)`?', text, re.M))
    need = []
    for t in [t for t in tests if t['feature'] == f]:
        steps = t['steps'] + [t['check']] + ([t['control']['request']] if t.get('control') else [])
        need += [('field', x, t['id']) for x in t['compare'] + (t.get('control') or {}).get('compare', [])]
        need += [('request key', x, t['id']) for s in steps for x in keys(s)]
        need += [('operation', op_name(s), t['id']) for s in steps]
        exp = TESTS / 'expected' / f"{t['id']}.json"
        if exp.exists():
            e = json.load(open(exp, encoding='utf-8'))['expected']
            for a in (e, e.get('_control') or {}):
                for x in a.get('message_list[].field') or []:
                    if x != '<absent>':
                        need.append(('error field', x, t['id']))
    seen = set()
    for kind, x, tid in need:
        if (kind, x) in seen:
            continue
        seen.add((kind, x))
        checked += 1
        ok = (x in headings) if kind == 'operation' else (re.search(r'(?<![\w.\[\]])' + re.escape(x) + r'(?![\w\[])', text) is not None)
        if not ok:
            missing.append(f'{f}: {kind} `{x}` (first needed by {tid}) not in SHARED.md or specs {ORDER[0]}..{f}')

report = [f'items checked: {checked}', f'missing: {len(missing)}', ''] + missing
(HERE / 'coverage_report.txt').write_text('\n'.join(report) + '\n', encoding='utf-8')
print('\n'.join(report[:2] + missing[:60]))
sys.exit(1 if missing else 0)
