# Intervention: show the agent the import neighbours of what it edits

**Aim.** The odds that the agent misses a needed file rise about ×3 per import hop from its first edit. Information foraging predicts that strengthening the "scent" along import links should lower that miss rate. The outcome is the per-file miss rate, not pass/fail.

**Hook.** `featurebench/harness/instruments/neighbours_hook.py` uses the standard library only and runs inside the agent's container.

- `build`: builds the import graph of the tree the agent sees, after FeatureBench removes its code. It handles Python imports, Go packages via `go.mod`, and relative TS/JS imports. Only production files are included (no tests, docs or vendored code).
- Variant `first` (PreToolUse): at the first edit of a production file, the edit is held back once (exit 2). The agent is shown the modules that import that file and the modules it imports, up to 15 of each.
- Variant `each` (PostToolUse, non-blocking): after each edit to a file not edited before, the agent is shown that file's import neighbours, leaving out files already listed or edited.
- Information used: only import statements in the code the agent can see. No tests, gold, task metadata or grader output. The same wording is used for every task.

## Checks (no API, no agent)

- `hook_selftest.sh` calls the hook as Claude Code does (JSON on stdin; exit code; message on stderr) on a synthetic repo. It checks that:
  - reads pass;
  - the first edit is held exactly once, and its list contains the right files and no test files;
  - 'each' lists only new neighbours, follows a leading `cd`, and ignores repeat edits.
  - **PASS.**
- `dryrun_fb.py` replays the 21 recorded FeatureBench first attempts through the hook's own code. Each tree is rebuilt as base commit + `mask.patch`. Results are in `dryrun_fb.csv`.

## Dry-run results (FeatureBench, 21 runs, 156 needed files the agent missed)

| | Variant `first` | Variant `each` |
|---|---|---|
| Fires at the right moment | 20 of 21 runs at the first production edit (the 21st: the extractor counted a /tmp scratch script; the hook was right) | after every edit to a new file |
| Notes per run | 1 | median 4 |
| Files listed per note | median 18 | median 13 |
| Missed needed files listed before the agent first touched them | 34 of 156 (22%) | **79 of 156 (51%)** |
| Needed files the agent never touched that get listed | — | 14 of 19 |
| Precision: listed files that are needed | 62 of 321 (19%) | 157 of 1497 (10%) |

## Design change: combined arm (2026-12-01)

A note shown after an edit cannot lower the miss rate as defined: a file the agent finds after the note still counts as found late. So the arm combines the two variants:
- `first` holds the first production edit once, with that file's neighbours. This targets the miss rate (needed files not seen before the first edit lands).
- `each` adds a note after each edit to a new file. This targets needed files never found in round 0.

State is shared, so nothing is listed twice.

| FeatureBench, 21 runs (dry run) | `first` | `each` | **combined** |
|---|---|---|---|
| Missed files listed before the first edit lands | 34 of 156 | 0 | **34 of 156 (22%)** |
| Missed files listed before the agent first touched them | 34 | 79 | **87 of 156 (56%)** |
| Never-touched needed files listed | — | 14 of 19 | **14 of 19** |
| Precision | 19% | 10% | 11% (171 of 1573) |

## SWE-bench Pro dry run (`dryrun_swepro.py`, 46 runs with needed files)

- Trees are shallow fetches of the base commits.
- The hook fires in 43 of 46 runs, 42 of them at the first production edit.
- Of the 142 missed files:
  - `first` lists 22 (15%);
  - `each` lists 29 (20%) before the agent first touches them;
  - 26 of the 106 never-touched files are listed.
- Precision is about 5%.
- TypeScript is weakest: 14 of 98 missed files are reachable. Only relative imports are resolved, while the repos use path aliases and packages.
- **Conclusion:** SWE-bench Pro is a much weaker target. No hook plumbing is built for its harness. The pilot runs on FeatureBench only.

## Harness (FeatureBench, live `run_cell.sh`; `patch_run_cell.py`, backup `run_cell.sh.pre_neighbours.bak`)

- **Arm:** `NEIGHBOURS=1` (requires `GOALRW=1`, no other hook arm), run id suffix `-nb`.
  - The hook, graph and settings sit in root-owned `/opt/neighbours` and are passed with `--settings` (PreToolUse `hook` + PostToolUse `hook each`).
  - The graph is built as root from the masked `/testbed` before the agent exists.
  - The hook log is copied to `runs/<id>/neighbours/`. Hashes go into `metrics.json` and `isolation.txt`.
- **Gate (before the agent exists; exit 6 on FAIL):**
  - the tree is unchanged by the build;
  - the graph names no test file, no F2P path, and no P2P test path;
  - `/opt/neighbours` is read-only to uid 1000;
  - as uid 1000, a read gives no note, the first edit is held (exit 2), and the same edit again passes.
