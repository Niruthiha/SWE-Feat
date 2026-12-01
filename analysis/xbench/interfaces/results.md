# Does information hiding work for the agent? Reading beneath interfaces (round 0)

132 runs (FeatureBench, FB, 21; SWE-bench Pro, SWE-Pro, 61; DeepSWE, DS, 50), Claude Code (Opus 5.5), one run per task. Round 0 only (the first unaided attempt), main thread, production files only (the `prod()` filter of `xb_extract.py`). Each benchmark is analysed on its own. No new agent runs.

Computed for 126 runs: FB 21/21, SWE-Pro 60/61 (1 run changed no file in the task language), DS 45/50 (5 Rust runs not computed: there is no Rust import graph).

## Findings

**Short answer.** Information hiding largely holds. The agent uses most of the modules its change imports through their names and signatures. When it opens one, it usually greps for a definition or prints a slice of the file. It reads a whole dependency mainly when the file is short. It rarely goes two or more hops down, and it almost never runs a dependency to see how it behaves. None of these behaviours grows with how scattered the change is (at equal lines of code). None differs between changes behind an extension point and changes that touch shared types. None is related to first-attempt success.

1. **Most dependencies are never opened.** Coverage is the share of 1-hop dependencies (internal modules that the edited files import) that the agent opened or printed.
   - Median coverage: FB **0.00** [95% CI 0.00, 0.02], SWE-Pro **0.00** [0.00, 0.00], DS **0.08** [0.04, 0.12].
   - Mean coverage: .02, .06 and .12.
   - Most runs still open at least one dependency: FB 43% [24, 62], SWE-Pro 31% [19, 43], DS 77% [63, 88].
   - Counting targeted greps as well: 76%, 53% and 88%.
   - Dependency files make up a median 0%, 0% and 14% of all distinct files read (means 5%, 10%, 15%).
   - Of the non-edited code files the agent reads, about 58–59% are 1-hop dependencies in all three benchmarks. When the agent leaves its own files, a dependency is what it most often opens.
2. **When it looks at a dependency, it mostly looks at the interface.** For each touched dependency file:

   | Benchmark | Grep only (signature or name lookup) | Read in part | Read in full (≥ 80% of lines shown) |
   |---|---|---|---|
   | FB | 67% | 27% | 6% |
   | SWE-Pro | 41% | 27% | 32% |
   | DS | 39% | 24% | 37% |

   - Full reads are almost only of short files. Of touched dependency files over 200 lines, the agent read 0 of 51 (FB), 1 of 15 (SWE-Pro) and 3 of 63 (DS) in full.
   - In FB, where a touched dependency has a median of 634 lines, a read shows a median **5%** [2, 14] of the file.
3. **Going deeper is uncommon.** Share of runs that read any module 2 or more import hops down that they did not edit:
   - FB **29%** [10, 48], SWE-Pro **8%** [2, 17], DS **9%** [2, 18].
   - Counting only modules that are not simply re-exported by a package entry (`__init__.py`, `index.*`): 24%, 8% and 4%.
4. **Running dependency code to learn it is essentially absent.**
   - Only **1 of 126** runs executed its own code that names a dependency module before its first edit (DS textual-richlog, a headless check of the existing widget).
   - After editing, agent-written check scripts that import a dependency (mostly to build inputs for the changed code) appear in FB 33% [14, 52], SWE-Pro 3% [0, 8] and DS 4% [0, 11] of runs.
   - In Go, `go test` on a dependency package appears in 8% (SWE-Pro) and 25% (DS) of runs, always after editing, as a regression check.
5. **Dependencies compared with callers.** Callers are the modules that import the edited files.
   - Runs reading at least one 1-hop caller: FB 45%, SWE-Pro 4%, DS 64%.
   - Paired difference in coverage (dependencies minus callers): FB +.005 [−.003, +.012], DS +.016 [−.022, +.053]; both include 0. SWE-Pro +.036 [+.016, +.061], p = .0002, because it reads callers almost never.
   - So the agent does not single out the code beneath an interface over the code that calls it, except in the one-file SWE-Pro fixes.
