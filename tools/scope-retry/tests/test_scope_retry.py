"""Run: python3 -m unittest discover -s tools/scope-retry/tests  (standard library only)."""
import json, os, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "scripts", "scope_retry.py")

def run(mode, payload, env=None):
    e = dict(os.environ); e.pop("SCOPE_RETRY_PATTERN", None); e.update(env or {})
    r = subprocess.run([sys.executable, SCRIPT, mode], input=json.dumps(payload), capture_output=True, text=True, env=e)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout) if r.stdout.strip() else None

def transcript(assistant_turns):
    f = tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False)
    f.write(json.dumps({"type": "user", "message": {"content": "add the feature"}}) + "\n")
    for _ in range(assistant_turns):
        f.write(json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": "done"}]}}) + "\n")
    f.close(); return f.name

FAILURES = [
    "This is not done correctly. Keep working on it until it is.",          # the benchmark's blind retry
    "tests fail", "The tests are still failing", "CI failed on main", "it still doesn't work",
    "that didn't work", "not fixed yet, try again", "build is broken after your change",
    "Traceback (most recent call last):\n  File \"x.py\", line 1",
    "--- FAIL: TestFoo (0.00s)\nFAIL", "error[E0425]: cannot find value `x` in this scope",
    "thread 'main' panicked at src/lib.rs:3:5", "There is a regression in the parser",
    "CI is red", "the build has 3 errors now",
]
ORDINARY = [
    "thanks, now also add a --verbose flag", "looks good", "can you explain how the cache works?",
    "rename the function to load_all", "write a test for the error path", "add error handling for missing files",
    "make the tests run in parallel", "add a check for empty input", "log an error when the file is missing",
]

class Breakage(unittest.TestCase):
    def test_python_undefined_name_is_reported(self):
        d = tempfile.mkdtemp()
        with open(os.path.join(d, "setup.py"), "w") as f: f.write("")
        with open(os.path.join(d, "mod.py"), "w") as f: f.write("def f():\n    return helper()\n")
        r = subprocess.run([sys.executable, "-c", "import pyflakes"], capture_output=True)
        if r.returncode != 0: self.skipTest("pyflakes not installed")
        out = run("session", {"source": "startup", "cwd": d}, {"SCOPE_RETRY_BASELINE": "1", "SCOPE_RETRY_PYTHON": sys.executable})
        self.assertIn("undefined name 'helper'", out["hookSpecificOutput"]["additionalContext"])

class PromptHook(unittest.TestCase):
    def test_fires_on_failure_reports_after_first_turn(self):
        t = transcript(1)
        for m in FAILURES:
            with self.subTest(m=m):
                out = run("prompt", {"prompt": m, "transcript_path": t})
                self.assertIsNotNone(out, m)
                ctx = out["hookSpecificOutput"]
                self.assertEqual(ctx["hookEventName"], "UserPromptSubmit")
                self.assertIn("Anything this behaviour needs", ctx["additionalContext"])

    def test_silent_on_ordinary_follow_ups(self):
        t = transcript(2)
        for m in ORDINARY:
            with self.subTest(m=m):
                self.assertIsNone(run("prompt", {"prompt": m, "transcript_path": t}), m)

    def test_never_on_first_prompt(self):
        t = transcript(0)
        self.assertIsNone(run("prompt", {"prompt": "tests fail in parser.py, fix them", "transcript_path": t}))
        self.assertIsNone(run("prompt", {"prompt": "tests fail"}))               # no transcript at all

    def test_disable_switch(self):
        self.assertIsNone(run("prompt", {"prompt": "tests fail", "transcript_path": transcript(1)},
                              {"SCOPE_RETRY_DISABLE": "1"}))

    def test_bad_input_never_blocks(self):
        r = subprocess.run([sys.executable, SCRIPT, "prompt"], input="not json", capture_output=True, text=True)
        self.assertEqual(r.returncode, 0); self.assertEqual(r.stdout.strip(), "")

class SessionHook(unittest.TestCase):
    def test_off_by_default(self):
        self.assertIsNone(run("session", {"source": "startup", "cwd": HERE}, {"SCOPE_RETRY_BASELINE": "0"}))

    def test_clean_repo_says_nothing(self):
        d = tempfile.mkdtemp()
        with open(os.path.join(d, "README.md"), "w") as f: f.write("no code here\n")
        self.assertIsNone(run("session", {"source": "startup", "cwd": d}, {"SCOPE_RETRY_BASELINE": "1"}))

    def test_skips_resume(self):
        self.assertIsNone(run("session", {"source": "resume", "cwd": HERE}, {"SCOPE_RETRY_BASELINE": "1"}))

if __name__ == "__main__":
    unittest.main()
