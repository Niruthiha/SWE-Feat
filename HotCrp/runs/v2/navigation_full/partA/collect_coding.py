#!/usr/bin/env python3
"""Collect the structured coding outputs and compute Cohen's kappa between coders.
Adapted from analysis/navigation/partA/collect_coding.py (sessions have neutral ids; *_ids.csv map them to steps).

usage (repo root, WSL): python3 HotCrp/runs/v2/navigation_full/partA/collect_coding.py <sessions_root> <version>
  <sessions_root>/a/<id>/out.json   coder 1: all 40 extension steps + 40 build-phase steps
  <sessions_root>/b/<id>/out.json   coder 2, identical prompt: reliability sample (8 extension + 8 build)
  <sessions_root>/v/<id>/out.json   coder 3, variant prompt (reworded, codes shuffled, other system prompt): same 16
Writes partA/coding_<v>.csv, coding_<v>_second.csv, coding_<v>_variant.csv (design, phase, k, step, passed, code,
present, lines, evidence), kappa_<v>.csv (coder 1 vs 2 and coder 1 vs 3; extension steps, and all 16), and the raw
structured outputs to partA/raw_<v>/<coder>/<step>.json.
Kappa: Cohen's kappa on present/absent; blank when undefined (both coders give one value on every step)."""
import csv, glob, json, os, sys
S, V = sys.argv[1], sys.argv[2]
P = 'HotCrp/runs/v2/navigation_full/partA/'
steps = {r['step']: r for r in csv.DictReader(open('HotCrp/runs/v2/navigation_full/steps.csv'))}


def load(sub, idfile):
    ids = {r['session']: r['step'] for r in csv.DictReader(open(P + idfile))}
    out, cost = {}, 0.0
    raw = os.path.join(P, f'raw_{V}', sub)
    os.makedirs(raw, exist_ok=True)
    for f in sorted(glob.glob(os.path.join(S, sub, '*', 'out.json'))):
        sid = os.path.basename(os.path.dirname(f))
        st = ids[sid]
        j = json.load(open(f, encoding='utf-8'))
        cost += j.get('total_cost_usd') or 0
        out[st] = j['structured_output']
        json.dump({'session': sid, 'step': st, 'cost_usd': j.get('total_cost_usd'), 'structured_output': j['structured_output']},
                  open(os.path.join(raw, st + '.json'), 'w', encoding='utf-8'), indent=0)
    return out, cost


def write(rows, name, codes):
    with open(os.path.join(P, name), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['design', 'phase', 'k', 'step', 'passed', 'code', 'present', 'lines', 'evidence'])
        for st, so in sorted(rows.items()):
            r = steps[st]
            for code in codes:
                v = so.get(code, {'present': False, 'lines': [], 'evidence': ''})
                w.writerow([r['design'], r['phase'], r['k'], st, r['passed'], code, int(bool(v['present'])),
                            ';'.join(str(x) for x in v.get('lines', [])), (v.get('evidence') or '').replace('\n', ' ')[:500]])


c1, k1 = load('a', 'code1_ids.csv')
c2, k2 = load('b', 'code2_ids.csv')
c3, k3 = load('v', 'code3_ids.csv')
codes = list(json.load(open(P + f'schema_{V}.json'))['required'])
write(c1, f'coding_{V}.csv', codes)
write(c2, f'coding_{V}_second.csv', codes)
write(c3, f'coding_{V}_variant.csv', codes)


def kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(a) / n, sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return po, ((po - pe) / (1 - pe) if pe < 1 else None)


krows = []
for code in codes:
    r = {'code': code, 'prevalence_coder1_ext': round(sum(int(bool(c1[s][code]['present'])) for s in c1 if steps[s]['phase'] == 'extension') / 40, 3),
         'prevalence_coder1_build': round(sum(int(bool(c1[s][code]['present'])) for s in c1 if steps[s]['phase'] == 'build') / 40, 3)}
    for tag, cc in (('second', c2), ('variant', c3)):
        for scope in ('ext', 'all'):
            rel = sorted(s for s in set(c1) & set(cc) if scope == 'all' or steps[s]['phase'] == 'extension')
            a = [int(bool(c1[s][code]['present'])) for s in rel]
            b = [int(bool(cc[s][code]['present'])) for s in rel]
            po, k = kappa(a, b)
            r[f'{tag}_{scope}_n'] = len(rel)
            r[f'{tag}_{scope}_agree'] = round(po, 3)
            r[f'{tag}_{scope}_kappa'] = '' if k is None else round(k, 3)
            r[f'{tag}_{scope}_c1_present'] = sum(a)
            r[f'{tag}_{scope}_other_present'] = sum(b)
    krows.append(r)
with open(os.path.join(P, f'kappa_{V}.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(krows[0]))
    w.writeheader(); w.writerows(krows)
print(f'coder1 {len(c1)} steps ${k1:.2f}; coder2 {len(c2)} ${k2:.2f}; variant {len(c3)} ${k3:.2f}')
for r in krows:
    print(f"{r['code']:34s} ext: k2={r['second_ext_kappa']!s:6s} k3={r['variant_ext_kappa']!s:6s} | all16: k2={r['second_all_kappa']!s:6s} "
          f"k3={r['variant_all_kappa']!s:6s} | prev ext={r['prevalence_coder1_ext']} build={r['prevalence_coder1_build']}")
