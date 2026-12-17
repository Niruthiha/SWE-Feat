"""What drives cost in the 132 benchmark runs (round 0): context against repo size, and rank correlations of
   cost and turns with run and change measures, within each benchmark. Writes nothing; prints the tables in
   bench_cost_tables.txt. Run (WSL, from the repo root): python3 analysis/context_cost/bench_cost_pattern.py"""
from pathlib import Path
import csv, sys, statistics as st
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'HotCrp/runs'))
from measure_depth import partial_spearman, ranks, pearson
A=str(ROOT / 'analysis') + '/'
rc={r['run']:r for r in csv.DictReader(open(A+'context_cost/run_context.csv')) if r['study']=='benchmark'}
ef={r['run']:r for r in csv.DictReader(open(A+'context_cost/effort_runs.csv')) if r['study']=='benchmark'}
rm={r['run']:r for r in csv.DictReader(open(A+'xbench/repos/runs_repos_merged.csv'))}
nav={r['run']:r for r in csv.DictReader(open(A+'navigation/run_navigation.csv'))}
print('joined', len(rc), len(ef), len(rm), len(nav), len(set(rc)&set(ef)&set(rm)&set(nav)))
rows=[]
for run in set(rc)&set(ef)&set(rm)&set(nav):
    c,e,m,n=rc[run],ef[run],rm[run],nav[run]
    f=lambda x: float(x) if x not in ('',None) else None
    rows.append(dict(bench=c['group'], cost=f(c['cost_usd']), turns=f(c['turns']), peak=f(c['peak_context']),
      think=f(c['thinking_tokens']), out=f(c['billed_output']), cr=f(c['billed_cache_read']),
      src_loc=f(m['src_loc']), src_files=f(m['src_files']), ref_files=f(m['g_files']), ref_lines=f(m['g_lines']),
      ref_dirs=f(m['g_dirs']), needed=f(n['needed_n']), files_read=f(m['files_read']), rereads=f(m['rereads']),
      edited_files=f(e['edited_files']), usd_find=f(e['usd_find']), usd_edit=f(e['usd_edit']), usd_think=f(e['usd_thinking']),
      usd_run=f(e['usd_run']), passed=f(c['passed']), calls=f(m['tool_calls'])))
B=sorted(set(r['bench'] for r in rows))
med=lambda xs: st.median([x for x in xs if x is not None])
print(f"{'bench':14}{'n':>4}{'repo src lines':>15}{'repo src files':>15}{'peak ctx med':>13}{'peak max':>10}{'turns med':>10}{'cost med':>9}{'cost tot':>9}{'pass':>6}{'ref files':>10}{'ref lines':>10}{'files read':>11}{'cost/turn':>10}")
for b in B:
    R=[r for r in rows if r['bench']==b]; g=lambda k:[r[k] for r in R]
    print(f"{b:14}{len(R):>4}{med(g('src_loc')):>15.0f}{med(g('src_files')):>15.0f}{med(g('peak')):>13.0f}{max(g('peak')):>10.0f}{med(g('turns')):>10.0f}{med(g('cost')):>9.2f}{sum(g('cost')):>9.2f}{st.mean(g('passed')):>6.2f}{med(g('ref_files')):>10.0f}{med(g('ref_lines')):>10.0f}{med(g('files_read')):>11.0f}{med([r['cost']/r['turns'] for r in R]):>10.3f}")
# pooled within-benchmark: partial rank correlation of cost with X, controlling benchmark (via ranks within bench -> use per-bench rank normalised)
def within(xk, yk, ctl=()):
    # rank within each benchmark, pool
    X=[];Y=[];C=[[] for _ in ctl]
    for b in B:
        R=[r for r in rows if r['bench']==b and r[xk] is not None and r[yk] is not None and all(r[c] is not None for c in ctl)]
        if len(R)<5: continue
        n=len(R)
        X+= [v/n for v in ranks([r[xk] for r in R])]; Y+=[v/n for v in ranks([r[yk] for r in R])]
        for i,c in enumerate(ctl): C[i]+= [v/n for v in ranks([r[c] for r in R])]
    if ctl: return partial_spearman(X,Y,C)
    return partial_spearman(X,Y,[[0]*len(X)]) if False else (pearson(X,Y), None)
print()
print('Rank correlation with total cost, within benchmark (pooled ranks); then holding the size of the reference change (lines) fixed')
for x in ('turns','peak','ref_lines','ref_files','needed','ref_dirs','edited_files','files_read','rereads','src_loc','src_files','think','out'):
    r0,_=within(x,'cost'); r1,p1=within(x,'cost',('ref_lines',)) if x!='ref_lines' else (float('nan'),float('nan'))
    print(f'  {x:14} {r0:+.2f}   | holding change size fixed: {r1:+.2f} (p={p1:.3f})')
print()
print('Does cost rise faster than turns? (cost per turn vs turns, within benchmark)')
for b in B:
    R=[r for r in rows if r['bench']==b]
    print(f"  {b:14} corr(cost/turn, turns)={pearson(ranks([r['cost']/r['turns'] for r in R]),ranks([r['turns'] for r in R])):+.2f}  corr(peak, turns)={pearson(ranks([r['peak'] for r in R]),ranks([r['turns'] for r in R])):+.2f}")
print()
print('Share of dollars by part (sum over runs)')
for b in B:
    R=[r for r in rows if r['bench']==b]; T=sum(r['cost'] for r in R)
    s=lambda k: sum(r[k] for r in R)/T
    print(f"  {b:14} find {s('usd_find'):.0%} edit {s('usd_edit'):.0%} think {s('usd_think'):.0%} run {s('usd_run'):.0%} other {1-s('usd_find')-s('usd_edit')-s('usd_think')-s('usd_run'):.0%}")
print()
print('Turns split: what drives turns (within bench, holding change size)')
for x in ('needed','ref_files','ref_dirs','src_files','files_read'):
    r1,p1=within(x,'turns',('ref_lines',)); print(f'  {x:12} {r1:+.2f} (p={p1:.3f})')
