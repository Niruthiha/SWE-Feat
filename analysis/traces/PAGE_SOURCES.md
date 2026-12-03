# Where every number on the results page comes from

This file maps each chart, table and headline number on the results page to:
- the script that computes it;
- the data file(s) the script reads;
- the output file the page uses.

The results page is the claude.ai artifact "Scattered vs localized changes: DeepSWE, SWE-bench Pro, FeatureBench". It is called "the page" below.

All paths are relative to the repo root, unless they start with `$HOME` (a local folder outside the repo) or `$SCRATCH` (the old working folder the scripts still name; see "Path assumptions").

Last checked: 2026-12-02, against the page's live version and the repo at commit `cdf2e46`.

---

## 1. Short answer: are the three trace CSVs enough?

**No, not for everything.** The three CSVs in `analysis/traces/` (`runs.csv`, `rounds.csv`, `tool_calls.csv`) are enough for the outcomes and the effort counts. They are not enough for most of the navigation, distance, failure and intervention results.

Terms used below:
- **Trace CSVs**: `analysis/traces/runs.csv` (one row per run), `rounds.csv` (one row per attempt round), `tool_calls.csv` (one row per tool call).
- **Reference patch** (also "gold patch"): the benchmark's own correct change. It is withheld from the repo.
- **Hidden tests**: the benchmark's grading tests. Also withheld.
- **Base commit**: the version of the project's code the agent started from.

Every result falls into one of three groups.

### (a) Rebuildable from the trace CSVs alone

- First-attempt pass, final pass, rounds used, cost, wall time (`runs.csv`, `rounds.csv`).
- Tool-call counts per run. With the filter `round == 0 and after_first_result == 0`, the count matches the published `tool_calls + subagent_calls` in all 132 runs (stated in `analysis/traces/README.md`).
- Searches, reads, edits, test runs, calls before the first edit. These come from sorting each Bash `command` into a kind (search, read, edit, …). The published rule for this is `categorize()` in `analysis/xbench/xb_extract.py`. One limit: `command` is cut at 2,000 characters, so a few long commands may sort differently. Check your counts against `analysis/xbench/xb_runs_merged.csv`.
- The "toolkit" facts that only need tool names and commands: no Grep or Glob tool calls, no to-do list, everything through Bash, partial reads with `sed -n`.
- Token totals and cost at list prices (the Cost chart), from `rounds.csv` token columns. The original script for this is not in the repo (see "Not found").

One caution, even for group (a): the change-size columns in `runs.csv` (`g_units`, `g_files`, `g_dirs`, `g_lines`, `a_units`, `a_files`, `a_dirs`, `a_lines`) are **copied** from `analysis/xbench/xb_runs_merged.csv` by `build_traces_csv.py`. They were not computed from the traces. The `g_*` (reference-change) columns needed the withheld reference patches. So you can use these columns, but you cannot recompute the `g_*` ones from what is in the repo.

### (b) Needs other committed CSVs (in the repo, not derivable from the trace CSVs)

These are in the repo, so you can re-run the statistics on them. You cannot rebuild the CSVs themselves from the trace CSVs.

| What | Committed file(s) |
|---|---|
| Per-run spread, navigation and "first seen via" measures (`nav_*`, `gold_found_pre_edit`, `lofo_files`, `a_units`) | `analysis/xbench/xb_runs_merged.csv`, `analysis/xbench/page_data/runs.csv` |
| All spread-vs-effort tests (heatmap, small multiples, split, pass/fail) | `analysis/xbench/xb_stats.json`, `page_data/tests.csv`, `split.csv`, `outcome.csv` |
| Places and folder distance per run; per-file misses | `analysis/xbench/places_distance/runs_locdist.csv`, `locdist_raw_*.csv`, `perfile_misses_*.csv` |
| Import hops per file (all three benchmarks); repository measures; prompt length | `analysis/xbench/repos/perfile_imphops.csv`, `repo_metrics.csv`, `run_repo_metrics.csv`, `runs_repos_merged.csv` |
| FeatureBench per-file hops (the ×3.44 model and the hop bar chart) | `analysis/xbench/modularity/perfile_featurebench.csv`, `page_data/perfile.csv`, `perfiletests.csv` |
| Process measures (search scope, checks per changed file, edit order) | `analysis/xbench/process/process_runs.csv`, `stats_main.csv`, `tertiles.csv` |
| Dependencies opened, read or run (information hiding) | `analysis/xbench/interfaces/interfaces_runs.csv`, `dep_files.csv`, `exec_actions.csv` |
| Trace codes from the ten trace readers (Claude Sonnet, one per batch) | `analysis/xbench/qual_all/json/K001–K132.json`, `qual_all_codes.csv`, `page_data/tracecodes.csv` |
| Failure codes, blind recodes, agreement | `analysis/xbench/failure_audit/final_codes.csv`, `failure_audit/recode/A/codes.csv`, `B/codes.csv`, `agreement.csv` |
| Strategy codes for the 10 matched pairs (the wiring step) | `analysis/xbench/strategy_coding/coder_A/codes.csv`, `coder_B/codes.csv` |
| Intervention runs on relational, valibot and scc | `analysis/xbench/interventions/interventions.csv` |

### (c) Needs inputs that cannot be derived from the traces

