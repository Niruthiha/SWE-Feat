# Agent traces: raw data for new analyses

This folder is the starting point for anyone who wants to run their own analysis on the agent traces: modelling distributions, controlling for confounds, or reading what the agent did. It gives you:
- where the raw traces of all 132 runs are;
- three flat CSVs built straight from those traces, with no analysis decisions in them;
- the outcome and covariate columns you will need, and where they come from.

The existing analyses (the research questions, the qualitative coding in `analysis/xbench/qual_all/json/`, the process tables) are **not** inputs here. Start from the raw traces, and use the published results only to check your numbers.

## The study in four lines

- One agent (Claude Code, model Opus 5.5), one run per task, 132 tasks from three public benchmarks: FeatureBench (21), SWE-bench Pro (61) and DeepSWE (50).
- **Round 0 is the first attempt.** If it failed, the agent was told only that it failed and tried again (round 1, 2, …), up to a cap (20 rounds in DeepSWE). Most analyses use round 0 only.
- The question: does the **shape of a change** matter? A *localized* change sits in one or two places; a *scattered* change is spread over many files or folders. A *place* is one function or class the change touches.
- **Analyse each benchmark on its own.** They differ in language, repository size, prompt length and pass rate, so pooling mixes those differences into any result.

## Where the raw traces are

Every run has its own folder: `<benchmark>/runs/<run id>/`, where `<benchmark>` is `featurebench`, `swebench-pro` or `deepswe`. The run id starts with the date and time, then the task name, then the seed (`-s1`).

**Every run folder in these three directories is a study run: 21 + 61 + 50 = 132, and nothing else.**
- FeatureBench folders end in `-s1-goalrw` (goal-only prompt).
- SWE-bench Pro folders end in `-s1-verb` (49) or `-s1` (12).
- DeepSWE folders end in `-s1`. The 10 from 2026-11-21 were the pilot tasks and are part of the 50.

`runs.csv` lists the same 132 (column `run_dir`).

