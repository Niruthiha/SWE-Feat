"""What the same runs would cost under other prices from the published Opus 5.5 / Opus 5 price list
(platform.claude.com/docs/en/about-claude/pricing, read 2026-12-15). Inputs: run_context.csv, run_activity.csv.
Writes pricing_whatif.csv (per group) and token_lifetime_price.csv (per activity)."""
import os, pandas as pd
d = os.path.dirname(os.path.abspath(__file__)) + '/'
c = pd.read_csv(d + 'run_context.csv'); a = pd.read_csv(d + 'run_activity.csv')
M = 1e-6
c['grp'] = c.group.where(c.study == 'benchmark', 'hotcrp_' + c.phase)
def cost(inp, w, rd, out):
    return (c.billed_input * inp + c.billed_cache_write * w + c.billed_cache_read * rd + c.billed_output * out) * M
c['rebuilt'] = cost(4, c.cache_write_price, 0.2, 20)            # published Opus 5.5 rates
c['no_cache'] = (c.billed_input + c.billed_cache_write + c.billed_cache_read) * 4 * M + c.billed_output * 20 * M
c['write_5m'] = cost(4, 5, 0.2, 20)                               # 5-minute writes, if no entry expired
c['read_0p1x'] = cost(4, c.cache_write_price, 0.4, 20)            # cache reads at the usual 0.1x of input
c['opus5'] = cost(5, c.cache_write_price * 1.25, 0.5, 25)         # Opus 5 prices, same tokens
c['fast'] = cost(8, c.cache_write_price * 2, 0.4, 40)            # fast mode, cache multipliers on top
c['thinking_output_usd'] = c.thinking_tokens * 20 * M
c['usd_cache_read'] = c.billed_cache_read * 0.2 * M
g = c.groupby('grp')
s = g[['cost_usd', 'rebuilt', 'no_cache', 'write_5m', 'read_0p1x', 'opus5', 'fast', 'thinking_output_usd', 'usd_cache_read',
       'billed_input', 'billed_cache_write', 'billed_cache_read', 'billed_output']].sum()
s.insert(0, 'runs', g.size())
s['median_run_usd'] = g.cost_usd.median(); s['max_run_usd'] = g.cost_usd.max()
s['share_tokens_cache_read'] = s.billed_cache_read / s[['billed_input', 'billed_cache_write', 'billed_cache_read', 'billed_output']].sum(axis=1)
s['share_usd_cache_read'] = s.usd_cache_read / s.cost_usd
s['runs_peak_over_100k'] = g.peak_context.apply(lambda x: (x > 100_000).mean())
for k in ['no_cache', 'write_5m', 'read_0p1x', 'opus5', 'fast']:
    s[k + '_x'] = s[k] / s.cost_usd
s = s.reset_index().round(4); s.to_csv(d + 'pricing_whatif.csv', index=False)
b = c[c.study == 'benchmark'].sort_values('cost_usd', ascending=False)
print(s.to_string()); print('max |rebuilt-billed| per run:', (c.rebuilt - c.cost_usd).abs().max())
print('benchmark top 10% of runs share of benchmark dollars:', b.cost_usd.head(len(b) // 10).sum() / b.cost_usd.sum())
print('all runs: share tokens cache read', c.billed_cache_read.sum() / (c.billed_input + c.billed_cache_write + c.billed_cache_read + c.billed_output).sum(),
      'share usd', c.usd_cache_read.sum() / c.cost_usd.sum(), 'total usd', c.cost_usd.sum(), 'no-cache usd', c.no_cache.sum())
# lifetime dollars per million tokens an activity added: its write + every later re-read + generation
a['grp'] = a.group.where(a.study == 'benchmark', 'hotcrp_' + a.phase)
t = a.groupby(['grp', 'activity'])[['added', 'carried', 'usd_read', 'usd_write', 'usd_generate']].sum()
t['times_carried'] = t.carried / t.added
t['usd_per_mtok_added'] = (t.usd_read + t.usd_write + t.usd_generate) / t.added * 1e6
t = t[t.added > 0].reset_index().round(3); t.to_csv(d + 'token_lifetime_price.csv', index=False)
print(t[t.grp.isin(['deepswe', 'featurebench', 'swebench_pro'])].pivot(index='activity', columns='grp', values='usd_per_mtok_added').to_string())
