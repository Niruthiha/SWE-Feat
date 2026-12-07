"""Default vs modular on spec version 2, over the features both ran (k = 0..LAST).

Usage (WSL, from HotCrp/runs):  python3 compare_conditions.py [LAST=100]
Reads v2/<cond>/report.csv (report.py), v2/<cond>/modularity.csv (measure_modularity.py), v2/<cond>/CAUSES.csv.
Writes v2/COMPARISON.md and v2/propagation_chart.svg.
"""
import csv, statistics as st, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
V2 = HERE / 'v2'
LAST = int(sys.argv[1]) if len(sys.argv) > 1 else 100
CONDS = ['default', 'modular']


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def rows(cond, name):
    return {int(r['k']): r for r in csv.DictReader(open(V2 / cond / name, encoding='utf-8')) if int(r['k']) <= LAST}


REP = {c: rows(c, 'report.csv') for c in CONDS}
MOD = {c: rows(c, 'modularity.csv') for c in CONDS}
K = sorted(set(REP['default']) & set(REP['modular']))


def col(R, key, ks):
    return [num(R[k][key]) for k in ks if k in R and num(R[k][key]) is not None]


def mean(v):
    return st.mean(v) if v else float('nan')


def med(v):
    return st.median(v) if v else float('nan')


def cross(c, t):
    return next((k for k in K if num(REP[c][k]['code_tokens_est']) >= t), None)


out = [f'# Default vs modular, spec version 2, features 0–{LAST}', '',
       'Both designs built the same features in the same order with the same specs (v2), tests, model '
       '(claude-opus-5-5), CLI (2.1.310) and 100k context window; only the design sentence in the prompt differs. '
       f'The default run went on to feature 110; the modular run was stopped after feature {LAST} (user decision), '
       f'so every number here covers features 0–{LAST} for both.', '',
       '**Run notes.** Steps set aside and rerun from the previous step\'s snapshot (kept in the run folders): '
       'default 47–54 and modular 76 (sign-in expired; the agent never ran), modular 98 (stopped by hand during '
       'grading). Default steps 0–46 ran under machinery freeze a45c9070, all later steps under d01d3a45 '
       '(only the run driver changed: a stop on sign-in failure).', '']

# 1. effort
out += ['## 1. Cost and effort', '', '| | default | modular | modular vs default |', '|---|---|---|---|']
for lab, key, fmt, agg in [('agent cost ($)', 'cost_usd', '{:.2f}', sum), ('tool calls', 'tool_calls', '{:.0f}', sum),
                           ('compactions', 'compactions', '{:.0f}', sum)]:
    a, b = agg(col(REP['default'], key, K)), agg(col(REP['modular'], key, K))
    out.append(f'| {lab} | {fmt.format(a)} | {fmt.format(b)} | {100 * (b / a - 1):+.0f}% |')
for lab, key in [('code lines after the last feature', 'code_lines'), ('code tokens after the last feature', 'code_tokens_est')]:
    a, b = num(REP['default'][K[-1]][key]), num(REP['modular'][K[-1]][key])
    out.append(f'| {lab} | {a:.0f} | {b:.0f} | {100 * (b / a - 1):+.0f}% |')
a, b = num(MOD['default'][K[-1]]['py_files']), num(MOD['modular'][K[-1]]['py_files'])
out.append(f'| Python files after the last feature | {a:.0f} | {b:.0f} | |')
a, b = med(col(REP['default'], 'share_read', K)), med(col(REP['modular'], 'share_read', K))
out.append(f'| share of the existing code read per feature (median) | {a:.2f} | {b:.2f} | |')
out.append('')

# 2. failures by cause
out += ['## 2. Failures by cause', '',
        'Every failing test was checked against the specs (and later specs) before a cause was given; '
        'notes in `v2/<cond>/CAUSES.csv`.', '',
        '| | default | modular |', '|---|---|---|']
for c in CONDS:
    pass
last = {c: REP[c][K[-1]] for c in CONDS}
for lab, key in [('failing tests after the last feature', 'failing_tests'), ('… agent', 'fail_agent'),
                 ('… spec', 'fail_spec'), ('… test', 'fail_test')]:
    out.append(f"| {lab} | {last['default'][key]} | {last['modular'][key]} |")
for c in CONDS:
    pass
ever = {}
for c in CONDS:
    causes = {r['test']: r['cause'] for r in csv.DictReader(open(V2 / c / 'CAUSES.csv', encoding='utf-8'))}
    failed = set()
    for k in K:
        failed |= {t for t in (REP[c][k].get('failing') or '').split() if t}
    ever[c] = (len(failed), sum(1 for t in failed if causes.get(t) == 'agent'), sum(1 for t in failed if causes.get(t) == 'spec'))
