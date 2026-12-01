# Number of places vs distance between them vs what the agent does: round-0 effort of Claude Code on repository feature tasks

Benchmarks are analysed separately and never pooled: FeatureBench (FB, n=21), SWE-bench Pro (SWE-Pro, n=61), DeepSWE (DS, n=50).
Effort is measured on round 0, the first unaided attempt: tool calls, searches, files read, and cost_r0. All are log-transformed.
The size control is always log lines changed, matched to the side being analysed: round-0 agent lines for agent-diff measures, reference lines for reference measures.
All results are observational. The mediation analysis (D) describes a statistical decomposition. It does not show a causal mechanism.

## Plain-language findings

**1. The number of places predicts effort in every benchmark, beyond lines of code.**
- The most consistent "number" measure is the count of distinct hunk-header contexts (approximately the enclosing functions or classes edited).
- Partial Spearman of units with tool calls, controlling lines and mean distance (agent side): FB +0.59, SWE-Pro +0.46, DS +0.46. All have BH q < .05.
- Counting files gives the same picture in FB and DS. In SWE-Pro the file count adds little, because 52% of round-0 agent diffs touch a single file.
- Once the number of places is in the model, lines add almost nothing to tool calls, searches or files read in DS: β ≈ 0, unique R² ≤ .003.
- Lines matter mainly for **cost**: β ≈ .6 in FB and .65 in SWE-Pro, where lines are the dominant predictor of cost. In DS, lines do not predict cost either.

**2. Distance between the places matters beyond their number only in FeatureBench. Elsewhere its signal is mostly the number of places.**
- **FB:** directory distance has its own effect, controlling lines and files.
  - Standardised β for mean directory distance: tool calls +0.29 [0.14, 0.45], searches +0.32, files read +0.39, cost +0.18 [0.05, 0.40].
  - Unique R² for distance is 0.06–0.10 (agent side) and 0.12–0.19 (reference side). Files contribute 0.15–0.22.
  - Most explained variance is shared between the predictors: about 0.6 of R² ≈ 0.9.
  - Max distance and subtree span behave the same way.
- **DS:** controlling lines only, distance correlates with searches (r = +0.37) and files read (+0.35). Beyond the file count it shrinks to r ≈ +0.2, and every confidence interval includes 0.
- **SWE-Pro, agent side:** distance adds nothing beyond files (r ≈ 0.04–0.09).
  - **Exception:** in multi-file SWE-Pro tasks (n=47), the spread of the *reference* solution predicts round-0 tool calls beyond lines and reference files: r = +0.40 [0.13, 0.64], p = .007.
  - This holds even though the agent itself often edits only one file. How spread out the task is drives the exploration, not where the agent ends up editing.
  - This is a robustness analysis outside the BH family. Treat it as a lead, not a finding.
- **Import-graph distance** is not a stronger signal than directory distance:
  - FB: it correlates with effort controlling lines (r ≈ .6–.7) but not beyond files on the agent side (β +0.06). It keeps a small reference-side effect (β +0.18 to +0.30).
  - DS (45 runs; Rust not computed): null throughout, β −0.24 to +0.24, all CIs include 0.

**3. Agent-chosen vs task-intrinsic measures.**
- In FB the agent's round-0 file set equals the reference set in about 90% of runs (Spearman of file counts 0.95), so the two cannot be separated there.
- In DS and SWE-Pro the agent's diff differs from the reference: same-file-set proxy 22% and 34%.
  - DS: reference-side and agent-side results agree. The number of reference files and units predicts effort (β ≈ .35–.5) and reference distance adds little. So the "number" effect is largely task-intrinsic, not an artefact of the agent choosing to touch more files.
  - SWE-Pro: reference measures explain very little effort (R² 0.08–0.21, almost all of it lines → cost). The agent-side diff predicts much better (R² 0.35–0.68), because it reflects what the agent actually did.

**4. Mediation: the extra effort from more places, and from farther places in FB, runs through searching. It does not run through late discoveries, re-reading or file switching.**
- **Searches** carry most of the number and distance effects on tool calls:
  - FB files → tool calls: indirect 0.48 [0.22, 0.77], 83% mediated, q = .02.
  - FB distance → tool calls: 0.26 [0.13, 0.50], 90% mediated, q = .02.
  - FB distance → cost: 0.20 [0.07, 0.37], q = .02.
  - DS files → tool calls: 0.34 [0.09, 0.67], 83% mediated, q = .07.
- **Files read before the first edit** carry the DS number effect: indirect 0.39 [0.08, 0.67], 94% mediated, q = .10. They do not carry it in FB.
- All six mediators jointly, DS files → tool calls: total indirect 0.48 [0.16, 0.86] with a direct effect of about 0. Every mediated share has a CI excluding 0, but the "ALL six" rows are not individually significant after BH.
- **Mechanical caveat:** searches are themselves tool calls and are paid for, so this pathway is partly an accounting identity. The informative part is the negative result below.
- The process-shape mediators carry nothing in any benchmark: share of calls before the first edit, late discoveries from the qualitative trace codes, re-read share, and the recomputed edit file-switch rate. All indirect-effect CIs include 0.
- So more places do not make the agent stumble on things late or re-read more. It searches more, and in DS it reads more before editing, roughly in proportion to the number of places.
- In SWE-Pro nothing is individually mediated after BH. With n = 61 and a weak total effect, power is low.

**5. Misses: distance predicts which reference files the agent does not find before it starts editing, but not in the same way in each benchmark.**
These are within-run conditional logits, controlling the file's reference lines. Only files that exist at the base commit are included, because a new reference file is "missed" before the first edit by construction.
- **FB (replicates the earlier finding with a re-implemented graph):** each import hop from the agent's first edited file raises the odds of a late or never-found file. OR 3.44 [1.50, 7.89], q = .03. Each directory hop raises the odds that the file is never touched: OR 2.83 [1.21, 6.57], q = .04.
- **SWE-Pro (new):** each directory hop raises the odds of a late or never-found file: OR 1.29 [1.07, 1.55], q = .02.
- **DS (surprise):** within a run, files farther from the seed in the import graph are *more* likely to be opened before the first edit: OR 0.63 per hop [0.45, 0.88], q = .08; 0.54 [0.37, 0.79], q = .02 when the seed is a reference file.
  - Yet farther files are *more* likely to be left out of the round-0 diff: all files with a new-file covariate, OR 2.06 [1.16, 3.65] per import hop and 1.39 [1.01, 1.90] per directory hop (q = .08 and .17).
  - In DS the agent reads distant files upfront, then edits nearby and omits the distant ones.
  - Pooled descriptive rates rise with directory distance (7% missed in the same directory, 32% at 3–4 hops), while the within-run estimate goes the other way. This is a between-run vs within-run (Simpson-type) contrast. The within-run model is the one that answers "which file in this task".

**6. Null results, stated plainly.**
- Level-2 module counts and the share of cross-module pairs add nothing in DS, and nothing beyond files elsewhere.
- Counts of new declarations never predict effort (r −0.42 to +0.26, all CIs include 0).
- Late discoveries, re-reads, front-loading (share before the first edit) and edit file-switching mediate nothing.
- Import distance is null in DS.
- Reference structure barely predicts SWE-Pro effort.

## Methods (short)

**A. Location** is taken from the round-0 diff (`rounds/r00/diff.patch`) and from the reference patch, using the same production-file filter as `xb_extract.py`. A file counts if it has at least one changed non-blank line. Measures:
- files, hunks;
- units = distinct (file, git hunk-header context), with a new file counting as 1. This approximates enclosing functions or classes using git's default funcname heuristic;
- new_defs (added declaration lines);
- directories, level-2 path prefixes.

**B. Distance:**
- Mean and max pairwise directory-tree distance (hops up to the common ancestor and back down; same directory = 0).
- Directory subtree span (edges of the minimal tree connecting the changed directories).
- Cross-module pair share.
- Import-graph hops among changed code files (cap 6; not connected = 7). The graph is the base tree plus the diff's own new files and added import lines.
  - FB: from the cached clones via `git ls-tree`/`git cat-file` with `GIT_NO_LAZY_FETCH=1`, with 0 missing blobs. This graph agrees exactly with the earlier perfile hops for 94% of files.
  - DS: from `git archive HEAD` of `/app` inside `dsexp-agent:<task>` with `--network none`. All 45 images had HEAD equal to base_commit and a clean tree.
  - Python uses AST imports. Go uses package imports from go.mod module paths, with files in the same package 1 hop apart. TS/JS uses relative imports plus workspace package names.
  - Not computed for Rust (5 DS tasks; `mod`/`use` resolution was too costly) or for SWE-Pro.
- Single-file changes have distance 0 by construction, so the multi-file robustness table is included.

**C. Analyses:**
- Spearman partial correlations (rank residualisation; percentile bootstrap CI, 2000 resamples).
- Standardised OLS with bootstrap CIs (2000) and VIFs. Max VIF is 2.9, or 3.8 with import hops, so collinearity is moderate.
- Commonality analysis (unique and shared R²) and general dominance weights. Unique-R² CIs are bounded at 0, so a lower bound of 0.000 means "compatible with no unique contribution".

**D. Single-mediator and joint six-mediator models.**
- X is either log files (with mean distance as a covariate) or mean distance (with log files as a covariate), always also with log lines.
- Everything is standardised. Percentile bootstrap uses 5000 resamples. Proportion mediated = ab/c; it is unstable when c ≈ 0, so read its CI.

**E. Per reference file, excluding the seed:**
- Seed = the agent's first edited production file (reference or round-0 diff). Bash-relative paths are resolved against the shell cwd.
- Conditional logit with strata = run.

**F. Multiple testing:** BH within benchmark × side (C1, C2, D) and within benchmark × file subset (E).

**Power.** The minimal detectable partial |r| at 80% power is .59 (n=21), .39 (n=50) and .35 (n=61). FB nulls are therefore uninformative for effects below about .6. FB has 21 tasks from 6 repositories, so its run-level results carry repository clustering that n=21 cannot model.

**Data issue found.** The `edit_switch_rate` column in `xb_runs_merged.csv` is degenerate: SWE-Pro is all 0, and DS and FB are almost only 0 or 1. It counts only Edit/MultiEdit/Write calls, while many edits go through Bash. `behav_extra.py` recomputes it as `edit_switch2` over all edit calls with a resolved production target. That version is used here.

## Files

- `runs_locdist.csv` — one row per run (132 runs). Contains the a0_* (agent round 0) and g_* (reference) location, distance and import measures, rereads, seed, the effort and behaviour columns from xb_runs_merged, the qualitative codes, and edit_switch2.
- `perfile_misses_<bench>.csv` — one row per reference file (not the seed): status, in_r0, dir_dist, same_dir, same_mod, imp_hops, new_file, lines.
- `stats_C1_partial_spearman.csv`, `stats_C2_regression.csv`, `stats_C3_commonality.csv`, `stats_collinearity.csv`, `stats_D_mediation.csv`, `stats_E_misses.csv` — full results.
- Scripts:
  - `build_locdist.py`: measures and graphs.
  - `behav_extra.py`: the edit switch rate.
  - `stats_locdist.py`: all statistics, and writes `tables.md`.
  - `run_build.sh`, `run_stats.sh`: WSL wrappers.
  - `graph_notes_*.txt`: per-task graph size and image HEAD check.

---
# Full tables (generated by stats_locdist.py)

## Descriptives and collinearity (Spearman)

| bench | side | n | single-file share | rho(lines,files) | rho(lines,meandist) | rho(files,meandist) | n with import dist | rho(files,imphops) | rho(meandist,imphops) |
|---|---|---|---|---|---|---|---|---|---|
| featurebench | agent r0 | 21 | 0.05 | 0.75 | 0.33 | 0.45 | 21 | 0.57 | 0.64 |
| featurebench | reference | 21 | 0.00 | 0.74 | 0.26 | 0.38 | 21 | 0.53 | 0.60 |
| swebench_pro | agent r0 | 61 | 0.52 | 0.34 | 0.31 | 0.85 | 0 |  |  |
| swebench_pro | reference | 61 | 0.23 | 0.30 | -0.04 | 0.69 | 0 |  |  |
| deepswe | agent r0 | 50 | 0.02 | 0.42 | 0.27 | 0.34 | 45 | 0.41 | 0.28 |
| deepswe | reference | 50 | 0.02 | 0.23 | 0.01 | 0.30 | 45 | 0.30 | 0.39 |

Medians per benchmark:

| index | deepswe | featurebench | swebench_pro |
|---|---|---|---|
| a0_files | 5.0 | 11.0 | 1.0 |
| a0_units | 11.0 | 19.0 | 3.0 |
| a0_dirs | 3.0 | 5.0 | 1.0 |
| a0_mods | 2.0 | 3.0 | 1.0 |
| a0_dist_mean | 1.59 | 1.88 | 0.0 |
| a0_dist_max | 3.0 | 3.0 | 0.0 |
| a0_imp_mean | 1.53 | 1.73 | nan |
| g_files | 6.0 | 11.0 | 3.0 |
| g_units | 12.5 | 23.0 | 6.0 |
| g_dirs | 3.0 | 5.0 | 3.0 |
| g_dist_mean | 1.37 | 1.88 | 2.0 |
| g_imp_mean | 1.47 | 1.73 | nan |
| tool_calls | 30.0 | 40.0 | 9.0 |
| n_search | 16.0 | 26.0 | 5.0 |
| files_read | 13.0 | 24.0 | 3.0 |
| cost_r0 | 1.53 | 1.55 | 0.32 |

Agent round-0 diff vs reference: share of runs with the same number of files AND the same mean directory distance (proxy for an identical file set): featurebench 0.90, swebench_pro 0.34, deepswe 0.22; Spearman(agent files, reference files): featurebench 0.95, swebench_pro 0.56, deepswe 0.82


### C1. Spearman partial correlation with tool_calls (side: agent r0; number controls: lines; distance controls: lines)

| measure | kind | featurebench: r [95% CI] q | swebench_pro: r [95% CI] q | deepswe: r [95% CI] q |
|---|---|---|---|---|
| files | number ctrl lines | +0.77 [+0.46,+0.92] q=0.000* | +0.30 [+0.04,+0.54] q=0.043* | +0.38 [+0.08,+0.61] q=0.026* |
| units (hunk contexts) | number ctrl lines | +0.63 [+0.19,+0.89] q=0.008* | +0.52 [+0.28,+0.69] q=0.001* | +0.51 [+0.23,+0.72] q=0.002* |
| hunks | number ctrl lines | +0.54 [-0.03,+0.89] q=0.024* | +0.49 [+0.26,+0.66] q=0.001* | +0.49 [+0.20,+0.71] q=0.003* |
| directories | number ctrl lines | +0.83 [+0.59,+0.94] q=0.000* | +0.32 [+0.06,+0.55] q=0.036* | +0.31 [+0.02,+0.54] q=0.080 |
| level-2 modules | number ctrl lines | +0.63 [+0.27,+0.83] q=0.008* | +0.34 [+0.11,+0.54] q=0.033* | +0.03 [-0.30,+0.32] q=0.924 |
| new defs | number ctrl lines | -0.25 [-0.59,+0.42] q=0.310 | -0.26 [-0.48,-0.00] q=0.084 | +0.20 [-0.14,+0.50] q=0.293 |
| mean dir distance | distance ctrl lines | +0.60 [+0.11,+0.84] q=0.011* | +0.28 [+0.01,+0.51] q=0.068 | +0.30 [+0.03,+0.53] q=0.087 |
| max dir distance | distance ctrl lines | +0.83 [+0.59,+0.93] q=0.000* | +0.28 [+0.03,+0.51] q=0.060 | +0.34 [+0.07,+0.57] q=0.046* |
| dir subtree span (log) | distance ctrl lines | +0.82 [+0.48,+0.93] q=0.000* | +0.31 [+0.05,+0.53] q=0.042* | +0.40 [+0.15,+0.61] q=0.015* |
| cross-module pair share | distance ctrl lines | +0.49 [+0.00,+0.80] q=0.045* | +0.31 [+0.08,+0.51] q=0.042* | -0.04 [-0.32,+0.25] q=0.920 |
| mean import hops | distance ctrl lines | +0.72 [+0.46,+0.88] q=0.001* | n/a | +0.02 [-0.29,+0.32] q=0.948 |
| share pairs not import-connected | distance ctrl lines | n/a | n/a | -0.00 [-0.36,+0.37] q=0.995 |

### C1. Spearman partial correlation with searches (side: agent r0; number controls: lines; distance controls: lines)

| measure | kind | featurebench: r [95% CI] q | swebench_pro: r [95% CI] q | deepswe: r [95% CI] q |
|---|---|---|---|---|
| files | number ctrl lines | +0.80 [+0.47,+0.95] q=0.000* | +0.31 [+0.03,+0.54] q=0.042* | +0.45 [+0.17,+0.67] q=0.006* |
| units (hunk contexts) | number ctrl lines | +0.61 [+0.13,+0.86] q=0.010* | +0.50 [+0.28,+0.67] q=0.001* | +0.54 [+0.27,+0.75] q=0.001* |
| hunks | number ctrl lines | +0.54 [-0.04,+0.87] q=0.023* | +0.49 [+0.28,+0.67] q=0.001* | +0.42 [+0.10,+0.67] q=0.010* |
| directories | number ctrl lines | +0.85 [+0.62,+0.93] q=0.000* | +0.33 [+0.05,+0.56] q=0.033* | +0.32 [+0.07,+0.56] q=0.065 |
| level-2 modules | number ctrl lines | +0.58 [+0.23,+0.82] q=0.013* | +0.33 [+0.09,+0.54] q=0.033* | +0.15 [-0.14,+0.42] q=0.464 |
| new defs | number ctrl lines | -0.23 [-0.58,+0.41] q=0.332 | -0.23 [-0.48,+0.03] q=0.142 | +0.04 [-0.28,+0.34] q=0.920 |
| mean dir distance | distance ctrl lines | +0.63 [+0.13,+0.85] q=0.008* | +0.30 [+0.05,+0.52] q=0.043* | +0.37 [+0.12,+0.57] q=0.029* |
| max dir distance | distance ctrl lines | +0.86 [+0.59,+0.94] q=0.000* | +0.30 [+0.06,+0.53] q=0.043* | +0.43 [+0.19,+0.62] q=0.010* |
| dir subtree span (log) | distance ctrl lines | +0.84 [+0.53,+0.95] q=0.000* | +0.33 [+0.08,+0.55] q=0.033* | +0.51 [+0.29,+0.69] q=0.002* |
| cross-module pair share | distance ctrl lines | +0.48 [-0.01,+0.79] q=0.049* | +0.31 [+0.06,+0.52] q=0.042* | +0.06 [-0.22,+0.34] q=0.858 |
| mean import hops | distance ctrl lines | +0.72 [+0.44,+0.88] q=0.001* | n/a | -0.03 [-0.32,+0.26] q=0.927 |
| share pairs not import-connected | distance ctrl lines | n/a | n/a | +0.08 [-0.25,+0.38] q=0.802 |

