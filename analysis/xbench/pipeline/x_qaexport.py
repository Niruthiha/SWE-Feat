import pandas as pd
from pathlib import Path
A = Path.home() / 'features/xb_analysis'; O = Path('$SCRATCH/page_data')
BN = {'featurebench': 'FeatureBench', 'swebench_pro': 'SWE-bench Pro', 'deepswe': 'DeepSWE'}
Q = pd.read_csv(A / 'qual_all_codes.csv')
Q['benchmark'] = Q.bench.map(BN); Q['spread'] = (Q.a_dirs > 1).map({True: 'scattered', False: 'localized'})
keep = ['tid', 'benchmark', 'spread', 'a_files', 'a_dirs', 'a_lines', 'final_pass', 'primary', 'entry', 'depth', 'plan', 'mod_level', 'mod_kinds_n', 'late_n', 'struggles_n'] + \
       [c for c in Q.columns if c.startswith(('share_', 'mod_', 'str_', 'late_via_')) and c not in ('mod_level', 'mod_kinds_n', 'mod_quote')]
Q[keep].to_csv(O / 'tracecodes.csv', index=False)
R = pd.read_csv(A / 'qual_all_tests.csv'); R['benchmark'] = R.bench.map(BN)
R = R[R.stat.notna()].copy(); R.insert(0, 'test_id', [f'c{i:04d}' for i in range(len(R))])
R[['test_id', 'benchmark', 'family', 'kind', 'x', 'xl', 'code', 'cl', 'stat', 'p', 'q', 'n', 'mean_scat', 'mean_loc', 'n_scat', 'n_loc']].to_csv(O / 'tracetests.csv', index=False)
print(len(Q), len(R), (O / 'tracecodes.csv').stat().st_size, (O / 'tracetests.csv').stat().st_size)
