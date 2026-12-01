# Cross-benchmark analysis (132 runs): replication guide

This folder holds every script and output behind the cross-benchmark results page: FeatureBench (21 runs), SWE-bench Pro (61) and DeepSWE (50), all with Claude Code (Opus 5.5), one run per task. The paper's lens is modularity: how many places a change touches, how far apart they are, which module boundaries it crosses, and whether the repository's design hides the change behind an existing extension point.

Last updated: 2026-12-01.

## The four research questions and where each answer comes from

| RQ | Question | Main result | Folder |
|---|---|---|---|
| RQ1 | Navigation: how does the agent find the places a change needs, and which does it miss, for localized vs scattered changes? | It finds what is near its first edit and misses what is far in the import graph. Odds of missing a needed file: ×3.44 per import hop in FeatureBench and ×3.28 in SWE-bench Pro, comparing files within a run. Scattered changes get a list of places first (8 of 10 matched pairs vs 2 of 10) and a separate wiring pass (10 of 10 vs 2 of 10). Search lists places rather than discovering them: 47–70% of greps run inside one file, repo-wide at most 13%. On scattered changes fewer search hits get opened (SWE-bench Pro .84 → .67, DeepSWE .64 → .40). Checking covers a smaller share of the changed files (SWE-bench Pro .98 → .72). An import hop is one import link between files, independent of directory or package: 59 of 86 files 1 hop away are in another directory. | `places_distance/`, `repos/`, `strategy_coding/`, `process/`, `qual_all/` |
| RQ2 | Why agents fail: structure (places never found) or specification? | Not structural. Of 17 failed first attempts, 10 are spec gaps, 13 fail in a file the agent edited, and only 1–2 are a missed place. Blind recode κ = .76 on the primary cause. The oracle clarification fixed 9 of 9 (an upper bound). | `failure_audit/`, `interventions/` |
| RQ3 | Information hiding: does the agent trust interfaces, or read and run what is underneath? | It mostly trusts them. The median share of dependency modules opened is 0%, 0% and 8%. Long dependencies are almost never read in full (4 of 129). A dependency was run before editing in 1 of 126 runs. About 85% of all file reads are line ranges (`sed -n`). This is unrelated to scattering and to first-attempt success. Behind an existing extension point the change stays smaller. | `interfaces/`, `qual_all/` (parnas) |
| RQ4 | Effort and outcomes: how do effort, first-attempt success and cost differ? | More places means more tool calls at equal lines of code: partial ρ +.59, +.46, +.46, with overlapping CIs. This holds with prompt length and repository controls (`robustness/`). Distance and package units add little. No spread measure predicts first-attempt success. Runs were retried until they passed, so passing in the end is not an outcome. | `places_distance/`, `xb_stats.*`, `robustness/`, `repos/` |

Interventions (a scope paragraph, self-check, hooks, retries, a reviewer subagent, and an oracle clarification) are in `interventions/`. The oracle fixed 9 of 9 but is an upper bound only: its text was written from the hidden tests.

## Layout

