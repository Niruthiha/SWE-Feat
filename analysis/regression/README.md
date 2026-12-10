# Regression tables for the 132 runs

Two files, built from CSVs already in the repo. Nothing in them is newly measured: the script copies columns, sums per-run counts and adds log versions of skewed columns.

| File | Rows | Use it for |
|---|---|---|
| `runs_132.csv` | one per run (132: FeatureBench 21, SWE-bench Pro 61, DeepSWE 50) | effort and pass/fail models |
| `files_needed.csv` | one per file the reference change needs (848) | H3: which needed files the agent misses |

Rebuild with `python3 analysis/traces/build_traces_csv.py`, then `python3 analysis/regression/build_regression_csv.py` (standard library only). Before writing, the second script checks that columns shared between sources agree.

## Words used below

- **Round 0** is the agent's first attempt at a task. If it failed, the agent was told only that, and tried again.
- A **place** is one function or class that a change touches.
- The **agent's change** is what the agent itself edited in round 0. This is the main exposure: when the agent's change spreads further, does it cost more?
- The **reference change** is the benchmark's own solution.
- A **needed file** is a file the reference change edits, other than the first file the agent edited. It is **missed** if the agent did not open it before its first edit.

## `runs_132.csv` columns

| Group | Columns | Meaning |
|---|---|---|
| Identifiers | `bench`, `run`, `task`, `repo`, `lang` | Benchmark, run id (the join key), task, repository, language |
| Flags | `used_subagent` | 1 for the 2 runs that started subagents (valibot in DeepSWE, 29 subagent calls; formats in FeatureBench, 72) |
| | `multi_segment` | 1 for the 10 runs whose round 0 has several result events (the agent said it was done, then carried on) |
| | `g_usable` | 0 for SWE-bench Pro, where the reference measures are not clean (see below) |
| Outcomes | `r0_pass` | 1 if the first attempt passed the hidden tests, else 0 |
| | `final_pass`, `rounds` | Passed in the end; number of attempts used |
| | `tool_calls` | Round-0 tool calls by the main agent, up to its first "done". The published effort outcome |
| | `subagent_calls`, `tool_calls_with_subagents` | Calls made inside subagents; the sum of the two |
| | `tool_calls_all_segments` | Every round-0 call, including subagents and calls after the first "done" |
| | `n_search`, `n_read`, `files_read` | Search calls, read calls and distinct files read in round 0 |
| | `cost_r0`, `wall_r0` | Round-0 cost (US dollars) and wall time (seconds), over the whole round |
| | `r0_num_turns`, `r0_*_tokens` | Round-0 turns and tokens, summed over all result events |
| Shape of the agent's change | `a0_units`, `a0_files`, `a0_dirs` | Places, files and folders the round-0 change touches (production code only) |
| | `a0_dist_mean` | Mean folder distance between pairs of changed files (0 for one file) |
| | `a0_imp_mean` | Mean import hops between pairs of changed files |
| | `localized` | 1 if `a0_dirs == 1`, the published definition of a localized change |
| Missed files | `needed_files_n`, `missed_n`, `never_n`, `missed_share` | Needed files that already existed; how many were missed; how many were never opened; the share missed |
| Shape of the reference change | `g_units`, `g_files`, `g_dirs`, `g_dist_mean`, `g_imp_mean` | The same measures for the benchmark's solution |
| Agent's final change | `final_files`, `final_dirs`, `final_lines` | The change after all retries. Equals `a0_*` whenever `r0_pass == 1` |
| Controls | `a0_lines`, `g_lines` | Lines changed (the main size control) |
| | `prompt_chars`, `prompt_words` | Length of the prompt the agent received |
| | `log_loc`, `src_files`, `depth_mean` | Repository size, number of source files, mean folder depth |
| | `g_density` | Density of the repository's import graph |
| Logs | `log10_*` | log10 of a skewed column. Counts use log10(max(x, 1)), as the published scripts do |

## `files_needed.csv` columns