### C1. Spearman partial correlation with files_read (side: agent r0; number controls: lines; distance controls: lines)

| measure | kind | featurebench: r [95% CI] q | swebench_pro: r [95% CI] q | deepswe: r [95% CI] q |
|---|---|---|---|---|
| files | number ctrl lines | +0.80 [+0.50,+0.93] q=0.000* | +0.45 [+0.19,+0.66] q=0.002* | +0.60 [+0.36,+0.79] q=0.000* |
| units (hunk contexts) | number ctrl lines | +0.65 [+0.23,+0.84] q=0.006* | +0.52 [+0.29,+0.70] q=0.001* | +0.60 [+0.35,+0.78] q=0.000* |
| hunks | number ctrl lines | +0.61 [+0.10,+0.84] q=0.010* | +0.49 [+0.27,+0.67] q=0.001* | +0.51 [+0.20,+0.75] q=0.002* |
| directories | number ctrl lines | +0.81 [+0.58,+0.93] q=0.000* | +0.38 [+0.11,+0.60] q=0.013* | +0.51 [+0.27,+0.69] q=0.002* |
| level-2 modules | number ctrl lines | +0.62 [+0.29,+0.84] q=0.009* | +0.29 [+0.02,+0.53] q=0.053 | +0.14 [-0.15,+0.43] q=0.495 |
| new defs | number ctrl lines | -0.30 [-0.63,+0.30] q=0.217 | -0.09 [-0.34,+0.18] q=0.538 | +0.03 [-0.32,+0.35] q=0.926 |
| mean dir distance | distance ctrl lines | +0.61 [+0.18,+0.86] q=0.010* | +0.33 [+0.06,+0.55] q=0.033* | +0.35 [+0.08,+0.58] q=0.043* |
| max dir distance | distance ctrl lines | +0.84 [+0.59,+0.95] q=0.000* | +0.33 [+0.07,+0.55] q=0.033* | +0.46 [+0.20,+0.66] q=0.005* |
| dir subtree span (log) | distance ctrl lines | +0.81 [+0.48,+0.94] q=0.000* | +0.38 [+0.12,+0.58] q=0.013* | +0.54 [+0.32,+0.70] q=0.001* |
| cross-module pair share | distance ctrl lines | +0.45 [-0.00,+0.74] q=0.067 | +0.22 [-0.05,+0.47] q=0.172 | +0.01 [-0.28,+0.31] q=0.963 |
| mean import hops | distance ctrl lines | +0.70 [+0.48,+0.85] q=0.002* | n/a | +0.23 [-0.09,+0.52] q=0.250 |
| share pairs not import-connected | distance ctrl lines | n/a | n/a | -0.12 [-0.50,+0.31] q=0.601 |

### C1. Spearman partial correlation with cost_r0 (side: agent r0; number controls: lines; distance controls: lines)

| measure | kind | featurebench: r [95% CI] q | swebench_pro: r [95% CI] q | deepswe: r [95% CI] q |
|---|---|---|---|---|
| files | number ctrl lines | +0.59 [+0.17,+0.82] q=0.012* | +0.26 [-0.03,+0.51] q=0.085 | +0.31 [-0.00,+0.59] q=0.074 |
| units (hunk contexts) | number ctrl lines | +0.37 [-0.14,+0.82] q=0.124 | +0.46 [+0.23,+0.65] q=0.002* | +0.48 [+0.21,+0.69] q=0.003* |
| hunks | number ctrl lines | +0.34 [-0.19,+0.79] q=0.155 | +0.45 [+0.19,+0.66] q=0.002* | +0.46 [+0.16,+0.73] q=0.005* |
| directories | number ctrl lines | +0.65 [+0.26,+0.84] q=0.006* | +0.16 [-0.10,+0.44] q=0.320 | +0.27 [-0.01,+0.51] q=0.124 |
| level-2 modules | number ctrl lines | +0.37 [-0.01,+0.64] q=0.128 | +0.16 [-0.09,+0.41] q=0.338 | -0.00 [-0.31,+0.30] q=0.995 |
| new defs | number ctrl lines | -0.21 [-0.58,+0.55] q=0.394 | -0.20 [-0.42,+0.07] q=0.229 | +0.15 [-0.18,+0.46] q=0.451 |
| mean dir distance | distance ctrl lines | +0.53 [+0.01,+0.80] q=0.026* | +0.11 [-0.13,+0.36] q=0.476 | +0.25 [-0.01,+0.49] q=0.165 |
| max dir distance | distance ctrl lines | +0.77 [+0.35,+0.93] q=0.000* | +0.12 [-0.12,+0.37] q=0.439 | +0.29 [+0.03,+0.53] q=0.094 |
| dir subtree span (log) | distance ctrl lines | +0.69 [+0.27,+0.87] q=0.003* | +0.16 [-0.10,+0.40] q=0.340 | +0.34 [+0.07,+0.57] q=0.046* |
| cross-module pair share | distance ctrl lines | +0.26 [-0.25,+0.63] q=0.288 | +0.11 [-0.13,+0.39] q=0.494 | -0.04 [-0.34,+0.28] q=0.902 |
| mean import hops | distance ctrl lines | +0.63 [+0.21,+0.83] q=0.008* | n/a | -0.07 [-0.37,+0.27] q=0.853 |
| share pairs not import-connected | distance ctrl lines | n/a | n/a | -0.08 [-0.44,+0.30] q=0.802 |

### C1. Spearman partial correlation with tool_calls (side: agent r0; number controls: lines+mean dist; distance controls: lines+files)

| measure | kind | featurebench: r [95% CI] q | swebench_pro: r [95% CI] q | deepswe: r [95% CI] q |
|---|---|---|---|---|
| files | number ctrl lines+mean dist | +0.77 [+0.40,+0.92] q=0.001* | +0.14 [-0.14,+0.36] q=0.408 | +0.32 [+0.03,+0.59] q=0.067 |
| units (hunk contexts) | number ctrl lines+mean dist | +0.59 [+0.07,+0.88] q=0.015* | +0.46 [+0.22,+0.63] q=0.002* | +0.46 [+0.18,+0.67] q=0.005* |
| hunks | number ctrl lines+mean dist | +0.52 [-0.09,+0.88] q=0.035* | +0.43 [+0.23,+0.58] q=0.004* | +0.47 [+0.20,+0.69] q=0.004* |
| directories | number ctrl lines+mean dist | +0.74 [+0.36,+0.91] q=0.001* | +0.18 [-0.07,+0.41] q=0.278 | +0.17 [-0.13,+0.46] q=0.413 |
| level-2 modules | number ctrl lines+mean dist | +0.45 [-0.12,+0.78] q=0.075 | +0.21 [-0.02,+0.43] q=0.205 | -0.06 [-0.39,+0.26] q=0.858 |
| new defs | number ctrl lines+mean dist | -0.42 [-0.76,+0.30] q=0.086 | -0.18 [-0.42,+0.08] q=0.271 | +0.19 [-0.11,+0.46] q=0.331 |
| mean dir distance | distance ctrl lines+files | +0.59 [-0.05,+0.85] q=0.015* | +0.04 [-0.18,+0.28] q=0.748 | +0.23 [-0.07,+0.49] q=0.227 |
| max dir distance | distance ctrl lines+files | +0.69 [+0.16,+0.89] q=0.003* | +0.05 [-0.17,+0.28] q=0.738 | +0.23 [-0.05,+0.50] q=0.217 |
| dir subtree span (log) | distance ctrl lines+files | +0.57 [-0.09,+0.88] q=0.021* | +0.09 [-0.13,+0.35] q=0.538 | +0.25 [-0.02,+0.52] q=0.165 |
| cross-module pair share | distance ctrl lines+files | +0.44 [-0.04,+0.76] q=0.077 | +0.14 [-0.08,+0.36] q=0.380 | -0.06 [-0.34,+0.23] q=0.858 |
| mean import hops | distance ctrl lines+files | +0.49 [+0.05,+0.80] q=0.047* | n/a | -0.15 [-0.45,+0.19] q=0.496 |
| share pairs not import-connected | distance ctrl lines+files | n/a | n/a | -0.05 [-0.35,+0.27] q=0.902 |

### C1. Spearman partial correlation with cost_r0 (side: agent r0; number controls: lines+mean dist; distance controls: lines+files)

| measure | kind | featurebench: r [95% CI] q | swebench_pro: r [95% CI] q | deepswe: r [95% CI] q |
|---|---|---|---|---|
| files | number ctrl lines+mean dist | +0.52 [-0.01,+0.82] q=0.034* | +0.31 [-0.09,+0.61] q=0.042* | +0.27 [-0.06,+0.57] q=0.142 |
| units (hunk contexts) | number ctrl lines+mean dist | +0.27 [-0.31,+0.80] q=0.288 | +0.51 [+0.26,+0.69] q=0.001* | +0.44 [+0.15,+0.67] q=0.008* |
| hunks | number ctrl lines+mean dist | +0.27 [-0.33,+0.79] q=0.277 | +0.49 [+0.23,+0.68] q=0.001* | +0.45 [+0.12,+0.70] q=0.007* |
| directories | number ctrl lines+mean dist | +0.49 [+0.03,+0.80] q=0.050* | +0.16 [-0.07,+0.37] q=0.343 | +0.16 [-0.13,+0.44] q=0.451 |
| level-2 modules | number ctrl lines+mean dist | +0.10 [-0.46,+0.55] q=0.694 | +0.11 [-0.12,+0.34] q=0.476 | -0.08 [-0.39,+0.24] q=0.802 |
| new defs | number ctrl lines+mean dist | -0.34 [-0.60,+0.48] q=0.171 | -0.17 [-0.39,+0.11] q=0.315 | +0.14 [-0.19,+0.46] q=0.495 |
| mean dir distance | distance ctrl lines+files | +0.45 [-0.08,+0.77] q=0.070 | -0.20 [-0.52,+0.17] q=0.215 | +0.19 [-0.09,+0.45] q=0.334 |
| max dir distance | distance ctrl lines+files | +0.64 [+0.06,+0.90] q=0.008* | -0.21 [-0.52,+0.21] q=0.195 | +0.19 [-0.08,+0.45] q=0.316 |
| dir subtree span (log) | distance ctrl lines+files | +0.46 [-0.14,+0.81] q=0.067 | -0.18 [-0.51,+0.30] q=0.278 | +0.21 [-0.05,+0.46] q=0.258 |
| cross-module pair share | distance ctrl lines+files | +0.12 [-0.37,+0.55] q=0.640 | -0.10 [-0.38,+0.20] q=0.498 | -0.06 [-0.37,+0.23] q=0.858 |
| mean import hops | distance ctrl lines+files | +0.42 [-0.17,+0.75] q=0.086 | n/a | -0.22 [-0.52,+0.14] q=0.276 |
| share pairs not import-connected | distance ctrl lines+files | n/a | n/a | -0.12 [-0.41,+0.24] q=0.601 |

### C1. Spearman partial correlation with tool_calls (side: reference; number controls: lines; distance controls: lines)

| measure | kind | featurebench: r [95% CI] q | swebench_pro: r [95% CI] q | deepswe: r [95% CI] q |
|---|---|---|---|---|
| files | number ctrl lines | +0.70 [+0.36,+0.89] q=0.002* | +0.03 [-0.24,+0.30] q=0.914 | +0.44 [+0.13,+0.68] q=0.011* |
| units (hunk contexts) | number ctrl lines | +0.57 [+0.06,+0.91] q=0.015* | +0.14 [-0.12,+0.40] q=0.621 | +0.48 [+0.19,+0.68] q=0.005* |
| hunks | number ctrl lines | +0.51 [+0.02,+0.90] q=0.030* | +0.20 [-0.07,+0.45] q=0.553 | +0.34 [+0.03,+0.59] q=0.043* |
| directories | number ctrl lines | +0.85 [+0.57,+0.95] q=0.000* | +0.12 [-0.16,+0.41] q=0.688 | +0.35 [+0.07,+0.57] q=0.042* |
| level-2 modules | number ctrl lines | +0.67 [+0.31,+0.84] q=0.004* | +0.22 [-0.05,+0.48] q=0.553 | +0.11 [-0.22,+0.37] q=0.612 |
| new defs | number ctrl lines | n/a | -0.16 [-0.42,+0.13] q=0.602 | +0.26 [-0.08,+0.53] q=0.150 |
| mean dir distance | distance ctrl lines | +0.64 [+0.16,+0.85] q=0.005* | +0.21 [-0.06,+0.46] q=0.553 | +0.38 [+0.14,+0.58] q=0.027* |
| max dir distance | distance ctrl lines | +0.84 [+0.62,+0.93] q=0.000* | +0.18 [-0.10,+0.44] q=0.553 | +0.32 [+0.07,+0.53] q=0.058 |
| dir subtree span (log) | distance ctrl lines | +0.84 [+0.52,+0.94] q=0.000* | +0.19 [-0.08,+0.46] q=0.553 | +0.43 [+0.17,+0.63] q=0.011* |
| cross-module pair share | distance ctrl lines | +0.55 [+0.12,+0.79] q=0.020* | +0.13 [-0.13,+0.38] q=0.670 | +0.01 [-0.28,+0.28] q=0.949 |
| mean import hops | distance ctrl lines | +0.69 [+0.38,+0.86] q=0.003* | n/a | +0.11 [-0.20,+0.42] q=0.613 |
| share pairs not import-connected | distance ctrl lines | n/a | n/a | n/a |

### C1. Spearman partial correlation with searches (side: reference; number controls: lines; distance controls: lines)

| measure | kind | featurebench: r [95% CI] q | swebench_pro: r [95% CI] q | deepswe: r [95% CI] q |
|---|---|---|---|---|
| files | number ctrl lines | +0.73 [+0.42,+0.91] q=0.001* | +0.06 [-0.21,+0.34] q=0.886 | +0.50 [+0.21,+0.75] q=0.003* |
| units (hunk contexts) | number ctrl lines | +0.59 [+0.13,+0.87] q=0.012* | +0.17 [-0.10,+0.44] q=0.575 | +0.54 [+0.28,+0.75] q=0.001* |
| hunks | number ctrl lines | +0.54 [+0.04,+0.87] q=0.022* | +0.21 [-0.05,+0.46] q=0.553 | +0.33 [+0.02,+0.59] q=0.057 |
| directories | number ctrl lines | +0.86 [+0.64,+0.93] q=0.000* | +0.17 [-0.10,+0.44] q=0.575 | +0.42 [+0.17,+0.62] q=0.013* |
| level-2 modules | number ctrl lines | +0.62 [+0.26,+0.82] q=0.007* | +0.25 [-0.02,+0.50] q=0.553 | +0.20 [-0.09,+0.48] q=0.257 |
| new defs | number ctrl lines | n/a | -0.09 [-0.36,+0.17] q=0.774 | +0.18 [-0.13,+0.46] q=0.324 |
| mean dir distance | distance ctrl lines | +0.67 [+0.11,+0.87] q=0.004* | +0.22 [-0.03,+0.46] q=0.553 | +0.41 [+0.18,+0.59] q=0.013* |
| max dir distance | distance ctrl lines | +0.87 [+0.63,+0.94] q=0.000* | +0.19 [-0.08,+0.44] q=0.553 | +0.39 [+0.15,+0.58] q=0.023* |
| dir subtree span (log) | distance ctrl lines | +0.86 [+0.53,+0.95] q=0.000* | +0.21 [-0.06,+0.46] q=0.553 | +0.50 [+0.27,+0.66] q=0.003* |
| cross-module pair share | distance ctrl lines | +0.53 [+0.07,+0.78] q=0.024* | +0.16 [-0.12,+0.41] q=0.602 | +0.10 [-0.17,+0.38] q=0.619 |
| mean import hops | distance ctrl lines | +0.68 [+0.37,+0.85] q=0.003* | n/a | +0.15 [-0.15,+0.42] q=0.439 |
| share pairs not import-connected | distance ctrl lines | n/a | n/a | n/a |

### C1. Spearman partial correlation with files_read (side: reference; number controls: lines; distance controls: lines)

| measure | kind | featurebench: r [95% CI] q | swebench_pro: r [95% CI] q | deepswe: r [95% CI] q |
|---|---|---|---|---|
| files | number ctrl lines | +0.77 [+0.44,+0.91] q=0.000* | +0.17 [-0.11,+0.45] q=0.575 | +0.56 [+0.28,+0.78] q=0.001* |
| units (hunk contexts) | number ctrl lines | +0.63 [+0.16,+0.90] q=0.007* | +0.15 [-0.12,+0.42] q=0.602 | +0.61 [+0.36,+0.78] q=0.000* |
| hunks | number ctrl lines | +0.62 [+0.09,+0.91] q=0.007* | +0.18 [-0.10,+0.44] q=0.553 | +0.46 [+0.16,+0.71] q=0.006* |
| directories | number ctrl lines | +0.83 [+0.57,+0.94] q=0.000* | +0.21 [-0.08,+0.47] q=0.553 | +0.57 [+0.35,+0.73] q=0.001* |
| level-2 modules | number ctrl lines | +0.64 [+0.31,+0.84] q=0.005* | +0.25 [-0.03,+0.50] q=0.553 | +0.22 [-0.09,+0.49] q=0.220 |
| new defs | number ctrl lines | n/a | -0.04 [-0.30,+0.27] q=0.914 | +0.12 [-0.18,+0.42] q=0.519 |
| mean dir distance | distance ctrl lines | +0.64 [+0.18,+0.87] q=0.006* | +0.21 [-0.09,+0.47] q=0.553 | +0.43 [+0.18,+0.62] q=0.011* |
| max dir distance | distance ctrl lines | +0.85 [+0.58,+0.96] q=0.000* | +0.20 [-0.09,+0.48] q=0.553 | +0.44 [+0.18,+0.64] q=0.010* |
| dir subtree span (log) | distance ctrl lines | +0.83 [+0.53,+0.95] q=0.000* | +0.23 [-0.05,+0.50] q=0.553 | +0.55 [+0.30,+0.73] q=0.001* |
| cross-module pair share | distance ctrl lines | +0.48 [+0.08,+0.75] q=0.043* | +0.14 [-0.12,+0.37] q=0.643 | +0.08 [-0.23,+0.37] q=0.691 |
| mean import hops | distance ctrl lines | +0.66 [+0.38,+0.82] q=0.004* | n/a | +0.38 [+0.09,+0.62] q=0.032* |
| share pairs not import-connected | distance ctrl lines | n/a | n/a | n/a |

