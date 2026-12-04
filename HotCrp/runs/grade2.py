"""Grade a rebuild with all frozen tests up to feature k (runs inside the grading container).

Tests: the 68 pilot tests (HotCrp/tests) and every batch's tests (HotCrp/tests2/batchNN) for features <= k.
Requests and answers come from runner2 (it reproduces all 68 pilot answers exactly); only the reset differs:
before every test the rebuild is stopped, DATA_DIR emptied and ./start.sh started again (specs/F00.md).
  recorded test : passes if the answer equals the recorded reference answer.
  invariant test: passes if status and ok equal the recorded ones and every assertion holds.
  python3 grade2.py <workspace> <last feature id>     prints JSON: one entry per test
"""
import json, os, shutil, signal, subprocess, sys, time, urllib.request
from pathlib import Path

G = Path(__file__).resolve().parent
os.environ.setdefault('HOTCRP_URL', 'http://127.0.0.1:8000')
sys.path.insert(0, str(G / 'HotCrp' / 'tests2'))
import runner2 as R  # noqa: E402

WS, LAST = Path(sys.argv[1]), sys.argv[2]
ORDER = [f['id'] for f in R.FEATS]
UPTO = set(ORDER[:ORDER.index(LAST) + 1])
SIZE = {f['id']: f.get('size') for f in R.FEATS}
DATA, FIX = Path('/tmp/hcdata'), Path('/fixture')
proc = None


def stop():
    global proc
    if proc and proc.poll() is None:
        os.killpg(proc.pid, signal.SIGTERM)
        try:
            proc.wait(5)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
    proc = None


def start():
    global proc
    shutil.rmtree(DATA, ignore_errors=True)
    DATA.mkdir(parents=True)
    env = dict(os.environ, PORT='8000', FIXTURE_DIR=str(FIX), DATA_DIR=str(DATA))
    proc = subprocess.Popen(['./start.sh'], cwd=WS, env=env, stdout=open('/tmp/server.log', 'a'),
                            stderr=subprocess.STDOUT, start_new_session=True)
    t0 = time.time()
    while time.time() - t0 < 30:
        try:
            urllib.request.urlopen(R.BASE + '/api/whoami', timeout=2)
            return True
        except urllib.error.HTTPError:
            return True
        except Exception:
            if proc.poll() is not None:
                return False
            time.sleep(0.3)
    return False


def reset():
    stop()
    if not start():
        raise RuntimeError('server did not start within 30 s')


R.reset = reset
suites = [(json.load(open(G / 'HotCrp/tests/pilot_tests.json')), G / 'HotCrp/tests/expected')]
for bd in sorted((G / 'HotCrp/tests2').glob('batch*')):
    if (bd / 'tests.json').exists():
        suites.append((json.load(open(bd / 'tests.json')), bd / 'expected'))
out = []
for tests, expdir in suites:
    for t in tests:
        if t['feature'] not in UPTO or not (expdir / f"{t['id']}.json").exists():
            continue                                   # dropped tests have no recorded answer
        expected = json.load(open(expdir / f"{t['id']}.json"))['expected']
        group = t.get('group', 'recorded')
        try:
            reset()
            got, notes = R.run_once(t)
            got = got or {}
            if group == 'invariant':
                ok = (got.get('_status') == expected.get('_status') and got.get('ok') == expected.get('ok')
                      and bool(got.get('_assert')) and all(got['_assert']))
            else:
                ok = got == expected
            diff = '' if ok else next((f"{k}: expected {json.dumps(expected.get(k))[:120]} got {json.dumps(got.get(k))[:120]}"
                                        for k in sorted(set(expected) | set(got)) if expected.get(k) != got.get(k)), notes)
        except Exception as e:
            ok, diff = False, f'error: {e}'
        out.append(dict(test=t['id'], feature=t['feature'], group=group, size=SIZE.get(t['feature']), passed=int(ok), diff=diff))
stop()
print(json.dumps(out))
