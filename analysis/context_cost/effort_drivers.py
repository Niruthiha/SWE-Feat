"""What the edit and thinking dollars are spent on, and whether they rise with where the change is
(spread, import hops, folder distance) or with the HotCRP design.

Run in WSL from the repo root:  ~/navenv/bin/python analysis/context_cost/effort_drivers.py
Inputs: turns.csv and run_activity.csv (this folder), analysis/navigation/run_navigation.csv and needed_found.csv,
HotCrp/runs/v2/navigation_full/steps.csv, step_navigation.csv and needed_found.csv.
Writes effort_*.csv and effort_tables.txt.
"""
import numpy as np, pandas as pd, statsmodels.formula.api as smf
from scipy import stats

D = 'analysis/context_cost/'
OUT = open(D + 'effort_tables.txt', 'w', encoding='utf-8')


def show(title, df):
    print('\n## ' + title, file=OUT)
    print(df.to_string() if hasattr(df, 'to_string') else df, file=OUT)


RUN = ('run_tests', 'run_code')
READ = ('read_whole', 'read_part', 'read_doc', 'read_test')
FIND = ('search_symbol', 'search_text', 'find_files', 'list_dir')
EDIT = ('edit', 'create_file')


def cls(types):
    """one class for a set of call types, by priority: what the agent saw (after) or did (does)"""
    if types in ('start', 'compaction', 'text_only'):
        return types
    t = set(types.split(';'))
    for name, group in (('edit', EDIT), ('run', RUN), ('read', READ), ('find', FIND)):
        if t & set(group):
            return name
    return 'other'


t = pd.read_csv(D + 'turns.csv', dtype={'before_first_edit': str, 'after_first_done': str}, keep_default_na=False)
t['grp'] = t.group.where(t.study == 'benchmark', t.study + '_' + t.phase + '_' + t.group)
t['bgrp'] = t.group.where(t.study == 'benchmark', 'hotcrp_' + t.phase)
t['after_c'] = t.after.map(cls)
t['does_c'] = t.does.map(cls)
t['stage'] = np.select([t.after_first_done == '1', t.before_first_edit == '1', t.before_first_edit == '0'],
                       ['after done', 'before first edit', 'after first edit'], 'text turn')
# a text-only turn has no call to date it: give it the stage of the previous turn in the same thread
t['stage'] = t.stage.replace('text turn', np.nan)
t['stage'] = t.groupby(['run', 'thread']).stage.ffill().fillna('before first edit')
# rework: a turn after the first edit that comes right after running tests or code
t['after_run'] = t.after_c.eq('run')

# 1. what the thinking is about: share of thinking tokens by what came just before, and by what the turn then did
ex = t[t.exact == 1]
for col, name in (('after_c', 'after'), ('does_c', 'does'), ('stage', 'stage')):
    s = ex.pivot_table(index=col, columns='bgrp', values='think', aggfunc='sum')
    show(f'share of thinking tokens by what the turn {"followed" if name == "after" else "did" if name == "does" else "stage"} (%)',
         (s / s.sum() * 100).round(1))
    s.div(s.sum()).reset_index().to_csv(D + f'effort_thinking_by_{name}.csv', index=False)