| File (inside the run folder) | What it is |
|---|---|
| `rounds/r00/transcript.jsonl` | **The trace of the first attempt.** Claude Code's stream-json output: one JSON event per line (the agent's messages, every tool call and its result, and a final `result` event with cost and tokens). `r01/`, `r02/`, … are the retries. |
| `session/<dir>/<uuid>.jsonl` | The same session as Claude Code saved it, with a timestamp on every event. Subagent sessions, if any, sit in the `<uuid>/` folder next to it. |
| `traces_readable/r00.txt` | The same trace as plain text, for reading by eye. Only in DeepSWE and some SWE-bench Pro runs. |
| `rounds/r00/prompt.txt` | The exact prompt the agent got. |
| `task.md`, `task_meta.json` | The task text and its metadata (repository, base commit, language, the benchmark's test list). |
| `rounds/r00/diff.patch` | The change the agent made in round 0. `diff.patch` at the top level is the final change. |
| `rounds/r00/accept_result` | The grader's verdict for round 0: `PASS` or `FAIL`. `rounds.tsv` lists every round with its verdict, test counts, cumulative cost and time. |
| `metrics.json`, `files_touched.txt` | Per-run summaries written by the harness. They are derived, so check them against the transcript before relying on them. |

Some things are left out of the repo on purpose:
- the benchmark's hidden tests, reference ("gold") patches and verifier scripts, which the agent never saw;
- the full test logs of 40 DeepSWE runs (some exceed 40 MB). The verdict files are included.

Personal details are replaced with placeholders: `<redacted-org>`, `<redacted-email>`, `$HOME`, `$USER`. Thinking text is empty in the traces: Claude Code stores only a signature for it, but thinking token counts are in the `result` event.

## The three CSVs

Build them with `python3 analysis/traces/build_traces_csv.py` (standard library only, about a minute). The script reads only the run folders above, plus the run list in `analysis/xbench/xb_runs_merged.csv`. The CSVs are committed, so you don't have to rebuild them.

### `runs.csv`: one row per run (132)

| Column | Meaning |
|---|---|
| `bench`, `run`, `task` | Benchmark, run id (the folder name) and short task name. `run` is the key for joining. |
| `instance_id`, `repo`, `base_commit`, `lang` | Which task, which repository, at which commit, in which language. |
| `g_units`, `g_files`, `g_dirs`, `g_lines` | Size and spread of the **reference change** (the benchmark's solution): places, files, folders and lines. This is the task's shape, fixed before the agent runs. |
| `a_units`, `a_files`, `a_dirs`, `a_lines` | The same for the **agent's final change** (after any retries). This equals the round-0 change only when the first attempt passed. For the round-0 change use `a0_*` in `analysis/xbench/repos/runs_repos_merged.csv`, or the combined table `analysis/regression/runs_132.csv`. Note: `g_units` and `a_units` are blank here for FeatureBench and SWE-bench Pro; the places counts for all 132 runs are in those two files. |
| `prompt_chars` | Length of the round-0 prompt. A known confound: longer prompts say more. |
| `n_rounds`, `r0_accept`, `final_accept`, `total_usd` | Rounds used, verdict of the first attempt, verdict at the end, total cost. |
| `tool_calls_all_rounds`, `run_dir` | Tool calls over all rounds; path to the run folder. |

### `rounds.csv`: one row per round (295)

`bench`, `run`, `round` and, from the harness's `rounds.tsv`: `accept` (the verdict), `f2p` and `p2p` (tests that should newly pass, and tests that should keep passing), `cum_usd` and `wall_ms`. In DeepSWE, `accept_committed` is the verdict when only the committed code is graded.

From the transcript's final `result` event:
- `cost_usd`, `duration_ms`, `num_turns`;
- `input_tokens`, `output_tokens`, `cache_read_tokens`, `cache_write_tokens`, `thinking_tokens`;
- `stop_reason`.

`tool_calls` counts the tool calls in the round. `tool_calls_before_first_result` counts only those before the agent's first "done" message; see the note below. `transcript` is the path to the file.

### `tool_calls.csv`: one row per tool call (5,752)

| Column | Meaning |
|---|---|
| `bench`, `run`, `round`, `seq` | Which run and round; `seq` is the call's position in that round (1, 2, …). |
| `agent`, `parent_tool_use_id` | `main`, or `subagent` with the id of the call that started the subagent. |
| `tool` | Claude Code's tool name. **Almost every call is `Bash`** (5,506 of 5,752): the agent reads, searches and runs tests through the shell, so `command` holds most of the information. |
| `file_path`, `pattern`, `command`, `description`, `subagent_type` | The call's input. `command` is cut at 2,000 characters, with newlines written as `\n`. |
| `edit_old_chars`, `edit_new_chars`, `input_chars` | Size of an Edit/Write, and of the whole input. |
| `is_error`, `result_chars`, `result_head` | Whether the tool returned an error, how long its output was, and its first 300 characters. |
| `t_call`, `t_result` | Timestamps (UTC) from the saved session, so `t_result − t_call` is the tool's run time. Missing for about 4% of calls. |
| `after_first_result` | 1 if the call came after the agent's first "done" message in that round (see below). |

**Note on `after_first_result`.** In a few rounds the agent says it is done and then continues, for example when a background task it started finishes. The published analyses stop at the first "done". To match them, keep `round == 0` and `after_first_result == 0`. With that filter, the tool-call count per run equals the published `tool_calls + subagent_calls` in all 132 runs. Only 130 calls in total are affected.

## Outcomes and covariates for modelling

**Outcomes** (all in the CSVs above):
- first-attempt pass (`r0_accept`);
- rounds to pass (`n_rounds`);
- cost (`total_usd`, or `cost_usd` for round 0);
- time (`duration_ms`);
- tool calls in round 0.

Effort measures (cost, calls, tokens) are strongly right-skewed. Look at the distributions per benchmark before choosing a model; the published analyses use ranks (Spearman) or logs.

**Main exposure:** how scattered the change is: `g_dirs` / `g_files` / `g_units` (the task) or `a_dirs` / `a_files` / `a_units` (what the agent did). The published comparison of localized and scattered changes uses `a_dirs == 1` as localized.

**Confounds the published analysis controls for:**

| Confound | Column | Where |
|---|---|---|
| Size of the change (the main control) | `a_lines` / `g_lines`, logged | `runs.csv` |
| Prompt length | `prompt_chars` here, or `prompt_words` | `analysis/xbench/repos/runs_repos_merged.csv` |
| Repository | `repo` (fixed effects only work in FeatureBench and SWE-bench Pro: DeepSWE has 46 repositories for 50 runs) | `runs.csv` |
| Repository traits | `log_loc` (size), `depth_mean` (mean folder depth of source files), `lang`, `g_density` (import-graph density) | `analysis/xbench/repos/runs_repos_merged.csv` |
| Folder distance between changed files | `a0_dist_mean`, `g_dist_mean` | `analysis/xbench/repos/runs_repos_merged.csv` |

`runs_repos_merged.csv` has one row per run and joins on `run`. How the published robustness check uses these (partial Spearman on ranks, permutation p-values, bootstrap CIs) is in `analysis/xbench/robustness/robust_controls.py`.

**Things to keep in mind:**
- **Few failures.** 17 failed first attempts in all: 13 in DeepSWE, 4 in FeatureBench and 0 in SWE-bench Pro. Pass/fail models will have very little power, and none at all in SWE-bench Pro.
- **One run per task.** There are no repeated seeds, so run-to-run noise cannot be separated from task differences. Our small seed check (`analysis/xbench/intervention_neighbours/README.md`) shows the noise is large.
- **SWE-bench Pro was sampled** to include more scattered tasks (`task_meta.json` → `stratum`), so its spread is not representative of the benchmark.
- **Benchmarks differ.** Compare within a benchmark, or include the benchmark as a factor and check whether the effect changes across benchmarks.

## Checking your numbers

The published per-run measures are in `analysis/xbench/xb_runs_merged.csv`. If you rebuild a measure from the traces, check it against that file. How the published scripts sort Bash commands into read, search, edit, test and so on is in `categorize()` in `analysis/xbench/xb_extract.py`. You can reuse it or replace it, but say which you used.
