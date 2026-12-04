"""Turn HotCRP's published API description (devel/openapi.json) into a table of operations.

One row per operation: id, method, path, area (OpenAPI tag), summary, OAuth scope, read/write,
parameters, request-body fields. Reads only the public API description, not HotCRP's code.

Run in WSL:  HOTCRP_DIR=~/features/hotcrp-ref/hotcrp python3 HotCrp/features/build_ops.py
Writes:      HotCrp/features/operations.csv
"""
import csv, json, os
from pathlib import Path

SRC = Path(os.environ.get('HOTCRP_DIR', Path.home() / 'features/hotcrp-ref/hotcrp')) / 'devel/openapi.json'
OUT = Path(__file__).resolve().parent / 'operations.csv'
d = json.load(open(SRC, encoding='utf-8'))
comp = d.get('components', {})


def deref(x):
    while isinstance(x, dict) and '$ref' in x:
        node = d
        for part in x['$ref'].lstrip('#/').split('/'):
            node = node[part]
        x = {**node, **{k: v for k, v in x.items() if k != '$ref'}}
    return x


def body_fields(op):
    rb = deref(op.get('requestBody') or {})
    names = []
    for ct in (rb.get('content') or {}).values():
        sch = deref(ct.get('schema') or {})
        for part in [sch] + [deref(s) for s in sch.get('allOf', [])]:
            names += list((part.get('properties') or {}).keys())
    return sorted(set(names))


rows = []
for path, item in d['paths'].items():
    shared = [deref(p) for p in item.get('parameters', [])]
    for method, op in item.items():
        if method not in ('get', 'post', 'put', 'delete', 'patch'):
            continue
        params = shared + [deref(p) for p in op.get('parameters', [])]
        scopes = sorted({s for sec in op.get('security', []) for v in sec.values() for s in v})
        rw = 'write' if any(s.endswith(':write') or s.endswith(':admin') for s in scopes) else \
             'read' if any(s.endswith(':read') for s in scopes) else ('read' if method == 'get' else 'write')
        rows.append(dict(
            order=op.get('x-order', ''), operation=op.get('operationId', ''), method=method.upper(), path=path,
            area=';'.join(op.get('tags', [])), summary=(op.get('summary') or '').strip(),
            scope=';'.join(scopes), read_write=rw,
            params=';'.join(f"{p.get('name')}{'*' if p.get('required') else ''}" for p in params if p.get('name')),
            body_fields=';'.join(body_fields(op)),
            badges=';'.join(b.get('name', '') for b in op.get('x-badges', [])),
            deprecated=int(bool(op.get('deprecated')))))

rows.sort(key=lambda r: (r['area'], r['order'] if r['order'] != '' else 999, r['path'], r['method']))
with open(OUT, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print(f'{OUT.name}: {len(rows)} operations')