out.append(f"| tests that failed at any step | {ever['default'][0]} | {ever['modular'][0]} |")
out.append(f"| … agent / spec | {ever['default'][1]} / {ever['default'][2]} | {ever['modular'][1]} / {ever['modular'][2]} |")
out.append(f"| features with a failing new test | {sum(1 for k in K if REP['default'][k]['new_passed'] != REP['default'][k]['new_total'])} "
           f"| {sum(1 for k in K if REP['modular'][k]['new_passed'] != REP['modular'][k]['new_total'])} |")
out.append('')

# 3. code size thresholds
out += ['## 3. After the code passed 100k tokens', '']
c100 = {c: cross(c, 100000) for c in CONDS}
c150 = {c: cross(c, 150000) for c in CONDS}
out += [f"Code passed 100k tokens at feature {c100['default']} (default) and {c100['modular']} (modular); "
        f"150k at {c150['default'] if c150['default'] is not None else '– (feature 102, after this range)'} and {c150['modular']}.", '',
        '| features | design | cost per feature ($) | tool calls per feature | compactions per feature | share of code read (median) | lines read (median) |',
        '|---|---|---|---|---|---|---|']


def band(c, ks, lab):
    R = REP[c]
    out.append(f"| {lab} | {c} | {mean(col(R, 'cost_usd', ks)):.2f} | {mean(col(R, 'tool_calls', ks)):.1f} | "
               f"{mean(col(R, 'compactions', ks)):.2f} | {med(col(R, 'share_read', ks)):.3f} | {med(col(R, 'lines_read', ks)):.0f} |")


for c in CONDS:
    band(c, [k for k in K if k < c100[c]], f'before 100k (< {c100[c]})')
    band(c, [k for k in K if k >= c100[c]], f'after 100k (≥ {c100[c]})')
both = max(c100.values())
for c in CONDS:
    band(c, [k for k in K if k >= both], f'{both}–{K[-1]}: both above 100k')
out += ['', f'Features {both}–{K[-1]} are the same features with both code bases above 100k tokens. '
        'Later features are also larger, so a before/after split mixes code size with feature difficulty; '
        'the same-features rows do not.', '']

# 4. modularity
out += ['## 4. Is the modular code more modular?', '',
        'Static measures from `measure_modularity.py` (method and limits in its docstring). '
        '**Propagation cost**: the share of pairs of parts (u, v) where a change to v can reach u through '
        'dependencies (MacCormack, Rusnak and Baldwin 2006); lower means a change reaches fewer parts. '
        '**Core**: the largest group of mutually dependent parts, as a share of all parts. '
        'The default design keeps its code in one file, so its file graph has one node; the comparable graph is '
        'the one between top-level functions and classes ("definitions"). Strict ignores calls on other objects '
        '(`obj.m()`); lenient links them when only one class defines the method.', '',
        '| after feature | design | files | definitions | file propagation cost | definition propagation cost (strict / lenient) | definition core (strict) |',
        '|---|---|---|---|---|---|---|']
for k in [25, 50, 75, K[-1]]:
    for c in CONDS:
        m = MOD[c][k]
        out.append(f"| {k} | {c} | {m['py_files']} | {m['defs']} | {num(m['file_pc']):.3f} | "
                   f"{num(m['def_pc_strict']):.3f} / {num(m['def_pc_lenient']):.3f} | {num(m['def_core_strict']):.3f} |")
out.append('')

# matched size
out += ['**At matched code size** (propagation cost tends to fall as a graph grows, and the modular code is larger; '
        'here steps are grouped by code size in tokens, and the mean over the steps of each design in the band is shown):', '',
        '| code size (tokens) | default: steps, definition PC strict / lenient | modular: steps, definition PC strict / lenient |',
        '|---|---|---|']
for lo in range(25000, 175000, 25000):
    cells = []
    for c in CONDS:
        ks = [k for k in K if lo <= num(REP[c][k]['code_tokens_est']) < lo + 25000]
        if ks:
            cells.append(f"{len(ks)}, {mean(col(MOD[c], 'def_pc_strict', ks)):.3f} / {mean(col(MOD[c], 'def_pc_lenient', ks)):.3f}")
        else:
            cells.append('–')
    out.append(f'| {lo // 1000}k–{(lo + 25000) // 1000}k | {cells[0]} | {cells[1]} |')
