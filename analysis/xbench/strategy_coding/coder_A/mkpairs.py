import csv, collections, sys, os
d = os.path.dirname(os.path.abspath(__file__))
rows = list(csv.DictReader(open(os.path.join(d, 'sample_src.csv'), encoding='utf-8-sig')))
by = collections.defaultdict(list)
for r in rows:
    by[r['bench']].append(r)
out = []
def num(x):
    try: return float(x)
    except: return None
for b, rs in by.items():
    print(b, len(rs), 'missing units:', sum(1 for r in rs if num(r['a0_units']) is None), 'missing lines:', sum(1 for r in rs if num(r['a0_lines']) is None))
    rs = [r for r in rs if num(r['a0_lines']) is not None]
    rs.sort(key=lambda r: (num(r['a0_lines']), r['run']))
    n = len(rs)
    terts = [rs[:n//3 + (1 if n%3>0 else 0)], None, None]
    # standard tertile split: sizes as even as possible, first tertiles get extras
    k = [n//3 + (1 if i < n%3 else 0) for i in range(3)]
    terts = [rs[:k[0]], rs[k[0]:k[0]+k[1]], rs[k[0]+k[1]:]]
    for ti, t in enumerate(terts):
        t = [r for r in t if num(r['a0_units']) is not None]
        lo = sorted(t, key=lambda r: (num(r['a0_units']), r['run']))
        hi = sorted(t, key=lambda r: (-num(r['a0_units']), r['run']))
        picks = [(1, lo[0], hi[0])]
        if b.lower().startswith('deep') and ti == 2:
            picks.append((2, lo[1], hi[1]))
        for rank, l, h in picks:
            out.append((b, ti+1, rank, l, h, min(num(r['a0_lines']) for r in t), max(num(r['a0_lines']) for r in t)))
w = csv.writer(open(os.path.join(d, 'pairs.csv'), 'w', newline='', encoding='utf-8'))
w.writerow(['pair_id','bench','lines_tertile','rank','tertile_lines_min','tertile_lines_max','role','run','task','a0_units','a0_lines'])
for i, (b, ti, rank, l, h, mn, mx) in enumerate(out, 1):
    for role, r in (('localized', l), ('scattered', h)):
        w.writerow([f'P{i:02d}', b, ti, rank, mn, mx, role, r['run'], r['task'], r['a0_units'], r['a0_lines']])
        print(f'P{i:02d}', b, ti, role, r['run'], r['a0_units'], r['a0_lines'])