| Input | Used for | In the repo? |
|---|---|---|
| **Reference ("gold") patches**: FeatureBench (`$HOME/features/xb_analysis/fb_gold/*.patch`), SWE-bench Pro (`$HOME/features/SWE-bench_Pro-os/helper_code/sweap_eval_full_v2.jsonl`), DeepSWE (`deepswe/harness/tasks/<task>/gold.patch`) | every `g_*` column, every "reference file" measure (`nav_*`, `gold_found_*`, missed files, hops to needed files), places in the reference | **No.** Withheld on purpose. SWE-bench Pro patches are in the public dataset; FeatureBench and DeepSWE patches come from their datasets. |
| **Hidden tests** | LOFO (leave-one-file-out: which reference files the tests truly need, `lofo_files`); the failure audit; the oracle clarifications | **No.** |
| **LOFO results / spread lists** `deepswe/lists/full_spread.tsv` | `a_units`, `lofo_files` for the 40 main DeepSWE runs (read by `xb_stats.py`) | **No.** Only `pilot_spread.tsv` (10 pilot runs) is committed. `agent_spread.py`, which builds it, is committed. |
| **Repositories at each base commit** | import graphs, folder trees, repository size/depth, dependencies of edited files | **No.** Fetched by `repos/fetch_repos.sh` and `interfaces/fetch_repos.sh` (public GitHub, depth 1). FeatureBench uses local clones in `$HOME/features/xb_analysis/repos`. DeepSWE in `places_distance` uses the offline Docker task images `dsexp-agent:<task>`. |
| **FeatureBench masks** (the code the benchmark removed before the agent started) | `repos/start_points.py` → `fb_masking_perfile.csv` ("code missing before it started") | **No.** Read from `$HOME/features/fbrun/featurebench/tasks`. The output CSV is committed. |
| **Blind-coding key** `KEY_DO_NOT_SHARE.csv` (maps trace-reader IDs K001–K132 to runs) | `qual_all/xb_qualall.py`, `xb_parnas.py` | **No.** But `qual_all/qual_all_codes.csv` (committed) already has a `run` column, so you can join codes to runs without it. |
| **Human (and LLM) coding** | failure audit, blind recode, strategy coding, trace codes | The **codes** are committed (group b). The coders' notes, evidence columns and adjudication notes are not. |
| **Intervention run folders** (relational/valibot/scc trials, DeepSWE retry comparison, oracle runs, scope-retry runs) | Part 2 intervention tables and costs | **No.** Only the 132 study runs are committed. `interventions/interventions.csv` holds a per-run summary for the relational/valibot/scc trials only. |
| `analysis/cells.csv` | pass/rounds/cost for SWE-bench Pro and FeatureBench in `xb_extract.py` | Yes. |
| `$HOME/features/xb_analysis/ds_repo_map.json` | DeepSWE local repo paths | No (local file). |

**Bottom line for a teammate:**
- To redo effort, cost and outcome analyses: the trace CSVs are enough.
- To redo navigation, distance, misses, information hiding: use the committed CSVs in group (b). Rebuilding those CSVs needs the reference patches and the repositories at base commit.
- Failure causes, wiring step and trace codes are coded by people or LLM readers. Their codes are committed; they cannot be recomputed.
- Most of the Part 2 intervention numbers cannot be reproduced from the repo at all.

---

## 2. Section by section, in page display order

How the page is built:
- The page text is HTML. **Most numbers on the page are typed into the text**, not computed live. For those, the table gives the script and the result file where the same number appears.
- Some numbers and all interactive charts are drawn live by the page's own scripts (`app.js`, `app2.js`, `app3.js`, stored in the artifact). They read datasets that were uploaded from CSV files. These are marked **live** below, with the dataset name.
- The uploaded datasets are copies of files in `analysis/xbench/page_data/` (same names: `runs`, `tests`, `split`, `outcome`, `tokens`, `perfile`, `perfiletests`, `modtests`, `parnas`, `tracecodes`, `tracetests`). Three uploaded datasets have no copy in `page_data/`: `qual.csv`, `interventions.csv` and `screen2.csv` (see "Not found"). Only hidden sections use these three.
- Some datasets are computed in the browser from another one (`dash.calc`): `summary`, `navmix` (from `runs`), `hopfacts` (from `perfile`), `keyfacts`, `tracesummary` (from `tracecodes`), `costs` (from `tokens`), `intersum` (from `interventions`).

Display order follows the page's last CSS `order` rules: Header, Answers at a glance, Part 1, Part 2, Part 3, Part 4, Part 5, The three benchmarks, Theory frame, Appendix. Sections marked `hidden` in the HTML are listed at the end.

Abbreviations in the tables: FB = FeatureBench, SBP = SWE-bench Pro, DS = DeepSWE. `xb/` = `analysis/xbench/`. `xb/xb_runs.csv` (the raw output of `xb_extract.py`) is not committed. Use `xb/xb_runs_merged.csv` instead: it has the same rows (one per run) with extra columns added.

### Header (`#top`) and Answers at a glance (`#glance2`)

