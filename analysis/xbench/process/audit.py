import json, sys, random
from collections import Counter
from pathlib import Path
O = Path(__file__).resolve().parent
src = (O / 'build_proc.py').read_text()
ns = {'__file__': str(O / 'build_proc.py')}
exec(src[:src.index('rows = []\nwith open')], ns)
mode = sys.argv[1]
A = [json.loads(l) for l in open(O / 'actions.jsonl')]
if mode == 'run':
    a = next(x for x in A if sys.argv[2] in x['run'])
    for x in a['acts']: print(x['ci'], x['k'], x['f'], x['x'], json.dumps(x['i'])[:160])
elif mode == 'search':
    random.seed(int(sys.argv[2]))
    S = [(x['run'][:30], y) for x in A for y in x['acts'] if y['k'] == 'search']
    for run, y in random.sample(S, 40):
        p = y['i'].get('pats') or ['']
        print(run, [ns['pat_kind'](q, True) for q in p], p[:3], y['i'].get('paths'), y['f'], y['x'])
elif mode == 'kinds':
    c = Counter((y['k'], y['i'].get('cmd', '') or y['i'].get('tool', '')) for x in A for y in x['acts'])
    for k, v in c.most_common(80): print(k, v)
elif mode == 'other':
    random.seed(1)
    S = [(x['run'][:30], y) for x in A for y in x['acts'] if y['k'] in sys.argv[2].split(',')]
    for run, y in random.sample(S, min(40, len(S))): print(run, y['k'], y['f'], y['x'], json.dumps(y['i'])[:200])
