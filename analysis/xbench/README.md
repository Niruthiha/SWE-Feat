# Cross-benchmark analysis (132 runs): replication guide

## What this study is

We gave a coding agent (Claude Code, model Opus 5.5) real programming tasks from three public benchmarks and recorded everything it did:
- FeatureBench: 21 tasks;
- SWE-bench Pro: 61 tasks;
- DeepSWE: 50 tasks.

Each task was run once.

The question is whether the **shape of a change** affects how the agent works:
- **Localized change:** the work sits in one or two places in the code.
- **Scattered change:** the work is spread over many files, possibly far apart.

A **place** is one function or class the change has to touch.

Two kinds of distance are used, for different questions:
- **Import hops** (for which files get missed): one hop is one import link between two files, so a file that imports the file being edited is 1 hop away. Hops are counted from the first file the agent edits to each file the change needs. Import hops often cross folders: 59 of 86 files that are 1 hop away sit in a different directory.
- **Folder distance** (for effort): how far apart the changed files are in the folder tree, averaged over pairs of changed files.

A needed file is **missed** if the agent did not open it before its first edit, so it found the file later or never.

We mainly look at the agent's **first attempt** at each task. After a failure, runs were retried with no extra hints until they passed or hit a round cap (DeepSWE: 20 rounds); 7 of the 17 failed first attempts never passed. So "passed in the end" tells us little; the outcomes are whether the first attempt passed, how many retries it took, and the cost.

The three benchmarks differ a lot, so each is analysed on its own. To compare tasks of different size fairly, we control for the number of lines changed.

Last updated: 2026-12-01.

## The four research questions and the short answers

### RQ1. Finding the code: how does the agent find the places a change needs, and which does it miss?

**In FeatureBench and SWE-bench Pro, it finds code close to where it starts editing and misses code that is far away.**
- With each import hop away from the agent's first edit, the odds that it misses a file it needed rise about 3.4 times in FeatureBench and 3.3 times in SWE-bench Pro. This compares files within the same run, so it is not just that some tasks are harder.
- DeepSWE shows the reverse (×0.60 per hop), but that rests on 3 TypeScript runs and is fragile.
- Once import hops are counted, how many folders away a file is makes no difference to whether it is missed.
- On scattered changes the agent works differently. Two independent coders compared 10 matched pairs of localized and scattered tasks. One of them recorded a separate wiring step in all 10 scattered tasks, against 2 of 10 localized ones: after writing the new code, the agent went back and connected it to the rest of the codebase, for example adding imports in the modules that use it or passing a new value through several files (`strategy_coding/coder_A/findings.md`).
- Search is mostly used to jump around inside a file the agent already has in mind, not to discover new files:
  - 47–70% of searches look inside a single file;
  - at most 13% search the whole repository.
- In SWE-bench Pro, the agent opens fewer of the files its searches turn up on scattered changes: comparing the most localized third of tasks with the most scattered third, the share falls from 84% to 67%. DeepSWE points the same way (62% to 40%) but less clearly, and much of the drop is explained by the agent simply doing more on scattered tasks.
- After editing, the agent checks its work by running a test, importing a changed module or running a small script. Each check usually aims at one file, so on scattered changes more of the changed files go unchecked. In SWE-bench Pro, 98% of changed files get a check aimed at them in the most localized third of tasks, but only 72% in the most scattered third.

Folders: `places_distance/`, `repos/`, `strategy_coding/`, `process/`, `qual_all/`.

### RQ2. Why the agent fails: is it because the code is scattered, or because the task description is unclear?

**Mostly the task description, not the scattering.** We studied all 17 failed first attempts:
- in 10, the hidden tests expected behaviour that the task left unstated or ambiguous; in 6 of these, the agent could have worked it out from the prompt or from code it had seen;
- in 13, the failure was in a file the agent had edited, not a file it never found;
- only 1 or 2 failed because the agent never found a place it needed to change.

Two further coders re-coded the main cause of every failure without seeing the original codes. They agreed with each other well (κ = .76, a standard agreement score; 1 is perfect), and less well with the original agreed codes (κ = .54 and .61).