| Item | What it shows | Script(s) | Input(s) | Output the page uses |
|---|---|---|---|---|
| "6 of the 17 failed first attempts never passed" (header note) | Failed first attempts that never passed | none (typed) | — | **Check:** `analysis/traces/runs.csv` gives 17 failed first attempts and **7** never passed (`r0_accept` FAIL and `final_accept` FAIL). The README also says 7. |
| Tile 1, ρ ≈ .5 and +.59 [.06, .87], +.46 [.24, .63], +.46 [.18, .68] | Places vs tool calls at equal lines, with bootstrap intervals | `xb/places_distance/stats_locdist.py` (point estimates); `xb/repos/stats1.py` (bootstrap) | `xb/places_distance/runs_locdist.csv` | `xb/repos/s1_rho_boot.csv`, `xb/repos/results.md` §1 |
| Tile 2, "1–2 of 17", "10" | Causes of the 17 failures | human coding | `xb/failure_audit/final_codes.csv` (`primary`), `recode/A`, `recode/B` | `xb/failure_audit/final_codes.csv` |
| Tile 2, "9 of 9" | Oracle fixed all 9 retried failures | not found | — | not found (intervention runs not in repo) |
| Tile 3, ×3.4 / hop (×3.44 FB, ×3.28 SBP, not DS) | Odds of missing a needed file per import hop | FB: `xb/places_distance/stats_locdist.py` (section E); SBP: `xb/repos/analysis.py` | FB: `xb/places_distance/perfile_misses_featurebench.csv`; SBP: `perfile_misses_swebench_pro.csv` + `xb/repos/perfile_imphops.csv` | FB: `xb/places_distance/results.md` (OR 3.44 [1.50, 7.89]); SBP: `xb/repos/a4_miss_models.csv`, `xb/repos/results.md` (OR 3.28 [1.10, 9.77]) |
| Tile 4, 0–8%, "1 of 126" | Share of dependencies opened; runs that ran a dependency before editing | `xb/interfaces/build_interfaces.py` → `stats_interfaces.py` | repos at base commit, raw transcripts, `xb/places_distance/runs_locdist.csv`, `xb/repos/run_meta.csv` | `xb/interfaces/results.md`, `interfaces_desc.csv` |
| Tile 5, "10 of 10" vs "2 of 10" | Separate wiring step, scattered vs localized | human coding (coder A) | `xb/strategy_coding/coder_A/codes.csv` | `xb/strategy_coding/coder_A/findings.md` |
| Bullet "98% vs 72%" | Share of changed files that get a targeted check, localized vs scattered third (SBP) | `xb/process/build_proc.py` → `stats_proc.py` | raw transcripts, reference patches, `xb/places_distance/runs_locdist.csv` | `xb/process/tertiles.csv`, `xb/process/results.md` ("SWE-Pro tertiles: .98 → .72") |
| RQ1 bullets: ×3.44 [1.50–7.89], ×3.28 [1.10–9.77], ×0.60 DS | Same as tile 3; DS ×0.60 is from the model with "same directory" also in it | as tile 3; DS: `xb/directories/dir_effect.py` | `xb/repos/perfile_imphops.csv`, `xb/places_distance/perfile_misses_*.csv` | `xb/directories/dir_effect.csv` (DS 0.60 [0.42, 0.85]) |
| RQ1 diagram: 57% / 64% / 74% missed, 86 / 146 / 19 files | FB miss rate by import hop | page (**live**, `hopfacts` from `perfile`); file built by `xb/modularity/xb_perfile.py` → `xb/pipeline/x_kfexport.py` | FB repos at base commit, FB reference patches | `xb/page_data/perfile.csv` (`hop_bin`, `missed`) |
| "59 of the 86 files 1 hop away sit in a different directory" | — | no script; it is a count over `perfile.csv` | — | `xb/page_data/perfile.csv`: rows with `hop_bin == "1 hop"` and `same_dir == 0` (I recounted: 59 of 86) |
| RQ1 "47–70% of searches inside one file; at most 13% repo-wide" | Search scope | `xb/process/build_proc.py` → `stats_proc.py` | raw transcripts | `xb/process/results.md` |
| RQ1 "84% → 67%" (SBP), "62% → 40%" (DS) | Share of search hits opened, localized vs scattered third | `xb/process/stats_proc.py` | `xb/process/process_runs.csv` | `xb/process/tertiles.csv`, `xb/process/results.md` |
| RQ2 bullets: 10, 6, 13, 8–9, 1–2 of 17 | Failure audit counts | human coding | `xb/failure_audit/final_codes.csv` | same |
| RQ2 κ = .76, .54, .61 | Agreement on the main cause | `xb/failure_audit/recode/kappa_recode.py` | `final_codes.csv`, `recode/A/codes.csv`, `recode/B/codes.csv` | `xb/failure_audit/recode/agreement.csv` (row `primary`) |
| RQ2/RQ3 "1 of 17 inside a dependency it never opened" | Where the expected behaviour sat | human check | `final_codes.csv`, `xb/interfaces/` outputs | `xb/failure_audit/answer_location.md` |
| RQ2 "all 9 failures we tried were fixed" | Oracle result | not found | — | not found |
| RQ3 median 0% / 0% / 8%; "4 times out of 129"; "1 of 126"; "about 85% of reads are `sed -n`" | Dependencies opened; full reads of long dependencies; runs that ran a dependency; partial reads | `xb/interfaces/stats_interfaces.py`; 85%: `xb/process/stats_proc.py` | `xb/interfaces/dep_files.csv`, `exec_actions.csv`; `xb/process/process_runs.csv` | `xb/interfaces/results.md` (0 of 51, 1 of 15, 3 of 63 = 4 of 129); `xb/process/results.md` |
| RQ3 "changes — files instead of —" (extension point) | Median files changed, hidden vs leaky (SBP) | **live** (`kfn` from `parnas`, row `test_id=h10`); file from `xb/qual_all/xb_parnas.py` → `xb/pipeline/x_kfexport.py` | `xb/qual_all/qual_all_codes.csv`, `xb/xb_runs_merged.csv` | `xb/page_data/parnas.csv` |
| RQ4 +.59, +.46, +.46; "about .48 together" | As tile 1; pooled ρ | `xb/repos/stats1.py`, `stats1b.py` | `xb/places_distance/runs_locdist.csv` | `xb/repos/results.md` §1 (pooled 0.48) |
| RQ4 +.72, +.49, +.42; within-repo +.48, +.74 | Same effect with prompt-length and repository controls; within one repository | `xb/robustness/robust_controls.py`; within-repo: `xb/repos/stats1.py` | `xb/repos/runs_repos_merged.csv` | `xb/robustness/robust_controls.csv`, `results.md`; `xb/repos/s1_within_repo.csv` |
| RQ4 "all q ≥ .24"; FB −.57 to −.67 | Scattering vs first-attempt success | `xb/xb_stats.py`; FB caution: `xb/robustness/robust_controls.py` | `xb/xb_runs.csv` (from `xb_extract.py`) | `xb/xb_stats.json` → `xb/page_data/outcome.csv`; `xb/robustness/results.md` |

### Part 1 · Effort and outcomes (`#p1`, `#outcomes`, `#sm`, `#places`, `#pass`)

