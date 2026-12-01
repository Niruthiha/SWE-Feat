"""Export the page's data files (CSV) from xb_runs_merged.csv + xb_stats.json."""
import json, pandas as pd, numpy as np
from pathlib import Path
D = Path.home() / 'features/xb_analysis'; O = D / 'page_data'; O.mkdir(exist_ok=True)
X = pd.read_csv(D / 'xb_runs_merged.csv')
BN = {'featurebench': 'FeatureBench', 'swebench_pro': 'SWE-bench Pro', 'deepswe': 'DeepSWE'}
X['benchmark'] = X.bench.map(BN)
keep = ['benchmark', 'task', 'lang', 'phase', 'auth', 'r0_pass', 'final_pass', 'final_pass_committed', 'rounds', 'cost_usd', 'cost_r0',
        'wall_s', 'g_files', 'g_dirs', 'g_units', 'g_lines', 'lofo_files', 'a_files', 'a_dirs', 'a_units', 'a_dos_dir', 'a_focus', 'a_lines',
        'a_in_gold', 'a_extra', 'tool_calls', 'n_search', 'files_read', 'n_read', 'n_edit', 'n_test_run', 'calls_pre_edit', 'share_pre_edit',
        'search_share', 'gold_found_pre_edit', 'gold_found_by_end', 'nav_prompt', 'nav_search', 'nav_following_code', 'nav_listing',
        'nav_tests', 'nav_other', 'nav_unseen_touched', 'nav_not_found', 'edit_switch_rate', 'test_before_edit', 'subagent_calls']
R = X[keep].copy()
# unique key: task names repeat across benchmarks? make run_id
R.insert(0, 'run_id', [f"{b[:2].upper()}-{i:03d}" for i, b in enumerate(X.bench)])
R['task'] = R.task.astype(str).str.replace('instance_', '', regex=False).str.slice(0, 70)
R.to_csv(O / 'runs.csv', index=False)
S = json.load(open(D / 'xb_stats.json'))
rows = []
for b in ('featurebench', 'swebench_pro', 'deepswe'):
    for t in ('effort', 'behaviour'):
        for d in S[b][t]:
            rows.append(dict(benchmark=BN[b], table=t, adjustment='raw' if d['kind'] == 'raw' else 'size-adjusted', x=d['x'], x_label=d['xl'],
                             y=d['y'], y_label=d['yl'], rho=d['rho'], p=d['p'], q=d.get('q'), n=d['n']))
T = pd.DataFrame(rows).dropna(subset=['rho']); T.insert(0, 'test_id', [f't{i:04d}' for i in range(len(T))]); T.to_csv(O / 'tests.csv', index=False)
rows = []
for b in ('featurebench', 'deepswe'):
    for d in S[b]['outcome']:
        rows.append(dict(benchmark=BN[b], outcome=d['ol'], kind=d['kind'], x=d['x'], x_label=d['xl'], r=d['r'], p=d['p'], q=d.get('q'), n_pass=d['n_pass'], n_fail=d['n_fail']))
U = pd.DataFrame(rows).dropna(subset=['r']); U.insert(0, 'test_id', [f'o{i:04d}' for i in range(len(U))]); U.to_csv(O / 'outcome.csv', index=False)
rows = []
for b in ('featurebench', 'swebench_pro', 'deepswe'):
    for d in S[b]['split']:
        rows.append(dict(benchmark=BN[b], grouping=d['group'], y=d['y'], y_label=d['yl'], r=d['r'], p=d['p'], q=d.get('q'),
                         n_scattered=d['n_scat'], n_localized=d['n_loc'], median_scattered=d['med_scat'], median_localized=d['med_loc']))
V = pd.DataFrame(rows).dropna(subset=['r']); V.insert(0, 'test_id', [f's{i:04d}' for i in range(len(V))]); V.to_csv(O / 'split.csv', index=False)
for f in O.iterdir(): print(f.name, f.stat().st_size, len(pd.read_csv(f)))
