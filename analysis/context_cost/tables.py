#!/usr/bin/env python3
"""Tables from run_activity.csv, run_context.csv and compactions.csv -> activity_shares.csv, reconciliation.csv,
compactions_by_group.csv, tables.txt. Run from the repo root after build_context_cost.py."""
import pandas as pd
D = 'analysis/context_cost/'
pd.set_option('display.width', 250, 'display.max_columns', 40, 'display.max_rows', 400)
a, r, c = (pd.read_csv(D + f + '.csv') for f in ('run_activity', 'run_context', 'compactions'))
K = ['study', 'phase', 'group']
ORDER = list(dict.fromkeys(a.activity))
CATS = ['start', 'search', 'list', 'read_whole', 'read_part', 'read_doc_test', 'run_tests', 'run_code', 'edit', 'git', 'other_calls',
        'thinking', 'agent_text', 'compaction_summary', 'other_messages']
log = open(D + 'tables.txt', 'w', encoding='utf-8')


def show(title, t):
    for f in (log, None):
        print('\n## ' + title + '\n' + t.to_string(), file=f)


a['usd'] = a.usd_read + a.usd_write + a.usd_generate
s = a.groupby(K + ['activity'])[['added', 'carried', 'cache_read', 'carried_mix', 'est_carried', 'usd_read', 'usd_write', 'usd_generate', 'usd']].sum()
g = s.groupby(level=K)
out = pd.DataFrame(index=s.index)
for k, col in (('produced', 'added'), ('carried', 'carried'), ('carried_split', 'carried_mix'), ('cost', 'usd')):
    out['share_' + k] = s[col] / g[col].transform('sum')
for k in ('added', 'carried'):      # without the fixed start of the context
    t = s[k].where(s.index.get_level_values('activity') != 'start')
    out[f'share_{k}_no_start'] = t / t.groupby(level=K).transform('sum')
for k in ('usd_read', 'usd_write', 'usd_generate'):
    out['share_cost_' + k[4:]] = s[k] / g.usd.transform('sum')
out['times_carried'] = s.carried / s.added
# median run: share of carried context
t = a.set_index(K + ['run', 'activity']).carried.unstack(fill_value=0)
m = t.div(t.sum(axis=1), axis=0).groupby(level=K).median().stack().rename('share_carried_median_run')
out = out.join(m)
out.round(4).to_csv(D + 'activity_shares.csv')
for k in ('share_produced', 'share_carried', 'share_added_no_start', 'share_carried_no_start', 'share_carried_split', 'share_carried_median_run', 'share_cost', 'times_carried'):
    show(k, (out[k].unstack('activity').reindex(columns=CATS).T * (1 if k == 'times_carried' else 100)).round(1))
show('share of cost by what was paid for', (out[['share_cost_read', 'share_cost_write', 'share_cost_generate']].groupby(level=K).sum() * 100).round(1))

q = r.groupby(K)
rec = pd.DataFrame(dict(runs=q.size(), carried_to_billed=q.carried_total.sum() / q.billed_cache_read.sum(),
                        carried_to_all_input=q.carried_total.sum() / (q.billed_cache_read.sum() + q.billed_cache_write.sum() + q.billed_input.sum()),
                        rebuilt_to_billed=q.cache_read_rebuilt.sum() / q.billed_cache_read.sum(),
                        est4_to_billed=q.est_carried_tools_text.sum() / q.billed_cache_read.sum(),
                        cost_attributed_to_billed=q.cost_attributed.sum() / q.cost_usd.sum()))
x = (r.carried_total / r.billed_cache_read).groupby([r[k] for k in K])
y = (r.cache_read_rebuilt / r.billed_cache_read).groupby([r[k] for k in K])
rec['carried_run_min'], rec['carried_run_max'], rec['rebuilt_run_min'], rec['rebuilt_run_max'] = x.min(), x.max(), y.min(), y.max()
rec.round(3).to_csv(D + 'reconciliation.csv')
show('reconciliation with the bill', rec.round(3))
show('runs whose rebuilt cache reads are off by more than 3%', r[((r.cache_read_rebuilt / r.billed_cache_read) - 1).abs() > .03][K + ['run', 'billed_cache_read', 'cache_read_rebuilt']])
show('runs whose attributed cost is off by more than 3%', r[((r.cost_attributed / r.cost_usd) - 1).abs() > .03][K + ['run', 'cost_usd', 'cost_attributed']])

b = pd.DataFrame(dict(runs=q.size(), runs_with=q.compactions.agg(lambda v: (v > 0).sum()), compactions=q.compactions.sum(), most_in_one=q.compactions.max(),
                      median_turns=q.main_turns.median(), peak_context_median=q.peak_context.median(), peak_context_max=q.peak_context.max()))
w = r[r.compactions > 0].groupby(K)
b['runs_reading_after'] = w.reads_after_compaction.agg(lambda v: (v > 0).sum())
b['runs_rereading_after'] = w.reread_after_compaction.sum()
b['reads_after'], b['rereads_after'] = w.reads_after_compaction.sum(), w.rereads_after_compaction.sum()
f = c.groupby(K)
b['turn_first_median'] = c[c.compaction == 1].groupby(K).after_turn.median()
b['turn_min'], b['turn_max'], b['position_median'] = f.after_turn.min(), f.after_turn.max(), f.position.median()
b['context_before_median'], b['context_after_median'] = f.context_before.median(), f.context_after.median()
b['compactions_followed_by_reread'] = f.reread_any.sum()
b = b.fillna(0)
b.round(3).to_csv(D + 'compactions_by_group.csv')
show('compactions', b.round(2).T)
show('extension-phase compactions', c[c.phase == 'extension'][['run', 'compaction', 'after_turn', 'turns_in_run', 'after_call', 'context_before', 'context_after', 'reads_after', 'rereads_after', 'files_reread']])
show('trigger', c.trigger.value_counts().to_frame())
