"""HotCRP build phase: agent behaviour per design on the same 101 steps (medians, means, Wilcoxon p against default).
Run in WSL from the repo root: ~/navenv/bin/python analysis/context_cost/modularity_behaviour.py. Writes modularity_behaviour.csv."""
import pandas as pd, numpy as np
from scipy import stats
R=''  # run from the repo root
sn=pd.read_csv(R+'HotCrp/runs/v2/navigation_full/step_navigation.csv')
st=pd.read_csv(R+'HotCrp/runs/v2/navigation_full/steps.csv')
h=pd.read_csv(R+'analysis/context_cost/effort_hotcrp_steps.csv')
t=pd.read_csv(R+'analysis/context_cost/turns.csv',keep_default_na=False,dtype=str)
t=t[(t.study=='hotcrp')&(t.phase=='build')]; t['think']=t.think.astype(int); t['ctx']=t.ctx.astype(int)
tm=t[t.thread=='main'].groupby('run').agg(turns=('turn','size'),think_turns=('think',lambda x:(x>0).sum()),think=('think','sum'),think_max=('think','max'),ctx_mean=('ctx','mean'))
b=sn[sn.phase=='build'].merge(st[['step','turns','code_files','code_lines','size']],on='step').merge(tm,left_on='step',right_index=True,how='left').merge(h[['step','usd_edit','usd_thinking','usd_find','usd_run','edit_turns','edited_files','rework_share']],on='step',how='left')
b['think_per_turn']=b.think/b.turns_x if 'turns_x' in b else b.think/b.turns
cols=['cost_usd','turns_x','tool_calls','calls_pre_edit','n_search_symbol','n_search_text','n_find_files','n_list_dir','n_read_whole','n_read_part','files_read_all','files_read_pre','rereads','reread_share','needed_n','coverage_pre_edit','calls_to_first_needed_file','files_changed','files_new','n_edit','n_create_file','n_run_tests','n_run_code','think','think_turns','think_max','ctx_mean','peak_context','compactions','code_files','code_lines','output_tokens','share_part_of_code_reads','share_symbol_of_search','found_import_from_read_file','found_symbol_search','found_text_search','found_named_in_prompt','found_same_folder_as_open_file','passed','self_log_reads','doc_read_attempts']
cols=[c for c in cols if c in b.columns]
w=b.pivot_table(index='k',columns='design',values=cols,aggfunc='first',dropna=False)
rows=[]
for c in cols:
    r={'measure':c}
    if any(d not in w[c].columns for d in ['default','modular','parnas','modular_reuse']): print('skip',c); continue
    for d in ['default','modular','parnas','modular_reuse']:
        r[d]=round(float(w[c][d].median()),3); r[d+'_mean']=round(float(w[c][d].mean()),3)
    for d in ['modular','parnas','modular_reuse']:
        x=w[c][[ 'default',d]].dropna()
        try: r['p_'+d]=round(stats.wilcoxon(x[d]-x['default']).pvalue,4)
        except Exception: r['p_'+d]=None
    rows.append(r)
pd.set_option('display.width',250)
out=pd.DataFrame(rows).set_index('measure')
out.to_csv('analysis/context_cost/modularity_behaviour.csv')
print(out[['default','modular','parnas','modular_reuse','default_mean','modular_mean','parnas_mean','modular_reuse_mean','p_modular','p_parnas','p_modular_reuse']].to_string())
print(b.groupby('design').passed.mean())
# cost by build stage (k thirds)
b['third']=pd.cut(b.k,[-1,33,66,101],labels=['early','mid','late'])
print(b.pivot_table(index='third',columns='design',values='cost_usd',aggfunc='sum').round(2))
print(b.pivot_table(index='third',columns='design',values='code_files',aggfunc='median'))
print(b.pivot_table(index='third',columns='design',values='code_lines',aggfunc='median'))
# per-turn thinking
print(b.groupby('design').apply(lambda x: x.think.sum()/x.turns_x.sum()).round(1))
print(b.groupby('design')[['think','turns_x','tool_calls']].sum())
