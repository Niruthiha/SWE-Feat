"""The agent's end-to-end workflow: which kinds of action follow which, and the common paths through a run.

Each main-thread turn of a run is given one class for what it did (find > read > edit > run priority reversed:
edit > run > read > find, as in effort_drivers.py), plus 'text' for a turn with no tool call.
Run in WSL from the repo root:  ~/navenv/bin/python analysis/context_cost/workflow_patterns.py
Input: turns.csv (this folder). Writes workflow_transitions.csv, workflow_runs.csv, workflow_summary.csv, workflow_tables.txt.
"""
import pandas as pd
from collections import Counter

D = 'analysis/context_cost/'
OUT = open(D + 'workflow_tables.txt', 'w', encoding='utf-8')
RUN = ('run_tests', 'run_code')
READ = ('read_whole', 'read_part', 'read_doc', 'read_test')
FIND = ('search_symbol', 'search_text', 'find_files', 'list_dir')
EDIT = ('edit', 'create_file')


def cls(types):
    if types in ('start', 'compaction'):
        return types
    if types == 'text_only':
        return 'text'
    t = set(types.split(';'))
    for name, group in (('edit', EDIT), ('run', RUN), ('read', READ), ('find', FIND)):
        if t & set(group):
            return name
    return 'other'


def show(title, df):
    print('\n## ' + title, file=OUT)
    print(df.to_string() if hasattr(df, 'to_string') else df, file=OUT)


t = pd.read_csv(D + 'turns.csv', dtype=str, keep_default_na=False)
t = t[t.thread == 'main'].copy()
t['turn'] = t.turn.astype(int)
t['bgrp'] = t.group.where(t.study == 'benchmark', 'hotcrp_' + t.phase)
t['does_c'] = t.does.map(cls)
t['after_c'] = t.after.map(cls)
t['err'] = t.after_error == '1'
t = t.sort_values(['study', 'phase', 'group', 'run', 'turn'])
GROUPS = ['featurebench', 'swebench_pro', 'deepswe', 'hotcrp_build', 'hotcrp_extension']

# ---- transitions between consecutive turns (what the agent did next) ----
rows = []
for (bg, run), g in t.groupby(['bgrp', 'run'], sort=False):
    seq = list(g.does_c)
    errs = list(g.err)
    for i in range(len(seq) - 1):
        a, b = seq[i], seq[i + 1]
        # for a run, split by whether its result was an error (seen by the next turn)
        if a == 'run':
            a = 'run (error)' if errs[i + 1] else 'run (ok)'
        rows.append((bg, a, b))
    rows.append((bg, 'run (ok)' if seq[-1] == 'run' else seq[-1], 'END'))  # a final run's result is never seen; counted as ok
tr = pd.DataFrame(rows, columns=['bgrp', 'from', 'to'])
tm = tr.groupby(['bgrp', 'from', 'to']).size().rename('n').reset_index()
tm['share'] = (tm.n / tm.groupby(['bgrp', 'from']).n.transform('sum')).round(3)
tm.to_csv(D + 'workflow_transitions.csv', index=False)
for bg in GROUPS:
    m = tm[tm.bgrp == bg].pivot(index='from', columns='to', values='share').fillna(0).round(2)
    show(f'{bg}: share of next turns, by what this turn did', m)