| Item | What it shows | Script(s) | Input(s) | Output the page uses |
|---|---|---|---|---|
| Runs and outcomes cards (runs, passed round 0, passed eventually, committed only) | Pass counts per benchmark | page (**live**, `summary` from `runs`); file from `xb/xb_extract.py` → `xb/xb_stats.py` → `xb/pipeline/xb_export.py` | raw run folders, `analysis/cells.csv`, DeepSWE `rounds.tsv` | `xb/page_data/runs.csv` (`r0_pass`, `final_pass`, `final_pass_committed`). Also rebuildable from `analysis/traces/runs.csv` and `rounds.csv` (group a). |
| Small multiples: spread vs effort, raw or size-adjusted (searches, tool calls, files read, cost r0) | One dot per run; size-adjusted = residual after log lines changed | page (**live**: residuals computed in the browser from `runs`); ρ under each panel from `tests` | `xb/page_data/runs.csv`, `xb/page_data/tests.csv` | as left. `tests.csv` comes from `xb/xb_stats.py` → `xb_stats.json` → `xb/pipeline/xb_export.py`. |
| "What directory dispersion means" table | Worked HHI examples | typed | — | — |
| Places vs distance table (ρ +.59*/+.46*/+.46*; β +.29 [.14, .45]; r ≈ .05; r ≈ .2; "83–90%" through searches) | Places, distance and effort at equal lines | `xb/places_distance/build_locdist.py` → `stats_locdist.py`; β: `xb/repos/stats1.py` | reference patches, repos at base commit, raw transcripts, `xb/xb_runs_merged.csv`, `xb/qual_all/qual_all_codes.csv`, `xb/places_distance/behav_extra.csv` | `xb/places_distance/stats_C1_partial_spearman.csv`, `stats_D_mediation.csv`, `results.md`; `xb/repos/s1_distance_beta.csv` |
| Note "r +.40 [.13, .64]" | Reference spread predicts tool calls in multi-file SBP tasks | `xb/places_distance/stats_locdist.py` | `xb/places_distance/runs_locdist.csv` | `xb/places_distance/results.md` |
| Does scattering predict first-attempt success? (dot plot) | Rank-biserial r, pass vs fail, per measure | page (**live**, from `outcome`); `xb/xb_stats.py` → `xb/pipeline/xb_export.py` | `xb/xb_runs.csv` | `xb/page_data/outcome.csv` |

### Part 2 · Failures and interventions (`#p3`, `#failures`, `#interventions`, `#ivtop`)

| Item | What it shows | Script(s) | Input(s) | Output the page uses |
|---|---|---|---|---|
| Part intro: 17, 10, 1–2, 9 of 9 | Summary | see rows below | — | — |
| Stacked bar: 6 / 4 / 3 / 2 / 1 / 1 | Adjudicated main cause of each failure | human coding | — | `xb/failure_audit/final_codes.csv` (`primary`: S1, S2, L2, B, L1, R/T) |
| "Counts per coder" table | Adjudicated vs blind coders A / B | human coding | — | `final_codes.csv`, `xb/failure_audit/recode/A/codes.csv`, `B/codes.csv` |
| Bullets: 13 of 17 in an edited file; 8 of 17 (9 adjudicated) chose otherwise; answer in repository 4–9; seen 3–6; coupling types | Failure audit details | human coding | — | `final_codes.csv` (`agent_lens`, `convention`, `convention_seen`, `coupling_v2`, `distance`), recode codes |
| "Hidden behind an interface? 4 / 3 / 1 / 1" | Where the expected behaviour sat | human check against interfaces outputs | `final_codes.csv`, `xb/interfaces/dep_files.csv` | `xb/failure_audit/answer_location.md` |
| Blind recode κ table (1.00, .80, .78, .76, .72/.74, .27/.31) | Agreement between blind coders | `xb/failure_audit/recode/kappa_recode.py` | `recode/A/codes.csv`, `recode/B/codes.csv`, `final_codes.csv` | `xb/failure_audit/recode/agreement.csv` (`kappa_AB`) |
| "What we found" list: $2.15 per task, 5 never solved in 19–26 rounds (~$99), 4 of 4 vs 0 of 4, 7 of 29, 4 of 13 | Intervention results | not found | intervention run folders (not in repo) | **not found**. Only "relational 4 of 4 vs 0 of 4" can be checked: `xb/interventions/interventions.csv` (method "Scope prompt" vs "Base", task relational). The base cost of never-solved tasks can be summed from `analysis/traces/runs.csv` (`total_usd`). |
| "The same 9 failed first attempts, retried four ways" table ($7.01, $2.92, $2.84, $43.78, $1.96; 3 of 6, 1 of 6, 6 of 6) | Retry methods compared | not found | — | **not found** in the repo. The runner scripts are in `xb/interventions/trials/` (e.g. `oracle.sh`, `ds_trials.sh`), but no results file. |
| "Everything we tried" table | Summary of methods | typed | — | Relational rows can be checked against `xb/interventions/interventions.csv`. |
| Exact texts: scope paragraph, fd oracle clarification | Prompt text | — | — | Scope (DeepSWE wording): `xb/interventions/scope_suffix_ds.txt`. The oracle text is withheld (written from hidden tests); only the fd example is on the page. |
| Every intervention we tried (`#ivtop`) table | One row per method, with prompt excerpt and result | typed | — | Hook texts: `xb/interventions/finishgate.py`, `whereelse_check.py`, `strict_block.txt`; scope-retry plugin: `tools/scope-retry/`. Relational counts: `xb/interventions/interventions.csv`. The DeepSWE results ($7.01 etc., "7 of 29") are **not found**. |

### Part 3 · Navigation (`#p2`, `#distance`, `#dirs`)

| Item | What it shows | Script(s) | Input(s) | Output the page uses |
|---|---|---|---|---|
| Hop bar chart: share of reference files missed by import hops (FB) | 57%, 64%, 74% | page (**live**, `hopfacts` from `perfile`); `xb/modularity/xb_perfile.py` → `xb/pipeline/x_kfexport.py` | FB repos at base commit, FB reference patches, raw transcripts | `xb/page_data/perfile.csv` |
| "What predicts a miss" table | Odds ratios from an earlier per-file model (×3.00 per hop) | page (**live**, from `perfiletests`); `xb/modularity/xb_perfile.py` | same as above | `xb/page_data/perfiletests.csv` (from `xb/modularity/perfile_featurebench_tests.csv`) |
| Note: current model ×3.44 [1.50, 7.89] (q = .03) | The newer per-file model | `xb/places_distance/stats_locdist.py` | `xb/places_distance/perfile_misses_featurebench.csv` | `xb/places_distance/stats_E_misses.csv`, `results.md` |
| Hidden vs leaky table (information hiding) | Median per run, extension point vs shared types | page (**live**, from `parnas`); `xb/qual_all/xb_parnas.py` → `xb/pipeline/x_kfexport.py` | `xb/qual_all/qual_all_codes.csv`, `xb/xb_runs_merged.csv`, `KEY_DO_NOT_SHARE.csv` (withheld) | `xb/page_data/parnas.csv` (from `xb/qual_all/parnas_tests.csv`) |
| "Which needed files get missed, in all three benchmarks" table | FB ×3.44 and ×2.83 (dir hop, never touched); SBP ×3.28 and ×1.29; DS ×0.63 and ×2.06 | FB/SBP dir hop/DS: `xb/places_distance/stats_locdist.py`; SBP import hop and DS ×0.63: `xb/repos/analysis.py` | `xb/places_distance/perfile_misses_*.csv`, `xb/repos/perfile_imphops.csv` | `xb/places_distance/results.md` (3.44, 2.83, 1.29, 2.06); `xb/repos/results.md`, `a4_miss_models.csv` (3.28, 0.63) |
| Folders vs imports Q&A table and "Folders and imports tested together" table (×1.29, ×1.14, ×1.12; ×0.70, ×0.23, ×0.33; ×3.21, ×3.06, ×0.60) | Conditional logit within run | `xb/directories/dir_effect.py` | `xb/repos/perfile_imphops.csv`, `xb/places_distance/perfile_misses_*.csv` | `xb/directories/dir_effect.csv` |
| "Share of needed files missed, by folder position" table (63% (43) … 29% (90)) | Raw miss rates by folder steps | `xb/directories/dir_effect.py` | same | `xb/directories/dir_missrates.csv` |
| Folder-tree diagram | Illustration | typed | — | — |

