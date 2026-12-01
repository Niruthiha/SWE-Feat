"""List diff files dropped as 'test' ONLY by a filename rule (not a test directory), in round-0 agent diffs and gold patches,
and whether their added lines contain test definitions. Read-only."""
import csv, json, re, sys
from pathlib import Path
A = Path.home()/'features/xb_analysis'; W = Path('/mnt/c/Users/$USER/SWE-Feat'); H = Path.home()/'features/SWE-Feat/deepswe/harness'
S = Path(__file__).resolve().parent
src = (W/'analysis/xbench/xb_extract.py').read_text(); ns = {}
exec(src[:src.index('# ---------------- benchmark adapters')], ns)
TEST_RE, NONCODE = ns['TEST_RE'], ns['NONCODE']
DIR_RE = re.compile(r'(^|/)(tests?|testing|__tests__|spec|specs|testdata|test_data|fixtures?|__fixtures__|e2e|benchmarks?)/')
TESTDEF = re.compile(r'^\+\s*(def test|async def test|class Test|func Test|#\[test\]|#\[cfg\(test\)\]|(describe|it|test)\()')
sbp = {}
for l in open(Path.home()/'features/SWE-bench_Pro-os/helper_code/sweap_eval_full_v2.jsonl'):
    j = json.loads(l); sbp[j['instance_id']] = j['patch']
def files(text):
    out = {}; cur = None
    for l in text.splitlines():
        if l.startswith('diff --git'):
            m = re.match(r'diff --git a/(\S+) b/(\S+)', l); cur = m.group(2) if m else None
            if cur: out.setdefault(cur, [0, 0])
        elif cur and l[:1] in '+-' and not l.startswith(('+++', '---')) and l[1:].strip():
            out[cur][0] += 1; out[cur][1] += bool(TESTDEF.match(l))
    return out
rows = list(csv.DictReader(open(S/'ana_dist/runs_locdist.csv')))
hit = []
for r in rows:
    if r['bench'] == 'deepswe':
        rd = H/'runs'/r['run']; gp = (H/'tasks'/r['task']/'gold.patch').read_text(errors='replace')
    else:
        rd = W/{'swebench_pro': 'swebench-pro', 'featurebench': 'featurebench'}[r['bench']]/'runs'/r['run']
        iid = json.load(open(rd/'metrics.json'))['instance_id']
        gp = sbp.get(iid) or sbp.get('instance_'+iid) or '' if r['bench'] == 'swebench_pro' else (A/'fb_gold'/f'{iid}.patch').read_text(errors='replace')
    for which, text in (('a0', (rd/'rounds/r00/diff.patch').read_text(errors='replace')), ('gold', gp)):
        for p, (n, td) in files(text).items():
            if TEST_RE.search(p) and not DIR_RE.search(p) and not NONCODE.search(p):
                hit.append((r['bench'], r['task'], r['run'], which, p, n, td))
w = csv.writer(open(S/'a0scan.csv', 'w', newline='')); w.writerow(['bench','task','run','which','path','changed_lines','test_def_lines']); w.writerows(hit)
susp = [h for h in hit if h[6] == 0]
print('files dropped by a filename rule only:', len(hit), '| with no test definitions in changed lines:', len(susp))
for h in sorted(set((h[0], h[1], h[3], h[4], h[5], h[6]) for h in susp)): print(*h)