# ---- per-run path features ----
R = []
for (st, ph, gr, run), g in t.groupby(['study', 'phase', 'group', 'run'], sort=False):
    s = [c for c in g.does_c if c not in ('compaction',)]
    e = list(g.err)
    acts = [c for c in s if c not in ('text', 'start', 'other')]
    first_edit = next((i for i, c in enumerate(s) if c == 'edit'), None)
    last_edit = max((i for i, c in enumerate(s) if c == 'edit'), default=None)
    pre = s[:first_edit] if first_edit is not None else s
    post = s[first_edit + 1:] if first_edit is not None else []
    # edit bursts: maximal stretches of edit turns
    bursts = sum(1 for i, c in enumerate(s) if c == 'edit' and (i == 0 or s[i - 1] != 'edit'))
    # an edit -> run -> edit cycle
    cycles = 0
    seen_run = False
    for c in post:
        if c == 'run':
            seen_run = True
        elif c == 'edit' and seen_run:
            cycles += 1
            seen_run = False
    tail = s[last_edit + 1:] if last_edit is not None else []
    gg = g[g.does_c != 'compaction']
    runs_after_edit = gg.iloc[first_edit + 1:] if first_edit is not None else gg.iloc[0:0]
    R.append(dict(study=st, phase=ph, group=gr, run=run, bgrp=g.bgrp.iloc[0], passed=g.passed.iloc[0],
                  turns=len(s), compactions=int((g.after_c == 'compaction').sum()),
                  first_action=acts[0] if acts else '',
                  turns_before_first_edit=first_edit if first_edit is not None else len(s),
                  share_before_first_edit=round((first_edit if first_edit is not None else len(s)) / max(len(s), 1), 3),
                  ran_before_edit=int('run' in pre), read_before_edit=int('read' in pre), find_before_edit=int('find' in pre),
                  edited=int(first_edit is not None), edit_bursts=bursts, edit_run_edit_cycles=cycles,
                  explored_after_first_edit=int(any(c in ('find', 'read') for c in post)),
                  find_read_turns_after_first_edit=sum(c in ('find', 'read') for c in post),
                  ran_after_last_edit=int('run' in tail),
                  last_action=acts[-1] if acts else '',
                  run_errors=int(((g.after_c == 'run') & g.err).sum()), runs=int((g.does_c == 'run').sum()),
                  turns_after_done=int((g.after_first_done == '1').sum())))
R = pd.DataFrame(R)
R.to_csv(D + 'workflow_runs.csv', index=False)

agg = dict(runs=('run', 'size'), median_turns=('turns', 'median'),
           median_turns_before_first_edit=('turns_before_first_edit', 'median'),
           median_share_before_first_edit=('share_before_first_edit', 'median'),
           first_is_find=('first_action', lambda x: (x == 'find').mean()),
           first_is_read=('first_action', lambda x: (x == 'read').mean()),
           first_is_run=('first_action', lambda x: (x == 'run').mean()),
           ran_before_edit=('ran_before_edit', 'mean'), never_edited=('edited', lambda x: 1 - x.mean()),
           median_edit_bursts=('edit_bursts', 'median'), median_cycles=('edit_run_edit_cycles', 'median'),
           no_cycle=('edit_run_edit_cycles', lambda x: (x == 0).mean()),
           explored_after_first_edit=('explored_after_first_edit', 'mean'),
           ran_after_last_edit=('ran_after_last_edit', 'mean'),
           last_is_run=('last_action', lambda x: (x == 'run').mean()),
           last_is_edit=('last_action', lambda x: (x == 'edit').mean()),
           runs_with_compaction=('compactions', lambda x: (x > 0).mean()),
           pass_rate=('passed', lambda x: (x == '1').mean()))
S = R.groupby('bgrp').agg(**agg).reindex(GROUPS).round(3)
S.to_csv(D + 'workflow_summary.csv')
show('per-run path features (share of runs unless median)', S.T)

# passed vs failed, benchmarks only
B = R[R.study == 'benchmark']
show('benchmarks: passed vs failed', B.groupby('passed').agg(**agg).round(3).T)

# HotCRP by design (build)
H = R[(R.study == 'hotcrp') & (R.phase == 'build')]
show('HotCRP build by design', H.groupby('group').agg(**agg).round(3).T)

# most common compressed paths (consecutive repeats merged)
def compress(seq):
    out = []
    for c in seq:
        if c in ('text', 'other', 'start', 'compaction'):
            continue
        if not out or out[-1] != c:
            out.append(c)
    return ' > '.join(out)


paths = t.groupby(['bgrp', 'run']).does_c.apply(lambda x: compress(list(x)))
for bg in GROUPS:
    p = paths[bg]
    show(f'{bg}: path length after merging repeats (median {p.str.count(">").median() + 1:.0f} steps); most common first 4 steps',
         p.map(lambda s: ' > '.join(s.split(' > ')[:4])).value_counts().head(8))