6. **(a) Scattering does not increase reading beneath interfaces.** Partial Spearman with places changed (`a0_units`), controlling log lines changed:
   - Coverage: FB +.31 [−.12, +.61], SWE-Pro −.01 [−.29, +.31], DS −.11 [−.43, +.23].
   - Every reading, depth, exec and full-read measure has a CI that includes 0, and all q ≥ .29.
   - More places do bring more dependencies into the graph: +.45 [+.04, +.76], +.35 [+.11, +.55], +.32 [+.03, +.56].
   - The number of dependencies the agent reads does not rise with them: +.35 [−.05, +.65], +.08, +.07. A scattered change adds interface surface, and the agent does not read proportionally more of it.
7. **(b) Hidden vs leaky: no difference survives BH.** This uses the same definition as `xb_parnas.py`, compared within thirds of round-0 lines changed.
   - Lead only, in the opposite direction to "a leaky design forces reading beneath": in DS, changes behind an extension point spend more of their reading on dependencies (dependency share of files read .26 vs .12; r = +.51, p = .034, q = .31; with thirds of final-diff lines, r = +.61, p = .008, q = .07). This fits reading the interface or base class that the extension plugs into.
   - Leaky changes (shared types or layers) do not show more coverage, depth, execution or full reads in any benchmark.
8. **(c) No link to first-attempt success.**
   - All rank-biserials have q ≥ .39. FB has 17 passes and 4 failures; DS has 36 passes and 9 failures among computed runs; SWE-Pro has no failures, so it was not tested.
   - Lead only: in DS, runs that passed the first attempt read more of their callers (r = +.43, p = .043, q = .39).

**What this does and does not show.** Low coverage is consistent with trusting interfaces. It is also consistent with the model already knowing the library: FB's pandas, xarray, sphinx and astropy are well known. These traces cannot separate trust from recall. Repo-wide greps display lines from many files, including dependency bodies. Those greps are not counted as reads here, so "never opened" does not mean "never saw a line of it".

## Definitions

- **E**: production code files in the task language changed in the round-0 diff (`parse_diff` of `build_locdist.py`).
- **Import graph**: directed, at the task's base commit. It uses the import resolution of `build_locdist.py` (as in `process/graph_dir.py`), plus the import lines the agent added to E (the overlay, as `build_locdist.py` does).
- **Module**: a file in Python and TS/JS. A package directory in Go, because a Go import names a package; E's own Go package is E, not a dependency.
- **Dependencies (DEPS1)**: modules that E's modules import, minus E.
- **Deep**: modules reachable 2 or more hops down, minus E, DEPS1 and the callers. Callers are removed because cycles through package entries (`__init__.py` re-exporting a whole package) otherwise put most callers "beneath" E.
- **Callers (CALLERS1)**: modules that import one of E's modules, minus E.
- **Sensitivity DEPS1X**: DEPS1 plus everything a package entry in DEPS1 imports, treating entries as re-export facades. This changes nothing material (table 1, `dep_read_cov_x`).
- **Read events**: `process/build_proc.py`'s action parser (heredocs cut out, commands split on `;` `&&` `||` and newline, each segment classified by its leading command):
  - commands: the Read tool, `cat`, `head`, `tail`, `sed -n`, `nl`, `awk`, `less`, `bat`, and `git show <rev>:<path>`;
  - paths: resolved against the shell cwd and the repo root, then matched to the base tree (exact match, else a unique path suffix).
  - File reads agree with `process_runs.csv` (Spearman .99 over 126 runs). They are slightly lower because files that do not exist at base are dropped.