### Part 4 · Information hiding (`#p4`, `#interfaces`)

| Item | What it shows | Script(s) | Input(s) | Output the page uses |
|---|---|---|---|---|
| Part intro: 0–8%, 1 of 126 | Summary | as below | — | — |
| Tiles: 0% · 0% · 8%; 29% · 8% · 9%; 1 of 126; 33% | Dependencies opened (median); runs reading 2+ hops down; ran a dependency before editing; post-edit import checks (FB) | `xb/interfaces/fetch_repos.sh`, `build_interfaces.py`, `stats_interfaces.py`, `make_tables.py` | repos at base commit (public GitHub, depth 1; FB local clones), raw transcripts, `xb/places_distance/runs_locdist.csv`, `xb/repos/run_meta.csv`, `xb/qual_all/qual_all_codes.csv` | `xb/interfaces/interfaces_desc.csv`, `interfaces_runs.csv`, `results.md`, `tables_md.txt` |
| Stacked bars: grep only / partial read / read in full (67/27/6, 41/27/32, 39/24/37; 66, 44, 153 files) | How deeply each touched dependency file was looked at | `xb/interfaces/stats_interfaces.py` | `xb/interfaces/dep_files.csv` | `xb/interfaces/results.md` |
| Bullets: 0 of 51, 1 of 15, 3 of 63; median 5%; ρ +.45, +.35, +.32; callers | Full reads, scattering, extension point, callers | `xb/interfaces/stats_interfaces.py` | `dep_files.csv`, `interfaces_raw.csv` | `xb/interfaces/results.md`, `interfaces_tests.csv` |

### Part 5 · How the agent works (`#p5`, `#approach`, `#howworks`, `#nav`, `#traces`)

| Item | What it shows | Script(s) | Input(s) | Output the page uses |
|---|---|---|---|---|
| Two workflow boxes; "47–70%", "13%", "10 of 10 vs 2 of 10" | Summary | see rows below | — | — |
| Strategy table (pinpoint patch, usage sweep, …; wiring 10 of 10) and κ ≈ .82, 17 of 20 | Strategy of 10 matched pairs by two coders | `xb/strategy_coding/coder_A/mkpairs.py` (pairs); `xb/strategy_coding/kappa_beh.py` (agreement, printed only); `xb/strategy_coding/coder_B/digest.py` (excerpts the coders read) | `coder_A/sample_src.csv`, raw transcripts | `xb/strategy_coding/coder_A/codes.csv`, `coder_B/codes.csv`, `coder_A/findings.md`, `strategy_types.md` |
| "Four differences" bullets: +.31 to +.42; −.30 to −.64; −.49 / −.41; +.19 to +.48; 73–94% | Process measures vs places, at equal lines | `xb/process/build_proc.py` → `stats_proc.py` | raw transcripts, reference patches, `xb/places_distance/runs_locdist.csv` | `xb/process/stats_main.csv`, `results.md`, `tables.md` |
| Note "about 2×", "8 of 10 each" | Cost and pass of matched pairs | coder A post-hoc | — | `xb/strategy_coding/coder_A/findings.md`, `outcomes_posthoc.csv` |
| Toolkit table (`#howworks`): Bash only, no Grep/Glob/to-do; 47–70%, 13%; 85%; 73–94%; probes 62/20/3%; tests 14/82/96%; git ~3%; 98% → 72%; 84% → 67% | Technique use and what changes with scattering | `xb/process/technique_mix.py`; `xb/process/stats_proc.py`; git share: `keyfacts` from trace codes | `xb/process/process_runs.csv`, `xb/places_distance/runs_locdist.csv` | `xb/process/technique_mix.txt`, `results.md`, `tertiles.csv`. "No Grep/Glob/TodoWrite" can be checked directly in `analysis/traces/tool_calls.csv` (group a). |
| How the agent first found each file (`#nav`, stacked bars) | Share of reference files by where the path first appeared, localized vs scattered, matched on lines | page (**live**, `navmix` from `runs`); columns from `xb/xb_extract.py` (`behaviour()`) | raw transcripts (full tool output, not the 300-character `result_head`), reference patches, task prompts | `xb/page_data/runs.csv` (`nav_*`) |
| Trace coding (`#traces`) bullets | Boundary reasoning, techniques, late discoveries | `xb/qual_all/xb_qualall.py` | `xb/qual_all/json/K001–K132.json`, `KEY_DO_NOT_SHARE.csv` (withheld), `xb/xb_runs_merged.csv` | `xb/qual_all/qual_all_codes.csv`, `qual_all_tests.csv`, `qual_all_report.txt` |
| Boundary-reasoning chart; technique-mix chart | Share of runs / of technique calls, matched on lines | page (**live**, from `tracecodes`); `xb/pipeline/x_qaexport.py` | `xb/qual_all/qual_all_codes.csv` | `xb/page_data/tracecodes.csv` |
| Tests: trace codes vs spread (dot plot) | ρ per code and benchmark | page (**live**, from `tracetests`); `xb/qual_all/xb_qualall.py` → `xb/pipeline/x_qaexport.py` | `qual_all_codes.csv`, `xb_runs_merged.csv` | `xb/page_data/tracetests.csv` |
| Localized vs scattered averages table | Per-run averages, matched on lines | page (**live**, `tracesummary` from `tracecodes`) | `xb/page_data/tracecodes.csv` | — |
| "Two data issues" box (gql session limit; qutebrowser prompt) | Data problems the readers found | not found (no scan script in the repo) | — | gql can be checked in `analysis/traces/rounds.csv` / the round-0 transcript of the gql run |

