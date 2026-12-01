"""make_tables.py -- markdown tables for results.md from interfaces_tests.csv / interfaces_desc.csv / interfaces_runs.csv."""
import numpy as np, pandas as pd
from pathlib import Path
O = Path(__file__).resolve().parent
T = pd.read_csv(O / 'interfaces_tests.csv'); D = pd.read_csv(O / 'interfaces_desc.csv'); R = pd.read_csv(O / 'interfaces_runs.csv')
BN = {'featurebench': 'FB', 'swebench_pro': 'SWE-Pro', 'deepswe': 'DS'}
def f(x, k=2):
    return '–' if pd.isna(x) else (f'{x:.{k}f}' if isinstance(x, (float, np.floating)) else str(x))
out = []
# Table 1 descriptives
ok = R[R.status == 'ok']
rows = [('runs computed / all', lambda d, b: f"{len(d)} / {int((R.bench == b).sum())}"),
        ('changed files E (median)', lambda d, b: f(d.E_n.median(), 0)),
        ('1-hop dependencies (median)', lambda d, b: f(d.deps1.median(), 1)),
        ('2+-hop dependencies (median)', lambda d, b: f(d.deep.median(), 1)),
        ('1-hop callers (median)', lambda d, b: f(d.callers1.median(), 1)),
        ('distinct files read (median)', lambda d, b: f(d.files_read_all.median(), 0))]
out.append('| | FB | SWE-Pro | DS |\n|---|---|---|---|')
for lab, fn in rows: out.append(f'| {lab} | ' + ' | '.join(fn(ok[ok.bench == b], b) for b in BN) + ' |')
def drow(lab, stat, pct=True, k=2):
    cells = []
    for b in BN:
        x = D[(D.bench == b) & (D.stat == stat)]
        if not len(x): cells.append('–'); continue
        x = x.iloc[0]; v = x.value
        if pd.isna(v): cells.append('–'); continue
        s = f'{100 * v:.0f}%' if pct else f'{v:.{k}f}'
        if not pd.isna(x.lo): s += f' [{100 * x.lo:.0f}, {100 * x.hi:.0f}]' if pct else f' [{x.lo:.{k}f}, {x.hi:.{k}f}]'
        s += f' (n={int(x.n)})'
        cells.append(s)
    out.append(f'| {lab} | ' + ' | '.join(cells) + ' |')
out.append('\n| measure (95% bootstrap CI) | FB | SWE-Pro | DS |\n|---|---|---|---|')
drow('dep_read_cov, median', 'median dep_read_cov', pct=False)
drow('dep_read_cov, mean', 'mean dep_read_cov', pct=False)
drow('runs reading >= 1 one-hop dependency', 'share runs reading >=1 1-hop dependency')
drow('runs reading or grepping >= 1 one-hop dependency', 'share runs touching (read or targeted grep) >=1 1-hop dependency')
drow('dep_read_share, median', 'median dep_read_share', pct=False)
drow('dep_read_share, mean', 'mean dep_read_share', pct=False)
drow('runs reading any 2+-hop dependency (deep_read)', 'share runs reading any 2+-hop dependency')
drow('... beyond package-entry facades', 'share runs reading any 2+-hop dependency beyond entry facades')
drow('caller_read_cov, mean', 'mean caller_read_cov', pct=False)
drow('runs reading >= 1 one-hop caller', 'share runs reading >=1 1-hop caller')
drow('dep_read_cov_x (entries as facades), mean', 'mean dep_read_cov_x (entries as facades)', pct=False)
drow('runs with >= 1 dependency exec (agent-written code)', 'share runs with >=1 dependency exec (agent-written code)')
drow('runs with >= 1 dependency exec before the first edit', 'share runs with >=1 dependency exec before first edit')
drow('Go runs: go test on a dependency package', 'share Go runs running go test on a dependency package')
drow('runs importing only a package entry (not counted as exec)', 'share runs importing only a package entry (import pkg; not counted)')
out.append('\n| touched 1-hop dependency files | FB | SWE-Pro | DS |\n|---|---|---|---|')
for mo in ('grep', 'partial', 'full'):
    cells = []
    for b in BN:
        x = D[(D.bench == b) & (D.stat == f'touched 1-hop dependency files: {mo}')].iloc[0]
        cells.append(f"{100 * x.value:.0f}% ({x.note.split()[-1]}/{int(x.n)})")
    out.append(f'| {mo} | ' + ' | '.join(cells) + ' |')