- **Measures**:
  1. `dep_read_cov` = DEPS1 modules with at least one file read ÷ |DEPS1|.
  2. `dep_read_share` = dependency files read ÷ distinct existing repo files read (any type).
  3. `deep_read_n` / `deep_read_any` = deep modules read.
  4. `caller_read_cov` = as `dep_read_cov`, for CALLERS1.
  5. `dep_exec` = exec actions whose code names a non-entry dependency module (see below).
  6. Interface signal, per touched dependency file:
     - **grep**: only a targeted content search on that file (`grep -n 'func X' -A15 file`, or the Grep tool with a file path), or a read piped into grep;
     - **partial**: the read lines cover less than 80% of the file;
     - **full**: 80% or more.
     - Lines shown come from Read offset/limit (no limit = 2,000 lines), `sed -n 'A,Bp'`, `head`/`tail -n`, awk `NR` ranges, and piped `head`/`tail`/`sed -n`. `cat`, `nl` and Read without a range count as the whole file.
     - `dep_full_share` = full ÷ touched dependency files.
- **Exec classification** (heuristic):
  - Actions considered: build_proc's `probe`, `e2e`, ad-hoc `test` scripts and `go test`.
  - Where the executed code comes from:
    - `python -c` and `node -e` arguments;
    - heredoc bodies (`python - <<EOF`);
    - scripts the agent wrote earlier (Write tool or `cat > f <<EOF`), looked up by path;
    - for `python -m mod`, `go run ./pkg` and `go test ./pkg`, the target itself.
  - Imports in that code are resolved with the graph's resolver.
  - Classes (first match):
    - `dep_pure`: names a non-entry DEPS1 or deep module and none of E's;
    - `dep_with_own`: names a non-entry dependency module and an E module;
    - `own_only`;
    - `entry_only`: names only package entries, such as `import pandas`. Importing the entry also runs E's code, so it is **not** counted as dependency execution;
    - `other_internal`;
    - `no_internal`.
  - `dep_exec` counts `dep_pure` plus `dep_with_own`, excluding `go test`; `go test` is reported separately (`dep_gotest`).
  - The 27 dependency-exec actions are listed by `exec_actions.csv` and were read one by one. 26 come after the first edit: check scripts and regression `go test` runs.
- **Statistics**:
  - **T1**: partial Spearman. Ranks are residualised on the ranks of log10 round-0 lines; permutation p by permuting residuals (B = 4,000, (hits + 1)/(B + 1)); bootstrap 95% CI (B = 2,000, rows resampled and re-ranked).
  - **T2**: stratified rank-biserial within thirds of log round-0 lines, labels shuffled within thirds (B = 5,000, as `xb_parnas.py`). Sensitivity uses thirds of final-diff lines, which is what `xb_parnas.py` uses.
  - **T3**: rank-biserial, + = passers have more, 5,000 label shuffles.
  - **T4**: paired difference, sign-flip permutation (B = 4,000).
  - BH q within benchmark × table.

## Tables

### Table 1. Descriptives (computed runs; 95% bootstrap CIs, B = 2,000)

| | FB | SWE-Pro | DS |
|---|---|---|---|
| runs computed / all | 21 / 21 | 60 / 61 | 45 / 50 |
| changed files E (median) | 11 | 1 | 5 |
| 1-hop dependencies (median) | 44.0 | 7.5 | 16.0 |
| 2+-hop dependencies (median) | 81.0 | 38.5 | 7.0 |
| 1-hop callers (median) | 40.0 | 3.0 | 10.0 |
| distinct files read (median) | 11 | 3 | 10 |