### C1. Spearman partial correlation with cost_r0 (side: reference; number controls: lines; distance controls: lines)

| measure | kind | featurebench: r [95% CI] q | swebench_pro: r [95% CI] q | deepswe: r [95% CI] q |
|---|---|---|---|---|
| files | number ctrl lines | +0.49 [+0.04,+0.79] q=0.038* | -0.06 [-0.32,+0.23] q=0.887 | +0.39 [+0.06,+0.64] q=0.023* |
| units (hunk contexts) | number ctrl lines | +0.43 [-0.03,+0.82] q=0.070 | -0.05 [-0.30,+0.23] q=0.914 | +0.43 [+0.13,+0.65] q=0.011* |
| hunks | number ctrl lines | +0.44 [-0.07,+0.81] q=0.061 | +0.01 [-0.24,+0.29] q=0.938 | +0.28 [-0.05,+0.56] q=0.109 |
| directories | number ctrl lines | +0.66 [+0.25,+0.86] q=0.004* | -0.01 [-0.30,+0.26] q=0.936 | +0.33 [+0.04,+0.56] q=0.050* |
| level-2 modules | number ctrl lines | +0.40 [+0.02,+0.69] q=0.086 | +0.06 [-0.24,+0.35] q=0.886 | +0.07 [-0.26,+0.33] q=0.722 |
| new defs | number ctrl lines | n/a | -0.04 [-0.31,+0.24] q=0.914 | +0.21 [-0.10,+0.49] q=0.231 |
| mean dir distance | distance ctrl lines | +0.55 [-0.09,+0.83] q=0.021* | +0.03 [-0.22,+0.29] q=0.914 | +0.28 [+0.04,+0.49] q=0.109 |
| max dir distance | distance ctrl lines | +0.73 [+0.22,+0.92] q=0.001* | +0.03 [-0.25,+0.30] q=0.914 | +0.25 [+0.00,+0.47] q=0.150 |
| dir subtree span (log) | distance ctrl lines | +0.68 [+0.22,+0.89] q=0.003* | +0.05 [-0.22,+0.31] q=0.914 | +0.36 [+0.11,+0.57] q=0.032* |
| cross-module pair share | distance ctrl lines | +0.32 [-0.25,+0.69] q=0.179 | -0.05 [-0.29,+0.21] q=0.894 | -0.03 [-0.33,+0.27] q=0.885 |
| mean import hops | distance ctrl lines | +0.50 [+0.10,+0.79] q=0.034* | n/a | +0.10 [-0.22,+0.39] q=0.627 |
| share pairs not import-connected | distance ctrl lines | n/a | n/a | n/a |

### C1. Spearman partial correlation with tool_calls (side: reference; number controls: lines+mean dist; distance controls: lines+files)

| measure | kind | featurebench: r [95% CI] q | swebench_pro: r [95% CI] q | deepswe: r [95% CI] q |
|---|---|---|---|---|
| files | number ctrl lines+mean dist | +0.71 [+0.25,+0.90] q=0.003* | -0.19 [-0.42,+0.07] q=0.553 | +0.36 [+0.05,+0.62] q=0.032* |
| units (hunk contexts) | number ctrl lines+mean dist | +0.46 [-0.19,+0.88] q=0.056 | +0.02 [-0.23,+0.28] q=0.918 | +0.40 [+0.12,+0.63] q=0.018* |
| hunks | number ctrl lines+mean dist | +0.47 [-0.18,+0.90] q=0.054 | +0.09 [-0.16,+0.33] q=0.774 | +0.26 [-0.03,+0.54] q=0.150 |
| directories | number ctrl lines+mean dist | +0.74 [+0.36,+0.90] q=0.001* | -0.09 [-0.36,+0.20] q=0.774 | +0.16 [-0.16,+0.45] q=0.376 |
| level-2 modules | number ctrl lines+mean dist | +0.47 [-0.14,+0.77] q=0.053 | +0.12 [-0.18,+0.40] q=0.688 | -0.08 [-0.40,+0.25] q=0.692 |
| new defs | number ctrl lines+mean dist | n/a | -0.10 [-0.37,+0.19] q=0.769 | +0.23 [-0.08,+0.50] q=0.197 |
| mean dir distance | distance ctrl lines+files | +0.65 [+0.09,+0.86] q=0.006* | +0.27 [+0.03,+0.48] q=0.553 | +0.28 [-0.03,+0.52] q=0.109 |
| max dir distance | distance ctrl lines+files | +0.75 [+0.31,+0.91] q=0.001* | +0.27 [+0.02,+0.47] q=0.553 | +0.15 [-0.18,+0.42] q=0.423 |
| dir subtree span (log) | distance ctrl lines+files | +0.67 [+0.08,+0.91] q=0.004* | +0.34 [+0.14,+0.52] q=0.553 | +0.24 [-0.07,+0.51] q=0.183 |
| cross-module pair share | distance ctrl lines+files | +0.56 [+0.08,+0.81] q=0.021* | +0.13 [-0.13,+0.37] q=0.670 | -0.01 [-0.29,+0.24] q=0.949 |
| mean import hops | distance ctrl lines+files | +0.47 [+0.05,+0.80] q=0.054 | n/a | -0.06 [-0.46,+0.29] q=0.760 |
| share pairs not import-connected | distance ctrl lines+files | n/a | n/a | n/a |

### C1. Spearman partial correlation with cost_r0 (side: reference; number controls: lines+mean dist; distance controls: lines+files)

| measure | kind | featurebench: r [95% CI] q | swebench_pro: r [95% CI] q | deepswe: r [95% CI] q |
|---|---|---|---|---|
| files | number ctrl lines+mean dist | +0.42 [-0.08,+0.79] q=0.085 | -0.12 [-0.35,+0.16] q=0.691 | +0.33 [-0.01,+0.61] q=0.057 |
| units (hunk contexts) | number ctrl lines+mean dist | +0.28 [-0.21,+0.75] q=0.250 | -0.08 [-0.32,+0.19] q=0.821 | +0.37 [+0.07,+0.61] q=0.029* |
| hunks | number ctrl lines+mean dist | +0.37 [-0.12,+0.79] q=0.128 | -0.01 [-0.26,+0.26] q=0.960 | +0.21 [-0.08,+0.51] q=0.243 |
| directories | number ctrl lines+mean dist | +0.48 [+0.05,+0.76] q=0.051 | -0.07 [-0.34,+0.22] q=0.883 | +0.22 [-0.10,+0.48] q=0.220 |
| level-2 modules | number ctrl lines+mean dist | +0.13 [-0.40,+0.53] q=0.600 | +0.06 [-0.27,+0.39] q=0.887 | -0.06 [-0.38,+0.26] q=0.738 |
| new defs | number ctrl lines+mean dist | n/a | -0.03 [-0.32,+0.25] q=0.914 | +0.19 [-0.10,+0.45] q=0.292 |
| mean dir distance | distance ctrl lines+files | +0.48 [-0.10,+0.81] q=0.048* | +0.10 [-0.14,+0.33] q=0.734 | +0.18 [-0.11,+0.44] q=0.309 |
| max dir distance | distance ctrl lines+files | +0.62 [+0.06,+0.89] q=0.009* | +0.13 [-0.15,+0.36] q=0.670 | +0.10 [-0.20,+0.36] q=0.633 |
| dir subtree span (log) | distance ctrl lines+files | +0.54 [-0.04,+0.82] q=0.025* | +0.20 [-0.03,+0.39] q=0.553 | +0.18 [-0.09,+0.45] q=0.309 |
| cross-module pair share | distance ctrl lines+files | +0.24 [-0.32,+0.69] q=0.327 | -0.04 [-0.31,+0.21] q=0.914 | -0.05 [-0.34,+0.24] q=0.809 |
| mean import hops | distance ctrl lines+files | +0.30 [-0.13,+0.71] q=0.223 | n/a | -0.04 [-0.39,+0.30] q=0.836 |
| share pairs not import-connected | distance ctrl lines+files | n/a | n/a | n/a |

### C1 robustness: distance measures in multi-file runs only (>= 2 changed files), controls lines + files; raw p (not in the BH family)

| side | outcome | measure | featurebench: n, r [95% CI], p | swebench_pro: n, r [95% CI], p | deepswe: n, r [95% CI], p |
|---|---|---|---|---|---|
| agent r0 | tool_calls | mean dir distance | n=20, +0.60 [-0.06,+0.87], p=0.008 | n=29, +0.29 [-0.23,+0.62], p=0.146 | n=49, +0.25 [-0.03,+0.52], p=0.092 |
| agent r0 | tool_calls | max dir distance | n=20, +0.70 [+0.14,+0.91], p=0.001 | n=29, +0.24 [-0.29,+0.60], p=0.229 | n=49, +0.25 [-0.05,+0.51], p=0.091 |
| agent r0 | tool_calls | dir subtree span (log) | n=20, +0.57 [-0.13,+0.88], p=0.015 | n=29, +0.30 [-0.20,+0.65], p=0.134 | n=49, +0.27 [-0.02,+0.51], p=0.070 |
| agent r0 | tool_calls | cross-module pair share | n=20, +0.47 [-0.04,+0.81], p=0.051 | n=29, +0.22 [-0.12,+0.57], p=0.265 | n=49, -0.04 [-0.34,+0.25], p=0.777 |
| agent r0 | tool_calls | mean import hops | n=20, +0.52 [+0.04,+0.84], p=0.027 | n/a | n=44, -0.12 [-0.43,+0.23], p=0.431 |
| agent r0 | tool_calls | share pairs not import-connected | n/a | n/a | n=44, -0.05 [-0.35,+0.28], p=0.761 |
| agent r0 | cost_r0 | mean dir distance | n=20, +0.48 [-0.06,+0.80], p=0.042 | n=29, -0.04 [-0.45,+0.49], p=0.839 | n=49, +0.23 [-0.05,+0.48], p=0.122 |
| agent r0 | cost_r0 | max dir distance | n=20, +0.67 [+0.07,+0.93], p=0.002 | n=29, -0.09 [-0.48,+0.45], p=0.661 | n=49, +0.23 [-0.05,+0.49], p=0.118 |
| agent r0 | cost_r0 | dir subtree span (log) | n=20, +0.47 [-0.15,+0.82], p=0.047 | n=29, -0.07 [-0.51,+0.52], p=0.720 | n=49, +0.24 [-0.02,+0.49], p=0.102 |
| agent r0 | cost_r0 | cross-module pair share | n=20, +0.14 [-0.39,+0.66], p=0.575 | n=29, -0.13 [-0.51,+0.33], p=0.517 | n=49, -0.03 [-0.32,+0.26], p=0.845 |
| agent r0 | cost_r0 | mean import hops | n=20, +0.47 [-0.16,+0.81], p=0.047 | n/a | n=44, -0.19 [-0.50,+0.19], p=0.239 |
| agent r0 | cost_r0 | share pairs not import-connected | n/a | n/a | n=44, -0.13 [-0.42,+0.20], p=0.403 |
| reference | tool_calls | mean dir distance | n=21, +0.65 [+0.04,+0.87], p=0.003 | n=47, +0.40 [+0.13,+0.64], p=0.007 | n=49, +0.30 [-0.04,+0.54], p=0.039 |
| reference | tool_calls | max dir distance | n=21, +0.75 [+0.30,+0.91], p=0.000 | n=47, +0.37 [+0.07,+0.61], p=0.013 | n=49, +0.16 [-0.17,+0.44], p=0.277 |
| reference | tool_calls | dir subtree span (log) | n=21, +0.67 [+0.01,+0.91], p=0.002 | n=47, +0.44 [+0.20,+0.63], p=0.003 | n=49, +0.25 [-0.07,+0.52], p=0.087 |
| reference | tool_calls | cross-module pair share | n=21, +0.56 [+0.11,+0.80], p=0.013 | n=47, +0.21 [-0.13,+0.48], p=0.159 | n=49, +0.01 [-0.28,+0.26], p=0.970 |
| reference | tool_calls | mean import hops | n=21, +0.47 [+0.03,+0.81], p=0.044 | n/a | n=44, -0.04 [-0.45,+0.29], p=0.812 |
| reference | tool_calls | share pairs not import-connected | n/a | n/a | n/a |
| reference | cost_r0 | mean dir distance | n=21, +0.48 [-0.07,+0.82], p=0.035 | n=47, +0.23 [-0.07,+0.49], p=0.136 | n=49, +0.21 [-0.09,+0.46], p=0.149 |
| reference | cost_r0 | max dir distance | n=21, +0.62 [+0.09,+0.89], p=0.005 | n=47, +0.21 [-0.12,+0.50], p=0.164 | n=49, +0.12 [-0.19,+0.38], p=0.428 |
| reference | cost_r0 | dir subtree span (log) | n=21, +0.54 [-0.02,+0.83], p=0.016 | n=47, +0.27 [+0.00,+0.48], p=0.077 | n=49, +0.20 [-0.09,+0.45], p=0.174 |
| reference | cost_r0 | cross-module pair share | n=21, +0.24 [-0.34,+0.69], p=0.323 | n=47, +0.10 [-0.24,+0.38], p=0.532 | n=49, -0.02 [-0.32,+0.25], p=0.888 |
| reference | cost_r0 | mean import hops | n=21, +0.30 [-0.09,+0.71], p=0.214 | n/a | n=44, -0.00 [-0.37,+0.33], p=0.984 |
| reference | cost_r0 | share pairs not import-connected | n/a | n/a | n/a |

n per cell: FeatureBench 21, SWE-bench Pro 61, DeepSWE 50 (import hops: FeatureBench 21, DeepSWE 45). Minimal detectable |partial r| (80% power, alpha .05, 1 covariate): n=21: 0.59, n=61: 0.35, n=50: 0.39; BH q within benchmark x side.


## C2. Standardised OLS of log effort on log lines + log files + mean dir distance (bootstrap 95% CI, 2000)


### model lines+files+meandist

| bench | side | outcome | n | R2 | term1 | term2 | term3 | max VIF |
|---|---|---|---|---|---|---|---|---|
| featurebench | agent r0 | tool_calls | 21 | 0.90 | lines +0.23 [+0.03,+0.41]* | files +0.58 [+0.37,+0.78]* | distance +0.29 [+0.14,+0.45]* | 2.2 |
| featurebench | agent r0 | searches | 21 | 0.89 | lines +0.19 [-0.03,+0.39] | files +0.59 [+0.29,+0.81]* | distance +0.32 [+0.19,+0.51]* | 2.2 |
| featurebench | agent r0 | files_read | 21 | 0.90 | lines -0.04 [-0.28,+0.20] | files +0.70 [+0.49,+0.93]* | distance +0.39 [+0.17,+0.57]* | 2.2 |
| featurebench | agent r0 | cost_r0 | 21 | 0.92 | lines +0.63 [+0.45,+0.79]* | files +0.30 [+0.01,+0.49] | distance +0.18 [+0.05,+0.40]* | 2.2 |
| featurebench | reference | tool_calls | 21 | 0.89 | lines +0.23 [+0.07,+0.41]* | files +0.53 [+0.26,+0.73]* | distance +0.39 [+0.20,+0.60]* | 1.9 |
| featurebench | reference | searches | 21 | 0.90 | lines +0.21 [+0.03,+0.40]* | files +0.54 [+0.24,+0.75]* | distance +0.41 [+0.24,+0.63]* | 1.9 |
| featurebench | reference | files_read | 21 | 0.88 | lines -0.04 [-0.27,+0.19] | files +0.64 [+0.39,+0.88]* | distance +0.48 [+0.24,+0.69]* | 1.9 |
| featurebench | reference | cost_r0 | 21 | 0.90 | lines +0.60 [+0.43,+0.78]* | files +0.27 [-0.06,+0.46] | distance +0.27 [+0.08,+0.55]* | 1.9 |
| swebench_pro | agent r0 | tool_calls | 61 | 0.35 | lines +0.35 [+0.20,+0.52]* | files +0.32 [-0.02,+0.64] | distance +0.06 [-0.22,+0.31] | 2.6 |
| swebench_pro | agent r0 | searches | 61 | 0.29 | lines +0.25 [+0.06,+0.44]* | files +0.32 [-0.02,+0.62] | distance +0.09 [-0.17,+0.34] | 2.6 |
| swebench_pro | agent r0 | files_read | 61 | 0.39 | lines +0.27 [+0.08,+0.47]* | files +0.45 [+0.09,+0.79]* | distance +0.03 [-0.31,+0.31] | 2.6 |
| swebench_pro | agent r0 | cost_r0 | 61 | 0.64 | lines +0.67 [+0.52,+0.82]* | files +0.33 [-0.01,+0.64] | distance -0.10 [-0.37,+0.17] | 2.6 |
| swebench_pro | reference | tool_calls | 61 | 0.08 | lines +0.19 [-0.03,+0.43] | files -0.14 [-0.56,+0.21] | distance +0.30 [-0.00,+0.66] | 2.1 |
| swebench_pro | reference | searches | 61 | 0.10 | lines +0.18 [-0.05,+0.37] | files -0.06 [-0.42,+0.28] | distance +0.30 [+0.04,+0.59] | 2.1 |
| swebench_pro | reference | files_read | 61 | 0.10 | lines +0.15 [-0.09,+0.35] | files +0.09 [-0.21,+0.43] | distance +0.20 [-0.19,+0.45] | 2.1 |
| swebench_pro | reference | cost_r0 | 61 | 0.21 | lines +0.47 [+0.25,+0.67]* | files -0.18 [-0.57,+0.17] | distance +0.23 [-0.05,+0.54] | 2.1 |
| deepswe | agent r0 | tool_calls | 50 | 0.27 | lines +0.04 [-0.26,+0.27] | files +0.41 [+0.11,+0.69]* | distance +0.14 [-0.13,+0.46] | 1.5 |
| deepswe | agent r0 | searches | 50 | 0.34 | lines +0.07 [-0.20,+0.30] | files +0.38 [+0.09,+0.68]* | distance +0.26 [-0.01,+0.52] | 1.5 |
| deepswe | agent r0 | files_read | 50 | 0.51 | lines -0.05 [-0.27,+0.14] | files +0.68 [+0.42,+0.92]* | distance +0.12 [-0.10,+0.36] | 1.5 |
| deepswe | agent r0 | cost_r0 | 50 | 0.28 | lines +0.19 [-0.15,+0.47] | files +0.35 [+0.03,+0.65] | distance +0.09 [-0.16,+0.41] | 1.5 |
| deepswe | reference | tool_calls | 50 | 0.22 | lines +0.07 [-0.16,+0.33] | files +0.35 [+0.02,+0.70] | distance +0.19 [-0.08,+0.47] | 1.2 |
| deepswe | reference | searches | 50 | 0.29 | lines +0.15 [-0.04,+0.41] | files +0.33 [+0.01,+0.71] | distance +0.25 [-0.01,+0.49] | 1.2 |
| deepswe | reference | files_read | 50 | 0.41 | lines +0.03 [-0.16,+0.29] | files +0.52 [+0.19,+0.85]* | distance +0.21 [-0.06,+0.45] | 1.2 |
| deepswe | reference | cost_r0 | 50 | 0.20 | lines +0.08 [-0.18,+0.42] | files +0.37 [+0.06,+0.69] | distance +0.09 [-0.15,+0.39] | 1.2 |