Telling the agent exactly what the tests expected fixed 9 of 9 failures. This is only an upper bound, because that text was written from the hidden tests, which a real user would not have.

Folders: `failure_audit/`, `interventions/`.

### RQ3. Information hiding: does the agent trust the code it calls, or does it open it up?

**It rarely opens it.** Good modular design lets you use a module through its names and signatures without reading its insides. The agent's behaviour is consistent with that, though it may also simply know the library already; the traces can't tell the two apart:
- In a typical run, it opens none or almost none of the modules its changed code depends on (median 0% in FeatureBench and SWE-bench Pro, 8% in DeepSWE).
- It reads a long dependency file in full only 4 times out of 129.
- It ran a dependency to see how it behaves before editing in only 1 of 126 runs.
- About 85% of its file reads show only a range of lines (`sed -n`), not the whole file.

This doesn't depend on whether the change is scattered, and it isn't linked to first-attempt success. In SWE-bench Pro, when the code already offers a hook for adding new behaviour (an extension point), the agent changes fewer files; DeepSWE shows no such difference.

Folders: `interfaces/`, `qual_all/` (the "parnas" analysis).

### RQ4. Effort and outcomes: do scattered changes cost more, and do they fail more?

**They take more effort, but they don't fail more often on the first attempt.**
- For tasks with the same number of changed lines, more places means more tool calls. The correlation after controlling for size, with its 95% bootstrap interval, is +.59 [.06, .87] in FeatureBench, +.46 [.24, .63] in SWE-bench Pro and +.46 [.18, .68] in DeepSWE. The intervals overlap (about .48 taken together), so the three don't differ reliably.
- This still holds when we also control for prompt length and for which repository the task comes from (`robustness/`).
- How far apart the places are (folder distance) adds little beyond how many there are.
- No measure of scattering predicts whether the first attempt passes. One caution: in FeatureBench, once prompt length is controlled, more places goes with fewer first-attempt passes (−.57 to −.67), but with only 4 failures this is too uncertain to rely on.

Folders: `places_distance/`, `xb_stats.*`, `robustness/`, `repos/`.

## Interventions

`interventions/` holds attempts to help the agent:
- an extra paragraph in the prompt about the scope of the change;
- a self-check step;
- hooks that pause the agent at certain moments;
- retries;
- a reviewer subagent;
- the clarification of what the tests expect (the "oracle", see RQ2).

`intervention_neighbours/` holds the newest one: a hook that, when the agent edits a file, shows it the files that import or are imported by that file. It is the direct test of RQ1's finding. Its write-up is in `intervention_neighbours/README.md`; the paid pilot is in progress.

## What each folder holds