m = ex.groupby(['bgrp', 'after_c']).think.agg(['size', 'mean', 'median']).round(0)
show('thinking tokens per turn by what came before', m.unstack(0)['mean'])
show('share of turns with any thinking', (ex.groupby('bgrp').think.apply(lambda x: (x > 0).mean()) * 100).round(1))
# concentration: how much of the thinking is in the top 10% of turns
show('share of thinking tokens in the top 10% of turns (by thinking)',
     ex.groupby('bgrp').think.apply(lambda x: x.sort_values(ascending=False).head(max(1, len(x) // 10)).sum() / max(1, x.sum()) * 100).round(1))

# 2. what the edits are: per run, edit calls, files, edits per file, rework after running
e = t[t.does_c == 'edit'].copy()
e['files'] = e.edit_targets.str.split(';')
ed = e.explode('files')
ed = ed[ed.files.ne('')]
per = t.groupby(['study', 'group', 'phase', 'run', 'grp', 'bgrp']).agg(turns=('turn', 'size'), think=('think', 'sum')).reset_index()
eg = e.groupby('run').agg(edit_turns=('turn', 'size'), rework_turns=('after_run', 'sum'),
                          edit_visible=('visible', 'sum'), rework_visible=('visible', lambda v: v[e.loc[v.index, 'after_run']].sum()))
fg = ed.groupby('run').files.agg(edited_files='nunique', edit_calls='size')
per = per.merge(eg, on='run', how='left').merge(fg, on='run', how='left').fillna(0)
per['edits_per_file'] = per.edit_calls / per.edited_files.replace(0, np.nan)
per['rework_share'] = per.rework_turns / per.edit_turns.replace(0, np.nan)
a = pd.read_csv(D + 'run_activity.csv')
u = a.assign(usd=a.usd_read + a.usd_write + a.usd_generate).pivot_table(index='run', columns='activity', values='usd', aggfunc='sum').fillna(0)
ctx = pd.read_csv(D + 'run_context.csv')[['run', 'cost_usd', 'passed']]
per = per.merge(u[['edit', 'thinking']].rename(columns={'edit': 'usd_edit', 'thinking': 'usd_thinking'}), on='run').merge(ctx, on='run')
per['usd_find'] = per.run.map(u[['search', 'list', 'read_whole', 'read_part', 'read_doc_test']].sum(axis=1))
per['usd_run'] = per.run.map(u[['run_tests', 'run_code']].sum(axis=1))
per.to_csv(D + 'effort_runs.csv', index=False)
show('per run, medians', per.groupby('bgrp')[['cost_usd', 'usd_edit', 'usd_thinking', 'edit_turns', 'edited_files', 'edits_per_file', 'rework_share']].median().round(3))
# edit dollars that went to rework: edit turns right after running tests or code (visible tokens of those turns)
rw = e.groupby('bgrp').apply(lambda x: x.loc[x.after_run, 'visible'].sum() / x.visible.sum() * 100).round(1)
show('share of edit-turn output written right after running tests or code (%)', rw)

# 3. benchmarks: does the location of the change go with the edit and thinking dollars?
nav = pd.read_csv('analysis/navigation/run_navigation.csv')
nf = pd.read_csv('analysis/navigation/needed_found.csv')
loc = nf.groupby('run').agg(hops_mean=('imp_hops', 'mean'), hops_max=('imp_hops', 'max'), dist_mean=('dir_dist', 'mean'),
                            dist_max=('dir_dist', 'max'), no_path=('no_import_path', 'mean'), same_dir=('same_dir', 'mean')).reset_index()
b = per[per.study == 'benchmark'].merge(nav[['run', 'bench', 'localized', 'a0_dirs', 'a0_units', 'a0_lines', 'needed_n', 'prompt_chars']], on='run') \
    .merge(loc, on='run', how='left')
b['log_lines'] = np.log(b.a0_lines)
X = ['a0_lines', 'a0_units', 'a0_dirs', 'localized', 'needed_n', 'hops_mean', 'hops_max', 'dist_mean', 'dist_max', 'no_path', 'prompt_chars']
Y = ['cost_usd', 'usd_edit', 'usd_thinking', 'usd_find', 'usd_run', 'edit_turns', 'rework_share', 'edits_per_file']
rows = []
for y in Y:
    for x in X:
        d = b[[x, y, 'bench']].dropna()
        # within-benchmark Spearman: rank inside each benchmark, so the benchmarks' different levels don't drive it
        rx = d.groupby('bench')[x].rank(pct=True); ry = d.groupby('bench')[y].rank(pct=True)
        r, p = stats.pearsonr(rx, ry)
        rows.append(dict(outcome=y, measure=x, n=len(d), rho_within_bench=round(r, 2), p=round(p, 4)))
cor = pd.DataFrame(rows)
cor.to_csv(D + 'effort_location_correlations.csv', index=False)
show('benchmarks: within-benchmark rank correlation of each outcome with each location measure',
     cor.pivot(index='measure', columns='outcome', values='rho_within_bench').loc[X, Y])
show('p values', cor.pivot(index='measure', columns='outcome', values='p').loc[X, Y])
# beyond the size of the change: log outcome ~ benchmark + log(change lines) + one location measure
reg = []
for y in ['cost_usd', 'usd_edit', 'usd_thinking', 'usd_find']:
    for x in ['a0_dirs', 'needed_n', 'hops_mean', 'hops_max', 'dist_mean', 'dist_max', 'localized', 'prompt_chars']:
        d = b[[x, y, 'bench', 'log_lines']].dropna().copy()
        d['ly'] = np.log(d[y] + 0.01)
        d['z'] = (d[x] - d[x].mean()) / d[x].std()
        f = smf.ols('ly ~ C(bench) + log_lines + z', d).fit(cov_type='HC3')
        reg.append(dict(outcome=y, measure=x, n=len(d), ratio_per_sd=round(np.exp(f.params['z']), 3), p=round(f.pvalues['z'], 4),
                        lines_ratio_per_doubling=round(2 ** f.params['log_lines'], 3), p_lines=round(f.pvalues['log_lines'], 4)))
reg = pd.DataFrame(reg)
reg.to_csv(D + 'effort_location_models.csv', index=False)
show('benchmarks: outcome ratio per 1 SD of the measure, holding benchmark and change size (log lines) fixed', reg)
show('benchmarks: medians by spread (localized = one folder)', b.groupby(['bench', 'localized'])[['cost_usd', 'usd_edit', 'usd_thinking', 'usd_find', 'a0_lines']].median().round(2))

# 4. HotCRP: the same steps in four designs (pairs by step number)
st = pd.read_csv('HotCrp/runs/v2/navigation_full/steps.csv')
sn = pd.read_csv('HotCrp/runs/v2/navigation_full/step_navigation.csv')
hn = pd.read_csv('HotCrp/runs/v2/navigation_full/needed_found.csv')
hl = hn.groupby('step').agg(hops_mean=('imp_hops', 'mean'), dist_mean=('dir_dist', 'mean'), needed=('file', 'size')).reset_index()
h = per[per.study == 'hotcrp'].merge(st[['step', 'k', 'code_files', 'code_lines']], left_on='run', right_on='step') \
    .merge(sn[['step', 'files_changed', 'files_new']], on='step').merge(hl, on='step', how='left')
h['design'] = h.group.str.replace('_plain', '')
h.to_csv(D + 'effort_hotcrp_steps.csv', index=False)
cols = ['cost_usd', 'usd_edit', 'usd_thinking', 'usd_find', 'usd_run', 'edit_turns', 'edited_files', 'edits_per_file', 'rework_share', 'files_changed', 'hops_mean', 'code_files']
show('HotCRP: medians per step', h.groupby(['phase', 'design'])[cols].median().round(3))
show('HotCRP: totals per design ($)', h.groupby(['phase', 'design'])[['cost_usd', 'usd_edit', 'usd_thinking', 'usd_find', 'usd_run']].sum().round(2))
pr = []
for ph in ('build', 'extension'):
    w = h[h.phase == ph].pivot_table(index='k', columns='design', values=['cost_usd', 'usd_edit', 'usd_thinking', 'usd_find'])
    for y in ('cost_usd', 'usd_edit', 'usd_thinking', 'usd_find'):
        for dz in ('modular', 'parnas', 'modular_reuse'):
            d = w[y][['default', dz]].dropna()
            r = np.log(d[dz] + 0.01) - np.log(d['default'] + 0.01)
            pr.append(dict(phase=ph, outcome=y, design=dz, pairs=len(d), median_ratio_to_default=round(float(np.exp(r.median())), 3),
                           total_ratio=round(d[dz].sum() / d['default'].sum(), 3), p_wilcoxon=round(stats.wilcoxon(r).pvalue, 4)))
pr = pd.DataFrame(pr)
pr.to_csv(D + 'effort_hotcrp_paired.csv', index=False)
show('HotCRP: each design against default on the same steps', pr)
# within design: does a step cost more when the code is bigger, more files change, or the needed files are further away?
hr = []
for y in ('cost_usd', 'usd_edit', 'usd_thinking', 'usd_find'):
    for x in ('code_files', 'files_changed', 'hops_mean', 'needed'):
        d = h[h.phase == 'build'][[x, y, 'design']].dropna()
        rx = d.groupby('design')[x].rank(pct=True); ry = d.groupby('design')[y].rank(pct=True)
        r, p = stats.pearsonr(rx, ry)
        hr.append(dict(outcome=y, measure=x, n=len(d), rho_within_design=round(r, 2), p=round(p, 4)))
show('HotCRP build: within-design rank correlations', pd.DataFrame(hr).pivot(index='measure', columns='outcome', values='rho_within_design'))
OUT.close()
print(open(D + 'effort_tables.txt', encoding='utf-8').read())