### model lines+units+meandist

| bench | side | outcome | n | R2 | term1 | term2 | term3 | max VIF |
|---|---|---|---|---|---|---|---|---|
| featurebench | agent r0 | tool_calls | 21 | 0.87 | lines +0.16 [-0.03,+0.35] | units +0.61 [+0.31,+0.82]* | distance +0.30 [+0.16,+0.52]* | 2.8 |
| featurebench | agent r0 | searches | 21 | 0.83 | lines +0.18 [-0.05,+0.40] | units +0.52 [+0.17,+0.79]* | distance +0.36 [+0.16,+0.62]* | 2.8 |
| featurebench | agent r0 | files_read | 21 | 0.83 | lines -0.08 [-0.33,+0.20] | units +0.67 [+0.30,+0.94]* | distance +0.42 [+0.20,+0.69]* | 2.8 |
| featurebench | agent r0 | cost_r0 | 21 | 0.91 | lines +0.59 [+0.34,+0.78]* | units +0.31 [+0.04,+0.57]* | distance +0.18 [+0.03,+0.41]* | 2.8 |
| featurebench | reference | tool_calls | 21 | 0.83 | lines +0.17 [-0.02,+0.48] | units +0.51 [+0.05,+0.79]* | distance +0.41 [+0.19,+0.68]* | 2.9 |
| featurebench | reference | searches | 21 | 0.81 | lines +0.19 [+0.00,+0.45] | units +0.45 [+0.02,+0.76] | distance +0.45 [+0.20,+0.73]* | 2.9 |
| featurebench | reference | files_read | 21 | 0.79 | lines -0.12 [-0.37,+0.25] | units +0.62 [+0.14,+0.98]* | distance +0.51 [+0.26,+0.80]* | 2.9 |
| featurebench | reference | cost_r0 | 21 | 0.88 | lines +0.59 [+0.39,+0.84]* | units +0.22 [-0.20,+0.47] | distance +0.29 [+0.08,+0.57]* | 2.9 |
| swebench_pro | agent r0 | tool_calls | 61 | 0.44 | lines +0.30 [+0.13,+0.44]* | units +0.50 [+0.31,+0.71]* | distance -0.02 [-0.21,+0.17] | 1.9 |
| swebench_pro | agent r0 | searches | 61 | 0.35 | lines +0.20 [+0.03,+0.39]* | units +0.44 [+0.18,+0.66]* | distance +0.06 [-0.13,+0.27] | 1.9 |
| swebench_pro | agent r0 | files_read | 61 | 0.42 | lines +0.25 [+0.04,+0.44]* | units +0.43 [+0.17,+0.71]* | distance +0.09 [-0.17,+0.33] | 1.9 |
| swebench_pro | agent r0 | cost_r0 | 61 | 0.68 | lines +0.65 [+0.43,+0.80]* | units +0.38 [+0.13,+0.65]* | distance -0.09 [-0.27,+0.08] | 1.9 |
| swebench_pro | reference | tool_calls | 61 | 0.08 | lines +0.12 [-0.11,+0.34] | units +0.12 [-0.19,+0.42] | distance +0.14 [-0.11,+0.37] | 1.7 |
| swebench_pro | reference | searches | 61 | 0.11 | lines +0.11 [-0.14,+0.33] | units +0.17 [-0.16,+0.47] | distance +0.16 [-0.10,+0.40] | 1.7 |
| swebench_pro | reference | files_read | 61 | 0.11 | lines +0.12 [-0.12,+0.35] | units +0.16 [-0.15,+0.46] | distance +0.17 [-0.13,+0.41] | 1.7 |
| swebench_pro | reference | cost_r0 | 61 | 0.20 | lines +0.45 [+0.21,+0.66]* | units -0.10 [-0.37,+0.21] | distance +0.16 [-0.10,+0.39] | 1.7 |
| deepswe | agent r0 | tool_calls | 50 | 0.37 | lines -0.00 [-0.26,+0.24] | units +0.55 [+0.28,+0.78]* | distance +0.12 [-0.13,+0.41] | 1.4 |
| deepswe | agent r0 | searches | 50 | 0.42 | lines +0.03 [-0.21,+0.25] | units +0.49 [+0.22,+0.78]* | distance +0.24 [-0.01,+0.48] | 1.4 |
| deepswe | agent r0 | files_read | 50 | 0.53 | lines -0.04 [-0.28,+0.20] | units +0.67 [+0.42,+0.93]* | distance +0.15 [-0.08,+0.38] | 1.4 |
| deepswe | agent r0 | cost_r0 | 50 | 0.38 | lines +0.14 [-0.18,+0.40] | units +0.51 [+0.29,+0.74]* | distance +0.06 [-0.18,+0.34] | 1.4 |
| deepswe | reference | tool_calls | 50 | 0.29 | lines +0.06 [-0.12,+0.34] | units +0.45 [+0.15,+0.73]* | distance +0.15 [-0.11,+0.42] | 1.2 |
| deepswe | reference | searches | 50 | 0.36 | lines +0.14 [-0.02,+0.39] | units +0.43 [+0.15,+0.74]* | distance +0.21 [-0.02,+0.45] | 1.2 |
| deepswe | reference | files_read | 50 | 0.43 | lines +0.05 [-0.12,+0.29] | units +0.55 [+0.30,+0.78]* | distance +0.19 [-0.06,+0.42] | 1.2 |
| deepswe | reference | cost_r0 | 50 | 0.27 | lines +0.07 [-0.14,+0.40] | units +0.48 [+0.20,+0.73]* | distance +0.04 [-0.20,+0.31] | 1.2 |

### model lines+files+importhops

| bench | side | outcome | n | R2 | term1 | term2 | term3 | max VIF |
|---|---|---|---|---|---|---|---|---|
| featurebench | agent r0 | tool_calls | 21 | 0.84 | lines +0.26 [+0.03,+0.59]* | files +0.68 [+0.24,+0.99]* | importdist +0.06 [-0.25,+0.43] | 3.8 |
| featurebench | agent r0 | searches | 21 | 0.83 | lines +0.24 [-0.03,+0.60] | files +0.66 [+0.20,+1.03]* | importdist +0.10 [-0.26,+0.49] | 3.8 |
| featurebench | agent r0 | files_read | 21 | 0.79 | lines +0.01 [-0.25,+0.35] | files +0.83 [+0.46,+1.15]* | importdist +0.07 [-0.15,+0.33] | 3.8 |
| featurebench | agent r0 | cost_r0 | 21 | 0.90 | lines +0.64 [+0.46,+0.86]* | files +0.38 [+0.07,+0.66]* | importdist +0.02 [-0.24,+0.36] | 3.8 |
| featurebench | reference | tool_calls | 21 | 0.81 | lines +0.37 [+0.17,+0.64]* | files +0.46 [+0.02,+0.71] | importdist +0.25 [+0.05,+0.56]* | 3.1 |
| featurebench | reference | searches | 21 | 0.81 | lines +0.37 [+0.12,+0.64]* | files +0.43 [+0.05,+0.73] | importdist +0.30 [+0.02,+0.58] | 3.1 |
| featurebench | reference | files_read | 21 | 0.71 | lines +0.09 [-0.14,+0.37] | files +0.63 [+0.27,+0.90]* | importdist +0.22 [+0.01,+0.45] | 3.1 |
| featurebench | reference | cost_r0 | 21 | 0.86 | lines +0.70 [+0.51,+0.88]* | files +0.21 [-0.09,+0.41] | importdist +0.18 [+0.03,+0.41]* | 3.1 |
| deepswe | agent r0 | tool_calls | 45 | 0.30 | lines +0.03 [-0.29,+0.27] | files +0.61 [+0.30,+0.86]* | importdist -0.18 [-0.42,+0.19] | 1.7 |
| deepswe | agent r0 | searches | 45 | 0.36 | lines +0.06 [-0.22,+0.29] | files +0.63 [+0.38,+0.86]* | importdist -0.13 [-0.37,+0.16] | 1.7 |
| deepswe | agent r0 | files_read | 45 | 0.59 | lines -0.07 [-0.24,+0.13] | files +0.89 [+0.63,+1.10]* | importdist -0.21 [-0.49,+0.17] | 1.7 |
| deepswe | agent r0 | cost_r0 | 45 | 0.31 | lines +0.20 [-0.18,+0.49] | files +0.54 [+0.22,+0.81]* | importdist -0.24 [-0.51,+0.14] | 1.7 |
| deepswe | reference | tool_calls | 45 | 0.22 | lines +0.03 [-0.22,+0.31] | files +0.47 [+0.03,+0.92] | importdist -0.02 [-0.41,+0.35] | 1.5 |
| deepswe | reference | searches | 45 | 0.29 | lines +0.12 [-0.10,+0.42] | files +0.49 [+0.03,+0.95] | importdist -0.01 [-0.38,+0.34] | 1.5 |
| deepswe | reference | files_read | 45 | 0.46 | lines +0.03 [-0.20,+0.29] | files +0.52 [+0.10,+0.90] | importdist +0.24 [-0.15,+0.54] | 1.5 |
| deepswe | reference | cost_r0 | 45 | 0.22 | lines +0.03 [-0.25,+0.38] | files +0.51 [+0.10,+0.91] | importdist -0.13 [-0.46,+0.23] | 1.5 |

(* = BH q < .05 within benchmark x side, bootstrap p)


## C3. Commonality / dominance (R2 units; bootstrap 95% CI)


### model lines+files+meandist

| bench | side | outcome | n | R2 | unique lines | unique files | unique distance | shared (all overlap) | dominance lines | dominance files | dominance distance |
|---|---|---|---|---|---|---|---|---|---|---|---|
| featurebench | agent r0 | tool_calls | 21 | 0.90 | 0.028 [0.001,0.090] | 0.155 [0.026,0.321] | 0.060 [0.008,0.157] | 0.657 | 0.237 [0.150,0.346] | 0.431 [0.344,0.529] | 0.231 [0.131,0.337] |
| featurebench | agent r0 | searches | 21 | 0.89 | 0.019 [0.000,0.074] | 0.158 [0.018,0.341] | 0.071 [0.015,0.171] | 0.646 | 0.218 [0.119,0.340] | 0.429 [0.325,0.546] | 0.248 [0.126,0.370] |
| featurebench | agent r0 | files_read | 21 | 0.90 | 0.001 [0.000,0.039] | 0.224 [0.047,0.422] | 0.104 [0.011,0.259] | 0.567 | 0.133 [0.060,0.270] | 0.465 [0.372,0.565] | 0.298 [0.157,0.417] |
| featurebench | agent r0 | cost_r0 | 21 | 0.92 | 0.213 [0.073,0.368] | 0.041 [0.000,0.126] | 0.022 [0.002,0.074] | 0.642 | 0.466 [0.350,0.583] | 0.310 [0.212,0.414] | 0.144 [0.055,0.264] |
| featurebench | reference | tool_calls | 21 | 0.89 | 0.032 [0.002,0.093] | 0.151 [0.020,0.307] | 0.120 [0.018,0.299] | 0.591 | 0.226 [0.128,0.351] | 0.400 [0.301,0.505] | 0.268 [0.134,0.414] |
| featurebench | reference | searches | 21 | 0.90 | 0.026 [0.001,0.079] | 0.153 [0.013,0.320] | 0.134 [0.027,0.308] | 0.585 | 0.213 [0.118,0.332] | 0.399 [0.302,0.512] | 0.286 [0.147,0.433] |
| featurebench | reference | files_read | 21 | 0.88 | 0.001 [0.000,0.040] | 0.218 [0.039,0.437] | 0.187 [0.027,0.406] | 0.470 | 0.111 [0.050,0.238] | 0.420 [0.316,0.553] | 0.345 [0.167,0.489] |
| featurebench | reference | cost_r0 | 21 | 0.90 | 0.213 [0.081,0.357] | 0.039 [0.000,0.122] | 0.058 [0.004,0.200] | 0.587 | 0.446 [0.303,0.575] | 0.283 [0.169,0.397] | 0.169 [0.060,0.330] |
| swebench_pro | agent r0 | tool_calls | 61 | 0.35 | 0.108 [0.034,0.223] | 0.038 [0.000,0.139] | 0.001 [0.000,0.040] | 0.202 | 0.158 [0.065,0.280] | 0.124 [0.033,0.250] | 0.067 [0.022,0.133] |
| swebench_pro | agent r0 | searches | 61 | 0.29 | 0.052 [0.003,0.166] | 0.039 [0.000,0.133] | 0.004 [0.000,0.048] | 0.193 | 0.091 [0.023,0.214] | 0.123 [0.026,0.252] | 0.074 [0.024,0.152] |
| swebench_pro | agent r0 | files_read | 61 | 0.39 | 0.065 [0.005,0.192] | 0.078 [0.004,0.222] | 0.000 [0.000,0.047] | 0.250 | 0.118 [0.032,0.251] | 0.188 [0.067,0.333] | 0.088 [0.033,0.166] |
| swebench_pro | agent r0 | cost_r0 | 61 | 0.64 | 0.392 [0.201,0.616] | 0.041 [0.000,0.151] | 0.004 [0.000,0.051] | 0.208 | 0.472 [0.316,0.644] | 0.128 [0.026,0.257] | 0.046 [0.011,0.114] |
| swebench_pro | reference | tool_calls | 61 | 0.08 | 0.033 [0.000,0.158] | 0.009 [0.000,0.119] | 0.045 [0.001,0.177] | -0.009 | 0.027 [0.001,0.143] | 0.009 [0.002,0.089] | 0.041 [0.003,0.147] |
| swebench_pro | reference | searches | 61 | 0.10 | 0.028 [0.000,0.120] | 0.002 [0.000,0.080] | 0.044 [0.001,0.145] | 0.022 | 0.025 [0.001,0.121] | 0.017 [0.003,0.108] | 0.053 [0.005,0.150] |
| swebench_pro | reference | files_read | 61 | 0.10 | 0.019 [0.000,0.111] | 0.003 [0.000,0.070] | 0.020 [0.000,0.098] | 0.058 | 0.023 [0.001,0.122] | 0.035 [0.002,0.169] | 0.042 [0.002,0.158] |
| swebench_pro | reference | cost_r0 | 61 | 0.21 | 0.195 [0.046,0.390] | 0.015 [0.000,0.129] | 0.025 [0.000,0.114] | -0.028 | 0.184 [0.046,0.370] | 0.009 [0.003,0.092] | 0.015 [0.002,0.086] |
| deepswe | agent r0 | tool_calls | 50 | 0.27 | 0.001 [0.000,0.064] | 0.112 [0.008,0.288] | 0.016 [0.000,0.151] | 0.140 | 0.036 [0.007,0.137] | 0.172 [0.038,0.339] | 0.060 [0.009,0.209] |
| deepswe | agent r0 | searches | 50 | 0.34 | 0.003 [0.000,0.067] | 0.093 [0.006,0.268] | 0.051 [0.001,0.203] | 0.194 | 0.050 [0.010,0.153] | 0.174 [0.041,0.359] | 0.117 [0.036,0.267] |
| deepswe | agent r0 | files_read | 50 | 0.51 | 0.002 [0.000,0.044] | 0.298 [0.120,0.483] | 0.012 [0.000,0.098] | 0.200 | 0.044 [0.011,0.128] | 0.386 [0.183,0.564] | 0.081 [0.018,0.197] |
| deepswe | agent r0 | cost_r0 | 50 | 0.28 | 0.026 [0.000,0.171] | 0.081 [0.002,0.260] | 0.006 [0.000,0.109] | 0.165 | 0.083 [0.016,0.255] | 0.150 [0.031,0.327] | 0.044 [0.005,0.182] |
| deepswe | reference | tool_calls | 50 | 0.22 | 0.004 [0.000,0.103] | 0.103 [0.002,0.354] | 0.032 [0.000,0.195] | 0.086 | 0.018 [0.002,0.123] | 0.143 [0.011,0.396] | 0.063 [0.008,0.226] |
| deepswe | reference | searches | 50 | 0.29 | 0.021 [0.000,0.153] | 0.091 [0.001,0.384] | 0.057 [0.001,0.211] | 0.122 | 0.046 [0.010,0.170] | 0.146 [0.012,0.456] | 0.099 [0.022,0.247] |
| deepswe | reference | files_read | 50 | 0.41 | 0.001 [0.000,0.081] | 0.229 [0.031,0.515] | 0.040 [0.000,0.181] | 0.137 | 0.020 [0.002,0.102] | 0.294 [0.062,0.583] | 0.093 [0.017,0.247] |
| deepswe | reference | cost_r0 | 50 | 0.20 | 0.006 [0.000,0.162] | 0.117 [0.004,0.349] | 0.007 [0.000,0.126] | 0.066 | 0.022 [0.002,0.191] | 0.148 [0.013,0.380] | 0.027 [0.003,0.155] |