| Path | What it is |
|---|---|
| `xb_extract.py` | Extracts one row per run from the run records of all three benchmarks: spread of the agent's and the reference change, effort, navigation. Output `xb_runs.csv` (not kept; regenerate). |
| `xb_stats.py` → `xb_stats.json`, `xb_stats.txt`, `xb_runs_merged.csv` | Spearman and size-adjusted tests, splits and pass/fail tests per benchmark, with BH correction. |
| `prompt_cues.csv`, `cue_runs_deepswe.csv`, `cue_tests.csv`, `xb_cues_stats.py` | What the prompt names (files, identifiers) and how that relates to navigation. |
| `pipeline/` | `xb_export.py` (page datasets runs/tests/split/outcome), `x_qaexport.py` (trace-coding datasets), `x_kfexport.py` (per-file, modularity and parnas datasets), `xb_validate.py` (check against the earlier published table), `a0scan.py` + `a0scan.csv` (the audit behind the 2026-11-30 mobly correction). |
| `qual_all/` | Coding of all 132 first-attempt traces: `TRACE_SPEC.md` (coding spec), `json/K001–K132.json` (one structured record per trace), `xb_qualall.py` → `qual_all_codes.csv`, `qual_all_tests.csv`, `qual_all_report.txt`; `xb_parnas.py` → `parnas_tests.csv` (information hiding, RQ3). |
| `modularity/` | FeatureBench import graphs and which reference files get missed (`xb_modularity.py`, `xb_perfile.py`, `xb_modstats.py`). The co-change history computed here is no longer reported; it gave only leads at 21 runs. |
| `places_distance/` | Number of places vs distance between them (RQ1, RQ2): `build_locdist.py` (per-run places, directory and import distance), `stats_locdist.py` (partial Spearman, regressions, commonality, mediation, per-file miss models), `results.md`, `tables.md`, `stats_*.csv`, `perfile_misses_<bench>.csv`. |
| `process/` | Every action of every first attempt, related to places and distance (`build_proc.py`, `stats_proc.py`, `results.md`, `tables.md`). `technique_mix.py` → `technique_mix.txt` gives the toolkit per benchmark, the numbers behind the page's "How the agent works" card. All work goes through Bash, with no Grep, Glob or to-do-list tool calls. Runs with a throwaway probe before the first edit: 62% FeatureBench, 20% DeepSWE, 3% SWE-bench Pro. Runs that write tests: 14%, 96%, 82%. Git history is about 3% of technique calls. Scattering changes how much the agent searches, reads and checks, not its toolkit. |
| `strategy_coding/` | Two blind coders' strategy types for 10 matched localized/scattered pairs (`coder_A/`, `coder_B/`: codes, findings, narratives) and `kappa_beh.py` (κ ≈ .82). |
| `repos/` | Do the benchmark differences come from the repositories and prompts? Repository metrics at each task's base commit, starting points, bootstrap CIs, within-repo checks, moderation models (`results.md`, tables T1–T6). `fetch_repos.sh` re-fetches the SWE-bench Pro snapshots it needs. |
| `interfaces/` | Does the agent read or run beneath interfaces? For each run, the dependencies of the edited files are taken from the import graph, and the reads, greps, partial or full reads, and executions of them are classified (`build_interfaces.py`, `stats_interfaces.py`, `results.md`, `interfaces_runs.csv`, `interfaces_tests.csv`, `interfaces_desc.csv`). `fetch_repos.sh` re-fetches the SWE-bench Pro and DeepSWE snapshots. |
| `robustness/` | Sensitivity of places → effort to added controls: prompt length, repository fixed effects, and repository traits (size, depth, language, import density) (`robust_controls.py`, `robust_controls.csv`, `results.md`). |
| `failure_audit/` | The audit of all 17 failed first attempts: `codebook_v2.md`, `final_codes.csv` (adjudicated codes), and the blind reliability recode in `recode/` (codebook, brief, both coders' codes before and after the codebook addendum, `kappa_recode.py`, `agreement.csv`). |
| `interventions/` | `interventions.csv` (every intervention run: method, pass, rounds, cost, gate fired), the hook scripts (`finishgate.py`, `whereelse_check.py`, `strict_block.txt`), the DeepSWE scope paragraph (`scope_suffix_ds.txt`), and the trial drivers in `trials/`. The scope-retry plugin itself is in `tools/scope-retry/` at the repo root. |
| `page_data/` | The datasets the results page reads, as published (after the mobly correction). |
| `verify/` | Independent re-implementation of the statistics (own code, seed and B = 5,000). `verify_independent/` holds the same report plus its run table and profiling script. |

## Rebuilding, in order

Everything runs in WSL with the analysis virtualenv (pandas, numpy, scipy). Scripts were written in a working folder and still refer to it as `$SCRATCH`, with the original folder names. Set `SCRATCH` to a working copy laid out like this, or edit the paths:

| Name the scripts use under `$SCRATCH` | Folder here |
|---|---|
| `ana_dist/` | `places_distance/` |
| `ana_repos/` | `repos/` |
| `beh_proc/` | `process/` |
| `beh_A/`, `beh_B/` | `strategy_coding/coder_A/`, `coder_B/` |
| `tax_adj/`, `recode/` | `failure_audit/`, `failure_audit/recode/` |
| `page_data/` | `page_data/` |
| `trials/` | `interventions/trials/` |

Other paths are written as `$HOME/features/...` (WSL clones of the benchmarks and repositories) and `/mnt/c/Users/$USER/SWE-Feat` (this repo).

1. `python xb_extract.py` → `xb_runs.csv`
2. `python xb_stats.py` → `xb_stats.json`, `xb_stats.txt`, `xb_runs_merged.csv`
3. `python pipeline/xb_export.py` → `page_data/` runs, tests, outcome, split
4. `python qual_all/xb_qualall.py` → `qual_all_codes.csv`, `qual_all_tests.csv`
5. `python qual_all/xb_parnas.py` → `parnas_tests.csv`
6. `python pipeline/x_qaexport.py` → `page_data/` tracecodes, tracetests
7. `python modularity/xb_modularity.py featurebench`, `xb_perfile.py`, `xb_modstats.py`, then `python pipeline/x_kfexport.py` → `page_data/` perfile, perfiletests, modtests, parnas
8. `bash places_distance/run_build.sh <bench>` for each benchmark, then `bash places_distance/run_stats.sh`
9. `bash process/run.sh build_proc.py`, then `bash process/run.sh stats_proc.py`
10. `repos/`: `fetch_repos.sh`, `repo_metrics.py`, `start_points.py`, `meta_runs.py`, `stats1.py`, `stats1b.py`, `analysis.py`, `extra.py`, `extra2.py` (see `repos/results.md`)
11. `python failure_audit/recode/kappa_recode.py`; `python strategy_coding/kappa_beh.py`
12. `bash interfaces/fetch_repos.sh`, then `bash interfaces/run.sh build_interfaces.py`, `bash interfaces/run.sh stats_interfaces.py`, `bash interfaces/run.sh make_tables.py`
13. `python robustness/robust_controls.py` (reads `repos/runs_repos_merged.csv`)

Statistics: Spearman with two-sided permutation p, (hits + 1)/(B + 1), B = 4,000; rank-biserial with 5,000 label shuffles; Benjamini–Hochberg q within each benchmark × table × adjustment. Lines of code is the only size control. Benchmarks are analysed separately; pooling appears only in the exploratory moderation models in `repos/`, with benchmark fixed effects.

## What is deliberately not in this folder

- **Hidden tests, gold (reference) patches and verifier files.** They stay out of the repo (see `featurebench/.gitignore`); regenerate them from the datasets.
- **Free-text evidence that quotes hidden tests or gold patches.** The `evidence` column of the recode codes, the `adjudication_note` column of `final_codes.csv`, and a free-text column in `strategy_coding/coder_A/outcomes_posthoc.csv` were dropped. The coders' working notes and the adjudication write-up are not included either.
- **The oracle clarifications** (written from the hidden tests). One example appears on the results page.
- **Trace excerpts** the strategy coders read, and the per-action log `process/actions.jsonl`. These are regenerated from the run records by `strategy_coding/coder_B/digest.py` and `process/build_proc.py`.
- **The answer key for blind coding** (`KEY_DO_NOT_SHARE.csv`) and `cue_required.csv` (which used hidden-test information).
- Personal paths were replaced with `$HOME`, `$USER` and `$SCRATCH`.

## Corrections log

- **2026-11-24.** The first page version read FeatureBench's original task statement instead of the goal-only prompt the agents received. Fixed; no effort or outcome result changed.
- **2026-11-30 (mobly).** The test-file filter dropped any `*_test.py` file, which removed `mobly/base_test.py` (production code in mobly). One DeepSWE run changed (54 → 572 lines; reference 62 → 547). `xb_extract.py` now has `PROD_OVERRIDE`; `pipeline/a0scan.*` is the audit of all 82 files excluded by a file-name rule (no other production file). All DeepSWE outputs were recomputed: shifts ≤ ±.03, two results crossed q = .05.
- **2026-11-30 (blind recode).** The first codebook given to the blind coders lacked the S1/S2 tie-break rules (removed by mistake with the worked examples). The rules were restored in an addendum and both coders re-checked the affected codes; `codes_before_addendum.csv` keeps the earlier codes. Sibling codes are unreliable (κ ≈ .3) and are not used for claims.
- **2026-12-01 (repos).** The earlier contrast ×3.44 (FeatureBench, per import hop) vs ×1.29 (SWE-bench Pro, per directory hop) compared two different measures. With SWE-bench Pro import graphs built in `repos/`, SWE-bench Pro is ×3.28 per import hop, about the same as FeatureBench. DeepSWE's "opens distant files earlier" rests on 3 TypeScript runs and is reported as fragile.

## Folder clean-up, 2026-12-01

- Removed three empty files at the repo root (`artefact.md`, `noop`, `SETUP`) and `qual_codes.csv` (the early 25-trace reading, superseded by `qual_all/`).
- Replaced six outputs that predated the mobly correction (`xb_runs_merged.csv`, `xb_stats.json`, `xb_stats.txt`, `qual_all/qual_all_codes.csv`, `qual_all/qual_all_tests.csv`, `qual_all/parnas_tests.csv`) with the current versions.
- The removed and replaced files are archived outside the repo, in the WSL analysis folder under `archive/repo_cleanup_2026-12-01/`.
- Kept on purpose: the run records and task metadata (`*/runs/`, `*/tasks/`, most of the repo's JSON files); `deepswe/harness/*.ds10.bak` (the ds-1.0 harness that produced the 10 pilot runs); and `analysis/` at the top level (the earlier SWE-bench Pro + FeatureBench study and its published table).

## Not yet done

- A FeatureBench rerun with its original task statement (which names the interface files), to test how much prompt pointing changes effort and misses. Planned, not run.
- Run-to-run variance: one run per task throughout.
