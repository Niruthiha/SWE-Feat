# Regression tables for the 132 runs

Two files, built from CSVs already in the repo. Nothing in them is newly measured: the script copies columns, sums per-run counts and adds log versions of skewed columns.

| File | Rows | Use it for |
|---|---|---|
| `runs_132.csv` | one per run (132: FeatureBench 21, SWE-bench Pro 61, DeepSWE 50) | effort and pass/fail models |
| `files_needed.csv` | one per existing file the reference change needs (752) | H3: which needed files the agent misses |

Rebuild with `python3 analysis/traces/build_traces_csv.py`, then `python3 analysis/regression/build_regression_csv.py` (standard library only). Before writing, the second script checks that columns shared between sources agree.

## Words used below

- **Round 0** is the agent's first attempt at a task. If it failed, the agent was told only that, and tried again.
- A **place** is one function or class that a change touches.
- The **agent's change** is what the agent itself edited in round 0. This is the main exposure: when the agent's change spreads further, does it cost more?
- The **reference change** is the benchmark's own solution.
- A **needed file** is a file that already exists and that the reference change edits, other than the first file the agent edited. It is **missed** if the agent did not open it before its first edit. Files the change has to create (96 of them) are left out: a file that doesn't exist yet can't be found by searching, and its import distance means nothing.
- **Import hops** count import links between two files, searched up to 6. When no path is found within 6, the source scripts write 7. That 7 is a code for "no import path", not a distance, so here it is a separate yes/no variable.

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
| | `cost_total` | Cost over all rounds. Equals `cost_r0` in the 115 single-round runs. The csstree run is counted to round 20, the study's cap (it ran to 26 before the user stopped it: $15.70 here, $16.58 in `traces/runs.csv`) |
| | `r0_num_turns`, `r0_*_tokens` | Round-0 turns and tokens, summed over all result events |
| Process of the first attempt | `calls_pre_edit`, `share_pre_edit` | Tool calls before the agent's first edit, and their share of all round-0 calls |
| | `time_to_first_edit_s`, `share_time_pre_edit` | Seconds from the prompt to the first edit, and that time as a share of the round's wall time. Blank in 2 runs without a saved session (`protonmail-8be4f6cb`, csstree) |
| | `rereads`, `reread_share` | Read calls that open a file already read in the round, as a count and as a share of read calls. **A read of different lines of the same file counts as a repeat**, and about 85% of reads show a line range. So this measures returning to a file, not rereading the same text |
| | `compactions` | Context compactions in round 0. **0 in every run** |
| | `peak_context_tokens` | The largest context a single main-thread request carried in round 0 |
| Shape of the agent's change | `a0_units`, `a0_files`, `a0_dirs` | Places, files and folders the round-0 change touches (production code only) |
| | `a0_dist_mean` | Mean folder distance between pairs of changed files (0 for one file) |
| | `a0_imp_mean` | Mean import hops between pairs of changed files that have an import path. Blank if no pair has one |
| | `a0_no_path_share` | Share of pairs of changed files with no import path within 6 hops (0 for a one-file change) |
| | `a0_dos_dir` | **Degree of scattering (DOS)**: 1 − HHI of changed lines over folders. 0 when all changed lines sit in one folder; it nears 1 when they are spread evenly over many folders. HHI is the sum of each folder's squared share of the changed lines |
| | `a0_focus` | Share of changed lines in the single file with the most changes (1 = all in one file) |
| | `localized` | 1 if `a0_dirs == 1`, the published definition of a localized change (the same runs as `a0_dos_dir == 0`) |
| Missed files | `needed_files_n`, `missed_n`, `never_n`, `missed_share` | Needed files; how many were missed; how many were never opened; the share missed (blank when there are no needed files) |
| Shape of the reference change | `g_units`, `g_files`, `g_dirs`, `g_dos_dir`, `g_focus`, `g_dist_mean`, `g_imp_mean`, `g_no_path_share` | The same measures for the benchmark's solution |
| Agent's final change | `final_files`, `final_dirs`, `final_lines` | The change after all retries. Equals `a0_*` whenever `r0_pass == 1` |
| Controls | `a0_lines`, `g_lines` | Lines changed (the main size control) |
| | `prompt_chars`, `prompt_words` | Length of the prompt the agent received |
| | `log_loc`, `src_files`, `depth_mean` | Repository size, number of source files, mean folder depth |
| | `g_density` | Density of the repository's import graph |
| Logs | `log10_*` | log10 of a skewed column. Counts use log10(max(x, 1)), as the published scripts do |