| Path | What it is |
|---|---|
| `xb_extract.py` | Reads the run records of all three benchmarks and writes one row per run: how spread out the agent's change and the reference change are, how much work the agent did, and how it navigated. Output `xb_runs.csv` (not kept; regenerate it). |
| `xb_stats.py` → `xb_stats.json`, `xb_stats.txt`, `xb_runs_merged.csv` | The main statistical tests, per benchmark: correlations with and without the size control, splits, and pass/fail comparisons. |
| `prompt_cues.csv`, `cue_runs_deepswe.csv`, `cue_tests.csv`, `xb_cues_stats.py` | What the task prompt names (files, functions) and whether that changes how the agent navigates. |
| `pipeline/` | Builds the datasets for the results page (`xb_export.py`, `x_qaexport.py`, `x_kfexport.py`), checks them against the earlier published table (`xb_validate.py`), and holds the audit behind the 2026-11-30 mobly correction (`a0scan.py`, `a0scan.csv`). |
| `../traces/` | The raw agent traces of all 132 runs, flattened into `runs.csv`, `rounds.csv` and `tool_calls.csv` for new analyses. See its `README.md`. |
| `qual_all/` | A structured reading of all 132 first attempts. `TRACE_SPEC.md` is the coding guide, `json/K001–K132.json` holds one record per run, and `xb_qualall.py` produces the tables. `xb_parnas.py` does the information-hiding analysis (RQ3). |
| `modularity/` | FeatureBench import graphs and which needed files get missed. It also computes which files change together in the project history, but that is no longer reported: with 21 runs it gave only leads. |
| `places_distance/` | Number of places vs distance between them (RQ1, RQ4). `build_locdist.py` measures them per run; `stats_locdist.py` runs the models, including the per-file "was this file missed?" model behind the 3.4× figure. Results in `results.md` and `tables.md`. |
| `process/` | Every action of every first attempt, related to places and distance (`build_proc.py`, `stats_proc.py`, `results.md`, `tables.md`). See the summary below the table. |
| `strategy_coding/` | Two coders, working separately, labelled the agent's strategy in 10 matched localized/scattered pairs (`coder_A/`, `coder_B/`). `kappa_beh.py` measures their agreement (κ ≈ .82). |
| `repos/` | Checks whether differences between benchmarks come from the repositories and prompts rather than the change shape: repository measurements at each task's starting commit, confidence intervals, and within-repository comparisons (`results.md`, tables T1–T6). `fetch_repos.sh` downloads the SWE-bench Pro code it needs. |
| `interfaces/` | RQ3. For each run, finds the modules the edited files depend on and records whether the agent searched, read (part or all) or ran them (`build_interfaces.py`, `stats_interfaces.py`, `results.md`, CSVs). `fetch_repos.sh` downloads the code. |
| `robustness/` | Checks that "more places means more effort" survives extra controls: prompt length, which repository, and repository size, depth, language and how many imports it has (`robust_controls.py`, `results.md`). |
| `failure_audit/` | RQ2: the study of the 17 failed first attempts. `codebook_v2.md` is the coding guide and `final_codes.csv` the agreed codes. `recode/` has the independent second coding and the agreement check. |
| `interventions/` | Every intervention run with its result, retries and cost (`interventions.csv`), the hook scripts, the DeepSWE scope paragraph, and the scripts that ran the trials (`trials/`). The scope-retry plugin is in `tools/scope-retry/` at the repo root. |
| `intervention_neighbours/` | The import-neighbours hook: design, dry runs on the recorded runs, the safety check, the pilot script and the analysis (see its README). |
| `directories/`, `failure_audit/answer_location.md` | Newer side analyses, not yet written up here. |
| `page_data/` | The datasets the results page reads, as published. |
| `verify/` | A separate re-implementation of the statistics with its own code, to check the main numbers. `verify_independent/` holds the same report plus its inputs. |

**How the agent works** (`process/technique_mix.py` → `technique_mix.txt`):
- It does everything through shell commands. It never uses the built-in search tools (Grep, Glob) or the to-do list.
- Some runs try out the code with a throwaway script before the first edit: 62% in FeatureBench, 20% in DeepSWE, 3% in SWE-bench Pro.
- Some runs write tests: 14%, 96% and 82%.
- It rarely looks at git history (about 3% of the technique calls the trace readers coded).
- Scattered changes change how much it searches, reads and checks, not which tools it uses.

## Rebuilding the results, in order

Everything runs in WSL (Linux on Windows) with the analysis Python environment (pandas, numpy, scipy).

The scripts were written in a separate working folder and still refer to it as `$SCRATCH`, with the old folder names. Either set `SCRATCH` to a copy laid out as below, or edit the paths:

| Name the scripts use under `$SCRATCH` | Folder here |
|---|---|
| `ana_dist/` | `places_distance/` |
| `ana_repos/` | `repos/` |
| `beh_proc/` | `process/` |
| `beh_A/`, `beh_B/` | `strategy_coding/coder_A/`, `coder_B/` |
| `tax_adj/`, `recode/` | `failure_audit/`, `failure_audit/recode/` |
| `page_data/` | `page_data/` |
| `trials/` | `interventions/trials/` |

Other paths are `$HOME/features/...` (local copies of the benchmarks and repositories) and `/mnt/c/Users/$USER/SWE-Feat` (this repo).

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