### The three benchmarks (`#bench`)

| Item | What it shows | Script(s) | Input(s) | Output the page uses |
|---|---|---|---|---|
| Table: share of files to change the prompt points to (6%, 31%, 23%) | Prompt names the file or an identifier it defines | `xb/repos/start_points.py` → `xb/repos/analysis.py` | prompts, reference patches, repos at base commit | `xb/repos/prompt_ids.csv`, `start_points.csv`, `results.md` |
| Table: typical change (files · places · lines: 11·19·562, 1·3·49, 5·11·546) | Medians of the first attempt | places/lines: `xb/repos/stats1.py`; files: `xb/places_distance/stats_locdist.py` | `xb/places_distance/runs_locdist.csv` | `xb/repos/results.md`, `s1_log.txt`; files from `runs_locdist.csv` (`a0_files`) |
| Table: typical tool calls (40, 9, 30) | Median round-0 tool calls | none (median) | — | `xb/page_data/runs.csv` (`tool_calls`), or `analysis/traces/tool_calls.csv` (group a) |
| Forest plot: +.59 [.06, .87], +.46 [.24, .63], +.46 [.18, .68], pooled .48 (drawn with fixed positions in HTML) | Places vs tool calls, bootstrap intervals | `xb/repos/stats1.py`, `stats1b.py` | `xb/places_distance/runs_locdist.csv` | `xb/repos/s1_rho_boot.csv`, `s1_rho_contrasts.csv`, `results.md` |
| p = .80; FB cluster interval [−.08, .89] | Test for any difference; repo-clustered bootstrap | `xb/repos/stats1.py` | `runs_locdist.csv`, `xb/repos/run_meta.csv` | `xb/repos/results.md` §1, §3; `s1_within_repo.csv` |
| ×0.14 (DS), ×0.06 (SBP) | A file defining a name the prompt mentions is rarely left out of the first change | `xb/repos/extra.py` | `xb/repos/prompt_ids.csv`, `xb/places_distance/perfile_misses_*.csv`, `xb/repos/perfile_imphops.csv` | `xb/repos/x_miss_symbol_cue.csv` (outcome `not_in_r0`, term `sym_cue`: DS 0.14, SBP 0.055), `x_log.txt` |

### Theory frame (`#theory`)

| Item | What it shows | Source |
|---|---|---|
| "×3 per import hop"; "reversed in DeepSWE" | Same as Part 3 | see Part 3 |
| "odds ×0.06–0.14" | Same as The three benchmarks. Note: the CSV values are for "left out of the first change" (`not_in_r0`); the page text here says "rarely missed". For "missed before the first edit", the SBP odds ratio is about 0.8. | `xb/repos/x_miss_symbol_cue.csv` |
| "prompts that point at more files weaken the link" (exploratory) | Moderation of the places → tool calls slope | `xb/repos/analysis.py` → `xb/repos/a4_slope_moderation.csv` (results.md table T4) |
| "about 85% of reads are line ranges" | Partial reads | `xb/process/results.md` |
| Middle column (human developers) and references | Literature summary | typed; no data |

### Appendix (`#papp` and following)

| Item | What it shows | Script(s) | Input(s) | Output the page uses |
|---|---|---|---|---|
| All findings in detail (`#findings`) | Text with **live** numbers: ρ from `tests` (e.g. `a_units` vs `files_read`, DS); miss rates from `hopfacts`; OR from `perfiletests` (`p01`); late discoveries and git share from `keyfacts`; trace ρ from `tracetests`; hidden/leaky from `parnas` | as in Parts 1, 3, 5 | — | `xb/page_data/tests.csv`, `perfile.csv`, `perfiletests.csv`, `tracecodes.csv`, `tracetests.csv`, `parnas.csv` |
| Goal, motivation and setup (`#goal`) | Text | typed | — | — |
| What "effort" means; How to read (`#effort-def`) | Definitions | typed | — | — |
| Glossary (`#glossary`) | Definitions | typed | — | Measure definitions match the docstring of `xb/xb_extract.py`. |
| Same, adjusted for size (`#adj`) | Outcome ÷ size-expected, one panel per measure × spread | page (**live**, from `runs`; ρ from `tests`) | `xb/page_data/runs.csv`, `tests.csv` | — |
| Explore any pair (`#explorer`) | Scatter of any spread vs any measure | page (**live**, from `runs`; chips from `tests`) | same | — |
| Every test at once (`#heat`) | Heatmap of ρ, effort or behaviour, raw or size-adjusted | page (**live**, from `tests`) | `xb/page_data/tests.csv` | — |
| Localized vs scattered, lines fixed (`#split`) | Rank-biserial r within thirds of lines | page (**live**, from `split`); `xb/xb_stats.py` → `xb/pipeline/xb_export.py` | `xb/xb_runs.csv` | `xb/page_data/split.csv` |
| Cost at $4 / $20 / $0.20 (`#cost`): chart, table, totals | Token totals priced per million | page (**live**, `costs` from `tokens`) | — | `xb/page_data/tokens.csv`. Its script (`x_tokcsv.py`) is **not found**. The token columns can be rebuilt from `analysis/traces/rounds.csv` (`input_tokens`, `output_tokens`, `cache_read_tokens`, `cache_write_tokens`); the page says DeepSWE rounds resume one session, so the last round holds the totals there. |
| DeepSWE: all 50 tasks (`#ds50`) | Sortable table: pass, rounds, reference files/units, needed (LOFO), agent files/units, in reference, lines, tool calls, cost | page (**live**, from `runs`) | — | `xb/page_data/runs.csv`. `lofo_files` and `g_units` need hidden tests / reference patches (group c). |
| Methods (`#methods`) | Text: definitions, statistics, corrections | typed | — | Corrections: `xb/README.md` "Corrections log"; mobly audit `xb/pipeline/a0scan.py` → `a0scan.csv`; independent check `xb/verify/verify_tests.py` → `verify_report.md`, `xb/verify_independent/`. "Effort counts agree with that table (.88–.99)": `xb/pipeline/xb_validate.py` (reads `analysis/cells.csv`). |

