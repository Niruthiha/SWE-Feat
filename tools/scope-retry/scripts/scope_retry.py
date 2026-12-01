#!/usr/bin/env python3
"""scope-retry: Claude Code hooks that add a "scope" instruction only where it helped in our experiments.

Modes (one per hook event; the hook JSON arrives on stdin, the answer goes to stdout as hook JSON):
  prompt   UserPromptSubmit. If this is NOT the first prompt of the session and the message says the previous attempt
           failed ("tests fail", "still broken", "not done correctly", a pasted traceback, ...), add the scope paragraph
           as extra context. First prompts and ordinary follow-ups are left alone.
  session  SessionStart (opt-in: SCOPE_RETRY_BASELINE=1). Run the project's own static check on the untouched tree and,
           if it already reports errors, tell the agent that broken code the task depends on is part of the task.
  scan     Print what `session` would report (for trying it by hand).
Only the user's message, the session transcript and the project's own tools are read. Standard library only.
"""
import json, os, re, subprocess, sys, time

SCOPE = (
    "The description names the behaviour, not every place that has to change. Anything this behaviour needs in order "
    "to work, in any file, is part of the task, even if the description does not mention it or it was already broken "
    "before you started. Before you finish: (1) call each function or class the description mentions, end to end, on "
    "a small realistic example that you write and run; passing the existing tests of the files you edited is not "
    "evidence, because the feature may have no tests of its own; (2) build the whole project and run a static check "
    "over it (its compiler, type checker or linter) and resolve every error on the code paths this feature uses; "
    "(3) keep existing imports, module-level names and public behaviour in place: add what is missing rather than "
    "moving or removing what is there. Do not stop while any of these checks fail."
)

# A message that reports the previous attempt did not work. Kept deliberately plain; tune with SCOPE_RETRY_PATTERN.
FAILED = re.compile(
    os.environ.get("SCOPE_RETRY_PATTERN") or
    r"\b(tests?|ci|build|checks?|pipeline)\b[^.\n]{0,40}\b(fail(s|ed|ing|ure)?|broken)\b|\b(ci|build|pipeline) is red\b"
    r"|\b(build|compil(e|ation|er))\b[^.\n]{0,20}\b(errors?|fails?)\b"
    r"|\bstill\b[^.\n]{0,30}\b(fail(s|ing)?|broken|wrong|not work(ing)?|crash(es|ing)?|error(s)?)\b"
    r"|\b(does ?n[o']t|did ?n[o']t|is ?n[o']t|not) (work(ing)?|fixed|done correctly|correct|right)\b"
    r"|\bnot done correctly\b|\bkeep working on it\b|\btry again\b|\bregression\b"
    r"|Traceback \(most recent call last\)|\bpanicked at\b|^\s*FAIL(ED)?\b|\berror(\[E\d+\])?:",
    re.I | re.M,
)

def emit(event, text):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}}))

def earlier_turns(transcript_path):
    """Number of assistant messages already in this session (0 = this is the first prompt)."""
    n = 0
    try:
        with open(transcript_path, errors="replace") as f:
            for line in f:
                if '"assistant"' not in line: continue
                try:
                    if json.loads(line).get("type") == "assistant": n += 1
                except ValueError: pass
    except (OSError, TypeError): pass
    return n

def on_prompt(payload):
    if os.environ.get("SCOPE_RETRY_DISABLE") == "1": return
    msg = payload.get("prompt") or ""
    if earlier_turns(payload.get("transcript_path")) == 0: return      # never on the first attempt
    if not FAILED.search(msg): return
    emit("UserPromptSubmit", "[scope-retry] The previous attempt did not succeed. " + SCOPE)

# ---------------- opt-in: pre-existing breakage on the untouched tree ----------------
BUDGET = float(os.environ.get("SCOPE_RETRY_BUDGET_S", "50")); T0 = time.time(); MAXLINES = 25

def sh(cmd, cwd):
    left = BUDGET - (time.time() - T0)
    if left < 3: return 124, ""
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=left)
        return r.returncode, r.stdout + r.stderr
    except subprocess.TimeoutExpired: return 124, ""
    except OSError: return 127, ""

def nbin(root, b):
    p = os.path.join(root, "node_modules", ".bin", b)
    return p if os.path.exists(p) else None

def static_findings(root):
    out = []
    if os.path.exists(os.path.join(root, "go.mod")):
        _, o = sh(["go", "build", "./..."], root)
        out += ["go build: " + l.strip() for l in o.splitlines() if re.match(r"\S+\.go:\d+:\d+: ", l.strip())]
    if os.path.exists(os.path.join(root, "Cargo.toml")):
        _, o = sh(["cargo", "check", "--offline", "--message-format", "short"], root)
        out += ["cargo: " + l.strip() for l in o.splitlines() if re.match(r"\S+\.rs:\d+:\d+: error", l.strip())]
    if os.path.exists(os.path.join(root, "tsconfig.json")) and nbin(root, "tsc"):
        _, o = sh([nbin(root, "tsc"), "--noEmit", "-p", "tsconfig.json"], root)
        out += ["tsc: " + l.strip() for l in o.splitlines() if re.match(r"\S+\(\d+,\d+\): error TS\d+", l.strip())]
    if any(f.endswith(".py") for f in os.listdir(root)) or os.path.exists(os.path.join(root, "pyproject.toml")) \
            or os.path.exists(os.path.join(root, "setup.py")):
        py = os.environ.get("SCOPE_RETRY_PYTHON") or "python3"
        rc, o = sh([py, "-m", "pyflakes", "."], root)
        if rc != 127 and "No module named pyflakes" not in o:
            skip = re.compile(r"(^|/)(\.?venv|node_modules|build|dist|\.git|site-packages)/")
            out += ["pyflakes: " + l.strip() for l in o.splitlines()       # undefined names only: code that cannot run
                    if re.search(r":\d+:(\d+:)? undefined name ", l) and not skip.search(l)]
    return out

def on_session(payload):
    if os.environ.get("SCOPE_RETRY_BASELINE") != "1": return
    if payload.get("source") not in (None, "startup"): return            # not on resume/compact/clear
    root = payload.get("cwd") or os.getcwd()
    f = static_findings(root)
    if not f: return
    more = "\n- ... and %d more" % (len(f) - MAXLINES) if len(f) > MAXLINES else ""
    emit("SessionStart",
         "[scope-retry] Before you started, the project's own static check already reports %d error(s) in this repository:\n"
         "%s%s\nIf the code your task needs is among them, fixing it is part of the task, even though the request does "
         "not mention it. Errors on unrelated code can be left alone." % (len(f), "\n".join("- " + x for x in f[:MAXLINES]), more))

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "prompt"
    if mode == "scan":
        f = static_findings(sys.argv[2] if len(sys.argv) > 2 else os.getcwd())
        print("%d findings (%.0fs)" % (len(f), time.time() - T0)); print("\n".join(f)); sys.exit(0)
    try: payload = json.load(sys.stdin)
    except ValueError: payload = {}
    try:
        on_prompt(payload) if mode == "prompt" else on_session(payload)
    except Exception as e:            # a hook must never block the user's work
        print("scope-retry: %s" % e, file=sys.stderr)
    sys.exit(0)
