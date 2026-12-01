# scope-retry

A Claude Code plugin that adds a **scope instruction only when an attempt has failed**.

In our experiments (DeepSWE and FeatureBench feature tasks, Claude Code agent), adding this paragraph to *every* first
prompt cost passes on tasks the agent already solved (7 of 29), while using it after a failed attempt rescued more
failures than a plain retry at about the same cost. So the plugin leaves first attempts alone and steps in on retries.

> The description names the behaviour, not every place that has to change. Anything this behaviour needs in order to
> work, in any file, is part of the task, even if the description does not mention it or it was already broken before
> you started. Before you finish: (1) call each function or class the description mentions, end to end, on a small
> realistic example that you write and run; … (2) build the whole project and run a static check over it … (3) keep
> existing imports, module-level names and public behaviour in place … Do not stop while any of these checks fail.

## What it does

| Part | When | What it adds |
|---|---|---|
| `UserPromptSubmit` hook | a message **after the first turn** that reports failure ("tests fail", "still broken", "not done correctly", "CI is red", a pasted traceback or `FAIL` line) | the scope paragraph, as extra context |
| `/scope-retry:retry-scope [what went wrong]` | when you run it | the same paragraph, explicitly |
| `SessionStart` hook, **opt-in** (`SCOPE_RETRY_BASELINE=1`) | new session | runs the project's own static check (`go build`, `cargo check --offline`, `tsc --noEmit`, `pyflakes` undefined names) on the untouched tree; if it already reports errors, tells the agent that broken code the task needs is part of the task |

Nothing hidden is read: only your message, the session transcript (to tell a first prompt from a retry) and the
project's own tools. Python 3 standard library only. A hook error never blocks your prompt.

## Install

At the prompt of a terminal session:

```
/plugin install scope-retry --marketplace Niruthiha/SWE-Feat
```

From a shell: `claude plugin install scope-retry --marketplace Niruthiha/SWE-Feat`
or, for a local copy, `claude --plugin-dir path/to/scope-retry`. Needs `python3` on `PATH` (on Windows, run Claude Code
in WSL or make sure a `python3` command exists).

## Settings (environment variables)

| Variable | Effect |
|---|---|
| `SCOPE_RETRY_DISABLE=1` | turn the retry hook off |
| `SCOPE_RETRY_PATTERN` | your own regex for "this attempt failed" |
| `SCOPE_RETRY_BASELINE=1` | turn on the start-of-session breakage check |
| `SCOPE_RETRY_BUDGET_S` | time limit for that check (default 50 s) |
| `SCOPE_RETRY_PYTHON` | interpreter that has `pyflakes` (default `python3`) |

## What the evidence does and does not say

- **Where it helps:** code the feature needs is already missing or broken and a whole-project check can find it
  (clear, replicated: 4 of 4 runs vs 0 of 4 on one task, where the missing code was removed by the benchmark when
  building the task, so expect less of this in real repositories); sometimes when the feature must also be wired into a
  file the request does not name.
- **Where it cannot help:** the spec is ambiguous or leaves a value unstated. The agent's own checks confirm its own
  reading, with or without this paragraph.
- **Measured as shipped (13 DeepSWE tasks the agent failed on a first attempt, 1 run each):** 4 passed a fresh plain
  first attempt, so the tool never acted. Of the 9 that reached a retry, the scope retry rescued 3 (a plain retry: 2).
  That is one extra task, within noise; the 6 it could not fix were all spec-gap tasks. Status: **experimental**.
- **The start-of-session check is untested** in our benchmark (its breakage comes from how the benchmark builds tasks,
  so testing it there would not be fair). It is off by default.

## Test

```
python3 -m unittest discover -s tests
```
