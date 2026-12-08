# How the agent navigated code larger than its context window (features 101–110)

**Question.** In the extension phase each design's code is already bigger than the agent's 100k-token context
window, so the agent cannot read all of it. How did it find what to change?

**What is compared.** The 10 extension features (101–110, plain prompt), built on each design's feature-100 code:
default, modular, information hiding, modular + reuse. One run per design: these describe four runs, not a test of
a difference. Script: `runs/navigation.py`; per-feature values: `v2/navigation.csv`.

**How reading is measured.** A line counts as read when the agent displayed it: the Read tool, or `cat`, `sed -n`,
`head`, `tail` in a shell command (including output cut by a pipe into `head`), and line hits printed by `grep -n`.
Only code that existed when the feature started counts. This is a lower bound (a file read by a Python one-liner is
not counted), and displaying a line does not mean the agent used it.

## Results

| Per feature, features 101–110 | default | modular | information hiding | modular + reuse |
|---|---|---|---|---|
| Code size at the start, tokens (times the window) | 149k–165k (1.5–1.7×) | 205k–225k (2.0–2.2×) | 187k–208k (1.9–2.1×) | 181k–199k (1.8–2.0×) |
| Code files at the start | 2 | 219 | 111 | 199 |
| Tool calls, total (median per feature) | 258 (17.5) | 311 (21.5) | 299 (24.5) | 212 (17) |
| … of which search / read / edit / run | 77 / 83 / 31 / 65 | 82 / 113 / 50 / 58 | 76 / 109 / 52 / 48 | 54 / 80 / 49 / 24 |
| Tool calls before the first edit (median) | 8.5 | 8.5 | 7 | 8 |
| Share of existing code read (median; range) | 6.9% (3–13%) | 5.9% (2–13%) | 6.0% (3–16%) | 5.8% (2–13%) |
| Files read (median) | 2 | 22.5 | 18.5 | 22 |
| Existing files changed (median) | 1 | 3 | 3.5 | 3 |
| Changed files that were read first | 10 of 10 | 33 of 33 | 33 of 33 | 28 of 28 |
| Share of lines read that were in files then changed (median) | 99% | 32% | 47% | 29% |
| Compactions (features with one) | 3 (104, 108, 110) | 6 (101, 104, 108, 110) | 5 (104, 108, 110) | 4 (104, 108, 110) |
| Files read again after a compaction | 4 | 37 | 38 | 24 |
| Lines displayed per distinct line read | 1.08 | 1.21 | 1.35 | 1.10 |
| New tests passed | 85/85 | 85/85 | 84/85 | 85/85 |

## What the agent did

- **It never tried to load the code.** In every one of the 40 steps it read a small slice: a median of about 6% of
  the existing lines in every design, at most 16%.
- **The same routine every time.** The first call of all 40 steps lists the files (`ls`, `find`), and in 15 steps it
  also looked for notes (`cat *.md`). It found none: the run harness deletes notes files (and git history) before every step, by design. Then it
  searched with `grep` and read the ranges it found with `sed -n` or `cat`. It wrote code after about 7–9 tool calls.
  No step used a subagent, although subagents were available.
- **It read before it changed.** Every existing file it changed (104 of 104) had been displayed earlier in the step.
- **How far it had to look depends on the design.** In default (one 15,000-line file plus a start script) nearly all
  reading is in the file it then changes. In the three multi-file designs it read about 18–23 files to change 3–4.
  Information hiding had the highest share of its reading in files it then changed (47%, against 29–32%).
- **Compaction follows the feature, not the design.** The same three large features (104, 108, 110) were compacted in
  every design. Context peaked at about 67k tokens; the conversation was compacted there, not at 100k. In those
  features the agent read about twice the share of code, and in the multi-file designs it re-read 24–38 files after a
  compaction (default: 4). Information hiding repeated the most reading (1.35 lines displayed per distinct line).

## Limits

- 10 features and one run per design: differences of a few files or percentage points may be noise.
- Reading is a lower bound and counts display, not understanding.
- "Compaction" is the agent tool shortening the conversation when context fills; what it keeps is not measured here.

## Change to `report.py` (2026-12-08)

The same reading measure is used in each run's `REPORT.md` and in `COMPARISON.md`. Its earlier version ignored `cd`,
so `cd /work/hotcrp; cat features/x.py` was not counted. Default's code sits at the top level and was unaffected;
in the multi-file designs reading was undercounted (modular, features 0–100: mean share 0.165 before the fix, 0.197
after). All reports were regenerated. `COMPARISON.md`'s median share for modular changed from 0.10 to 0.13.