out.append('')

# change impact
out += ['**What each feature changed** (from the code before to the code after the step; features 1–'
        f'{K[-1]}):', '', '| | default | modular |', '|---|---|---|']
ks1 = [k for k in K if k >= 1]
for lab, key, f in [('existing definitions modified, share (median)', 'share_defs_modified', med),
                    ('existing definitions modified, share (mean)', 'share_defs_modified', mean),
                    ('existing definitions modified, count (median)', 'defs_modified', med),
                    ('definitions added (median)', 'defs_added', med),
                    ('existing files modified, share (median)', 'share_files_modified', med),
                    ('existing files modified, count (median)', 'files_modified', med),
                    ('files added (median)', 'files_added', med)]:
    a, b = f(col(MOD['default'], key, ks1)), f(col(MOD['modular'], key, ks1))
    out.append(f'| {lab} | {a:.3f} | {b:.3f} |' if 'share' in lab else f'| {lab} | {a:.1f} | {b:.1f} |')
out += ['', 'Limits: static analysis of Python only; dynamic dispatch, `getattr` and registries are not seen. '
        'A file depends on another when it uses something defined there (MacCormack, Rusnak and Baldwin 2006): '
        'an import, a field of the passed-in `services` object (-> the file of that field\'s class), or a use of '
        '`store` / `router`. Receiving the `services` container itself adds no dependency (rule changed '
        '2026-12-07; the imports-only and old-rule values are in modularity.csv as file_pc_imports and file_pc_container).', '']
(V2 / 'COMPARISON.md').write_text('\n'.join(out) + '\n', encoding='utf-8')

# chart: definition propagation cost (strict) per feature, both designs
W, H, L, R_, T, B = 760, 360, 56, 110, 40, 44
ys = [num(MOD[c][k]['def_pc_strict']) for c in CONDS for k in K if k >= 5]
ymax = max(ys) * 1.1
X = lambda k: L + (W - L - R_) * k / K[-1]
Y = lambda v: T + (H - T - B) * (1 - v / ymax)
colors = {'default': '#2a6fdb', 'modular': '#d9822b'}
svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="sans-serif" font-size="12">',
       f'<rect width="{W}" height="{H}" fill="#fff"/>',
       f'<text x="{L}" y="22" font-size="14" fill="#222">Propagation cost between functions and classes (strict), per feature</text>']
for i in range(5):
    v = ymax * i / 4
    svg.append(f'<line x1="{L}" x2="{W - R_}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="#e5e5e5"/>')
    svg.append(f'<text x="{L - 6}" y="{Y(v) + 4:.1f}" text-anchor="end" fill="#666">{v:.2f}</text>')
for k in range(0, K[-1] + 1, 10):
    svg.append(f'<text x="{X(k):.1f}" y="{H - B + 16}" text-anchor="middle" fill="#666">{k}</text>')
svg.append(f'<text x="{(L + W - R_) / 2}" y="{H - 8}" text-anchor="middle" fill="#444">feature step (k); first 5 steps left out (tiny code)</text>')
for c in CONDS:
    pts = ' '.join(f'{X(k):.1f},{Y(num(MOD[c][k]["def_pc_strict"])):.1f}' for k in K if k >= 5)
    svg.append(f'<polyline points="{pts}" fill="none" stroke="{colors[c]}" stroke-width="2"/>')
    v = num(MOD[c][K[-1]]['def_pc_strict'])
    svg.append(f'<text x="{X(K[-1]) + 6:.1f}" y="{Y(v) + 4:.1f}" fill="#222">{c} {v:.3f}</text>')
    k1 = c100[c]
    svg.append(f'<line x1="{X(k1):.1f}" x2="{X(k1):.1f}" y1="{T}" y2="{H - B}" stroke="{colors[c]}" stroke-dasharray="3,3"/>')
    svg.append(f'<text x="{X(k1) + 3:.1f}" y="{T + 12 + (14 if c == "modular" else 0)}" fill="#444">{c}: 100k tokens</text>')
lx = W - R_ + 8
for i, c in enumerate(CONDS):
    svg.append(f'<rect x="{lx}" y="{T + 60 + 18 * i}" width="12" height="3" fill="{colors[c]}"/>')
    svg.append(f'<text x="{lx + 16}" y="{T + 65 + 18 * i}" fill="#222">{c}</text>')
svg.append('</svg>')
(V2 / 'propagation_chart.svg').write_text('\n'.join(svg), encoding='utf-8')
print('\n'.join(out))
