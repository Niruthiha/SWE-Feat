"""Build tests2/features.json: the ordered registry of all features.
Pilot F-features: operations from features/operation_to_feature.csv, fields/keys from the frozen tests/registry.py.
Catalogue N-features: operations from features/catalogue.csv; 'out' and 'in' are filled batch by batch when tests are written.
An operation belongs to the first feature in the order that lists it. Existing entries' out/in are kept on rebuild."""
import csv, json, re, sys
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent / 'tests'))
from registry import PILOT, OUT, IN
old = {f['id']: f for f in json.load(open(H / 'features.json'))} if (H / 'features.json').exists() else {}
group_ops = {}
for r in csv.DictReader(open(H.parent / 'features/operation_to_feature.csv', encoding='utf-8')):
    if r['feature']:
        group_ops.setdefault(r['feature'], []).append(f"{r['method']} {r['path']}")
feats, owned = [], set()
# pilot assignment actions and search keywords (values that identify a feature; see runner2.step_values)
PILOT_VALUES = {'F11': dict(actions=['primary', 'secondary', 'conflict', 'tag', 'clearreview']),
                'F07': dict(keywords=['ti:', 'au:']), 'F08': dict(keywords=['#'])}
# POST /papers is in F03's group but F03's spec leaves it untested; the catalogue feature N007 (bulk import) owns it
NOT_OWNED = {'F03': {'POST /papers'}}
for fid, name, kind in PILOT:
    ops = [o for o in group_ops.get(fid, []) if o not in owned and o not in NOT_OWNED.get(fid, set())]; owned |= set(ops)
    keys = IN.get(fid, []) + (['tag'] if fid == 'F11' else [])   # F11: the 'tag' field of a tag-assignment row
    feats.append(dict(id=fid, name=name, kind=kind, size=None, batch=0, ops=ops, out=OUT.get(fid, []), **{'in': keys},
                      actions=PILOT_VALUES.get(fid, {}).get('actions', []), keywords=PILOT_VALUES.get(fid, {}).get('keywords', [])))
for r in csv.DictReader(open(H.parent / 'features/catalogue.csv', encoding='utf-8')):
    ops = re.findall(r'\b(GET|POST|DELETE|PUT|PATCH)\s+(/[^\s;,)]+)', r['operations'])
    ops = [f'{m} {p.split("?")[0]}' for m, p in ops]
    mine = [o for o in dict.fromkeys(ops) if o not in owned]; owned |= set(mine)
    o = old.get(r['id'], {})
    feats.append(dict(id=r['id'], name=r['name'], kind=r['kind'], size=r['size'], batch=None, ops=o.get('ops', mine),
                      out=o.get('out', []), **{'in': o.get('in', [])}, actions=o.get('actions', []), keywords=o.get('keywords', [])))
# batch numbers from catalogue.md headings "Batch N ... (N001–N010)"
md = (H.parent / 'features/catalogue.md').read_text(encoding='utf-8')
for b, a, z in re.findall(r'### Batch\s+(\d+)[^\n]*?\(N(\d{3})(?:\s*[–-]\s*N(\d{3}))?[;)]', md):
    for f in feats:
        if f['id'].startswith('N') and int(a) <= int(f['id'][1:]) <= int(z or a):
            f['batch'] = int(b)
json.dump(feats, open(H / 'features.json', 'w'), indent=1)
print(len(feats), 'features;', sum(1 for f in feats if f['id'].startswith('N') and f['batch'] is None), 'N-features without batch;',
      'new ops owned by N-features:', sum(len(f['ops']) for f in feats if f['id'].startswith('N')))