for stat, lab, pct in (('median lines of touched 1-hop dependency files', 'median length of a touched dependency file (lines)', False),
                       ('median share of lines shown, read dependency files', 'median share of its lines shown, when read', True),
                       ('touched 1-hop dependency files > 200 lines: read in full', 'files > 200 lines read in full', True),
                       ('share runs (with touched deps) reading >=1 dependency in full', 'runs (with touched deps) reading >= 1 dependency in full', True)):
    cells = []
    for b in BN:
        x = D[(D.bench == b) & (D.stat == stat)].iloc[0]
        s = (f'{100 * x.value:.0f}%' if pct else f'{x.value:.0f}') if not pd.isna(x.value) else '–'
        if not pd.isna(x.lo): s += f' [{100 * x.lo:.0f}, {100 * x.hi:.0f}]'
        cells.append(s + f' (n={int(x.n)})')
    out.append(f'| {lab} | ' + ' | '.join(cells) + ' |')
out.append('\n| non-edited code files read, by position | FB | SWE-Pro | DS |\n|---|---|---|---|')
for ro, lab in (('dep1', '1-hop dependency'), ('caller1', '1-hop caller'), ('deep', '2+ hops down'), ('other', 'elsewhere (siblings, templates)')):
    cells = []
    for b in BN:
        x = D[(D.bench == b) & (D.stat == f'non-edited code files read: role {ro}')].iloc[0]
        cells.append(f"{100 * x.value:.0f}% ({x.note.split()[-1]}/{int(x.n)})")
    out.append(f'| {lab} | ' + ' | '.join(cells) + ' |')
# tests
LAB = dict(T.drop_duplicates('measure').set_index('measure').label)
def ttable(tab, cols):
    out.append(f'\n**{tab}**\n\n| measure | ' + ' | '.join(BN.values()) + ' |\n|---|---|---|---|')
    for m in T[T.table == tab].measure.drop_duplicates():
        cells = []
        for b in BN:
            x = T[(T.table == tab) & (T.bench == b) & (T.measure == m)]
            if not len(x) or pd.isna(x.iloc[0].stat): cells.append('–' if not len(x) else f"– (n={int(x.iloc[0].n)})"); continue
            cells.append(cols(x.iloc[0]))
        out.append(f'| `{m}` | ' + ' | '.join(cells) + ' |')
ttable('T1_places_partial_spearman', lambda x: f"{x.stat:+.2f} [{x.lo:+.2f}, {x.hi:+.2f}] p={x.p:.3f} q={x.q:.2f} (n={int(x.n)})")
ttable('T2_hidden_vs_leaky', lambda x: f"r={x.stat:+.2f} p={x.p:.3f} q={x.q:.2f}; mean H {x.mean_hidden:.2f} vs L {x.mean_leaky:.2f} (n={int(x.n_hidden)}/{int(x.n_leaky)})")
ttable('T2s_hidden_vs_leaky_final_lines', lambda x: f"r={x.stat:+.2f} p={x.p:.3f} q={x.q:.2f}")
ttable('T3_r0_pass', lambda x: f"r={x.stat:+.2f} p={x.p:.3f} q={x.q:.2f}; mean pass {x.mean_pass:.2f} vs fail {x.mean_fail:.2f} ({int(x.n_pass)}/{int(x.n_fail)})")
ttable('T4_deps_minus_callers', lambda x: f"{x.stat:+.3f} [{x.lo:+.3f}, {x.hi:+.3f}] p={x.p:.4f} (n={int(x.n)}; dep {x.mean_dep:.3f}, caller {x.mean_caller:.3f})")
(O / 'tables_md.txt').write_text('\n'.join(out) + '\n')
print('\n'.join(out))