| measure (95% bootstrap CI) | FB | SWE-Pro | DS |
|---|---|---|---|
| dep_read_cov, median | 0.00 [0.00, 0.02] (n=21) | 0.00 [0.00, 0.00] (n=58) | 0.08 [0.04, 0.12] (n=43) |
| dep_read_cov, mean | 0.02 [0.01, 0.03] (n=21) | 0.06 [0.03, 0.11] (n=58) | 0.12 [0.08, 0.16] (n=43) |
| runs reading >= 1 one-hop dependency | 43% [24, 62] (n=21) | 31% [19, 43] (n=58) | 77% [63, 88] (n=43) |
| runs reading or grepping >= 1 one-hop dependency | 76% [57, 95] (n=21) | 53% [41, 67] (n=58) | 88% [79, 98] (n=43) |
| dep_read_share, median | 0.00 [0.00, 0.09] (n=21) | 0.00 [0.00, 0.00] (n=56) | 0.14 [0.09, 0.17] (n=45) |
| dep_read_share, mean | 0.05 [0.02, 0.08] (n=21) | 0.10 [0.06, 0.15] (n=56) | 0.15 [0.11, 0.19] (n=45) |
| runs reading any 2+-hop dependency (deep_read) | 29% [10, 48] (n=21) | 8% [2, 17] (n=60) | 9% [2, 18] (n=45) |
| ... beyond package-entry facades | 24% [10, 43] (n=21) | 8% [2, 15] (n=60) | 4% [0, 11] (n=45) |
| caller_read_cov, mean | 0.01 [0.01, 0.03] (n=20) | 0.00 [0.00, 0.00] (n=56) | 0.10 [0.06, 0.14] (n=44) |
| runs reading >= 1 one-hop caller | 45% [25, 65] (n=20) | 4% [0, 9] (n=56) | 64% [50, 77] (n=44) |
| dep_read_cov_x (entries as facades), mean | 0.01 [0.00, 0.02] (n=21) | 0.06 [0.02, 0.10] (n=58) | 0.12 [0.08, 0.16] (n=43) |
| runs with >= 1 dependency exec (agent-written code) | 33% [14, 52] (n=21) | 3% [0, 8] (n=60) | 4% [0, 11] (n=45) |
| runs with >= 1 dependency exec before the first edit | 0% [0, 0] (n=21) | 0% [0, 0] (n=60) | 2% [0, 7] (n=45) |
| Go runs: go test on a dependency package | – | 8% (n=26) | 25% (n=16) |
| runs importing only a package entry (not counted as exec) | 71% (n=21) | 0% (n=60) | 18% (n=45) |

n differs between rows: coverage is undefined when a run has no 1-hop dependency (or caller), and the share is undefined when it read no file.

### Table 2. How dependencies are read (interface signal), and where the non-edited reads go

| touched 1-hop dependency files | FB | SWE-Pro | DS |
|---|---|---|---|
| grep only | 67% (44/66) | 41% (18/44) | 39% (60/153) |
| partial read | 27% (18/66) | 27% (12/44) | 24% (36/153) |
| full read (≥ 80% of lines) | 6% (4/66) | 32% (14/44) | 37% (57/153) |
| median length of a touched dependency file (lines) | 634 (n=66) | 108 (n=44) | 152 (n=153) |
| median share of its lines shown, when read | 5% [2, 14] (n=22) | 90% [40, 100] (n=26) | 100% [89, 100] (n=93) |
| files > 200 lines read in full | 0% (n=51) | 7% (n=15) | 5% (n=63) |
| runs (with touched deps) reading >= 1 dependency in full | 12% [0, 31] (n=16) | 39% [23, 58] (n=31) | 47% [32, 63] (n=38) |

| non-edited code files read, by position | FB | SWE-Pro | DS |
|---|---|---|---|
| 1-hop dependency | 59% (22/37) | 58% (26/45) | 59% (93/158) |
| 1-hop caller | 11% (4/37) | 0% (0/45) | 16% (25/158) |
| 2+ hops down | 24% (9/37) | 16% (7/45) | 11% (18/158) |
| elsewhere (siblings, templates) | 5% (2/37) | 27% (12/45) | 14% (22/158) |

### Table 3 (T1). Partial Spearman with places changed (a0_units), controlling log lines changed

Each cell gives ρ_partial [bootstrap 95% CI], permutation p, BH q within benchmark, and n.

