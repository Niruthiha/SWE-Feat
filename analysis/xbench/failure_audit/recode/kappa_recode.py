"""Agreement for the blind v2 recode: coder A vs coder B (reliability), and each vs the adjudicated codes (tax_adj/final_codes.csv).
Cohen's kappa + raw agreement per field, n = 17. Writes recode/agreement.csv and prints a table."""
import csv, re
from collections import Counter
from pathlib import Path
R = Path(__file__).resolve().parent; S = R.parent

def norm_run(r): return r.strip()
def low(v): return (v or '').strip().lower()
def sib_present(v): v = low(v); return 'none' if (not v or v.startswith('none')) else 'named'
def wouldprev_final(v):
    v = low(v)
    if v.startswith('none'): return 'na'
    if 'would not' in v or 'would_not' in v: return 'no'
    if 'uncertain' in v or 'weak' in v: return 'uncertain'
    if 'would have prevented' in v: return 'yes'
    return 'uncertain'
def wouldprev_coder(v, sib):
    v = low(v)
    if sib == 'none': return 'na'
    return v if v in ('yes', 'no', 'uncertain') else 'uncertain'
def conv(v): return 'yes' if low(v).startswith('yes') else 'no'
def seen(v, c):
    if c == 'no': return 'na'
    v = low(v); return 'not seen' if v.startswith('not') else ('seen' if v.startswith('seen') else 'na')
def scat(v):
    v = low(v)
    if v.startswith('yes') and 'not' in v: return 'yes (not causal)'
    if v.startswith('yes'): return 'yes (causal)'
    return 'no'
def coup(v):
    v = low(v).replace(' ', '')
    for k in ('inheritance', 'protocol', 'registration', 'configuration', 'data-contract', 'none'):
        if v.startswith(k): return k
    return v or 'none'
def lens(v): return low(v)[:1]
def prim(v): return (v or '').strip().upper()[:2]

def load_final():
    out = {}
    for r in csv.DictReader(open(S / 'final_codes.csv', encoding='utf-8')):
        sp = sib_present(r['sibling_v2']); c = conv(r['convention'])
        out[norm_run(r['run'])] = dict(primary=prim(r['primary']), sibling=sp, would_prevent=wouldprev_final(r['sibling_v2']),
                                      convention=c, convention_seen=seen(r['convention_seen'], c), scattered=scat(r['scattered']),
                                      coupling=coup(r['coupling_v2']), agent_lens=lens(r['agent_lens']))
    return out
def load_coder(p):
    out = {}
    for r in csv.DictReader(open(p, encoding='utf-8')):
        sp = sib_present(r['sibling']); c = conv(r['convention'])
        out[norm_run(r['run'])] = dict(primary=prim(r['primary']), sibling=sp, would_prevent=wouldprev_coder(r['sibling_would_have_prevented'], sp),
                                      convention=c, convention_seen=seen(r['convention_seen'], c), scattered=scat(r['scattered']),
                                      coupling=coup(r['coupling']), agent_lens=lens(r['agent_lens']))
    return out
def kappa(a, b):
    n = len(a); po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b); pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / n / n
    return po, (po - pe) / (1 - pe) if pe < 1 else 1.0

F = load_final(); A = load_coder(R / 'A/codes.csv'); B = load_coder(R / 'B/codes.csv')
runs = [r for r in F if r in A and r in B]
print('runs coded by both and adjudicated:', len(runs), '| missing:', [r for r in F if r not in A or r not in B])
fields = ['primary', 'agent_lens', 'scattered', 'convention', 'convention_seen', 'sibling', 'would_prevent', 'coupling']
rows = []
print(f"{'field':16s} {'A vs B':>16s} {'A vs final':>16s} {'B vs final':>16s}")
for f in fields:
    res = []
    for X, Y in ((A, B), (A, F), (B, F)):
        po, k = kappa([X[r][f] for r in runs], [Y[r][f] for r in runs]); res.append((po, k))
    rows.append([f] + [f'{po:.2f}' for po, _ in res] + [f'{k:.2f}' for _, k in res])
    print(f"{f:16s} " + ' '.join(f"{po*17:4.0f}/17 k={k:+.2f}" for po, k in res))
w = csv.writer(open(R / 'agreement.csv', 'w', newline='')); w.writerow(['field', 'agree_AB', 'agree_AF', 'agree_BF', 'kappa_AB', 'kappa_AF', 'kappa_BF']); w.writerows(rows)
print('\nDisagreements A vs B:')
for f in fields:
    d = [(r.split('-s1')[0][-38:], A[r][f], B[r][f], F[r][f]) for r in runs if A[r][f] != B[r][f]]
    for x in d: print(f'  {f:15s} {x[0]:38s} A={x[1]:18s} B={x[2]:18s} final={x[3]}')