### Sections present in the HTML but hidden

They do not show on the page. Listed so nobody hunts for them.

| Section | Data it would use |
|---|---|
| `#glance`, `#headline`, `#hl-old`, `#keyfindings`, `#rqs` (older summaries) | Same sources as the visible sections; `modtests` (`xb/page_data/modtests.csv`, from `xb/modularity/xb_modstats.py`) |
| `#interventions-old` (older intervention write-up, tables 1–5) | `interventions` and `screen2.csv` datasets (uploaded to the page). `interventions` matches `xb/interventions/interventions.csv` in columns. `screen2.csv` is **not in the repo**. |
| `#qual` (blind reading of 25 traces) | `qual.csv` dataset, **not in the repo** (superseded by `qual_all/`; the README says the 25-run file was removed). |

---

## 3. Rebuild order

### Environment

- Python 3 with pandas, numpy and scipy. Several scripts also import statsmodels (the per-file miss models and regressions): `places_distance/stats_locdist.py`, `repos/stats1.py`, `analysis.py`, `extra.py`, `extra2.py`, `directories/dir_effect.py`, `modularity/xb_perfile.py`, `verify/verify_tests.py`.
- `analysis/traces/build_traces_csv.py` needs only the standard library.
- The original runs were in WSL (Linux on Windows). Some steps also need git, network access to public GitHub (`fetch_repos.sh`) and Docker with the DeepSWE task images (`places_distance/build_locdist.py`, `process/graph_dir.py`).

### Path assumptions

The scripts hardcode paths from the working folder they were written in. Before running, either recreate this layout or edit the paths.

| Path in the scripts | What it is | Where it is here |
|---|---|---|
| `$HOME/features/xb_analysis/` | The main working folder: `xb_runs.csv`, `xb_runs_merged.csv`, `xb_stats.json`, `qual_all_codes.csv`, `parnas_tests.csv`, `perfile_featurebench*.csv`, `fb_gold/`, `repos/`, `ds_repo_map.json`, `qual_all/KEY_DO_NOT_SHARE.csv` | Outputs are copied into `analysis/xbench/` and its subfolders. `fb_gold/`, `repos/`, `ds_repo_map.json` and the key are not in the repo. |
| `$HOME/features/SWE-Feat/deepswe/harness` | DeepSWE harness: `runs/`, `tasks/<task>/gold.patch`, `runs/pilot-state.tsv`, `full-state.tsv` | Run folders are in `deepswe/runs/`, tasks in `deepswe/tasks/` (prompt and metadata only, no gold patches). The state files `pilot-state.tsv` and `full-state.tsv`, which `xb_extract.py` uses to list the DeepSWE runs, are not in the repo; `analysis/traces/runs.csv` (`run_dir`) lists the same 50 runs. |
| `$HOME/features/SWE-Feat/deepswe/lists` | `pilot_spread.tsv`, `full_spread.tsv`, `deepswe_units.tsv` | `deepswe/lists/` (`full_spread.tsv` is missing) |
| `$HOME/features/SWE-bench_Pro-os/helper_code/sweap_eval_full_v2.jsonl` | SWE-bench Pro dataset with reference patches | Not in repo; public dataset |
| `$HOME/features/fbrun/featurebench/tasks` | FeatureBench tasks with masks | Not in repo |
| `/mnt/c/Users/$USER/SWE-Feat` | This repo, as seen from WSL | the repo root |
| `$SCRATCH/ana_dist`, `ana_repos`, `beh_proc`, `beh_A`, `beh_B`, `tax_adj`, `recode`, `page_data`, `trials` | Old folder names | `places_distance/`, `repos/`, `process/`, `strategy_coding/coder_A`, `coder_B`, `failure_audit/`, `failure_audit/recode/`, `page_data/`, `interventions/trials/` (the mapping is in `analysis/xbench/README.md`) |

Some scripts use `O.parent / 'ana_dist'` (e.g. `process/build_proc.py`, `repos/analysis.py`), which only works in the old `$SCRATCH` layout. In this repo the folder is `places_distance/`.

### Order

Steps marked **(c)** need inputs that are not in the repo (see section 1).

0. `python3 analysis/traces/build_traces_csv.py` → `analysis/traces/runs.csv`, `rounds.csv`, `tool_calls.csv`. Reads the run folders and `analysis/xbench/xb_runs_merged.csv`.
1. **(c)** `python xb/xb_extract.py` → `xb_runs.csv`. Needs reference patches, `analysis/cells.csv`, DeepSWE state files and `deepswe_units.tsv`.
2. **(c)** `python xb/xb_stats.py` → `xb_stats.json`, `xb_stats.txt`, `xb_runs_merged.csv`. Needs `pilot_spread.tsv` and `full_spread.tsv` (LOFO, from hidden tests).
3. `python xb/pipeline/xb_export.py` → `page_data/runs.csv`, `tests.csv`, `outcome.csv`, `split.csv`.
4. **(c)** `python xb/qual_all/xb_qualall.py` → `qual_all_codes.csv`, `qual_all_tests.csv`. Needs `KEY_DO_NOT_SHARE.csv`.
5. **(c)** `python xb/qual_all/xb_parnas.py` → `parnas_tests.csv`, `parnas_quotes.csv`. Needs the key.
6. `python xb/pipeline/x_qaexport.py` → `page_data/tracecodes.csv`, `tracetests.csv`.
7. **(c)** `python xb/modularity/xb_modularity.py featurebench`, then `xb_perfile.py`, `xb_modstats.py`, then `python xb/pipeline/x_kfexport.py` → `page_data/perfile.csv`, `perfiletests.csv`, `modtests.csv`, `parnas.csv`. Needs FB repos and reference patches.
8. **(c)** `bash xb/places_distance/run_build.sh <bench>` for each benchmark (runs `build_locdist.py`; needs repos at base commit and DeepSWE Docker images), `python xb/places_distance/behav_extra.py`, then `bash xb/places_distance/run_stats.sh` (`stats_locdist.py`).
9. **(c)** `bash xb/process/run.sh build_proc.py` (writes `process_runs_raw.csv`, not committed), then `bash xb/process/run.sh stats_proc.py`, then `python xb/process/technique_mix.py`.
10. **(c)** `xb/repos/`: `fetch_repos.sh`, `meta_runs.py`, `repo_metrics.py`, `start_points.py`, `stats1.py`, `stats1b.py`, `analysis.py` (writes `runs_repos_merged.csv`), `extra.py`, `extra2.py`.
11. `python xb/directories/dir_effect.py` → `dir_effect.csv`, `dir_missrates.csv`.
12. `python xb/failure_audit/recode/kappa_recode.py` → `agreement.csv`; `python xb/strategy_coding/kappa_beh.py` (prints only).
13. **(c)** `bash xb/interfaces/fetch_repos.sh`, then `bash xb/interfaces/run.sh build_interfaces.py`, `stats_interfaces.py`, `make_tables.py`.
14. `python xb/robustness/robust_controls.py` (reads `repos/runs_repos_merged.csv`).