### model lines+units+meandist

| bench | side | outcome | n | R2 | unique lines | unique units | unique distance | shared (all overlap) | dominance lines | dominance units | dominance distance |
|---|---|---|---|---|---|---|---|---|---|---|---|
| featurebench | agent r0 | tool_calls | 21 | 0.87 | 0.011 [0.000,0.050] | 0.130 [0.018,0.263] | 0.063 [0.013,0.178] | 0.671 | 0.228 [0.134,0.329] | 0.416 [0.303,0.517] | 0.231 [0.116,0.361] |
| featurebench | agent r0 | searches | 21 | 0.83 | 0.014 [0.000,0.052] | 0.095 [0.006,0.229] | 0.088 [0.015,0.240] | 0.635 | 0.214 [0.114,0.323] | 0.363 [0.248,0.488] | 0.255 [0.115,0.418] |
| featurebench | agent r0 | files_read | 21 | 0.83 | 0.003 [0.000,0.043] | 0.159 [0.017,0.364] | 0.119 [0.021,0.283] | 0.550 | 0.135 [0.061,0.262] | 0.391 [0.272,0.531] | 0.305 [0.146,0.470] |
| featurebench | agent r0 | cost_r0 | 21 | 0.91 | 0.151 [0.027,0.311] | 0.034 [0.001,0.092] | 0.023 [0.001,0.098] | 0.704 | 0.432 [0.324,0.536] | 0.338 [0.231,0.442] | 0.142 [0.052,0.262] |
| featurebench | reference | tool_calls | 21 | 0.83 | 0.011 [0.000,0.062] | 0.091 [0.001,0.239] | 0.132 [0.024,0.365] | 0.600 | 0.213 [0.120,0.325] | 0.349 [0.202,0.507] | 0.272 [0.110,0.471] |
| featurebench | reference | searches | 21 | 0.81 | 0.014 [0.000,0.052] | 0.069 [0.001,0.199] | 0.158 [0.027,0.388] | 0.573 | 0.205 [0.114,0.310] | 0.314 [0.179,0.471] | 0.295 [0.118,0.502] |
| featurebench | reference | files_read | 21 | 0.79 | 0.006 [0.000,0.056] | 0.132 [0.005,0.345] | 0.206 [0.044,0.440] | 0.447 | 0.114 [0.054,0.236] | 0.321 [0.177,0.506] | 0.355 [0.160,0.569] |
| featurebench | reference | cost_r0 | 21 | 0.88 | 0.137 [0.043,0.255] | 0.017 [0.000,0.078] | 0.066 [0.004,0.242] | 0.655 | 0.403 [0.287,0.517] | 0.304 [0.185,0.418] | 0.168 [0.055,0.340] |
| swebench_pro | agent r0 | tool_calls | 61 | 0.44 | 0.075 [0.012,0.175] | 0.133 [0.047,0.249] | 0.000 [0.000,0.026] | 0.235 | 0.141 [0.061,0.247] | 0.236 [0.127,0.348] | 0.066 [0.024,0.132] |
| swebench_pro | agent r0 | searches | 61 | 0.35 | 0.036 [0.001,0.130] | 0.101 [0.017,0.233] | 0.002 [0.000,0.037] | 0.212 | 0.083 [0.023,0.187] | 0.195 [0.073,0.339] | 0.074 [0.022,0.149] |
| swebench_pro | agent r0 | files_read | 61 | 0.42 | 0.055 [0.002,0.176] | 0.100 [0.015,0.241] | 0.005 [0.000,0.061] | 0.255 | 0.113 [0.031,0.242] | 0.211 [0.093,0.356] | 0.091 [0.032,0.184] |
| swebench_pro | agent r0 | cost_r0 | 61 | 0.68 | 0.353 [0.121,0.602] | 0.078 [0.009,0.215] | 0.005 [0.000,0.040] | 0.246 | 0.452 [0.276,0.635] | 0.184 [0.053,0.357] | 0.046 [0.012,0.113] |
| swebench_pro | reference | tool_calls | 61 | 0.08 | 0.013 [0.000,0.103] | 0.008 [0.000,0.093] | 0.013 [0.000,0.087] | 0.042 | 0.019 [0.000,0.114] | 0.031 [0.002,0.154] | 0.027 [0.001,0.118] |
| swebench_pro | reference | searches | 61 | 0.11 | 0.011 [0.000,0.096] | 0.018 [0.000,0.117] | 0.018 [0.000,0.098] | 0.065 | 0.018 [0.001,0.110] | 0.051 [0.002,0.191] | 0.042 [0.002,0.129] |
| swebench_pro | reference | files_read | 61 | 0.11 | 0.013 [0.000,0.112] | 0.016 [0.000,0.112] | 0.019 [0.000,0.110] | 0.065 | 0.020 [0.001,0.121] | 0.050 [0.002,0.199] | 0.043 [0.002,0.159] |
| swebench_pro | reference | cost_r0 | 61 | 0.20 | 0.179 [0.031,0.385] | 0.006 [0.000,0.087] | 0.016 [0.000,0.088] | -0.003 | 0.178 [0.041,0.383] | 0.009 [0.003,0.105] | 0.011 [0.001,0.082] |
| deepswe | agent r0 | tool_calls | 50 | 0.37 | 0.000 [0.000,0.061] | 0.216 [0.059,0.394] | 0.011 [0.000,0.127] | 0.145 | 0.036 [0.008,0.132] | 0.280 [0.103,0.444] | 0.057 [0.010,0.197] |
| deepswe | agent r0 | searches | 50 | 0.42 | 0.001 [0.000,0.050] | 0.173 [0.035,0.374] | 0.045 [0.000,0.178] | 0.203 | 0.049 [0.010,0.145] | 0.259 [0.090,0.462] | 0.113 [0.033,0.252] |
| deepswe | agent r0 | files_read | 50 | 0.53 | 0.001 [0.000,0.057] | 0.319 [0.137,0.488] | 0.018 [0.000,0.119] | 0.195 | 0.044 [0.011,0.135] | 0.405 [0.196,0.565] | 0.084 [0.018,0.206] |
| deepswe | agent r0 | cost_r0 | 50 | 0.38 | 0.015 [0.000,0.122] | 0.185 [0.061,0.359] | 0.003 [0.000,0.085] | 0.180 | 0.077 [0.015,0.230] | 0.263 [0.125,0.426] | 0.042 [0.006,0.166] |
| deepswe | reference | tool_calls | 50 | 0.29 | 0.003 [0.000,0.109] | 0.170 [0.019,0.395] | 0.018 [0.000,0.155] | 0.100 | 0.018 [0.002,0.141] | 0.217 [0.045,0.442] | 0.056 [0.009,0.202] |
| deepswe | reference | searches | 50 | 0.36 | 0.019 [0.000,0.142] | 0.155 [0.018,0.420] | 0.039 [0.000,0.168] | 0.142 | 0.045 [0.011,0.164] | 0.220 [0.050,0.496] | 0.090 [0.024,0.227] |
| deepswe | reference | files_read | 50 | 0.43 | 0.002 [0.000,0.079] | 0.253 [0.077,0.465] | 0.031 [0.000,0.156] | 0.145 | 0.021 [0.003,0.103] | 0.322 [0.123,0.536] | 0.088 [0.014,0.236] |
| deepswe | reference | cost_r0 | 50 | 0.27 | 0.005 [0.000,0.152] | 0.195 [0.033,0.400] | 0.001 [0.000,0.084] | 0.073 | 0.021 [0.002,0.182] | 0.230 [0.049,0.419] | 0.024 [0.004,0.128] |

### model lines+files+importhops

| bench | side | outcome | n | R2 | unique lines | unique files | unique importdist | shared (all overlap) | dominance lines | dominance files | dominance importdist |
|---|---|---|---|---|---|---|---|---|---|---|---|
| featurebench | agent r0 | tool_calls | 21 | 0.84 | 0.034 [0.001,0.146] | 0.119 [0.011,0.245] | 0.002 [0.000,0.083] | 0.686 | 0.250 [0.150,0.372] | 0.422 [0.324,0.525] | 0.169 [0.094,0.279] |
| featurebench | agent r0 | searches | 21 | 0.83 | 0.028 [0.000,0.151] | 0.113 [0.008,0.241] | 0.004 [0.000,0.120] | 0.681 | 0.230 [0.129,0.370] | 0.415 [0.323,0.512] | 0.182 [0.108,0.309] |
| featurebench | agent r0 | files_read | 21 | 0.79 | 0.000 [0.000,0.054] | 0.181 [0.037,0.332] | 0.002 [0.000,0.054] | 0.611 | 0.141 [0.068,0.283] | 0.452 [0.328,0.583] | 0.201 [0.101,0.308] |
| featurebench | agent r0 | cost_r0 | 21 | 0.90 | 0.205 [0.070,0.391] | 0.037 [0.001,0.087] | 0.000 [0.000,0.052] | 0.654 | 0.476 [0.354,0.607] | 0.322 [0.237,0.405] | 0.098 [0.035,0.198] |
| featurebench | reference | tool_calls | 21 | 0.81 | 0.069 [0.014,0.170] | 0.068 [0.001,0.220] | 0.033 [0.001,0.129] | 0.637 | 0.261 [0.153,0.384] | 0.374 [0.251,0.511] | 0.172 [0.073,0.296] |
| featurebench | reference | searches | 21 | 0.81 | 0.068 [0.008,0.173] | 0.059 [0.001,0.212] | 0.048 [0.001,0.172] | 0.637 | 0.249 [0.138,0.381] | 0.367 [0.258,0.499] | 0.197 [0.099,0.310] |
| featurebench | reference | files_read | 21 | 0.71 | 0.004 [0.000,0.059] | 0.129 [0.015,0.344] | 0.025 [0.000,0.101] | 0.555 | 0.130 [0.055,0.262] | 0.392 [0.248,0.581] | 0.192 [0.079,0.318] |
| featurebench | reference | cost_r0 | 21 | 0.86 | 0.249 [0.103,0.401] | 0.015 [0.000,0.069] | 0.018 [0.001,0.071] | 0.575 | 0.483 [0.320,0.614] | 0.290 [0.183,0.399] | 0.084 [0.027,0.192] |
| deepswe | agent r0 | tool_calls | 45 | 0.30 | 0.000 [0.000,0.069] | 0.221 [0.040,0.397] | 0.022 [0.000,0.124] | 0.054 | 0.032 [0.005,0.124] | 0.244 [0.078,0.407] | 0.021 [0.006,0.110] |
| deepswe | agent r0 | searches | 45 | 0.36 | 0.003 [0.000,0.065] | 0.237 [0.074,0.410] | 0.012 [0.000,0.089] | 0.111 | 0.049 [0.007,0.156] | 0.285 [0.135,0.444] | 0.028 [0.006,0.116] |
| deepswe | agent r0 | files_read | 45 | 0.59 | 0.004 [0.000,0.036] | 0.473 [0.187,0.664] | 0.028 [0.000,0.178] | 0.086 | 0.041 [0.008,0.123] | 0.507 [0.314,0.656] | 0.042 [0.017,0.204] |
| deepswe | agent r0 | cost_r0 | 45 | 0.31 | 0.028 [0.000,0.183] | 0.173 [0.024,0.361] | 0.040 [0.000,0.173] | 0.074 | 0.080 [0.012,0.253] | 0.210 [0.049,0.397] | 0.025 [0.010,0.126] |
| deepswe | reference | tool_calls | 45 | 0.22 | 0.001 [0.000,0.094] | 0.146 [0.002,0.483] | 0.000 [0.000,0.124] | 0.073 | 0.014 [0.002,0.119] | 0.182 [0.021,0.470] | 0.023 [0.004,0.131] |
| deepswe | reference | searches | 45 | 0.29 | 0.014 [0.000,0.150] | 0.159 [0.002,0.538] | 0.000 [0.000,0.103] | 0.115 | 0.044 [0.009,0.177] | 0.216 [0.025,0.553] | 0.028 [0.003,0.113] |
| deepswe | reference | files_read | 45 | 0.46 | 0.001 [0.000,0.077] | 0.174 [0.009,0.528] | 0.040 [0.000,0.190] | 0.240 | 0.018 [0.002,0.088] | 0.294 [0.055,0.584] | 0.143 [0.010,0.333] |
| deepswe | reference | cost_r0 | 45 | 0.22 | 0.001 [0.000,0.127] | 0.170 [0.008,0.454] | 0.012 [0.000,0.141] | 0.036 | 0.017 [0.002,0.181] | 0.188 [0.023,0.442] | 0.014 [0.003,0.097] |

## D. Mediation (observational; standardised; covariates: log lines + the other location measure; bootstrap 5000)


### side agent r0, outcome cost_r0

| bench | X | mediator | n | total c [CI] | a | b | indirect ab [CI] | q | prop. mediated [CI] |
|---|---|---|---|---|---|---|---|---|---|
| featurebench | files (number) | searches (log) | 21 | +0.30 [+0.01,+0.51] | 0.59 | 0.63 | +0.371 [+0.124,+0.576] | 0.036* | 1.24 [0.09,4.64] |
| featurebench | files (number) | files read pre-edit (log) | 21 | +0.30 [+0.02,+0.51] | 0.43 | 0.06 | +0.026 [-0.017,+0.174] | 0.532 | 0.09 [-0.11,1.65] |
| featurebench | files (number) | share of calls pre-edit | 21 | +0.30 [+0.01,+0.51] | -0.22 | 0.05 | -0.012 [-0.079,+0.062] | 0.952 | -0.04 [-0.38,0.36] |
| featurebench | files (number) | late discoveries (qual) | 21 | +0.30 [+0.01,+0.51] | 0.63 | -0.05 | -0.034 [-0.201,+0.134] | 0.952 | -0.11 [-1.22,0.98] |
| featurebench | files (number) | edit file-switch rate | 21 | +0.30 [+0.00,+0.50] | 1.06 | -0.26 | -0.277 [-0.652,+0.080] | 0.399 | -0.93 [-6.68,1.74] |
| featurebench | files (number) | re-read share | 21 | +0.30 [+0.01,+0.50] | 0.72 | -0.01 | -0.005 [-0.156,+0.146] | 0.952 | -0.02 [-1.02,0.75] |
| featurebench | files (number) | ALL six jointly | 21 | +0.30 [-0.01,+0.51] |  |  | +0.189 [-1.084,+1.149] | 0.952 | 0.63 [-7.71,6.64] |
| featurebench | mean dir distance | searches (log) | 21 | +0.18 [+0.05,+0.39] | 0.32 | 0.63 | +0.202 [+0.068,+0.372] | 0.017* | 1.13 [0.31,3.26] |
| featurebench | mean dir distance | files read pre-edit (log) | 21 | +0.18 [+0.05,+0.39] | -0.07 | 0.06 | -0.004 [-0.113,+0.042] | 0.952 | -0.02 [-0.63,0.28] |
| featurebench | mean dir distance | share of calls pre-edit | 21 | +0.18 [+0.05,+0.39] | -0.27 | 0.05 | -0.014 [-0.098,+0.068] | 0.952 | -0.08 [-0.63,0.45] |
| featurebench | mean dir distance | late discoveries (qual) | 21 | +0.18 [+0.05,+0.39] | 0.35 | -0.05 | -0.019 [-0.138,+0.095] | 0.952 | -0.11 [-1.11,0.66] |
| featurebench | mean dir distance | edit file-switch rate | 21 | +0.18 [+0.05,+0.39] | -0.39 | -0.26 | +0.103 [-0.046,+0.204] | 0.436 | 0.58 [-0.29,1.69] |
| featurebench | mean dir distance | re-read share | 21 | +0.18 [+0.06,+0.39] | -0.07 | -0.01 | +0.000 [-0.042,+0.084] | 0.952 | 0.00 [-0.22,0.58] |
| featurebench | mean dir distance | ALL six jointly | 21 | +0.18 [+0.05,+0.39] |  |  | +0.181 [-0.256,+0.588] | 0.532 | 1.01 [-1.42,3.89] |
| swebench_pro | files (number) | searches (log) | 61 | +0.33 [-0.04,+0.63] | 0.32 | 0.49 | +0.155 [-0.029,+0.302] | 0.444 | 0.48 [-0.17,1.30] |
| swebench_pro | files (number) | files read pre-edit (log) | 61 | +0.33 [-0.01,+0.63] | 0.39 | 0.39 | +0.150 [-0.002,+0.361] | 0.430 | 0.46 [-0.29,2.18] |
| swebench_pro | files (number) | share of calls pre-edit | 61 | +0.33 [-0.03,+0.64] | -0.13 | -0.16 | +0.021 [-0.050,+0.100] | 0.759 | 0.06 [-0.41,0.73] |
| swebench_pro | files (number) | late discoveries (qual) | 61 | +0.33 [-0.03,+0.64] | 0.32 | 0.25 | +0.080 [-0.028,+0.244] | 0.592 | 0.24 [-0.29,1.73] |
| swebench_pro | files (number) | edit file-switch rate | 61 | +0.33 [-0.02,+0.64] | 0.44 | 0.02 | +0.009 [-0.117,+0.119] | 0.889 | 0.03 [-0.49,1.01] |
| swebench_pro | files (number) | re-read share | 61 | +0.33 [-0.04,+0.64] | 0.17 | 0.19 | +0.032 [-0.064,+0.137] | 0.759 | 0.10 [-0.52,1.29] |
| swebench_pro | files (number) | ALL six jointly | 61 | +0.33 [-0.03,+0.64] |  |  | +0.191 [-0.020,+0.381] | 0.430 | 0.59 [-0.53,2.32] |
| swebench_pro | mean dir distance | searches (log) | 61 | -0.10 [-0.42,+0.16] | 0.09 | 0.49 | +0.046 [-0.079,+0.170] | 0.759 | -0.47 [-7.31,7.01] |
| swebench_pro | mean dir distance | files read pre-edit (log) | 61 | -0.10 [-0.41,+0.15] | 0.10 | 0.39 | +0.038 [-0.145,+0.169] | 0.787 | -0.38 [-6.33,7.26] |
| swebench_pro | mean dir distance | share of calls pre-edit | 61 | -0.10 [-0.42,+0.15] | 0.17 | -0.16 | -0.028 [-0.109,+0.030] | 0.759 | 0.28 [-3.03,3.64] |
| swebench_pro | mean dir distance | late discoveries (qual) | 61 | -0.10 [-0.42,+0.17] | 0.07 | 0.25 | +0.017 [-0.106,+0.126] | 0.884 | -0.17 [-3.61,4.48] |
| swebench_pro | mean dir distance | edit file-switch rate | 61 | -0.10 [-0.41,+0.15] | 0.19 | 0.02 | +0.004 [-0.053,+0.074] | 0.889 | -0.04 [-2.02,1.90] |
| swebench_pro | mean dir distance | re-read share | 61 | -0.10 [-0.41,+0.16] | -0.14 | 0.19 | -0.026 [-0.125,+0.062] | 0.759 | 0.26 [-2.99,3.60] |
| swebench_pro | mean dir distance | ALL six jointly | 61 | -0.10 [-0.41,+0.15] |  |  | -0.003 [-0.213,+0.156] | 0.973 | 0.03 [-4.90,5.09] |
| deepswe | files (number) | searches (log) | 50 | +0.35 [+0.02,+0.76] | 0.38 | 0.79 | +0.297 [+0.068,+0.615] | 0.067 | 0.85 [0.30,2.47] |
| deepswe | files (number) | files read pre-edit (log) | 50 | +0.35 [+0.02,+0.76] | 0.71 | 0.51 | +0.361 [+0.062,+0.654] | 0.099 | 1.03 [-0.08,6.11] |
| deepswe | files (number) | share of calls pre-edit | 50 | +0.35 [+0.02,+0.75] | -0.01 | -0.15 | +0.001 [-0.098,+0.099] | 0.983 | 0.00 [-0.34,0.34] |
| deepswe | files (number) | late discoveries (qual) | 50 | +0.35 [+0.02,+0.76] | 0.23 | 0.49 | +0.110 [-0.064,+0.279] | 0.515 | 0.31 [-0.52,1.06] |
| deepswe | files (number) | edit file-switch rate | 50 | +0.35 [+0.02,+0.75] | 0.54 | -0.09 | -0.049 [-0.316,+0.119] | 0.839 | -0.14 [-2.25,0.58] |
| deepswe | files (number) | re-read share | 50 | +0.35 [+0.02,+0.74] | -0.05 | 0.08 | -0.004 [-0.049,+0.056] | 0.983 | -0.01 [-0.29,0.29] |
| deepswe | files (number) | ALL six jointly | 50 | +0.35 [+0.02,+0.76] |  |  | +0.455 [+0.130,+0.820] | 0.067 | 1.29 [0.40,4.76] |
| deepswe | mean dir distance | searches (log) | 50 | +0.09 [-0.17,+0.37] | 0.26 | 0.79 | +0.203 [-0.017,+0.437] | 0.179 | 2.24 [-12.13,13.60] |
| deepswe | mean dir distance | files read pre-edit (log) | 50 | +0.09 [-0.17,+0.35] | 0.14 | 0.51 | +0.069 [-0.038,+0.259] | 0.534 | 0.77 [-3.69,5.31] |
| deepswe | mean dir distance | share of calls pre-edit | 50 | +0.09 [-0.16,+0.36] | -0.31 | -0.15 | +0.046 [-0.075,+0.188] | 0.839 | 0.51 [-6.37,7.10] |
| deepswe | mean dir distance | late discoveries (qual) | 50 | +0.09 [-0.18,+0.36] | 0.09 | 0.49 | +0.044 [-0.132,+0.223] | 0.839 | 0.49 [-4.60,5.11] |
| deepswe | mean dir distance | edit file-switch rate | 50 | +0.09 [-0.16,+0.36] | 0.03 | -0.09 | -0.003 [-0.052,+0.087] | 0.983 | -0.03 [-2.21,2.01] |
| deepswe | mean dir distance | re-read share | 50 | +0.09 [-0.17,+0.37] | -0.27 | 0.08 | -0.021 [-0.092,+0.070] | 0.839 | -0.23 [-2.98,2.80] |
| deepswe | mean dir distance | ALL six jointly | 50 | +0.09 [-0.17,+0.37] |  |  | +0.300 [+0.015,+0.580] | 0.132 | 3.31 [-20.57,22.43] |