- **`gate_all_fb.sh`** (`NB_GATE_ONLY=1`: the agent is never started, no API use): **PASS on all 12 tasks that can start.**
  - The other 9 refuse to start: their `preflight.json` is missing or stale for the current image. This was already the case before this arm.

## Outcome analysis (`analyse_arms.py`, fixed before any run)

- **Primary outcomes:**
  - P1, miss rate: needed files not seen before the first landed edit;
  - P2, never found in round 0.
  - Both use a logit with task fixed effects plus per-task paired differences (sign test).
- **Secondary outcomes:**
  - the hop slope by arm;
  - round-0 tool calls and files read;
  - notes shown and files listed;
  - first-attempt success (descriptive only).
- **Validated on the 21 published runs:** it reproduces `perfile_misses_featurebench.csv` with 99.6% agreement on missed and 96.8% on never (252 files).

## Reading

- A single list at the first edit can reach at most about a fifth of the misses. Most missed files are 2 or more hops away, which is the finding itself.
- Listing the neighbours of each newly edited file reaches about half of the misses, and most of the never-touched files. The price is noisy lists: about 1 in 10 listed files is needed.
- **Arm: combined** (see the design change above; an earlier draft recommended `each` alone).
- **Outcomes:** see "Outcome analysis" above.
- **Comparison:** fresh base reruns of the same tasks.

## Pilot (run 2026-12-01/02; driver `fb_nb_pilot.sh`)

**Design as run:**
- 8 FeatureBench tasks: the 11 planned minus the 3 pandas tasks, at the user's choice to save cost.
- Seed 1 throughout, at most one blind retry (`MAX_ROUNDS=1`).
- Hook arm (`GOALRW=1 NEIGHBOURS=1`) on all 8.
- Base runs (`GOALRW=1`) were newly run for build_gettext, backends_chunks and git_versioning. The other 5 base runs are reused from the 2026-11-24/25 pilot: same harness, same prompt files.
- Total spend: about $25.70 for 11 runs.

**Incidents:**
- One vo hook attempt never started because the login had expired (`invalid-*`; the agent did not run). It was re-run after re-login.
- The metrics collector crashed on one transcript event with plain-string content. This was fixed with a guard (`collect_metrics.live.py`) and the missing metrics regenerated.
- The final isolation audit flagged the new arm as an unexpected settings file. The audit was updated to know the neighbours arm (`audit_isolation.live.sh`) and passes.
- The hook's safety check passed in all 9 hook cells.

| Task | Missed, base | Missed, hook | First attempt (base / hook) | Round-0 calls (base / hook) |
|---|---|---|---|---|
| build_gettext | 27 of 29 | 24 of 29 | fail / fail | 74 / 83 |
| napoleon_docstring | 9 of 15 | 0 of 14 | pass / pass | 64 / 111 |
| relational | 3 of 7 | 7 of 8 | fail / fail | 11 / 15 |
| vo | 11 of 11 | 11 of 11 | pass / pass | 76 / 65 |
| git_versioning | 4 of 5 | 4 of 5 | pass / pass | 41 / 43 |
| line | 7 of 9 | 7 of 9 | fail / fail | 21 / 26 |
| regression | 3 of 5 | 3 of 5 | pass / pass | 31 / 33 |
| backends_chunks | 4 of 6 | 4 of 6 | pass / pass | 25 / 23 |

**Reading:**
- **No evidence of an effect.**
  - The miss rate is the same in 5 of 8 tasks. It is lower with the hook in 2 and higher in 1.
  - Pooled, 69% vs 78% of needed files were missed.
  - First-attempt pass/fail is identical in all 8 pairs.
- **Run-to-run noise is as large as the differences.** Base relational missed 3, 6 and 7 of 7 in its three seeds (s1, s3, s4).
- **The hook costs effort.** Round-0 calls rose by about 16% (399 vs 343), and the notes listed 411 files across the 8 hook runs.

**Measurement caveats, which also apply to the published per-file analysis:**
- The "first edit" rule counts a scratch script in `/tmp` (for example `/tmp/patch.py`) as the first edit. That happened in 5 of 16 runs.
- Edits made by running such a script don't mark the target files as touched, which inflates "never".
- napoleon's large difference coincides with a different first-edit file in the two arms (`/tmp/patch.py` vs `sphinx/config.py`), so it may be partly a measurement artefact.

**Conclusion:** at this size the pilot cannot show a benefit, and nothing suggests a large one. A real test would need several seeds per task and a fixed first-edit rule that ignores `/tmp`.

`analyse_arms.py 20261124` also picks up runs outside the pilot (command_line, relational s3/s4). The table above is restricted to seed-1 runs of the 8 pilot tasks.