OUT.close()
print(open(D + 'workflow_tables.txt', encoding='utf-8').read())

# ---- merged view used for the diagram: find and read are one node ('explore'), because one shell
# command often does both; a run is not split by exit code, because a non-zero exit is not a test result ----
MERGE = {'find': 'explore', 'read': 'explore', 'edit': 'edit', 'run': 'run', 'text': 'text', 'other': 'other'}
rows = []
for (bg, run), g in t.groupby(['bgrp', 'run'], sort=False):
    s = [MERGE[c] for c in g.does_c if c in MERGE]
    rows += [(bg, a, b) for a, b in zip(s, s[1:])] + [(bg, s[-1], 'END')]
mm = pd.DataFrame(rows, columns=['bgrp', 'from', 'to']).groupby(['bgrp', 'from', 'to']).size().rename('n').reset_index()
mm['share'] = (mm.n / mm.groupby(['bgrp', 'from']).n.transform('sum')).round(3)
mm.to_csv(D + 'workflow_transitions_merged.csv', index=False)
with open(D + 'workflow_tables.txt', 'a', encoding='utf-8') as f:
    for bg in GROUPS:
        print(f'\n## {bg} (merged): share of next turns', file=f)
        print(mm[mm.bgrp == bg].pivot(index='from', columns='to', values='share').fillna(0).round(2).to_string(), file=f)

# ---- HotCRP build: the workflow by design (same 101 steps in each design) ----
from scipy import stats
hb = t[(t.study == 'hotcrp') & (t.phase == 'build')]
rows = []
for (gr, run), g in hb.groupby(['group', 'run'], sort=False):
    s = [MERGE[c] for c in g.does_c if c in MERGE]
    rows += [(gr, a, b) for a, b in zip(s, s[1:])]
dm = pd.DataFrame(rows, columns=['design', 'from', 'to']).groupby(['design', 'from', 'to']).size().rename('n').reset_index()
dm['share'] = (dm.n / dm.groupby(['design', 'from']).n.transform('sum')).round(3)
dm.to_csv(D + 'workflow_hotcrp_design_transitions.csv', index=False)
H = R[(R.study == 'hotcrp') & (R.phase == 'build')].copy()
H['k'] = H.run.str.extract(r'__(\d+)')[0].astype(int)
H['explore_turns'] = H.find_read_turns_after_first_edit
cnt = hb.assign(c=hb.does_c.map(MERGE)).groupby(['group', 'run']).c.value_counts().unstack(fill_value=0)
H = H.join(cnt[['explore', 'edit', 'run']].add_prefix('n_'), on=['group', 'run'])
feats = ['turns', 'turns_before_first_edit', 'n_explore', 'n_edit', 'n_run', 'edit_bursts', 'edit_run_edit_cycles',
         'find_read_turns_after_first_edit', 'compactions']
out = []
base = H[H.group == 'default'].set_index('k')
for z in ['modular', 'parnas', 'modular_reuse']:
    o = H[H.group == z].set_index('k')
    for f in feats:
        a, b = base[f].align(o[f], join='inner')
        p = stats.wilcoxon(a, b).pvalue if (a != b).any() else 1.0
        out.append(dict(design=z, measure=f, default_median=a.median(), design_median=b.median(),
                        default_mean=round(a.mean(), 2), design_mean=round(b.mean(), 2), p_wilcoxon=round(p, 4)))
DP = pd.DataFrame(out)
DP.to_csv(D + 'workflow_hotcrp_design_paired.csv', index=False)
with open(D + 'workflow_tables.txt', 'a', encoding='utf-8') as f:
    print('\n## HotCRP build by design: merged transitions (share of next turns)', file=f)
    print(dm.pivot_table(index=['from', 'to'], columns='design', values='share').fillna(0).round(2).to_string(), file=f)
    print('\n## HotCRP build: paired per-step workflow measures vs default (Wilcoxon)', file=f)
    print(DP.to_string(), file=f)