| measure | FB | SWE-Pro | DS |
|---|---|---|---|
| `dep_read_cov` | +0.31 [-0.12, +0.61] p=0.163 q=0.29 (n=21) | -0.01 [-0.29, +0.31] p=0.906 q=0.97 (n=58) | -0.11 [-0.43, +0.23] p=0.487 q=0.66 (n=43) |
| `dep_read_share` | +0.29 [-0.13, +0.61] p=0.190 q=0.29 (n=21) | -0.01 [-0.29, +0.32] p=0.967 q=0.97 (n=56) | -0.22 [-0.50, +0.13] p=0.162 q=0.66 (n=45) |
| `deep_read_n` | +0.32 [-0.11, +0.62] p=0.166 q=0.29 (n=21) | +0.09 [-0.12, +0.31] p=0.492 q=0.78 (n=60) | +0.13 [-0.17, +0.38] p=0.411 q=0.66 (n=45) |
| `caller_read_cov` | +0.21 [-0.30, +0.60] p=0.383 q=0.49 (n=20) | +0.21 [-0.05, +0.35] p=0.131 q=0.59 (n=56) | +0.13 [-0.21, +0.49] p=0.406 q=0.66 (n=44) |
| `dep_exec` | +0.11 [-0.36, +0.50] p=0.649 q=0.67 (n=21) | -0.15 [-0.45, +0.14] p=0.266 q=0.78 (n=60) | -0.10 [-0.26, +0.08] p=0.554 q=0.66 (n=45) |
| `dep_full_share` | +0.11 [-0.23, +0.59] p=0.670 q=0.67 (n=16) | +0.15 [-0.21, +0.53] p=0.416 q=0.78 (n=31) | +0.17 [-0.18, +0.49] p=0.332 q=0.66 (n=38) |
| `dep1_mods_read` (count) | +0.35 [-0.05, +0.65] p=0.117 q=0.29 (n=21) | +0.08 [-0.19, +0.37] p=0.521 q=0.78 (n=60) | +0.07 [-0.25, +0.39] p=0.637 q=0.66 (n=45) |
| `deps1` (dependencies in graph) | +0.45 [+0.04, +0.76] p=0.044 q=0.29 (n=21) | +0.35 [+0.11, +0.55] p=0.007 q=0.07 (n=60) | +0.32 [+0.03, +0.56] p=0.035 q=0.32 (n=45) |
| `dep_read_cov_x` | +0.35 [-0.06, +0.66] p=0.127 q=0.29 (n=21) | -0.02 [-0.30, +0.28] p=0.861 q=0.97 (n=58) | -0.06 [-0.38, +0.27] p=0.665 q=0.66 (n=43) |

### Table 4 (T2). Hidden (extension point) vs leaky (shared types or layering), within thirds of round-0 lines

r > 0 means hidden has more. Group means are shown, with n as hidden/leaky. The last column is the sensitivity with thirds of final-diff lines (the strata `xb_parnas.py` uses).