### side agent r0, outcome tool_calls

| bench | X | mediator | n | total c [CI] | a | b | indirect ab [CI] | q | prop. mediated [CI] |
|---|---|---|---|---|---|---|---|---|---|
| featurebench | files (number) | searches (log) | 21 | +0.58 [+0.35,+0.83] | 0.59 | 0.82 | +0.484 [+0.218,+0.771] | 0.022* | 0.83 [0.46,1.15] |
| featurebench | files (number) | files read pre-edit (log) | 21 | +0.58 [+0.36,+0.83] | 0.43 | 0.10 | +0.041 [-0.029,+0.219] | 0.532 | 0.07 [-0.05,0.40] |
| featurebench | files (number) | share of calls pre-edit | 21 | +0.58 [+0.35,+0.83] | -0.22 | 0.04 | -0.008 [-0.099,+0.070] | 0.952 | -0.01 [-0.17,0.13] |
| featurebench | files (number) | late discoveries (qual) | 21 | +0.58 [+0.37,+0.83] | 0.63 | 0.01 | +0.004 [-0.190,+0.187] | 0.952 | 0.01 [-0.34,0.34] |
| featurebench | files (number) | edit file-switch rate | 21 | +0.58 [+0.37,+0.84] | 1.06 | -0.33 | -0.346 [-0.639,-0.040] | 0.179 | -0.59 [-1.47,-0.06] |
| featurebench | files (number) | re-read share | 21 | +0.58 [+0.36,+0.83] | 0.72 | 0.04 | +0.032 [-0.115,+0.210] | 0.952 | 0.06 [-0.19,0.40] |
| featurebench | files (number) | ALL six jointly | 21 | +0.58 [+0.36,+0.82] |  |  | +0.407 [-0.526,+1.360] | 0.532 | 0.70 [-1.03,2.26] |
| featurebench | mean dir distance | searches (log) | 21 | +0.29 [+0.16,+0.46] | 0.32 | 0.82 | +0.264 [+0.129,+0.505] | 0.017* | 0.90 [0.48,1.61] |
| featurebench | mean dir distance | files read pre-edit (log) | 21 | +0.29 [+0.16,+0.46] | -0.07 | 0.10 | -0.006 [-0.151,+0.054] | 0.952 | -0.02 [-0.58,0.20] |
| featurebench | mean dir distance | share of calls pre-edit | 21 | +0.29 [+0.16,+0.46] | -0.27 | 0.04 | -0.010 [-0.126,+0.080] | 0.952 | -0.03 [-0.44,0.30] |
| featurebench | mean dir distance | late discoveries (qual) | 21 | +0.29 [+0.17,+0.46] | 0.35 | 0.01 | +0.003 [-0.158,+0.116] | 0.952 | 0.01 [-0.56,0.38] |
| featurebench | mean dir distance | edit file-switch rate | 21 | +0.29 [+0.16,+0.46] | -0.39 | -0.33 | +0.129 [-0.002,+0.256] | 0.246 | 0.44 [-0.01,0.84] |
| featurebench | mean dir distance | re-read share | 21 | +0.29 [+0.17,+0.46] | -0.07 | 0.04 | -0.003 [-0.054,+0.085] | 0.952 | -0.01 [-0.20,0.30] |
| featurebench | mean dir distance | ALL six jointly | 21 | +0.29 [+0.16,+0.47] |  |  | +0.266 [-0.057,+0.637] | 0.283 | 0.90 [-0.21,2.21] |
| swebench_pro | files (number) | searches (log) | 61 | +0.32 [-0.02,+0.64] | 0.32 | 0.78 | +0.248 [-0.024,+0.499] | 0.430 | 0.79 [-0.03,1.68] |
| swebench_pro | files (number) | files read pre-edit (log) | 61 | +0.32 [-0.02,+0.65] | 0.39 | 0.50 | +0.192 [-0.008,+0.463] | 0.430 | 0.61 [-0.64,3.25] |
| swebench_pro | files (number) | share of calls pre-edit | 61 | +0.32 [-0.02,+0.63] | -0.13 | -0.29 | +0.037 [-0.094,+0.160] | 0.759 | 0.12 [-0.74,0.85] |
| swebench_pro | files (number) | late discoveries (qual) | 61 | +0.32 [-0.04,+0.63] | 0.32 | 0.46 | +0.150 [-0.061,+0.434] | 0.592 | 0.48 [-0.78,2.44] |
| swebench_pro | files (number) | edit file-switch rate | 61 | +0.32 [-0.02,+0.64] | 0.44 | 0.12 | +0.054 [-0.069,+0.196] | 0.759 | 0.17 [-0.59,1.21] |
| swebench_pro | files (number) | re-read share | 61 | +0.32 [-0.03,+0.63] | 0.17 | 0.30 | +0.051 [-0.096,+0.206] | 0.759 | 0.16 [-0.68,1.75] |
| swebench_pro | files (number) | ALL six jointly | 61 | +0.32 [-0.02,+0.65] |  |  | +0.317 [+0.006,+0.627] | 0.430 | 1.01 [0.24,2.42] |
| swebench_pro | mean dir distance | searches (log) | 61 | +0.06 [-0.23,+0.29] | 0.09 | 0.78 | +0.073 [-0.139,+0.285] | 0.759 | 1.31 [-5.18,6.56] |
| swebench_pro | mean dir distance | files read pre-edit (log) | 61 | +0.06 [-0.22,+0.30] | 0.10 | 0.50 | +0.048 [-0.197,+0.238] | 0.787 | 0.86 [-7.19,8.31] |
| swebench_pro | mean dir distance | share of calls pre-edit | 61 | +0.06 [-0.23,+0.30] | 0.17 | -0.29 | -0.049 [-0.176,+0.050] | 0.759 | -0.87 [-7.52,7.34] |
| swebench_pro | mean dir distance | late discoveries (qual) | 61 | +0.06 [-0.24,+0.30] | 0.07 | 0.46 | +0.031 [-0.189,+0.220] | 0.884 | 0.56 [-6.94,6.19] |
| swebench_pro | mean dir distance | edit file-switch rate | 61 | +0.06 [-0.23,+0.29] | 0.19 | 0.12 | +0.024 [-0.043,+0.120] | 0.759 | 0.42 [-2.88,4.02] |
| swebench_pro | mean dir distance | re-read share | 61 | +0.06 [-0.23,+0.30] | -0.14 | 0.30 | -0.040 [-0.187,+0.090] | 0.759 | -0.72 [-6.41,6.21] |
| swebench_pro | mean dir distance | ALL six jointly | 61 | +0.06 [-0.24,+0.31] |  |  | +0.023 [-0.257,+0.242] | 0.889 | 0.42 [-5.63,5.64] |
| deepswe | files (number) | searches (log) | 50 | +0.41 [+0.10,+0.79] | 0.38 | 0.91 | +0.344 [+0.087,+0.674] | 0.073 | 0.83 [0.48,1.43] |
| deepswe | files (number) | files read pre-edit (log) | 50 | +0.41 [+0.08,+0.78] | 0.71 | 0.55 | +0.388 [+0.076,+0.669] | 0.099 | 0.94 [0.08,3.75] |
| deepswe | files (number) | share of calls pre-edit | 50 | +0.41 [+0.08,+0.81] | -0.01 | -0.17 | +0.001 [-0.098,+0.104] | 0.983 | 0.00 [-0.24,0.26] |
| deepswe | files (number) | late discoveries (qual) | 50 | +0.41 [+0.09,+0.81] | 0.23 | 0.47 | +0.107 [-0.063,+0.280] | 0.515 | 0.26 [-0.28,0.69] |
| deepswe | files (number) | edit file-switch rate | 50 | +0.41 [+0.09,+0.81] | 0.54 | -0.08 | -0.042 [-0.320,+0.138] | 0.839 | -0.10 [-1.70,0.41] |
| deepswe | files (number) | re-read share | 50 | +0.41 [+0.08,+0.79] | -0.05 | 0.14 | -0.006 [-0.062,+0.067] | 0.983 | -0.02 [-0.25,0.19] |
| deepswe | files (number) | ALL six jointly | 50 | +0.41 [+0.09,+0.80] |  |  | +0.481 [+0.160,+0.855] | 0.067 | 1.16 [0.70,2.55] |
| deepswe | mean dir distance | searches (log) | 50 | +0.14 [-0.12,+0.45] | 0.26 | 0.91 | +0.235 [-0.013,+0.496] | 0.179 | 1.64 [-6.13,9.01] |
| deepswe | mean dir distance | files read pre-edit (log) | 50 | +0.14 [-0.12,+0.45] | 0.14 | 0.55 | +0.075 [-0.038,+0.288] | 0.534 | 0.52 [-2.12,3.28] |
| deepswe | mean dir distance | share of calls pre-edit | 50 | +0.14 [-0.12,+0.45] | -0.31 | -0.17 | +0.051 [-0.067,+0.188] | 0.809 | 0.36 [-4.93,5.52] |
| deepswe | mean dir distance | late discoveries (qual) | 50 | +0.14 [-0.13,+0.45] | 0.09 | 0.47 | +0.043 [-0.120,+0.226] | 0.839 | 0.30 [-3.07,4.07] |
| deepswe | mean dir distance | edit file-switch rate | 50 | +0.14 [-0.12,+0.46] | 0.03 | -0.08 | -0.002 [-0.056,+0.086] | 0.983 | -0.02 [-1.52,1.42] |
| deepswe | mean dir distance | re-read share | 50 | +0.14 [-0.12,+0.46] | -0.27 | 0.14 | -0.037 [-0.115,+0.038] | 0.606 | -0.26 [-2.09,1.60] |
| deepswe | mean dir distance | ALL six jointly | 50 | +0.14 [-0.13,+0.46] |  |  | +0.328 [+0.057,+0.615] | 0.099 | 2.30 [-12.35,14.38] |

### side reference, outcome cost_r0