If you only want to re-run the **statistics** on committed data, start at steps 3, 6, 8 (`stats_locdist.py` only), 9 (`stats_proc.py` only), 10 (`stats1.py`, `stats1b.py`, `extra2.py`), 11, 12 and 14. Those read committed CSVs only (after fixing paths). Check each script's reads first: for example `stats_locdist.py` reads `qual_all_codes.csv` and `xb_runs_merged.csv` from `$HOME/features/xb_analysis`.

---

## 4. Notes

### What is withheld from the public repo, and which figures depend on it

| Withheld | Figures that depend on it |
|---|---|
| Reference (gold) patches | All `g_*` columns; every "reference file" measure (`nav_*`, `gold_found_*`); missed files and import hops (Part 3, tile 3, theory); places in the reference; process checks per changed file (98% → 72%); how the agent first found each file (`#nav`); interfaces (dependencies of edited files use the agent's diff, but the run table joins on `runs_locdist.csv`, which needed gold). The committed outputs still let you re-run the statistics. |
| Hidden tests | LOFO (`lofo_files`, the "Needed" column in `#ds50`); the failure audit codes (coders read the hidden tests); the oracle clarifications (Part 2). |
| LOFO list for main DeepSWE runs (`full_spread.tsv`) | `a_units`, `g_units` effects, package-unit tests, `#ds50` "Needed". |
| FeatureBench masks | "Code missing before it started" analysis (`repos/fb_masking_perfile.csv`, committed as output). |
| `KEY_DO_NOT_SHARE.csv` | Rebuilding `qual_all_codes.csv` and `parnas_tests.csv` from the JSON records. Not needed to use them: `qual_all_codes.csv` has `run`. |
| `cue_required.csv` | No script in `analysis/xbench/` reads it, and I found no page figure that depends on it. |
| Evidence and adjudication notes; coders' working notes; strategy excerpts; `process/actions.jsonl` | No figure depends on them directly. Excerpts and `actions.jsonl` can be regenerated with `strategy_coding/coder_B/digest.py` and `process/build_proc.py`. |
| Intervention run folders and results | The whole Part 2 intervention section, except the relational/valibot/scc rows in `interventions/interventions.csv`. |

### Join keys between files

- **`run`** (the run folder name, e.g. `20261122-171914-boa-hierarchical-evaluation-cancellation-s1`) is the main key. It is in `analysis/traces/*.csv`, `xb_runs_merged.csv`, `places_distance/runs_locdist.csv`, `perfile_misses_*.csv`, `repos/runs_repos_merged.csv`, `repos/run_meta.csv`, `process/process_runs.csv`, `interfaces/interfaces_runs.csv`, `qual_all/qual_all_codes.csv`, `failure_audit/final_codes.csv`, `interventions/interventions.csv` (its own runs).
- **`page_data/runs.csv` has no `run` column.** Its `run_id` (e.g. `SW-000`, `FE-…`, `DE-098`) is the first two letters of the benchmark key plus the **row number** in `xb_runs_merged.csv` (`xb_export.py`). So row *i* of `page_data/runs.csv` is row *i* of `xb_runs_merged.csv`. Join by row order, or by `benchmark` + `task`.
- `page_data/tracecodes.csv` is keyed by `tid` (K001–K132). Map `tid` → `run` with `qual_all/qual_all_codes.csv`.
- `page_data/tokens.csv` is keyed by `token_id` (k000…), with `group` and `task`. Join on `task` within the benchmark.
- `page_data/perfile.csv` is keyed by `file_id`, with `task` and `file` (FeatureBench only).
- `page_data/tests.csv`, `split.csv`, `outcome.csv`, `tracetests.csv`, `parnas.csv`, `perfiletests.csv`, `modtests.csv` are test tables, not per-run tables. The page looks up rows by `test_id` or by (`benchmark`, `x`, `y`, `adjustment`).
- Benchmark names: scripts use `featurebench`, `swebench_pro`, `deepswe`. The page uses `FeatureBench`, `SWE-bench Pro`, `DeepSWE`. The trace CSVs use the `bench` column; check its values before joining.

### Not found

I found no source in the repo for these:
- Part 2: the retry comparison table ($7.01, $2.92, $2.84, $43.78, $1.96; 3 of 6, 1 of 6, 6 of 6), "9 of 9", "$2.15 per task", "about $99", "7 of 29" passes lost, "4 of 13" fresh reruns. The runner scripts are in `interventions/trials/`, but there is no results file.
- `page_data/tokens.csv`: the script named in its upload note (`x_tokcsv.py`) is not in the repo.
- The page's `qual.csv` and `screen2.csv` datasets (hidden sections only).
- The "Two data issues" scan ("no other case in every round of every run"; "No other prompt of 263").
- Header note "6 of the 17 failed first attempts never passed": the trace CSVs give 7 (also 7 in `analysis/xbench/README.md`).
