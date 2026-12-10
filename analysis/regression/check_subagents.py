"""Sensitivity check: does the main effort result depend on the two runs that used subagents?

Main model (published, RQ4): partial Spearman correlation between places (a0_units) and round-0
tool calls, controlling for lines changed and mean folder distance, per benchmark. Partial
Spearman = rank everything, regress the ranks of x and y on the ranks of the controls, and
correlate the residuals. 95% interval from 2,000 bootstrap resamples of runs.

Variants:
  all runs                          the published model (should give +.59 / +.46 / +.46)
  without subagent runs             drops valibot (DeepSWE) and formats (FeatureBench)
  y = calls incl. subagent calls    keeps all runs, adds the subagents' calls to the outcome
  without multi-segment runs        drops the 10 runs whose round 0 had several result events

Standard library only. Run from the repo root:
  python3 analysis/regression/check_subagents.py > analysis/regression/check_subagents.txt
"""
import csv
import random

ROWS = list(csv.DictReader(open('analysis/regression/runs_132.csv', encoding='utf-8')))
BENCHES = [('featurebench', 'FeatureBench'), ('swebench_pro', 'SWE-bench Pro'), ('deepswe', 'DeepSWE')]


def ranks(v):
    order = sorted(range(len(v)), key=lambda i: v[i])
    r = [0.0] * len(v)
    i = 0
    while i < len(v):
        j = i
        while j + 1 < len(v) and v[order[j + 1]] == v[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def solve(A, b):
    n = len(A)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c]))
        M[c], M[p] = M[p], M[c]
        if abs(M[c][c]) < 1e-12:
            raise ZeroDivisionError
        for r in range(n):
            if r != c:
                f = M[r][c] / M[c][c]
                M[r] = [a - f * bb for a, bb in zip(M[r], M[c])]
    return [M[i][n] / M[i][i] for i in range(n)]


def resid(y, Z):
    X = [[1.0] + list(z) for z in Z]
    k = len(X[0])
    XtX = [[sum(x[i] * x[j] for x in X) for j in range(k)] for i in range(k)]
    Xty = [sum(x[i] * yy for x, yy in zip(X, y)) for i in range(k)]
    b = solve(XtX, Xty)
    return [yy - sum(bi * xi for bi, xi in zip(b, x)) for x, yy in zip(X, y)]


def pearson(a, b):
    n = len(a)
    ma, mb = sum(a) / n, sum(b) / n
    sab = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    saa = sum((x - ma) ** 2 for x in a)
    sbb = sum((y - mb) ** 2 for y in b)
    return sab / (saa * sbb) ** 0.5


def partial_spearman(d, y):
    x = ranks([float(r['a0_units']) for r in d])
    yy = ranks([float(r[y]) for r in d])
    c1 = ranks([float(r['a0_lines']) for r in d])
    c2 = ranks([float(r['a0_dist_mean']) for r in d])
    Z = list(zip(c1, c2))
    return pearson(resid(x, Z), resid(yy, Z))


def boot(d, y, B=2000, seed=1):
    rng = random.Random(seed)
    out = []
    while len(out) < B:
        s = [d[rng.randrange(len(d))] for _ in d]
        try:
            out.append(partial_spearman(s, y))
        except ZeroDivisionError:
            continue
    out.sort()
    return out[int(0.025 * B)], out[int(0.975 * B) - 1]


VARIANTS = [
    ('all runs (published model)', 'tool_calls', lambda r: True),
    ('without the 2 subagent runs', 'tool_calls', lambda r: r['used_subagent'] == '0'),
    ('y = tool calls incl. subagent calls', 'tool_calls_with_subagents', lambda r: True),
    ('without the 10 multi-segment runs', 'tool_calls', lambda r: r['multi_segment'] == '0'),
]

print('Partial Spearman: places (a0_units) vs round-0 tool calls | lines changed, mean folder distance')
print('95% bootstrap interval, 2,000 resamples of runs\n')
for b, name in BENCHES:
    print(name)
    for label, y, keep in VARIANTS:
        d = [r for r in ROWS if r['bench'] == b and keep(r)]
        rho = partial_spearman(d, y)
        lo, hi = boot(d, y)
        print(f'  {label:<38} n={len(d):<3} rho={rho:+.2f}  [{lo:+.2f}, {hi:+.2f}]')
    print()
