"""Grade a rebuild with the frozen tests (runs inside the grading container).

Uses the frozen runner (tests/runner.py) for requests and answers; only the reset differs: before every test the
rebuild is stopped, DATA_DIR is emptied, and ./start.sh is started again (specs/F00.md). A test passes if its answer
(status, ok, spec-named fields, error field names, control answer) equals the recorded reference answer.

  python3 grade.py <workspace> <features...>   e.g. grade.py /work F00 F01 F02
Writes JSON to stdout: per-test pass/fail and the first difference.
"""
import json, os, shutil, signal, subprocess, sys, time, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
os.environ.setdefault('HOTCRP_URL', 'http://127.0.0.1:8000')
sys.path.insert(0, str(HERE / 'HotCrp' / 'tests'))
import runner as R  # noqa: E402  (frozen)

WS, FEATS = Path(sys.argv[1]), sys.argv[2:]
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
            return True          # any HTTP answer means the server is up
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
tests = [t for t in json.load(open(HERE / 'HotCrp/tests/pilot_tests.json')) if t['feature'] in FEATS]
out = []
for t in tests:
    exp_p = HERE / 'HotCrp/tests/expected' / f"{t['id']}.json"
    expected = json.load(open(exp_p))['expected']
    try:
        reset()
        got, notes = R.run_once(t)
        ok = got == expected
        diff = '' if ok else next((f"{k}: expected {json.dumps(expected.get(k))[:120]} got {json.dumps((got or {}).get(k))[:120]}"
                                    for k in sorted(set(expected) | set(got or {})) if expected.get(k) != (got or {}).get(k)), notes)
    except Exception as e:
        ok, diff = False, f'error: {e}'
    out.append(dict(test=t['id'], feature=t['feature'], passed=int(ok), diff=diff))
stop()
print(json.dumps(out))