| bench | X | mediator | n | total c [CI] | a | b | indirect ab [CI] | q | prop. mediated [CI] |
|---|---|---|---|---|---|---|---|---|---|
| featurebench | files (number) | searches (log) | 21 | +0.27 [-0.05,+0.47] | 0.54 | 0.68 | +0.363 [+0.095,+0.662] | 0.042* | 1.34 [-3.16,6.94] |
| featurebench | files (number) | files read pre-edit (log) | 21 | +0.27 [-0.05,+0.48] | 0.33 | 0.10 | +0.032 [-0.009,+0.184] | 0.707 | 0.12 [-0.57,2.12] |
| featurebench | files (number) | share of calls pre-edit | 21 | +0.27 [-0.06,+0.47] | -0.22 | 0.10 | -0.021 [-0.106,+0.047] | 0.837 | -0.08 [-1.07,0.60] |
| featurebench | files (number) | late discoveries (qual) | 21 | +0.27 [-0.06,+0.48] | 0.50 | 0.13 | +0.062 [-0.127,+0.263] | 0.839 | 0.23 [-0.91,2.18] |
| featurebench | files (number) | edit file-switch rate | 21 | +0.27 [-0.04,+0.48] | 0.70 | 0.20 | +0.141 [-0.240,+0.307] | 0.934 | 0.52 [-1.65,2.18] |
| featurebench | files (number) | re-read share | 21 | +0.27 [-0.06,+0.47] | 0.62 | 0.00 | +0.002 [-0.118,+0.106] | 0.997 | 0.01 [-0.76,0.59] |
| featurebench | files (number) | ALL six jointly | 21 | +0.27 [-0.05,+0.47] |  |  | +0.356 [-0.834,+0.808] | 0.726 | 1.31 [-6.06,6.82] |
| featurebench | mean dir distance | searches (log) | 21 | +0.27 [+0.08,+0.53] | 0.41 | 0.68 | +0.278 [+0.061,+0.597] | 0.042* | 1.03 [0.28,2.68] |
| featurebench | mean dir distance | files read pre-edit (log) | 21 | +0.27 [+0.08,+0.52] | 0.00 | 0.10 | +0.000 [-0.104,+0.060] | 0.997 | 0.00 [-0.42,0.23] |
| featurebench | mean dir distance | share of calls pre-edit | 21 | +0.27 [+0.08,+0.55] | -0.29 | 0.10 | -0.028 [-0.152,+0.038] | 0.837 | -0.10 [-0.91,0.13] |
| featurebench | mean dir distance | late discoveries (qual) | 21 | +0.27 [+0.08,+0.54] | 0.48 | 0.13 | +0.060 [-0.109,+0.303] | 0.837 | 0.22 [-0.56,1.14] |
| featurebench | mean dir distance | edit file-switch rate | 21 | +0.27 [+0.08,+0.55] | -0.10 | 0.20 | -0.020 [-0.063,+0.220] | 0.837 | -0.07 [-0.34,1.12] |
| featurebench | mean dir distance | re-read share | 21 | +0.27 [+0.08,+0.54] | 0.01 | 0.00 | +0.000 [-0.068,+0.054] | 0.997 | 0.00 [-0.23,0.31] |
| featurebench | mean dir distance | ALL six jointly | 21 | +0.27 [+0.08,+0.54] |  |  | +0.194 [-0.287,+0.761] | 0.709 | 0.72 [-1.37,3.33] |
| swebench_pro | files (number) | searches (log) | 61 | -0.18 [-0.54,+0.17] | -0.06 | 0.69 | -0.040 [-0.286,+0.202] | 0.895 | 0.22 [-3.59,3.76] |
| swebench_pro | files (number) | files read pre-edit (log) | 61 | -0.18 [-0.54,+0.17] | 0.02 | 0.63 | +0.011 [-0.177,+0.278] | 0.895 | -0.06 [-5.92,5.78] |
| swebench_pro | files (number) | share of calls pre-edit | 61 | -0.18 [-0.55,+0.16] | 0.10 | -0.39 | -0.038 [-0.221,+0.096] | 0.895 | 0.21 [-2.59,2.82] |
| swebench_pro | files (number) | late discoveries (qual) | 61 | -0.18 [-0.55,+0.17] | 0.11 | 0.48 | +0.052 [-0.136,+0.254] | 0.895 | -0.29 [-5.94,5.85] |
| swebench_pro | files (number) | edit file-switch rate | 61 | -0.18 [-0.55,+0.18] | 0.17 | 0.48 | +0.080 [-0.063,+0.259] | 0.771 | -0.44 [-7.23,6.53] |
| swebench_pro | files (number) | re-read share | 61 | -0.18 [-0.54,+0.17] | 0.00 | 0.33 | +0.000 [-0.125,+0.220] | 0.895 | -0.00 [-3.42,3.76] |
| swebench_pro | files (number) | ALL six jointly | 61 | -0.18 [-0.55,+0.16] |  |  | -0.030 [-0.316,+0.280] | 0.895 | 0.16 [-5.48,6.78] |
| swebench_pro | mean dir distance | searches (log) | 61 | +0.23 [-0.05,+0.57] | 0.30 | 0.69 | +0.205 [+0.022,+0.433] | 0.437 | 0.91 [-0.90,3.34] |
| swebench_pro | mean dir distance | files read pre-edit (log) | 61 | +0.23 [-0.06,+0.57] | 0.29 | 0.63 | +0.183 [-0.091,+0.350] | 0.505 | 0.81 [-1.29,3.73] |
| swebench_pro | mean dir distance | share of calls pre-edit | 61 | +0.23 [-0.06,+0.57] | -0.04 | -0.39 | +0.014 [-0.087,+0.207] | 0.895 | 0.06 [-1.37,1.58] |
| swebench_pro | mean dir distance | late discoveries (qual) | 61 | +0.23 [-0.07,+0.56] | 0.05 | 0.48 | +0.026 [-0.124,+0.228] | 0.895 | 0.11 [-2.22,1.95] |
| swebench_pro | mean dir distance | edit file-switch rate | 61 | +0.23 [-0.07,+0.57] | 0.27 | 0.48 | +0.129 [-0.044,+0.327] | 0.505 | 0.57 [-1.31,3.40] |
| swebench_pro | mean dir distance | re-read share | 61 | +0.23 [-0.05,+0.57] | -0.12 | 0.33 | -0.040 [-0.305,+0.057] | 0.895 | -0.18 [-2.78,2.38] |
| swebench_pro | mean dir distance | ALL six jointly | 61 | +0.23 [-0.06,+0.56] |  |  | +0.244 [-0.015,+0.501] | 0.448 | 1.08 [-0.88,3.84] |
| deepswe | files (number) | searches (log) | 50 | +0.37 [+0.05,+0.80] | 0.33 | 0.83 | +0.273 [+0.009,+0.627] | 0.164 | 0.73 [0.08,1.53] |
| deepswe | files (number) | files read pre-edit (log) | 50 | +0.37 [+0.04,+0.81] | 0.53 | 0.50 | +0.269 [+0.000,+0.494] | 0.164 | 0.72 [-0.07,3.35] |
| deepswe | files (number) | share of calls pre-edit | 50 | +0.37 [+0.04,+0.78] | -0.20 | -0.14 | +0.027 [-0.063,+0.161] | 0.758 | 0.07 [-0.35,0.47] |
| deepswe | files (number) | late discoveries (qual) | 50 | +0.37 [+0.05,+0.80] | 0.16 | 0.51 | +0.080 [-0.063,+0.248] | 0.531 | 0.21 [-0.44,0.69] |
| deepswe | files (number) | edit file-switch rate | 50 | +0.37 [+0.04,+0.80] | 0.20 | -0.01 | -0.001 [-0.208,+0.048] | 0.758 | -0.00 [-0.87,0.24] |
| deepswe | files (number) | re-read share | 50 | +0.37 [+0.05,+0.78] | -0.22 | 0.07 | -0.016 [-0.112,+0.039] | 0.758 | -0.04 [-0.68,0.15] |
| deepswe | files (number) | ALL six jointly | 50 | +0.37 [+0.04,+0.78] |  |  | +0.428 [+0.129,+0.793] | 0.078 | 1.14 [0.51,3.26] |
| deepswe | mean dir distance | searches (log) | 50 | +0.09 [-0.15,+0.38] | 0.25 | 0.83 | +0.210 [-0.009,+0.455] | 0.164 | 2.40 [-12.41,13.48] |
| deepswe | mean dir distance | files read pre-edit (log) | 50 | +0.09 [-0.16,+0.37] | 0.18 | 0.50 | +0.092 [-0.027,+0.289] | 0.433 | 1.05 [-3.97,5.50] |
| deepswe | mean dir distance | share of calls pre-edit | 50 | +0.09 [-0.15,+0.37] | -0.18 | -0.14 | +0.025 [-0.057,+0.139] | 0.758 | 0.29 [-3.73,4.67] |
| deepswe | mean dir distance | late discoveries (qual) | 50 | +0.09 [-0.15,+0.37] | 0.18 | 0.51 | +0.092 [-0.078,+0.300] | 0.531 | 1.05 [-5.17,5.53] |
| deepswe | mean dir distance | edit file-switch rate | 50 | +0.09 [-0.16,+0.36] | 0.11 | -0.01 | -0.001 [-0.066,+0.098] | 0.900 | -0.01 [-1.91,2.37] |
| deepswe | mean dir distance | re-read share | 50 | +0.09 [-0.15,+0.36] | -0.13 | 0.07 | -0.010 [-0.064,+0.048] | 0.819 | -0.11 [-1.64,1.73] |
| deepswe | mean dir distance | ALL six jointly | 50 | +0.09 [-0.15,+0.37] |  |  | +0.297 [+0.036,+0.612] | 0.143 | 3.39 [-18.09,19.97] |

### side reference, outcome tool_calls

| bench | X | mediator | n | total c [CI] | a | b | indirect ab [CI] | q | prop. mediated [CI] |
|---|---|---|---|---|---|---|---|---|---|
| featurebench | files (number) | searches (log) | 21 | +0.53 [+0.30,+0.76] | 0.54 | 0.86 | +0.459 [+0.192,+0.778] | 0.034* | 0.86 [0.43,1.33] |
| featurebench | files (number) | files read pre-edit (log) | 21 | +0.53 [+0.30,+0.77] | 0.33 | 0.13 | +0.044 [-0.022,+0.200] | 0.707 | 0.08 [-0.05,0.40] |
| featurebench | files (number) | share of calls pre-edit | 21 | +0.53 [+0.29,+0.77] | -0.22 | 0.08 | -0.017 [-0.134,+0.044] | 0.837 | -0.03 [-0.29,0.09] |
| featurebench | files (number) | late discoveries (qual) | 21 | +0.53 [+0.30,+0.76] | 0.50 | 0.17 | +0.082 [-0.125,+0.246] | 0.837 | 0.15 [-0.21,0.54] |
| featurebench | files (number) | edit file-switch rate | 21 | +0.53 [+0.30,+0.77] | 0.70 | 0.14 | +0.096 [-0.347,+0.257] | 0.981 | 0.18 [-0.68,0.54] |
| featurebench | files (number) | re-read share | 21 | +0.53 [+0.30,+0.76] | 0.62 | 0.06 | +0.039 [-0.107,+0.178] | 0.837 | 0.07 [-0.21,0.36] |
| featurebench | files (number) | ALL six jointly | 21 | +0.53 [+0.30,+0.76] |  |  | +0.505 [-0.192,+0.997] | 0.455 | 0.95 [-0.39,1.87] |
| featurebench | mean dir distance | searches (log) | 21 | +0.39 [+0.20,+0.61] | 0.41 | 0.86 | +0.351 [+0.146,+0.670] | 0.011* | 0.91 [0.48,1.55] |
| featurebench | mean dir distance | files read pre-edit (log) | 21 | +0.39 [+0.19,+0.60] | 0.00 | 0.13 | +0.000 [-0.128,+0.074] | 0.997 | 0.00 [-0.41,0.17] |
| featurebench | mean dir distance | share of calls pre-edit | 21 | +0.39 [+0.18,+0.61] | -0.29 | 0.08 | -0.022 [-0.177,+0.055] | 0.837 | -0.06 [-0.49,0.14] |
| featurebench | mean dir distance | late discoveries (qual) | 21 | +0.39 [+0.20,+0.62] | 0.48 | 0.17 | +0.079 [-0.100,+0.297] | 0.837 | 0.20 [-0.31,0.62] |
| featurebench | mean dir distance | edit file-switch rate | 21 | +0.39 [+0.20,+0.61] | -0.10 | 0.14 | -0.014 [-0.046,+0.235] | 0.837 | -0.03 [-0.13,0.72] |
| featurebench | mean dir distance | re-read share | 21 | +0.39 [+0.19,+0.61] | 0.01 | 0.06 | +0.001 [-0.070,+0.063] | 0.997 | 0.00 [-0.19,0.17] |
| featurebench | mean dir distance | ALL six jointly | 21 | +0.39 [+0.20,+0.60] |  |  | +0.343 [-0.082,+0.777] | 0.419 | 0.88 [-0.23,2.05] |
| swebench_pro | files (number) | searches (log) | 61 | -0.14 [-0.52,+0.24] | -0.06 | 0.87 | -0.050 [-0.361,+0.253] | 0.895 | 0.37 [-4.23,5.36] |
| swebench_pro | files (number) | files read pre-edit (log) | 61 | -0.14 [-0.53,+0.22] | 0.02 | 0.66 | +0.012 [-0.191,+0.284] | 0.895 | -0.09 [-5.53,5.83] |
| swebench_pro | files (number) | share of calls pre-edit | 61 | -0.14 [-0.52,+0.24] | 0.10 | -0.40 | -0.040 [-0.249,+0.096] | 0.895 | 0.29 [-2.86,3.21] |
| swebench_pro | files (number) | late discoveries (qual) | 61 | -0.14 [-0.52,+0.26] | 0.11 | 0.61 | +0.066 [-0.179,+0.308] | 0.895 | -0.48 [-8.14,6.79] |
| swebench_pro | files (number) | edit file-switch rate | 61 | -0.14 [-0.53,+0.23] | 0.17 | 0.46 | +0.076 [-0.061,+0.240] | 0.771 | -0.56 [-6.47,7.72] |
| swebench_pro | files (number) | re-read share | 61 | -0.14 [-0.53,+0.23] | 0.00 | 0.43 | +0.000 [-0.164,+0.284] | 0.895 | -0.00 [-4.92,4.92] |
| swebench_pro | files (number) | ALL six jointly | 61 | -0.14 [-0.54,+0.24] |  |  | -0.044 [-0.383,+0.292] | 0.895 | 0.33 [-3.82,6.04] |
| swebench_pro | mean dir distance | searches (log) | 61 | +0.30 [+0.02,+0.67] | 0.30 | 0.87 | +0.258 [+0.033,+0.526] | 0.437 | 0.86 [0.31,1.91] |
| swebench_pro | mean dir distance | files read pre-edit (log) | 61 | +0.30 [+0.01,+0.65] | 0.29 | 0.66 | +0.189 [-0.096,+0.382] | 0.505 | 0.63 [-0.54,2.45] |
| swebench_pro | mean dir distance | share of calls pre-edit | 61 | +0.30 [+0.01,+0.66] | -0.04 | -0.40 | +0.014 [-0.090,+0.235] | 0.895 | 0.05 [-0.82,0.83] |
| swebench_pro | mean dir distance | late discoveries (qual) | 61 | +0.30 [+0.01,+0.67] | 0.05 | 0.61 | +0.033 [-0.159,+0.295] | 0.895 | 0.11 [-1.79,1.21] |
| swebench_pro | mean dir distance | edit file-switch rate | 61 | +0.30 [+0.00,+0.66] | 0.27 | 0.46 | +0.122 [-0.040,+0.341] | 0.505 | 0.41 [-0.40,1.81] |
| swebench_pro | mean dir distance | re-read share | 61 | +0.30 [+0.02,+0.67] | -0.12 | 0.43 | -0.052 [-0.386,+0.080] | 0.895 | -0.17 [-2.49,0.61] |
| swebench_pro | mean dir distance | ALL six jointly | 61 | +0.30 [+0.01,+0.67] |  |  | +0.255 [-0.008,+0.547] | 0.448 | 0.85 [0.14,1.72] |
| deepswe | files (number) | searches (log) | 50 | +0.35 [+0.02,+0.73] | 0.33 | 0.91 | +0.302 [+0.005,+0.664] | 0.164 | 0.86 [0.19,1.80] |
| deepswe | files (number) | files read pre-edit (log) | 50 | +0.35 [+0.03,+0.74] | 0.53 | 0.55 | +0.292 [+0.032,+0.512] | 0.143 | 0.83 [-0.05,3.74] |
| deepswe | files (number) | share of calls pre-edit | 50 | +0.35 [+0.03,+0.76] | -0.20 | -0.14 | +0.028 [-0.053,+0.159] | 0.758 | 0.08 [-0.32,0.52] |
| deepswe | files (number) | late discoveries (qual) | 50 | +0.35 [+0.03,+0.73] | 0.16 | 0.49 | +0.078 [-0.062,+0.251] | 0.531 | 0.22 [-0.46,0.88] |
| deepswe | files (number) | edit file-switch rate | 50 | +0.35 [+0.03,+0.74] | 0.20 | 0.03 | +0.007 [-0.179,+0.065] | 0.819 | 0.02 [-0.82,0.38] |
| deepswe | files (number) | re-read share | 50 | +0.35 [+0.03,+0.75] | -0.22 | 0.15 | -0.031 [-0.132,+0.023] | 0.572 | -0.09 [-1.13,0.10] |
| deepswe | files (number) | ALL six jointly | 50 | +0.35 [+0.02,+0.74] |  |  | +0.453 [+0.140,+0.827] | 0.078 | 1.29 [0.68,3.47] |
| deepswe | mean dir distance | searches (log) | 50 | +0.19 [-0.08,+0.50] | 0.25 | 0.91 | +0.232 [-0.008,+0.499] | 0.164 | 1.23 [-2.50,4.99] |
| deepswe | mean dir distance | files read pre-edit (log) | 50 | +0.19 [-0.06,+0.51] | 0.18 | 0.55 | +0.100 [-0.027,+0.309] | 0.433 | 0.53 [-1.32,2.35] |
| deepswe | mean dir distance | share of calls pre-edit | 50 | +0.19 [-0.06,+0.50] | -0.18 | -0.14 | +0.025 [-0.051,+0.138] | 0.758 | 0.13 [-1.33,2.20] |
| deepswe | mean dir distance | late discoveries (qual) | 50 | +0.19 [-0.07,+0.51] | 0.18 | 0.49 | +0.090 [-0.076,+0.286] | 0.531 | 0.48 [-1.70,2.73] |
| deepswe | mean dir distance | edit file-switch rate | 50 | +0.19 [-0.08,+0.50] | 0.11 | 0.03 | +0.003 [-0.057,+0.121] | 0.819 | 0.02 [-1.02,1.38] |
| deepswe | mean dir distance | re-read share | 50 | +0.19 [-0.07,+0.50] | -0.13 | 0.15 | -0.019 [-0.085,+0.034] | 0.758 | -0.10 [-0.95,0.64] |
| deepswe | mean dir distance | ALL six jointly | 50 | +0.19 [-0.07,+0.49] |  |  | +0.310 [+0.057,+0.610] | 0.142 | 1.65 [-4.02,7.03] |

## E. Which reference files are missed? Conditional logit within run (strata = run), control log lines of the file's reference change

Outcomes: missed = not opened/edited before the agent's first edit (late or never); never = not touched in round 0; not_in_r0 = not in the round-0 diff. Seed = agent's first edited production file. Share of reference files that are NEW files (excluded from the primary subsets and from the descriptive tables): {'deepswe': 0.21, 'featurebench': 0.0, 'swebench_pro': 0.07}.