| measure | FB | SWE-Pro | DS | sensitivity (final-diff thirds): FB / SWE-Pro / DS |
|---|---|---|---|---|
| `dep_read_cov` | r=+0.41 p=0.402 q=0.56; H 0.01 vs L 0.03 (4/12) | r=-0.10 p=0.597 q=1.00; H 0.11 vs L 0.05 (14/17) | r=+0.10 p=0.684 q=1.00; H 0.14 vs L 0.11 (8/32) | +.17 / −.10 / +.21 (all p ≥ .40) |
| `dep_read_share` | r=+0.64 p=0.106 q=0.24; H 0.05 vs L 0.06 (4/12) | r=-0.03 p=0.869 q=1.00; H 0.12 vs L 0.10 (13/18) | **r=+0.51 p=0.034 q=0.31**; H 0.26 vs L 0.12 (8/34) | +.39 / −.03 / **+.61 (p = .008, q = .07)** |
| `deep_read_n` | r=+0.52 p=0.098 q=0.24; H 0.75 vs L 0.50 (4/12) | r=+0.05 p=0.759 q=1.00; H 0.27 vs L 0.11 (15/18) | r=-0.12 p=0.539 q=1.00; H 0.00 vs L 0.53 (8/34) | +.52 / +.05 / −.12 |
| `caller_read_cov` | r=+0.42 p=0.408 q=0.56; H 0.01 vs L 0.02 (4/11) | r=-0.12 p=0.484 q=1.00; H 0.00 vs L 0.00 (12/18) | r=+0.03 p=0.894 q=1.00; H 0.10 vs L 0.09 (7/34) | +.08 / −.12 / +.24 |
| `dep_exec` | r=-0.30 p=0.496 q=0.56; H 0.00 vs L 0.83 (4/12) | r=+0.00 p=1.000 q=1.00; H 0.00 vs L 0.00 (15/18) | r=-0.06 p=1.000 q=1.00; H 0.00 vs L 0.12 (8/34) | −.48 / .00 / −.06 |
| `dep_full_share` | r=+0.00 p=1.000 q=1.00; H 0.00 vs L 0.07 (2/11) | r=+0.36 p=0.296 q=1.00; H 0.43 vs L 0.38 (6/11) | r=+0.05 p=0.845 q=1.00; H 0.31 vs L 0.31 (8/27) | −.15 / +.36 / +.19 |
| `dep1_mods_read` | r=+0.64 p=0.095 q=0.24; H 1.00 vs L 1.42 (4/12) | r=-0.13 p=0.476 q=1.00; H 0.53 vs L 0.61 (15/18) | r=+0.34 p=0.134 q=0.41; H 2.12 vs L 1.97 (8/34) | +.39 / −.13 / +.42 |
| `deps1` | r=+0.30 p=0.501 q=0.56; H 57.5 vs L 50.0 (4/12) | r=-0.20 p=0.347 q=1.00; H 11.3 vs L 19.9 (15/18) | r=+0.36 p=0.137 q=0.41; H 38.8 vs L 24.0 (8/34) | +.18 / −.20 / +.22 |

FB has only 4 hidden runs, so its rank-biserials are unstable: in the FB column, r > 0 can go with a lower hidden mean when one leaky run is extreme.

### Table 5 (T3). First-attempt success (r0_pass), rank-biserial (+ = passers have more)

| measure | FB (17 pass / 4 fail) | SWE-Pro (no failures) | DS (36 / 9) |
|---|---|---|---|
| `dep_read_cov` | r=+0.25 p=0.446 q=0.72; pass 0.02 vs fail 0.01 | not testable | r=+0.00 p=1.000 q=1.00; 0.12 vs 0.13 |
| `dep_read_share` | r=+0.34 p=0.256 q=0.72; 0.06 vs 0.02 | not testable | r=-0.11 p=0.634 q=1.00; 0.14 vs 0.17 |
| `deep_read_n` | r=-0.21 p=0.539 q=0.72; 0.41 vs 0.50 | not testable | r=+0.11 p=0.570 q=1.00; 0.50 vs 0.00 |
| `caller_read_cov` | r=+0.28 p=0.395 q=0.72; 0.02 vs 0.00 | not testable | r=+0.43 p=0.043 q=0.39; 0.11 vs 0.04 |
| `dep_exec` | r=+0.15 p=0.739 q=0.83; 0.59 vs 0.25 | not testable | r=+0.06 p=1.000 q=1.00; 0.11 vs 0.00 |
| `dep_full_share` | r=+0.15 p=1.000 q=1.00; 0.06 vs 0.00 | not testable | r=+0.04 p=0.892 q=1.00; 0.30 vs 0.25 |
| `dep1_mods_read` | r=+0.25 p=0.471 q=0.72; 1.18 vs 0.50 | not testable | r=+0.04 p=0.831 q=1.00; 2.00 vs 1.78 |
| `deps1` | r=+0.54 p=0.100 q=0.72; 54.1 vs 21.8 | not testable | r=+0.03 p=0.881 q=1.00; 25.9 vs 23.9 |

