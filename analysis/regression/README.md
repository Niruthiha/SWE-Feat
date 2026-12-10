# Regression table for the 132 runs

`runs_132.csv` has one row per run (132 rows: FeatureBench 21, SWE-bench Pro 61, DeepSWE 50). It puts the outcomes, the shape of the change and the controls in one file, so a regression needs no joins. The data is not new: it is copied from the CSVs listed below, with log versions of the skewed columns added.

Rebuild it with `python3 analysis/regression/build_regression_csv.py` (standard library only). Before writing the file, the script checks that the columns its sources share agree.

## Words used below

- **Round 0** is the agent's first attempt at a task. If it failed, the agent was told only that, and tried again.
- A **place** is one function or class that a change touches.
- The **reference change** is the benchmark's own solution. It describes the task, fixed before the agent ran.
- The **agent's change** is what the agent itself edited in round 0.

## Columns

| Group | Columns | Meaning |
|---|---|---|
| Identifiers | `bench`, `run`, `task`, `repo`, `lang` | Benchmark, run id (the join key), task, repository, language |
| Outcomes | `r0_pass` | 1 if the first attempt passed the hidden tests, else 0 |
| | `final_pass`, `rounds` | Passed in the end; number of attempts used |
| | `tool_calls`, `subagent_calls` | Tool calls in round 0 by the main agent, and by subagents |
| | `n_search`, `n_read`, `files_read` | Search calls, read calls and distinct files read in round 0 |
| | `cost_r0`, `wall_r0` | Round-0 cost (US dollars) and wall time (seconds) |
| | `r0_num_turns`, `r0_*_tokens` | Round-0 turns and token counts, from the transcript's final event |
| Shape of the agent's change | `a0_units`, `a0_files`, `a0_dirs` | Places, files and folders the round-0 change touches (production code only) |
| | `a0_dist_mean` | Mean folder distance between pairs of changed files (0 for one file) |
| | `a0_imp_mean` | Mean import hops between pairs of changed files |
| | `localized` | 1 if `a0_dirs == 1`, the published definition of a localized change |
| Shape of the reference change | `g_units`, `g_files`, `g_dirs`, `g_dist_mean`, `g_imp_mean` | The same measures for the benchmark's solution |
| Agent's final change | `final_files`, `final_dirs`, `final_lines` | The change after all retries. Equals `a0_*` whenever `r0_pass == 1` |
| Controls | `a0_lines`, `g_lines` | Lines changed (the main size control) |
| | `prompt_chars`, `prompt_words` | Length of the prompt the agent received |
| | `log_loc`, `src_files`, `depth_mean` | Repository size, number of source files, mean folder depth |
| | `g_density` | Density of the repository's import graph |
| Logs | `log10_*` | log10 of a skewed column. Counts use log10(max(x, 1)), as the published scripts do |

## Before you fit a model

- **Fit each benchmark on its own**, or include `bench` as a factor and check whether the effect differs between benchmarks. The benchmarks differ in language, repository size, prompt length and pass rate.
- **Few failures.** Only 17 first attempts failed: 13 in DeepSWE, 4 in FeatureBench and none in SWE-bench Pro. A logistic model of `r0_pass` cannot be fitted in SWE-bench Pro, and in the other two it has very little power.
- **Effort is right-skewed.** Use the `log10_` columns or ranks. The published analyses use partial Spearman correlations on ranks (`analysis/xbench/robustness/robust_controls.py`).
- **Places, files and lines are correlated.** Check collinearity before putting them in one model. The published checks are in `analysis/xbench/places_distance/stats_collinearity.csv`.
- **Gaps:** import hops (`a0_imp_mean`, `g_imp_mean`) are missing for all of SWE-bench Pro and the 5 Rust tasks in DeepSWE. `g_density` is missing for those 5 Rust tasks.
- **Repository fixed effects** work in FeatureBench and SWE-bench Pro only: DeepSWE has 46 repositories for 50 runs.
- **One run per task**, so run-to-run noise cannot be separated from differences between tasks.

## Sources

| Columns | From |
|---|---|
| Shape, distance, controls, most outcomes | `analysis/xbench/repos/runs_repos_merged.csv` |
| `final_pass`, `rounds`, `subagent_calls`, `final_*` | `analysis/xbench/xb_runs_merged.csv` |
| Round-0 tokens and turns | `analysis/traces/rounds.csv` (round 0) |

For the separate question of **which needed files the agent misses** (one row per file, not per run), use `analysis/xbench/places_distance/perfile_misses_<bench>.csv`.

To check your numbers, compare against `analysis/xbench/places_distance/stats_C2_regression.csv` (published regressions) and `stats_C1_partial_spearman.csv` (published partial correlations).