| bench | seeds | outcome | feature | files (informative / runs) | base rate | OR [95% CI] | p | q |
|---|---|---|---|---|---|---|---|---|
| featurebench | existing files, all seeds | missed | dir distance from seed (+1 hop) | 252 (208/13) | 0.62 | 1.48 [0.91,2.42] | 0.117 | 0.235 |
| featurebench | existing files, all seeds | missed | same directory as seed | 252 (208/13) | 0.62 | 0.45 [0.13,1.56] | 0.207 | 0.331 |
| featurebench | existing files, all seeds | missed | same level-2 module as seed | 252 (208/13) | 0.62 | 0.55 [0.17,1.85] | 0.338 | 0.451 |
| featurebench | existing files, all seeds | missed | import hops from seed (+1; 7 = unconnected) | 252 (208/13) | 0.62 | 3.44 [1.50,7.89] | 0.003 | 0.028* |
| featurebench | existing files, all seeds | never | dir distance from seed (+1 hop) | 252 (70/3) | 0.08 | 2.83 [1.21,6.57] | 0.016 | 0.042* |
| featurebench | existing files, all seeds | never | same directory as seed | 252 (70/3) | 0.08 | 0.74 [0.13,4.34] | 0.739 | 0.739 |
| featurebench | existing files, all seeds | never | same level-2 module as seed | 252 (70/3) | 0.08 | 0.07 [0.01,0.55] | 0.011 | 0.042* |
| featurebench | existing files, all seeds | never | import hops from seed (+1; 7 = unconnected) | 252 (70/3) | 0.08 | 1.38 [0.24,7.94] | 0.718 | 0.739 |
| featurebench | existing files, all seeds | not_in_r0 | dir distance from seed (+1 hop) | 252 (22/1) | 0.03 |  [,] |  |  |
| featurebench | existing files, all seeds | not_in_r0 | same directory as seed | 252 (22/1) | 0.03 |  [,] |  |  |
| featurebench | existing files, all seeds | not_in_r0 | same level-2 module as seed | 252 (22/1) | 0.03 |  [,] |  |  |
| featurebench | existing files, all seeds | not_in_r0 | import hops from seed (+1; 7 = unconnected) | 252 (22/1) | 0.03 |  [,] |  |  |
| featurebench | existing files, seed is a reference file | missed | dir distance from seed (+1 hop) | 230 (186/12) | 0.63 | 1.40 [0.84,2.33] | 0.198 | 0.395 |
| featurebench | existing files, seed is a reference file | missed | same directory as seed | 230 (186/12) | 0.63 | 0.60 [0.15,2.30] | 0.452 | 0.603 |
| featurebench | existing files, seed is a reference file | missed | same level-2 module as seed | 230 (186/12) | 0.63 | 0.75 [0.20,2.73] | 0.659 | 0.659 |
| featurebench | existing files, seed is a reference file | missed | import hops from seed (+1; 7 = unconnected) | 230 (186/12) | 0.63 | 3.54 [1.41,8.91] | 0.007 | 0.029* |
| featurebench | existing files, seed is a reference file | never | dir distance from seed (+1 hop) | 230 (48/2) | 0.08 |  [,] |  |  |
| featurebench | existing files, seed is a reference file | never | same directory as seed | 230 (48/2) | 0.08 |  [,] |  |  |
| featurebench | existing files, seed is a reference file | never | same level-2 module as seed | 230 (48/2) | 0.08 |  [,] |  |  |
| featurebench | existing files, seed is a reference file | never | import hops from seed (+1; 7 = unconnected) | 230 (48/2) | 0.08 |  [,] |  |  |
| featurebench | existing files, seed is a reference file | not_in_r0 | dir distance from seed (+1 hop) | 230 (0/0) | 0.03 |  [,] |  |  |
| featurebench | existing files, seed is a reference file | not_in_r0 | same directory as seed | 230 (0/0) | 0.03 |  [,] |  |  |
| featurebench | existing files, seed is a reference file | not_in_r0 | same level-2 module as seed | 230 (0/0) | 0.03 |  [,] |  |  |
| featurebench | existing files, seed is a reference file | not_in_r0 | import hops from seed (+1; 7 = unconnected) | 230 (0/0) | 0.03 |  [,] |  |  |
| featurebench | all files (+new-file covariate) | missed | dir distance from seed (+1 hop) | 252 (208/13) | 0.62 | 1.48 [0.91,2.42] | 0.117 | 0.235 |
| featurebench | all files (+new-file covariate) | missed | same directory as seed | 252 (208/13) | 0.62 | 0.45 [0.13,1.56] | 0.207 | 0.331 |
| featurebench | all files (+new-file covariate) | missed | same level-2 module as seed | 252 (208/13) | 0.62 | 0.55 [0.17,1.85] | 0.338 | 0.451 |
| featurebench | all files (+new-file covariate) | missed | import hops from seed (+1; 7 = unconnected) | 252 (208/13) | 0.62 | 3.44 [1.50,7.89] | 0.003 | 0.028* |
| featurebench | all files (+new-file covariate) | never | dir distance from seed (+1 hop) | 252 (70/3) | 0.08 | 2.83 [1.21,6.57] | 0.016 | 0.042* |
| featurebench | all files (+new-file covariate) | never | same directory as seed | 252 (70/3) | 0.08 | 0.74 [0.13,4.34] | 0.739 | 0.739 |
| featurebench | all files (+new-file covariate) | never | same level-2 module as seed | 252 (70/3) | 0.08 | 0.07 [0.01,0.55] | 0.011 | 0.042* |
| featurebench | all files (+new-file covariate) | never | import hops from seed (+1; 7 = unconnected) | 252 (70/3) | 0.08 | 1.38 [0.24,7.94] | 0.718 | 0.739 |
| featurebench | all files (+new-file covariate) | not_in_r0 | dir distance from seed (+1 hop) | 252 (22/1) | 0.03 |  [,] |  |  |
| featurebench | all files (+new-file covariate) | not_in_r0 | same directory as seed | 252 (22/1) | 0.03 |  [,] |  |  |
| featurebench | all files (+new-file covariate) | not_in_r0 | same level-2 module as seed | 252 (22/1) | 0.03 |  [,] |  |  |
| featurebench | all files (+new-file covariate) | not_in_r0 | import hops from seed (+1; 7 = unconnected) | 252 (22/1) | 0.03 |  [,] |  |  |
| swebench_pro | existing files, all seeds | missed | dir distance from seed (+1 hop) | 206 (118/17) | 0.69 | 1.29 [1.07,1.55] | 0.007 | 0.016* |
| swebench_pro | existing files, all seeds | missed | same directory as seed | 206 (118/17) | 0.69 | 0.16 [0.04,0.61] | 0.007 | 0.016* |
| swebench_pro | existing files, all seeds | missed | same level-2 module as seed | 206 (118/17) | 0.69 | 0.12 [0.03,0.49] | 0.003 | 0.016* |
| swebench_pro | existing files, all seeds | missed | import hops from seed (+1; 7 = unconnected) | 0 (0/0) | nan |  [,] |  |  |
| swebench_pro | existing files, all seeds | never | dir distance from seed (+1 hop) | 206 (101/14) | 0.51 | 1.18 [0.97,1.43] | 0.105 | 0.158 |
| swebench_pro | existing files, all seeds | never | same directory as seed | 206 (101/14) | 0.51 | 0.47 [0.10,2.12] | 0.323 | 0.415 |
| swebench_pro | existing files, all seeds | never | same level-2 module as seed | 206 (101/14) | 0.51 | 0.08 [0.02,0.45] | 0.004 | 0.016* |
| swebench_pro | existing files, all seeds | never | import hops from seed (+1; 7 = unconnected) | 0 (0/0) | nan |  [,] |  |  |
| swebench_pro | existing files, all seeds | not_in_r0 | dir distance from seed (+1 hop) | 206 (104/15) | 0.57 | 1.02 [0.87,1.18] | 0.842 | 0.897 |
| swebench_pro | existing files, all seeds | not_in_r0 | same directory as seed | 206 (104/15) | 0.57 | 0.91 [0.24,3.54] | 0.897 | 0.897 |
| swebench_pro | existing files, all seeds | not_in_r0 | same level-2 module as seed | 206 (104/15) | 0.57 | 0.25 [0.07,0.82] | 0.022 | 0.040* |
| swebench_pro | existing files, all seeds | not_in_r0 | import hops from seed (+1; 7 = unconnected) | 0 (0/0) | nan |  [,] |  |  |
| swebench_pro | existing files, seed is a reference file | missed | dir distance from seed (+1 hop) | 199 (113/16) | 0.70 | 1.29 [1.07,1.55] | 0.008 | 0.019* |
| swebench_pro | existing files, seed is a reference file | missed | same directory as seed | 199 (113/16) | 0.70 | 0.16 [0.04,0.61] | 0.007 | 0.019* |
| swebench_pro | existing files, seed is a reference file | missed | same level-2 module as seed | 199 (113/16) | 0.70 | 0.14 [0.03,0.55] | 0.005 | 0.019* |
| swebench_pro | existing files, seed is a reference file | missed | import hops from seed (+1; 7 = unconnected) | 0 (0/0) | nan |  [,] |  |  |
| swebench_pro | existing files, seed is a reference file | never | dir distance from seed (+1 hop) | 199 (96/13) | 0.52 | 1.17 [0.96,1.42] | 0.123 | 0.184 |
| swebench_pro | existing files, seed is a reference file | never | same directory as seed | 199 (96/13) | 0.52 | 0.47 [0.10,2.16] | 0.332 | 0.427 |
| swebench_pro | existing files, seed is a reference file | never | same level-2 module as seed | 199 (96/13) | 0.52 | 0.09 [0.02,0.52] | 0.007 | 0.019* |
| swebench_pro | existing files, seed is a reference file | never | import hops from seed (+1; 7 = unconnected) | 0 (0/0) | nan |  [,] |  |  |
| swebench_pro | existing files, seed is a reference file | not_in_r0 | dir distance from seed (+1 hop) | 199 (97/13) | 0.58 | 1.02 [0.87,1.20] | 0.773 | 0.773 |
| swebench_pro | existing files, seed is a reference file | not_in_r0 | same directory as seed | 199 (97/13) | 0.58 | 0.78 [0.19,3.25] | 0.732 | 0.773 |
| swebench_pro | existing files, seed is a reference file | not_in_r0 | same level-2 module as seed | 199 (97/13) | 0.58 | 0.28 [0.08,0.96] | 0.042 | 0.076 |
| swebench_pro | existing files, seed is a reference file | not_in_r0 | import hops from seed (+1; 7 = unconnected) | 0 (0/0) | nan |  [,] |  |  |
| swebench_pro | all files (+new-file covariate) | missed | dir distance from seed (+1 hop) | 222 (136/19) | 0.71 | 1.29 [1.07,1.55] | 0.007 | 0.016* |
| swebench_pro | all files (+new-file covariate) | missed | same directory as seed | 222 (136/19) | 0.71 | 0.16 [0.04,0.61] | 0.007 | 0.016* |
| swebench_pro | all files (+new-file covariate) | missed | same level-2 module as seed | 222 (136/19) | 0.71 | 0.12 [0.03,0.49] | 0.003 | 0.016* |
| swebench_pro | all files (+new-file covariate) | missed | import hops from seed (+1; 7 = unconnected) | 0 (0/0) | nan |  [,] |  |  |
| swebench_pro | all files (+new-file covariate) | never | dir distance from seed (+1 hop) | 222 (118/16) | 0.54 | 1.11 [0.94,1.32] | 0.209 | 0.314 |
| swebench_pro | all files (+new-file covariate) | never | same directory as seed | 222 (118/16) | 0.54 | 0.63 [0.16,2.52] | 0.511 | 0.654 |
| swebench_pro | all files (+new-file covariate) | never | same level-2 module as seed | 222 (118/16) | 0.54 | 0.13 [0.03,0.54] | 0.005 | 0.016* |
| swebench_pro | all files (+new-file covariate) | never | import hops from seed (+1; 7 = unconnected) | 0 (0/0) | nan |  [,] |  |  |
| swebench_pro | all files (+new-file covariate) | not_in_r0 | dir distance from seed (+1 hop) | 222 (119/16) | 0.58 | 1.04 [0.90,1.21] | 0.582 | 0.654 |
| swebench_pro | all files (+new-file covariate) | not_in_r0 | same directory as seed | 222 (119/16) | 0.58 | 0.79 [0.22,2.83] | 0.713 | 0.713 |
| swebench_pro | all files (+new-file covariate) | not_in_r0 | same level-2 module as seed | 222 (119/16) | 0.58 | 0.22 [0.07,0.70] | 0.010 | 0.018* |
| swebench_pro | all files (+new-file covariate) | not_in_r0 | import hops from seed (+1; 7 = unconnected) | 0 (0/0) | nan |  [,] |  |  |
| deepswe | existing files, all seeds | missed | dir distance from seed (+1 hop) | 293 (163/18) | 0.18 | 0.87 [0.64,1.19] | 0.380 | 0.651 |
| deepswe | existing files, all seeds | missed | same directory as seed | 293 (163/18) | 0.18 | 0.44 [0.12,1.63] | 0.222 | 0.651 |
| deepswe | existing files, all seeds | missed | same level-2 module as seed | 293 (163/18) | 0.18 | 0.63 [0.18,2.21] | 0.469 | 0.704 |
| deepswe | existing files, all seeds | missed | import hops from seed (+1; 7 = unconnected) | 267 (159/17) | 0.20 | 0.63 [0.45,0.88] | 0.007 | 0.083 |
| deepswe | existing files, all seeds | never | dir distance from seed (+1 hop) | 293 (143/15) | 0.12 | 1.00 [0.67,1.50] | 0.983 | 0.983 |
| deepswe | existing files, all seeds | never | same directory as seed | 293 (143/15) | 0.12 | 0.48 [0.11,2.13] | 0.335 | 0.651 |
| deepswe | existing files, all seeds | never | same level-2 module as seed | 293 (143/15) | 0.12 | 0.85 [0.18,4.03] | 0.838 | 0.983 |
| deepswe | existing files, all seeds | never | import hops from seed (+1; 7 = unconnected) | 267 (139/14) | 0.13 | 0.83 [0.57,1.19] | 0.301 | 0.651 |
| deepswe | existing files, all seeds | not_in_r0 | dir distance from seed (+1 hop) | 293 (194/25) | 0.20 | 1.41 [0.96,2.07] | 0.082 | 0.327 |
| deepswe | existing files, all seeds | not_in_r0 | same directory as seed | 293 (194/25) | 0.20 | 0.88 [0.34,2.29] | 0.798 | 0.983 |
| deepswe | existing files, all seeds | not_in_r0 | same level-2 module as seed | 293 (194/25) | 0.20 | 0.93 [0.32,2.72] | 0.901 | 0.983 |
| deepswe | existing files, all seeds | not_in_r0 | import hops from seed (+1; 7 = unconnected) | 267 (181/22) | 0.21 | 1.70 [0.96,3.00] | 0.068 | 0.327 |
| deepswe | existing files, seed is a reference file | missed | dir distance from seed (+1 hop) | 170 (114/12) | 0.24 | 0.63 [0.44,0.90] | 0.011 | 0.066 |
| deepswe | existing files, seed is a reference file | missed | same directory as seed | 170 (114/12) | 0.24 | 1.10 [0.23,5.19] | 0.905 | 0.980 |
| deepswe | existing files, seed is a reference file | missed | same level-2 module as seed | 170 (114/12) | 0.24 | 6.77 [0.68,67.56] | 0.103 | 0.276 |
| deepswe | existing files, seed is a reference file | missed | import hops from seed (+1; 7 = unconnected) | 157 (110/11) | 0.25 | 0.54 [0.37,0.79] | 0.002 | 0.020* |
| deepswe | existing files, seed is a reference file | never | dir distance from seed (+1 hop) | 170 (108/11) | 0.16 | 0.74 [0.50,1.12] | 0.153 | 0.276 |
| deepswe | existing files, seed is a reference file | never | same directory as seed | 170 (108/11) | 0.16 | 1.02 [0.18,5.72] | 0.980 | 0.980 |
| deepswe | existing files, seed is a reference file | never | same level-2 module as seed | 170 (108/11) | 0.16 | 5.70 [0.41,78.32] | 0.193 | 0.290 |
| deepswe | existing files, seed is a reference file | never | import hops from seed (+1; 7 = unconnected) | 157 (104/10) | 0.17 | 0.75 [0.51,1.11] | 0.149 | 0.276 |
| deepswe | existing files, seed is a reference file | not_in_r0 | dir distance from seed (+1 hop) | 170 (125/14) | 0.22 | 1.51 [0.85,2.70] | 0.161 | 0.276 |
| deepswe | existing files, seed is a reference file | not_in_r0 | same directory as seed | 170 (125/14) | 0.22 | 0.77 [0.17,3.42] | 0.734 | 0.881 |
| deepswe | existing files, seed is a reference file | not_in_r0 | same level-2 module as seed | 170 (125/14) | 0.22 | 0.68 [0.10,4.56] | 0.690 | 0.881 |
| deepswe | existing files, seed is a reference file | not_in_r0 | import hops from seed (+1; 7 = unconnected) | 157 (115/12) | 0.22 | 1.66 [0.86,3.21] | 0.130 | 0.276 |
| deepswe | all files (+new-file covariate) | missed | dir distance from seed (+1 hop) | 373 (315/37) | 0.36 | 0.87 [0.64,1.19] | 0.379 | 0.682 |
| deepswe | all files (+new-file covariate) | missed | same directory as seed | 373 (315/37) | 0.36 | 0.44 [0.12,1.63] | 0.221 | 0.664 |
| deepswe | all files (+new-file covariate) | missed | same level-2 module as seed | 373 (315/37) | 0.36 | 0.63 [0.18,2.21] | 0.469 | 0.682 |
| deepswe | all files (+new-file covariate) | missed | import hops from seed (+1; 7 = unconnected) | 341 (292/34) | 0.37 | 0.63 [0.45,0.88] | 0.007 | 0.082 |
| deepswe | all files (+new-file covariate) | never | dir distance from seed (+1 hop) | 373 (276/31) | 0.27 | 1.12 [0.79,1.60] | 0.509 | 0.682 |
| deepswe | all files (+new-file covariate) | never | same directory as seed | 373 (276/31) | 0.27 | 0.65 [0.21,2.01] | 0.454 | 0.682 |
| deepswe | all files (+new-file covariate) | never | same level-2 module as seed | 373 (276/31) | 0.27 | 0.90 [0.30,2.70] | 0.847 | 0.924 |
| deepswe | all files (+new-file covariate) | never | import hops from seed (+1; 7 = unconnected) | 341 (259/29) | 0.28 | 0.89 [0.63,1.26] | 0.511 | 0.682 |
| deepswe | all files (+new-file covariate) | not_in_r0 | dir distance from seed (+1 hop) | 373 (304/37) | 0.31 | 1.39 [1.01,1.90] | 0.042 | 0.168 |
| deepswe | all files (+new-file covariate) | not_in_r0 | same directory as seed | 373 (304/37) | 0.31 | 0.88 [0.40,1.93] | 0.748 | 0.898 |
| deepswe | all files (+new-file covariate) | not_in_r0 | same level-2 module as seed | 373 (304/37) | 0.31 | 1.03 [0.43,2.44] | 0.950 | 0.950 |
| deepswe | all files (+new-file covariate) | not_in_r0 | import hops from seed (+1; 7 = unconnected) | 341 (291/34) | 0.33 | 2.06 [1.16,3.65] | 0.014 | 0.082 |

Miss rates by directory distance from the seed:

| bench | band | files | missed | never | not_in_r0 |
|---|---|---|---|---|---|
| deepswe | same dir | 75 | 0.07 | 0.05 | 0.17 |
| deepswe | 1-2 hops | 128 | 0.18 | 0.12 | 0.13 |
| deepswe | 3-4 hops | 78 | 0.32 | 0.21 | 0.35 |
| deepswe | 5+ hops | 12 | 0.08 | 0.08 | 0.17 |
| featurebench | same dir | 43 | 0.63 | 0.21 | 0.16 |
| featurebench | 1-2 hops | 144 | 0.56 | 0.03 | 0.01 |
| featurebench | 3-4 hops | 65 | 0.75 | 0.08 | 0.0 |
| swebench_pro | same dir | 30 | 0.43 | 0.4 | 0.57 |
| swebench_pro | 1-2 hops | 63 | 0.71 | 0.59 | 0.65 |
| swebench_pro | 3-4 hops | 56 | 0.64 | 0.45 | 0.48 |
| swebench_pro | 5+ hops | 57 | 0.84 | 0.56 | 0.58 |

Miss rates by import hops from the seed (FeatureBench; DeepSWE python/go/ts/js):

| bench | iband | files | missed | never | not_in_r0 |
|---|---|---|---|---|---|
| deepswe | 1 hop | 117 | 0.1 | 0.04 | 0.17 |
| deepswe | 2 hops | 83 | 0.33 | 0.22 | 0.18 |
| deepswe | 3-6 hops | 32 | 0.22 | 0.22 | 0.34 |
| deepswe | unconnected | 35 | 0.2 | 0.14 | 0.26 |
| featurebench | 1 hop | 81 | 0.56 | 0.07 | 0.05 |
| featurebench | 2 hops | 155 | 0.65 | 0.08 | 0.02 |
| featurebench | 3-6 hops | 16 | 0.62 | 0.06 | 0.06 |