**How the statistics work:**
- **Correlations** are Spearman rank correlations. The p-value comes from shuffling the data 4,000 times and counting how often chance gives a result as strong.
- **Group comparisons** use the rank-biserial effect size, with 5,000 shuffles.
- **Many tests:** we run many tests, so p-values are adjusted with the Benjamini–Hochberg method (reported as q) within each benchmark and table.
- **Size control:** lines of code is the only one.
- **Benchmarks** are never pooled, except in some exploratory models in `repos/`, which include a separate term for each benchmark.

## What is deliberately not in this folder

- **Hidden tests, reference solutions and grader files.** They stay out of the repo (see `featurebench/.gitignore`). Regenerate them from the benchmark datasets.
- **Notes that quote hidden tests or reference solutions.** We removed:
  - the `evidence` column of the recode codes;
  - the `adjudication_note` column of `final_codes.csv`;
  - a free-text column in `strategy_coding/coder_A/outcomes_posthoc.csv`.
  
  The coders' working notes and the write-up of how disagreements were settled are not included either.
- **The oracle clarifications**, since they were written from the hidden tests. One example is on the results page.
- **Excerpts of the agent's runs** that the strategy coders read, and the per-action log `process/actions.jsonl`. They can be regenerated from the run records with `strategy_coding/coder_B/digest.py` and `process/build_proc.py`.
- **The answer key for blind coding** (`KEY_DO_NOT_SHARE.csv`) and `cue_required.csv`, which used hidden-test information.
- **Personal paths**, which were replaced with `$HOME`, `$USER` and `$SCRATCH`.

## Corrections log

- **2026-11-24.** The first version of the page analysed FeatureBench's original task description instead of the shorter, goal-only prompt the agents actually received. Fixed; no effort or outcome result changed.
- **2026-11-30 (mobly).** A filter meant to drop test files removed every file ending in `_test.py`. That also dropped `mobly/base_test.py`, which is real program code in the mobly project.
  - One DeepSWE run changed: 54 → 572 lines changed by the agent, and 62 → 547 lines in the reference.
  - `xb_extract.py` now has an exception list (`PROD_OVERRIDE`).
  - `pipeline/a0scan.*` checks all 82 files dropped by a file-name rule; no other real code file was affected.
  - All DeepSWE results were recomputed. Numbers moved by at most .03; two results crossed the q = .05 line.
- **2026-11-30 (blind recode).** The first coding guide given to the second coders was missing the rules for breaking ties between two codes (deleted by mistake). The rules were restored in an addendum and both coders re-checked the affected cases; `codes_before_addendum.csv` keeps their earlier codes. One finer-grained code had poor agreement (κ ≈ .3) and is not used for any claim.
- **2026-12-01 (repos).** An earlier version compared "×3.44 per import hop" in FeatureBench with "×1.29 per folder hop" in SWE-bench Pro, which are two different measures. After building SWE-bench Pro import graphs, it is ×3.28 per import hop, about the same as FeatureBench. The DeepSWE result "opens far-away files earlier" rests on only 3 TypeScript runs and is reported as fragile.

## Folder clean-up, 2026-12-01

- Removed three empty files at the repo root (`artefact.md`, `noop`, `SETUP`), and `qual_codes.csv`, an early reading of 25 runs replaced by `qual_all/`.
- Replaced six outputs made before the mobly correction with current versions: `xb_runs_merged.csv`, `xb_stats.json`, `xb_stats.txt`, `qual_all/qual_all_codes.csv`, `qual_all/qual_all_tests.csv` and `qual_all/parnas_tests.csv`.
- The removed and replaced files are archived outside the repo, under `archive/repo_cleanup_2026-12-01/` in the WSL analysis folder.
- Kept on purpose:
  - the run records and task data (`*/runs/`, `*/tasks/`);
  - `deepswe/harness/*.ds10.bak`, the older DeepSWE setup that produced the first 10 pilot runs;
  - `analysis/` at the top level, an earlier SWE-bench Pro + FeatureBench study and its published table.

## Not yet done

- Rerun FeatureBench with its original task description, which names the files to change. This would show how much pointing at files in the prompt changes effort and misses.
- Run-to-run variation: every task was run only once, so we can't yet say how much results vary between runs of the same task.