DS: 4 of its 13 first-attempt failures are in Rust runs and could not be computed. Two DS coverage rows have n = 43, because 2 runs have no 1-hop dependency.

### Table 6 (T4). Dependencies vs callers within run (dep_read_cov − caller_read_cov)

| | FB | SWE-Pro | DS |
|---|---|---|---|
| mean paired difference [95% CI], p | +0.005 [−0.003, +0.012], p = .26 (n=20) | +0.036 [+0.016, +0.061], p = .0002 (n=54) | +0.016 [−0.022, +0.053], p = .41 (n=42) |
| mean dependency vs caller coverage | .019 vs .014 | .037 vs .000 | .116 vs .100 |

## Trace quotes (agent text and commands only)

1. **Interface first, then a small window** (FB, mlflow `scorers`). The agent runs `grep -n "def \|class \|feedback_value_type\|raise" mlflow/genai/judges/instructions_judge/__init__.py | head -80`, an outline of signatures. It then writes: "Checking how `InstructionsJudge` validates inputs and what the existing `make_judge` tests expect." Next it prints `sed -n 440,475p` of the same file: 19% of its lines.
2. **Grep the definition, answer a narrow question** (DS, helm-unified-manifest-stream). The agent writes: "Checking whether install relies on manifest order before deciding where to reorder." It runs `grep -n "func sortManifestsByKind" -A15 pkg/release/v1/util/kind_sorter.go`.
3. **Reading beneath because the interface hides state** (SWE-Pro, navidrome-6bd4c0f6). The agent writes: "My guess is that `auth.TokenAuth` hasn't been set up when `serveIndex` runs before any login test does. Checking:" It runs `grep -n "func Init" -A20 core/auth/auth.go | head -30`, then: "Confirmed. I'll call `auth.Init(ds)` in `serveIndex` so it doesn't rely on route order, the same way `Login` and `CreateAdmin` do." The interface did not reveal the initialisation order; the body did.
4. **Reading the implementation to reuse its structure** (DS, csstree-shorthand-expansion-compression). The agent writes: "I'm checking how the lexer's match tree is structured so I can map matched fragments onto longhands." It runs `sed -n 1,50p lib/lexer/prepare-tokens.js`, which is the whole file.
5. **Whole body, then a filtered look** (DS, dynamodb-toolbox-conditional-attribute-requirements). The agent prints a dependency in full with `cat ../parse/utils.ts`. It then writes: "Next: adding the `requiredIf` prop type and builder methods, then check(), the put parser, and update conditions. Checking how list/set/record validate their element props first." It follows with `sed -n 1,200p list/schema.ts | grep -n "throw\|elements\.props\|Error("`, a filtered look at the next dependency.

## Caveats

- **Read and exec classification is heuristic.**
  - Shell commands are parsed by rule.
  - A `sed -n '/regex/,/regex/p'` read has unknown extent and counts as partial.
  - A read piped into `grep` counts as a grep.
  - Repo-wide searches (`grep -rn`, `rg`) display lines of dependency bodies but are not counted as reads. Only searches aimed at one named file are.
  - Execution is attributed only when the executed code can be recovered: `-c`/`-e` arguments, heredocs, or scripts written earlier in the same round. Pre-existing repo scripts count only as their own module.
  - Imports that run E's code through a package entry (`import pandas`) are deliberately not counted.