## `files_needed.csv` columns

`missed`, `never`, `status` (`pre_edit`, `late` or `never`), `in_r0` (the file is in the round-0 change), `no_import_path` (1 if there is no import path within 6 hops from the agent's first edited file), `imp_hops` (import hops from that file, 1–6; blank when there is no path), `dir_dist`, `same_dir`, `same_mod`, `lines`, `log10_lines`, `sym_cue` (the prompt names a symbol defined in the file), `seed_in_gold`.

To keep the no-path files in one model, enter both `no_import_path` and the hop count, with the hop count set to 0 where `no_import_path == 1`. The hop coefficient is then the effect of distance among files that have a path. Or fit the hop model only on files with `no_import_path == 0`.

**This differs from the published model.** The published model (`analysis/xbench/repos/a4_miss_models.csv`) is a conditional logit of `missed` on hops capped at 7 and log lines, grouped by run. It treated 7 as a distance. Its samples (FeatureBench 208 files in 13 runs, SWE-bench Pro 104 in 15, DeepSWE 159 in 17, counting only runs with both missed and found files) are the same as this table's, but its odds ratios (3.44, 3.28 and 0.63 per hop) need refitting with the no-path coding. That matters most in DeepSWE, which has 35 of the 36 no-path files. They are missed as often as files with a path (20% each), so scoring them as the farthest distance pulls the slope down.

## Before you fit a model

- **Fit each benchmark on its own**, or include `bench` as a factor and check whether the effect differs between benchmarks.
- **Effort outcomes: use cost, tool calls and time.** Turns and tokens were wrong in 10 runs until 2026-12-10 (see corrections). They are fixed now, but cost, calls and time are the measures the published analyses used.
- **`tool_calls` and cost don't cover the same span.** `tool_calls` stops at the agent's first "done"; cost and time cover the whole round. The difference matters only in the 10 `multi_segment` runs. `tool_calls_all_segments` matches the span of cost.
- **Subagents.** The 2 `used_subagent` runs did work that `tool_calls` doesn't count. `check_subagents.txt` reruns the main model without them (below).
- **Few failures.** Only 17 first attempts failed: 13 in DeepSWE, 4 in FeatureBench and none in SWE-bench Pro. A logistic model of `r0_pass` cannot be fitted in SWE-bench Pro, and in the other two it has very little power.
- **Effort is right-skewed.** Use the `log10_` columns or ranks. The published analyses use partial Spearman correlations on ranks.
- **Places, files and lines are correlated.** Check collinearity before putting them in one model (`analysis/xbench/places_distance/stats_collinearity.csv`).
- **Missing values:** see the next section.
- **Repository fixed effects** work in FeatureBench and SWE-bench Pro only: DeepSWE has 46 repositories for 50 runs.
- **One run per task**, so run-to-run noise cannot be separated from differences between tasks.

## How the process measures were made

`build_r0_process.py` writes `r0_process.csv`, which the main builder joins in.
- **What counts as the first edit:** the published definition, taken unchanged from `analysis/xbench/xb_extract.py` (`categorize()`). An edit is an Edit/Write call, or a shell command that writes a code file (`sed -i`, `>` redirection, `git apply` and so on). The script checks that it reproduces the published `calls_pre_edit` in all 132 runs.
- **Time to first edit:** the timestamp of that call in the saved session, minus the earliest event of that session file (the prompt).
- **Compactions:** counted as `compact_boundary` events, the same marker the HotCrp analysis counts. As a positive check, the same detector finds the compaction in `HotCrp/runs/default/015-N006`. With 0 in all 132 runs, compaction can't explain anything here, so leave it out of models.
- **Peak context:** the largest input + cache-read + cache-write token count of any main-thread request in round 0. Medians are 85k (FeatureBench), 33k (SWE-bench Pro) and 86k (DeepSWE); the maximum is 344k.
- **Repeated reads** come from `analysis/xbench/places_distance/build_locdist.py`, unchanged.

## Missing values

Each gap below is either **not measured** (the data is missing) or **not defined** (there is nothing to measure). Only the first kind is missing data.

| What | Not measured | Not defined |
|---|---|---|
| Import hops, agent's change (`a0_imp_mean`, `a0_no_path_share`) | 6 runs: the 5 Rust tasks in DeepSWE (no import graph was built for Rust) and 1 SWE-bench Pro run (`flipt-io-abaa5953`) | 1 more run has a blank `a0_imp_mean`: `ansible-29aea9ff` changes 2 files with no import path between them (`a0_no_path_share` = 1) |
| Import hops, reference change (`g_imp_mean`, `g_no_path_share`) | 5 runs: the Rust tasks | 1 run, the same `ansible-29aea9ff` |
| Import hops, needed files (`no_import_path`) | 42 of 752 files, in 15 runs: 26 Rust files, 7 files that are not code (stylesheets, templates, `go.sum`), and 9 code files outside the graph that was built | |
| Needed-file counts (`needed_files_n`, `missed_n`, `never_n`) | 1 run: `protonmail-708ed4a2` has no recorded first edit, so misses could not be measured | 16 runs have 0 needed files: in 15 the reference changes one file and the agent edited it first; in dasel the other 3 needed files are new. Their counts are 0 and `missed_share` is blank |
| Import graph density (`g_density`) | 5 runs: the Rust tasks | |
| Time to first edit (`time_to_first_edit_s`, `share_time_pre_edit`) | 2 runs with no saved session: `protonmail-8be4f6cb` and csstree | |

So the import-hop models cover 126 runs (agent's change) and 710 needed files. The counts before the new files were removed (53 files without hops, 17 runs without counts) included the new files and the runs with nothing to miss.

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
- **DOS for the first attempt.** Degree of scattering had been published only for the final change (`a_dos_dir` in `xb_runs_merged.csv`). `a0_dos_dir` and `a0_focus` are computed from each run's `rounds/r00/diff.patch` with the published function in `xb_extract.py`, run unchanged. On the final patches, that function reproduces the published DOS, focus, files, folders and lines in all 132 runs. On the round-0 patches, it reproduces `a0_files`, `a0_dirs` and `a0_lines`. Round-0 and final DOS differ in 15 runs, all of them retried ones.
- **New files left out of the miss data.** `files_needed.csv` had 96 files the change had to create. They are gone (752 files remain). The per-run counts never included them.
- **7 hops is "no path", not a distance.** Per file, it is now `no_import_path`, with the hop count blank. Per run, the means were averaging 7 in for unconnected pairs. They are now recomputed over connected pairs only, as (mean − 7 × share) / (1 − share), and the share is its own column. This changes 5 runs for the agent's change and 3 for the reference change.
- **Zero vs missing needed files.** Runs with nothing to miss now have counts of 0 instead of blanks.
- **First attempt vs final change.** The `a_*` columns of `analysis/traces/runs.csv` and `xb_runs_merged.csv` describe the final change, not round 0. They differ from `a0_*` in the 17 retried runs.

## Sources

| Columns | From |
|---|---|
| Shape, distance, import hops, controls, most outcomes | `analysis/xbench/repos/runs_repos_merged.csv` |
| `final_pass`, `rounds`, `cost_total`, `subagent_calls`, `final_*`, `g_dos_dir`, `g_focus` | `analysis/xbench/xb_runs_merged.csv` |
| `a0_dos_dir`, `a0_focus` | computed from `<run>/rounds/r00/diff.patch` with `shape()` in `analysis/xbench/xb_extract.py` |
| Round-0 tokens, turns, `tool_calls_all_segments` | `analysis/traces/rounds.csv` (round 0) |
| Missed files, `files_needed.csv` | `analysis/xbench/repos/perfile_with_cues.csv` |
