"""Grade a rebuild with the frozen tests up to feature k (runs inside the grading container).

Tests: the 68 pilot tests (HotCrp/tests) and the tests of every batch present in the bundle (HotCrp/tests2/batchNN;
the run script copies only frozen batches up to the current one) for features <= k.
Requests and answers come from runner2 (it reproduces all 68 pilot answers exactly). Reset before EVERY test:
  - the server's processes are stopped (its process group, then any process still running from /work);
  - /work is replaced by a fresh copy of the read-only workspace /ws (nothing the previous test wrote survives);
  - DATA_DIR is emptied, the port must be free, and ./start.sh is started again (specs/F00.md).
A test passes only if every set-up step succeeded as on the reference (2xx and ok:true, unless marked
"expect_fail") AND:
  recorded test : the answer equals the recorded reference answer (status, ok, fields, error fields, control);
  invariant test: status and ok equal the recorded ones, every assertion holds, and the control answer matches.
A missing ./start.sh fails every test.
  python3 grade2.py <ws_ro> <work> <last feature id> [--only FEATURE]     prints JSON: one entry per test
"""
import json, os, shutil, signal, socket, subprocess, sys, time, urllib.request
from pathlib import Path

G = Path(__file__).resolve().parent
os.environ.setdefault('HOTCRP_URL', 'http://127.0.0.1:8000')
sys.path.insert(0, str(G / 'HotCrp' / 'tests2'))
import runner2 as R  # noqa: E402

WS_RO, WORK, LAST = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
ONLY = sys.argv[sys.argv.index('--only') + 1] if '--only' in sys.argv else None
ORDER = [f['id'] for f in R.FEATS]
UPTO = set(ORDER[:ORDER.index(LAST) + 1])
SIZE = {f['id']: f.get('size') for f in R.FEATS}
DATA, FIX, PORT = Path('/tmp/hcdata'), Path('/fixture'), 8000
proc = None


def port_open():
    with socket.socket() as s:
        s.settimeout(0.3)
        return s.connect_ex(('127.0.0.1', PORT)) == 0


def kill_strays():
    """Kill any process still running from the work folder (e.g. one that left the process group)."""
    for p in Path('/proc').iterdir():
        if not p.name.isdigit() or int(p.name) == os.getpid():
            continue
        try:
            if os.readlink(p / 'cwd').startswith(str(WORK)):
                os.kill(int(p.name), signal.SIGKILL)
        except (OSError, ProcessLookupError):
            pass


def stop():
    global proc
    if proc and proc.poll() is None:
        try:
            os.killpg(proc.pid, signal.SIGTERM)
            proc.wait(5)
        except (subprocess.TimeoutExpired, ProcessLookupError):
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
    proc = None
    kill_strays()
    t0 = time.time()
    while port_open() and time.time() - t0 < 5:
        time.sleep(0.2)


def start():
    global proc
    if port_open():
        raise RuntimeError(f'port {PORT} still in use before start')
    shutil.rmtree(WORK, ignore_errors=True)
    shutil.copytree(WS_RO, WORK, symlinks=True)
    if not os.access(WORK / 'start.sh', os.X_OK):
        raise RuntimeError('no executable ./start.sh')
    shutil.rmtree(DATA, ignore_errors=True)
    DATA.mkdir(parents=True)
    env = dict(os.environ, PORT=str(PORT), FIXTURE_DIR=str(FIX), DATA_DIR=str(DATA))
    proc = subprocess.Popen(['./start.sh'], cwd=WORK, env=env, stdout=open('/tmp/server.log', 'a'),
                            stderr=subprocess.STDOUT, start_new_session=True)
    t0 = time.time()
    while time.time() - t0 < 30:
        try:
            urllib.request.urlopen(R.BASE + '/api/whoami', timeout=2)
            return
        except urllib.error.HTTPError:
            return
        except Exception:
            if proc.poll() is not None:
                raise RuntimeError('server exited during start')
            time.sleep(0.3)
    raise RuntimeError('server did not start within 30 s')


def reset():
    stop()
    start()


R.reset = reset
suites = [(json.load(open(G / 'HotCrp/tests/pilot_tests.json')), G / 'HotCrp/tests/expected')]
for bd in sorted((G / 'HotCrp/tests2').glob('batch*')):
    if (bd / 'tests.json').exists():
        suites.append((json.load(open(bd / 'tests.json')), bd / 'expected'))
out = []
for tests, expdir in suites:
    for t in tests:
        if t['feature'] not in UPTO or (ONLY and t['feature'] != ONLY) or not (expdir / f"{t['id']}.json").exists():
            continue                                   # later features, or tests dropped by the filters
        expected = json.load(open(expdir / f"{t['id']}.json"))['expected']
        group = t.get('group', 'recorded')
        try:
            reset()
            got, notes = R.run_once(t)
            got = got or {}
            if notes:
                ok, diff = False, 'set-up differs from the reference: ' + notes[:300]
            else:
                if group == 'invariant':
                    ok = (got.get('_status') == expected.get('_status') and got.get('ok') == expected.get('ok')
                          and bool(got.get('_assert')) and all(got['_assert']) and got.get('_control') == expected.get('_control'))
                else:
                    ok = got == expected
                diff = '' if ok else next((f"{k}: expected {json.dumps(expected.get(k))[:120]} got {json.dumps(got.get(k))[:120]}"
                                            for k in sorted(set(expected) | set(got)) if expected.get(k) != got.get(k)), 'assertion failed')
        except Exception as e:
            ok, diff = False, f'error: {e}'
        out.append(dict(test=t['id'], feature=t['feature'], group=group, size=SIZE.get(t['feature']), passed=int(ok), diff=diff))
stop()
print(json.dumps(out))