`missed`, `never`, `status` (`pre_edit`, `late` or `never`), `in_r0` (the file is in the round-0 change), `new_file`, `imp_hops` (import hops from the agent's first edited file), `imp_hops_c7` (capped at 7, as published), `dir_dist`, `same_dir`, `same_mod`, `lines`, `log10_lines`, `sym_cue` (the prompt names a symbol defined in the file), `seed_in_gold`.

The published model is a conditional logit of `missed` on `imp_hops_c7` and `log10_lines`, grouped by run, on files with `new_file == 0`. Only runs that have both missed and found files count. This gives FeatureBench 208 files in 13 runs, SWE-bench Pro 104 in 15 and DeepSWE 159 in 17, the same as the published `analysis/xbench/repos/a4_miss_models.csv` (odds ratio per hop 3.44, 3.28 and 0.63).

## Before you fit a model

- **Fit each benchmark on its own**, or include `bench` as a factor and check whether the effect differs between benchmarks.
- **Effort outcomes: use cost, tool calls and time.** Turns and tokens were wrong in 10 runs until 2026-12-10 (see corrections). They are fixed now, but cost, calls and time are the measures the published analyses used.
- **`tool_calls` and cost don't cover the same span.** `tool_calls` stops at the agent's first "done"; cost and time cover the whole round. The difference matters only in the 10 `multi_segment` runs. `tool_calls_all_segments` matches the span of cost.
- **Subagents.** The 2 `used_subagent` runs did work that `tool_calls` doesn't count. `check_subagents.txt` reruns the main model without them (below).
- **Few failures.** Only 17 first attempts failed: 13 in DeepSWE, 4 in FeatureBench and none in SWE-bench Pro. A logistic model of `r0_pass` cannot be fitted in SWE-bench Pro, and in the other two it has very little power.
- **Effort is right-skewed.** Use the `log10_` columns or ranks. The published analyses use partial Spearman correlations on ranks.
- **Places, files and lines are correlated.** Check collinearity before putting them in one model (`analysis/xbench/places_distance/stats_collinearity.csv`).
- **Import hops** are missing only for the 5 Rust tasks in DeepSWE and 1 SWE-bench Pro run (`a0_imp_mean`), so import-hop models cover 126 runs.
- **Missed files** are blank for 17 runs where the reference change has no existing file besides the one the agent edited first, so there was nothing to miss.
- **Repository fixed effects** work in FeatureBench and SWE-bench Pro only: DeepSWE has 46 repositories for 50 runs.
- **One run per task**, so run-to-run noise cannot be separated from differences between tasks.

## The reference measures are not clean in SWE-bench Pro

The SWE-bench Pro reference commits are tangled: they include changes that the task doesn't need. In 18 of the 61 SWE-bench Pro runs, the reference change touches at least 3 times as many production files as the agent's change. That happens in 1 FeatureBench run and no DeepSWE runs. The largest gap is `protonmail-32ff1099`: 12 reference files and 269 lines, against the agent's 1 file and 6 lines, and the agent passed. So `g_*` in SWE-bench Pro measures the commit more than the task.

The main analysis does not depend on this, because it uses the agent's change (`a0_*`). A robustness check that uses the reference change instead works only in FeatureBench and DeepSWE (`g_usable == 1`).

## Subagent check (`check_subagents.py` → `check_subagents.txt`)

The main model is the partial Spearman correlation between places (`a0_units`) and `tool_calls`, controlling for lines changed and mean folder distance. The interval is a 95% bootstrap interval (2,000 resamples).

| | FeatureBench | SWE-bench Pro | DeepSWE |
|---|---|---|---|
| All runs (published) | +.59 [+.06, +.88], n=21 | +.46 [+.24, +.64], n=61 | +.46 [+.18, +.68], n=50 |
| Without the 2 subagent runs | +.50 [−.11, +.85], n=20 | unchanged (no subagent runs) | +.45 [+.17, +.68], n=49 |
| Outcome includes subagent calls | +.44 [−.09, +.81], n=21 | unchanged | +.46 [+.18, +.68], n=50 |
| Without the 10 multi-segment runs | +.59 [+.02, +.91], n=16 | +.42 [+.17, +.61], n=58 | +.45 [+.16, +.69], n=48 |

DeepSWE and SWE-bench Pro don't move. In FeatureBench, dropping the formats run, or counting its subagent calls, lowers the estimate to about +.45 to +.50, and the interval then includes 0. The FeatureBench result rests on 21 runs, and one run moves it noticeably.

## Corrections (2026-12-10)

- **Turns and tokens.** In 10 runs, round 0 has several `result` events. Each event reports turns, durations and tokens for its own segment only, and `analysis/traces/rounds.csv` had kept just the last one. For example, pandas describe showed 2 turns for 109 tool calls. `build_traces_csv.py` now sums them over all events. Cost was unaffected, because each event reports a running total.
- **Import hops for SWE-bench Pro.** The first version of this table took `a0_imp_mean` and `g_imp_mean` from columns that leave SWE-bench Pro blank. The values computed later in `analysis/xbench/repos/` (`*_recomputed`) fill them in, and match the originals exactly in all 66 runs where both exist.
- **First attempt vs final change.** The `a_*` columns of `analysis/traces/runs.csv` and `xb_runs_merged.csv` describe the final change, not round 0. They differ from `a0_*` in the 17 retried runs.

## Sources

| Columns | From |
|---|---|
| Shape, distance, import hops, controls, most outcomes | `analysis/xbench/repos/runs_repos_merged.csv` |
| `final_pass`, `rounds`, `subagent_calls`, `final_*` | `analysis/xbench/xb_runs_merged.csv` |
| Round-0 tokens, turns, `tool_calls_all_segments` | `analysis/traces/rounds.csv` (round 0) |
| Missed files, `files_needed.csv` | `analysis/xbench/repos/perfile_with_cues.csv` |
