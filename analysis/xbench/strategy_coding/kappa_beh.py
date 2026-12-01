import csv, collections, re
S='$SCRATCH/'
A = {(r['pair_id'].replace('P0','P'), r['role'][0].upper()): r for r in csv.DictReader(open(S+'beh_A/codes.csv', encoding='utf-8-sig'))}
B = {(r['pair'], r['role'][0].upper()): r for r in csv.DictReader(open(S+'beh_B/codes.csv', encoding='utf-8-sig'))}
MAP = [('anchor-and-patch','A'),('anchor and patch','A'),('gap-inventory','F'),('gap inventory','F'),('recall-direct','B'),('recall direct','B'),
       ('anchor-then-propagate','E'),('anchor then propagate','E'),('new module','C'),('central-file','B'),('central file','B'),('survey-then-layered','D'),('survey then layered','D')]
def bmap(s):
    s = s.lower()
    for k, v in MAP:
        if k in s: return v
    return '?' + s[:20]
def amap(s): return (s.strip() or '?')[0].upper()
keys = sorted(set(A) & set(B)); print('runs matched', len(keys))
def kappa(a, b):
    n = len(a); po = sum(x == y for x, y in zip(a, b)) / n; ca, cb = collections.Counter(a), collections.Counter(b)
    pe = sum(ca[c] * cb[c] for c in set(a) | set(b)) / n / n; return po, (po - pe) / (1 - pe)
a = [amap(A[k]['strategy_primary']) for k in keys]; b = [bmap(B[k]['strategy_primary']) for k in keys]
po, k = kappa(a, b); print('strategy (B mapped to A types): agreement %.0f%% kappa %.2f' % (po*100, k))
for kk, x, y in zip(keys, a, b):
    if x != y: print('  disagree', kk, 'A', x, '| B', B[kk]['strategy_primary'][:40])
def yn_wiring(s): s = s.lower(); return 'none' if ('none' in s or 'incidental' in s or 'absent' in s) and 'pass' not in s else 'pass'
a = [yn_wiring(A[k]['connection_handling']) for k in keys]; b = [yn_wiring(B[k]['connection_handling']) for k in keys]
po, k = kappa(a, b); print('explicit wiring pass yes/no: agreement %.0f%% kappa %.2f' % (po*100, k))
print('  wiring pass by role, A:', collections.Counter((kk[1], x) for kk, x in zip(keys, a)), ' B:', collections.Counter((kk[1], x) for kk, x in zip(keys, b)))
def tim(s): s = s.lower(); return 'interleaved' if 'interleav' in s or 'per layer' in s or 'per-layer' in s else ('end' if 'end' in s else s[:12])
a = [tim(A[k]['verification_timing']) for k in keys]; b = [tim(B[k]['verification_timing']) for k in keys]
po, k = kappa(a, b); print('verification timing: agreement %.0f%% kappa %.2f' % (po*100, k))