- **Static import graphs.**
  - The graph does not see dynamic imports, plugin registries resolved at run time, TS path aliases (`tsconfig paths`), or Python imports inside strings.
  - Python `from pkg import Name` resolves to `pkg/__init__.py` when `Name` is not a submodule. The re-exported module is therefore one hop further. The `DEPS1X` sensitivity treats entries as facades and changes nothing material.
  - Module granularity differs: file for Python/TS/JS, package for Go. Coverage is therefore not comparable across languages, which is one reason the benchmarks are analysed separately.
  - DEPS1 can be large, especially in FB (median 44), because FB tasks change many files. Coverage ratios are then small by construction; the counts (`dep1_mods_read`) are reported alongside.
- **No Rust.** 5 DS runs (fd, pest, boa, wasmi, oxvg) are not computed, and 4 of DS's 13 first-attempt failures are among them.
- **Trust vs recall.** Not reading a dependency is read here as trusting its interface. In widely used libraries the model may know the implementation already.
- **Small groups.**
  - FB has 4 first-attempt failures and 4 hidden runs; SWE-Pro has no failures.
  - Hidden/leaky labels come from the blind trace codes (`qual_all`), which describe what the agent did, not an independent design audit.
- **Base trees.** SWE-Pro and DS trees come from depth-1 public snapshots at the base commit, with blobs over 1 MB filtered out (as `repos/fetch_repos.sh` does), because the local DS clones are partial. Graph sizes match `places_distance/graph_notes_deepswe.txt`, e.g. csstree 186 files and dateutil 22. The snapshots were deleted after the run.
- **Main thread only.** Reads by subagents are not counted, as in `xb_extract.py`.

## Not supported by these data

- That the agent **systematically reads or runs dependency implementations** instead of using interfaces. Median coverage is 0–8%. Full reads of files over 200 lines are 0–7%. Dependency execution before the first edit happens in 1 of 126 runs.
- That **scattered changes make the agent read further beneath interfaces**. No T1 measure has a CI excluding 0; only the number of dependencies in the graph grows.
- That **leaky designs (shared types or layers) push the agent beneath interfaces**. No difference survives BH. The only lead (DS dependency share) favours hidden changes.
- That **reading beneath interfaces helps or hurts first-attempt success**. All q ≥ .39, and SWE-Pro cannot be tested.
- That **low coverage means trust** rather than prior knowledge of the library (not separable here).
- Any claim about **Rust** repositories.
- Any claim about **run-to-run variance**: there is one run per task.

## Files

| File | What it is |
|---|---|
| `build_interfaces.py` | Per-run extraction. It reuses `places_distance/build_locdist.py` (prod filter, diff parsing, import resolution) and `process/build_proc.py` (shell action parser) by `exec`, as `repos/common.py` does. Outputs `interfaces_raw.csv`, `dep_files.csv` (run × touched non-E file: role, mode, share of lines shown), `exec_actions.csv` (classified exec actions, commands truncated), `quote_candidates.jsonl`, `graph_notes.txt`. |
| `stats_interfaces.py` | T1–T4 and descriptives: `interfaces_runs.csv` (one row per run, 132, with status), `interfaces_tests.csv`, `interfaces_desc.csv`. |
| `make_tables.py` → `tables_md.txt` | The tables above, generated from the CSVs. |
| `quotes_scan.py` | Lists candidate quotes; the five above were picked by hand. |
| `fetch_repos.sh` | Depth-1 fetch of the SWE-Pro and DS base commits into `./clones` (deleted after the run; rerun to recreate). |
| `run.sh` | Runs a script with the analysis virtualenv. |

Rebuild, in WSL, from this folder:

```bash
bash fetch_repos.sh
bash run.sh build_interfaces.py
bash run.sh stats_interfaces.py
bash run.sh make_tables.py
rm -rf clones
```

The scripts find their inputs at `$HOME/features/xb_analysis` (FB repos, `ds_repo_map.json`), `$HOME/features/SWE-Feat/deepswe/harness` (DS runs) and `/mnt/c/Users/$USER/SWE-Feat` (FB and SWE-Pro runs, and this repo's `places_distance/`, `process/`, `repos/run_meta.csv`, `qual_all/`).
