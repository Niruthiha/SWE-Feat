# DeepSWE: 50 tasks, and scattered vs localized changes across three benchmarks (2026-11-21 to 23)

Model: claude-opus-5-5 in Claude Code 2.1.310, one run per task, one task at a time.
- **Harness:** the 10 pilot runs used `ds-1.0`; the 40 main runs used `ds-1.1`, which adds skills off, a neutral git identity and committed-only grading.
- **Rounds:** round 0 is Datacurve's `instruction.md`, unchanged. Later rounds send only a fixed "not passing yet" message. Each task is capped at 20 rounds.
- **Interactive page:** charts with hover and toggles are in the private artifact "Scattered vs localized changes" (link in the session).

## 1. Results

| | Runs | Passed round 0 | Passed in the end, working tree | Passed in the end, committed only |
|---|---|---|---|---|
| Pilot (ds-1.0) | 10 | 5 | 6 | not recorded |
| Main (ds-1.1) | 40 | 32 | 37 | 36 |
| **All** | **50** | **37** | **43** | |

- **Main-run failures:**
  - **boa:** 16/17 target tests in every round for 20 rounds.
  - **termenv:** 34/35 in every round for 20 rounds.
  - **gql:** all 17 target tests passed but 1 of 811 existing tests broke. In its final rounds it slipped to 16/17 target tests.
- **Graded on committed work only, valibot also fails.** Its fix was left uncommitted.
- **Pilot failures:** all four were 1–5 tests short from round 0 (see `PILOT_REPORT.md`).
- **Converting after round 0 is rare.** It happened in fd (round 3), ipython and textual-kitty (round 1), bandit-incremental (round 1), oxvg (round 3) and scc (round 12, the only late conversion). No failure improved after round 0; all 7 failures ran to the round cap.
- **Cost:** $265.88 at list price ($71.82 pilot + $194.06 main).
  - 21 main-run attempts used an API key ($85.17), and the rest used the subscription. Effort did not differ by auth (tool calls p .81, round-0 cost p .27).
  - Two runs were stopped by usage limits, termenv on the API key and adaptix on the subscription. Both were marked invalid and re-run from scratch, so neither counts as a result.
- **Audit:**
  - **Validation:** all 40 new tasks passed (reference passes, empty change fails).
  - **Checkpoints:** all 8 were clean (5, 10, …, 40, plus the final one). Checkpoint 5 first halted on an audit false positive: the bare word "conflict" matched go-git's test names. The regex was fixed and the checkpoint re-run.
  - **Re-grades:** every final diff was re-graded in a fresh container, and all of them reproduced the recorded result.
  - **Isolation:** only Anthropic hosts got through the egress proxy, and there were no hidden-path probes, web tools or credential strings.
- **Existing-test edits** (non-halting flags, all checked by hand):
  - **mobly:** `mobly/base_test.py` is library source, not a test.
  - **scriggo:** the agent removed 25 `// skip: method declarations not supported` lines from Go-compat testdata. This enables tests for the feature it built, so it is not weakening.
  - **yjs:** the agent registered its new test module in `tests/index.js`, which the hidden test patch overwrites.
  - **kombu:** the agent changed one assertion from `_put` to `put` to match its refactor. With the original assertion, `test_Topic::test_deliver` fails on the agent's code. The reference solution makes the same `_put` → `put` change, and that test is not in the graded pass-to-pass list, so no graded regression is hidden.

| # | Task | Lang | Phase | Result (working tree) | Committed only | Rounds | Ref. files / units | Needed files | Agent files / units | In ref. / extra | Ref. lines | Tool calls r0 | Cost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | dateutil-rfc5545-timezone-interop | python | pilot | PASS (r0) | n/a | 1 | 1 / 1 | 1 | 1 / 1 | 1 / 0 | 702 | 29 | $1.85 |
| 2 | csstree-shorthand-expansion-compression | js | pilot | **FAIL** | n/a | 20 | 3 / 1 | 3 | 3 / 1 | 2 / 1 | 448 | 25 | $15.70 |
| 3 | dasel-html-document-format | go | pilot | PASS (r0) | n/a | 1 | 4 / 1 | 4 | 4 / 2 | 3 / 1 | 959 | 27 | $1.34 |
| 4 | fd-deterministic-multi-key-sorting | rust | pilot | PASS (round 3) | n/a | 4 | 5 / 1 | 5 | 7 / 1 | 5 / 2 | 572 | 30 | $4.21 |
| 5 | koota-query-predicates | ts | pilot | PASS (r0) | n/a | 1 | 17 / 1 | 14 | 14 / 1 | 9 / 5 | 721 | 35 | $2.10 |
| 6 | clack-async-autocomplete-options | ts | pilot | **FAIL** | n/a | 20 | 4 / 2 | 3 | 5 / 2 | 3 / 2 | 505 | 20 | $13.64 |
| 7 | abs-module-cache-flags | go | pilot | PASS (r0) | n/a | 1 | 4 / 3 | 4 | 3 / 2 | 2 / 1 | 605 | 26 | $1.00 |
| 8 | pest-character-class-coalescing | rust | pilot | **FAIL** | n/a | 20 | 5 / 4 | 4 | 6 / 5 | 5 / 1 | 441 | 20 | $10.09 |
| 9 | helm-array-merge-strategies | go | pilot | **FAIL** | n/a | 19 | 10 / 6 | 8 | 17 / 9 | 10 / 7 | 514 | 38 | $18.04 |
| 10 | python-statemachine-state-data-scoping | python | pilot | PASS (r0) | n/a | 1 | 17 / 6 | 12 | 15 / 5 | 14 / 1 | 418 | 70 | $3.85 |
| 11 | mobly-grouped-test-barriers | python | main | PASS (r0) | PASS | 1 | 2 / 1 | 2 | 2 / 1 | 2 / 0 | 62 | 25 | $1.46 |
| 12 | textual-richlog-follow-state | python | main | PASS (r0) | PASS | 1 | 3 / 1 | 2 | 4 / 2 | 3 / 1 | 542 | 39 | $1.80 |
| 13 | go-git-worktree-merge-conflicts | go | main | PASS (r0) | PASS | 1 | 3 / 1 | 3 | 5 / 2 | 2 / 3 | 976 | 26 | $1.76 |
| 14 | katex-multicolumn-array-spans | ts | main | PASS (r0) | PASS | 1 | 4 / 1 | 3 | 3 / 1 | 2 / 1 | 532 | 30 | $2.01 |
| 15 | httpx-multipart-response-parsing | python | main | PASS (r0) | PASS | 1 | 5 / 1 | 3 | 3 / 1 | 3 / 0 | 547 | 31 | $1.08 |
| 16 | testem-per-launcher-reports | js | main | PASS (r0) | PASS | 1 | 6 / 1 | 6 | 7 / 1 | 6 / 1 | 426 | 24 | $0.83 |
| 17 | boa-hierarchical-evaluation-cancellation | rust | main | **FAIL** | **FAIL** | 20 | 7 / 1 | 5 | 16 / 1 | 7 / 9 | 500 | 36 | $31.67 |
| 18 | yjs-map-conflict-detection | js | main | PASS (r0) | PASS | 1 | 8 / 1 | 6 | 6 / 1 | 5 / 1 | 607 | 21 | $1.25 |
| 19 | pebble-durability-wait-apis | go | main | PASS (r0) | PASS | 1 | 8 / 1 | 8 | 8 / 1 | 7 / 1 | 614 | 31 | $1.53 |
| 20 | vitest-duration-sharding | ts | main | PASS (r0) | PASS | 1 | 10 / 1 | 9 | 11 / 1 | 6 / 5 | 757 | 19 | $0.91 |
| 21 | wasmi-trap-coredumps | rust | main | PASS (r0) | PASS | 1 | 11 / 1 | 11 | 14 / 1 | 11 / 3 | 603 | 76 | $4.11 |
| 22 | kysely-window-grouping-helpers | ts | main | PASS (r0) | PASS | 1 | 15 / 1 | 15 | 18 / 1 | 12 / 6 | 725 | 39 | $1.66 |
| 23 | valibot-recursive-schema-composition | ts | main | PASS (r0) | **FAIL** | 1 | 22 / 1 | 22 | 29 / 2 | 8 / 21 | 790 | 70 | $5.01 |
| 24 | dynamodb-toolbox-conditional-attribute-requirements | ts | main | PASS (r0) | PASS | 1 | 36 / 1 | 16 | 47 / 1 | 34 / 13 | 573 | 63 | $2.81 |
| 25 | oxvg-structural-selector-preservation | rust | main | PASS (round 3) | PASS | 4 | 3 / 2 | 3 | 7 / 2 | 2 / 5 | 743 | 66 | $12.73 |
| 26 | anko-default-function-arguments | go | main | PASS (r0) | PASS | 1 | 3 / 2 | 2 | 8 / 4 | 1 / 7 | 427 | 23 | $1.13 |
| 27 | ipython-session-bundle-replay | python | main | PASS (round 1) | PASS | 2 | 3 / 2 | 3 | 4 / 2 | 2 / 2 | 479 | 16 | $2.98 |
| 28 | mashumaro-flattened-dataclass-fields | python | main | PASS (r0) | PASS | 1 | 3 / 2 | 3 | 4 / 3 | 2 / 2 | 503 | 36 | $1.69 |
| 29 | igel-persist-feature-schema | python | main | PASS (r0) | PASS | 1 | 5 / 2 | 5 | 5 / 2 | 4 / 1 | 524 | 23 | $0.96 |
| 30 | textual-kitty-key-phases | python | main | PASS (round 1) | PASS | 2 | 6 / 2 | 3 | 8 / 2 | 3 / 5 | 429 | 30 | $1.58 |
| 31 | query-persist-restored-query-state | ts | main | PASS (r0) | PASS | 1 | 6 / 2 | 5 | 5 / 2 | 4 / 1 | 640 | 30 | $1.11 |
| 32 | kgateway-consistent-hash-policy | go | main | PASS (r0) | PASS | 1 | 8 / 2 | 7 | 6 / 2 | 6 / 0 | 885 | 43 | $1.86 |
| 33 | bandit-interprocedural-taint-checks | python | main | PASS (r0) | PASS | 1 | 8 / 2 | 8 | 12 / 2 | 2 / 10 | 680 | 24 | $1.25 |
| 34 | termenv-preserve-ansi-resets | go | main | **FAIL** | **FAIL** | 20 | 8 / 2 | 8 | 6 / 3 | 3 / 3 | 472 | 12 | $7.84 |
| 35 | scc-bounded-memory-spilling | go | main | PASS (round 12) | PASS | 13 | 11 / 2 | 11 | 4 / 2 | 3 / 1 | 868 | 48 | $20.33 |
| 36 | wazero-multi-module-snapshots | go | main | PASS (r0) | PASS | 1 | 14 / 2 | 2 | 5 / 1 | 3 / 2 | 480 | 9 | $0.51 |
| 37 | abs-stepped-slices | go | main | PASS (r0) | PASS | 1 | 3 / 3 | 3 | 3 / 3 | 3 / 0 | 464 | 25 | $0.92 |
| 38 | fastapi-deprecation-response-headers | python | main | PASS (r0) | PASS | 1 | 4 / 3 | 4 | 4 / 3 | 4 / 0 | 770 | 19 | $0.80 |
| 39 | aiomonitor-task-snapshots-diff | python | main | PASS (r0) | PASS | 1 | 4 / 3 | 4 | 6 / 3 | 4 / 2 | 548 | 15 | $1.17 |
| 40 | psd-tools-blend-range-api | python | main | PASS (r0) | PASS | 1 | 4 / 3 | 4 | 4 / 3 | 4 / 0 | 401 | 24 | $0.98 |
| 41 | kombu-virtual-queue-dead-lettering | python | main | PASS (r0) | PASS | 1 | 6 / 3 | 5 | 5 / 3 | 5 / 0 | 574 | 25 | $1.38 |
| 42 | bandit-incremental-cache-control | python | main | PASS (round 1) | PASS | 2 | 6 / 3 | 5 | 7 / 3 | 3 / 4 | 627 | 27 | $2.37 |
| 43 | gql-incremental-graphql-delivery | python | main | **FAIL** | **FAIL** | 20 | 7 / 3 | 6 | 10 / 3 | 6 / 4 | 440 | 44 | $46.46 |
| 44 | adaptix-name-mapping-aliases | python | main | PASS (r0) | PASS | 1 | 8 / 3 | 7 | 5 / 3 | 5 / 0 | 458 | 49 | $2.41 |
| 45 | helm-unified-manifest-stream | go | main | PASS (r0) | PASS | 1 | 12 / 3 | 7 | 9 / 3 | 7 / 2 | 463 | 43 | $1.85 |
| 46 | goreleaser-retry-publish-auditing | go | main | PASS (r0) | PASS | 1 | 7 / 5 | 7 | 5 / 5 | 4 / 1 | 585 | 30 | $1.44 |
| 47 | scriggo-method-declarations | go | main | PASS (r0) | PASS | 1 | 18 / 5 | 18 | 21 / 5 | 13 / 8 | 831 | 201 | $14.12 |
| 48 | expr-try-catch-errors | go | main | PASS (r0) | PASS | 1 | 11 / 6 | 11 | 16 / 8 | 10 / 6 | 442 | 66 | $3.74 |
| 49 | arcane-drift-detection-baselines | go | main | PASS (r0) | PASS | 1 | 14 / 6 | 10 | 14 / 6 | 14 / 0 | 938 | 29 | $1.80 |
| 50 | narwhals-rolling-window-suite | python | main | PASS (r0) | PASS | 1 | 11 / 7 | 7 | 14 / 9 | 11 / 3 | 724 | 59 | $2.76 |

"Needed files" counts the reference files the hidden tests need (leave-one-file-out). csstree is counted at its 20-round cap.

## 2. Does spread matter? Three benchmarks, one method

**Data:** FeatureBench 21 runs, SWE-bench Pro 61, DeepSWE 50. All three use the same isolation and the same model. The methods are those of `analysis/STATISTICS.md`:
- **Spread** is measured on the agent's own final diff, production code only.
- **Size adjustment:** the residual of log10(measure) on log10(lines changed), fitted within each benchmark.
- **p-values:** Spearman ρ with two-sided permutation p (B = 4,000).
- **Correction:** Benjamini–Hochberg q within each benchmark × table × adjustment.
- **Inference:** within a benchmark only.

**Behaviour** comes from the round-0 transcript, with one extractor applied to all 132 runs (`analysis/xbench/xb_extract.py`). Against the published SWE-Pro/FB table its counts agree closely: tool calls ρ .89/.99, searches .93/.88, gold shape 1.00/.97. The navigation measures use a different definition: all reference files rather than only test-required ones.

**Minimum detectable |ρ|** (α .05, power .8): FeatureBench .58, SWE-bench Pro .35, DeepSWE .39.

### 2a. Effort grows with files and directories beyond size, but not with package units

| Size-adjusted ρ (q) | FeatureBench | SWE-bench Pro | DeepSWE |
|---|---|---|---|
| files changed ~ files read | +.65 (.004) | +.30 (.08) | **+.55 (.007)** |
| files changed ~ searches | +.62 (.007) | +.26 (.08) | **+.43 (.02)** |
| files changed ~ tool calls | +.60 (.01) | +.27 (.08) | +.33 (.07) |
| directories changed ~ tool calls | **+.76 (.002)** | +.29 (.08) | +.22 (.16) |
| focus (share in largest file) ~ files read | −.52 (.02) | −.34 (.08) | **−.42 (.02)** |
| files changed ~ cost, round 0 | +.59 (.01) | +.17 (.27) | +.29 (.15) |
| **package units changed (agent) ~ files read** | n/a | n/a | **+.14 (.52)** |
| **package units (task) ~ tool calls** | n/a | n/a | **+.06 (.78)** |
| tests with q < .05, size-adjusted effort table | 21 / 24 | 0 / 24 | 8 / 42 |

- **Files and directories:** in FeatureBench and DeepSWE, more files and directories go with more reading and searching even at equal lines changed. In SWE-bench Pro, the median change is 1 file and the same signs appear, but nothing survives correction (best q .08).
- **Package units carry no effort signal beyond file count.** That holds for the agent's own change and for the task's reference (|ρ| ≤ .15, all p ≥ .33). Crossing a package boundary costs nothing extra; touching more files does.
- **The effect is on reading, not money.** Size-adjusted cost tracks spread weakly outside FeatureBench.
- **DeepSWE main run only (n = 40):** files changed ~ files read stays at +.50 (q .01).

### 2b. Localized vs scattered, with lines of code held fixed (stratified, no linear model)

Rank-biserial r is computed within terciles of lines changed, with labels shuffled within terciles.

- **SWE-bench Pro** (26 multi-directory vs 35 one-directory runs). Scattered runs spent more calls before the first edit (r +.39, p .017), searched more (search share r +.37, p .022), and more often found reference files through search (r +.30, p .034). None survive correction (q ≥ .23).
- **FeatureBench:** scattered runs used far more calls, searches and reads (r +.90 to +1.00, p ≤ .011, q .08), but against only 4 localized runs.
- **DeepSWE:** only 4 runs stayed in one directory. Splitting by task package units (19 single-unit vs 31 multi-unit tasks), nothing differs at equal size: effort |r| ≤ .13, and pass rate is also flat.

### 2c. What goes with failing (DeepSWE, 7 final failures; FeatureBench, 4 round-0 failures)

- **No spread measure predicts pass/fail after correction.** Files, directories, dispersion, focus, and agent or task package units all give q ≥ .17 in both benchmarks.
  - By task package units, the final pass rate was 17/19 (1 unit), 11/13 (2), 9/10 (3), 0/1 (4), 2/2 (5), 3/4 (6) and 1/1 (7).
  - By language: Go 14/16, Python 17/18, TS 7/8, JS 2/3, Rust 3/5.
- **Behavioural leads (uncorrected p < .05, q ≥ .29):**
  - Failing runs more often edited reference files whose path they had never seen in tool output, i.e. by recall or convention. Round 0: r −.41, p .02; final: r −.47 size-adjusted, p .048.
  - Under committed-only grading, failing runs had a higher search share (r −.49, p .03).
  - Re-test these; they are not findings.
- **Two leads are artifacts, as the verifier flagged.** "First seen via code it read" and "subagent calls" are non-zero in only 2 and 1 DeepSWE runs. Residualising them on size turns them into a size proxy, so they are excluded from the page.
- **The 7 failures sit in the middle of the size range** (440–514 reference lines). They are neither the largest nor the most scattered tasks.

### 2d. How the agents navigated: blind reading of 25 traces

A separate reader coded 25 round-0 traces with a fixed codebook, blind to benchmark, outcome and spread. The sample was 11 DeepSWE, 8 SWE-Pro and 6 FeatureBench runs: the most localized and most scattered within each half of the size range. Codes were joined with the runs afterwards.

| Code | Localized (one directory, 12) | Scattered (13) |
|---|---|---|
| Main way it found the files | recall 4, following references 4, structure 3, search 1 | search 6, mixed 5, structure 1, references 1 |
| Exploration before the first edit | shallow 7, moderate 2, deep 3 | shallow 2, moderate 5, deep 6 |
| Explicit plan before editing | 1 | 4 |
| Reasons about cross-module wiring | yes 4, partial 7, no 1 | **yes 13** |
| Edit pattern | single file 5, file by file 7 | file by file 11, interleaved 2 |
| New files discovered after editing began (mean) | 0.25 | 1.6 |

**Recurring mechanisms in the scattered runs:**
- **Sibling as a map:** the agent greps for the nearest existing feature and copies its layout across layers. "Now compliant protocols, polars, pandas-like, dask."
- **Callers first:** it searches for the callers of an API before changing it, then changes the definition and every caller together.
- **A long reading phase, then one wiring pass.**
- **Custom gap scanners in stripped repos:** "I'll write a quick undefined-name checker since no linter is installed."
- **Late discovery even so:** "Another missing piece: the versioning module…"

**Localized runs** went straight to one file, often by recall or convention (opening a file whose path no prompt or output had shown) or by following references, and sometimes knowingly left related places alone ("the existing components don't use it yet").

**The two failing runs in the sample** (boa, helm) explored deeply and reasoned about the wiring. Their failures were near misses, not navigation failures.

This is the mechanism behind 2a: scattering costs effort because the agent must *find* more files, and it finds them by searching for siblings and callers rather than by reading code. It does not cost success, because the agents that scatter also plan the wiring.

### 2e. Independent verification

A separate agent re-implemented V1–V6 from `runs.csv` and `STATISTICS.md` alone: its own code, seed and B = 5,000, with no access to these numbers. The report is in `analysis/xbench/verify/`.
- **Size-adjusted correlations:** reproduced to within ±.01. For example, DeepSWE files ~ files read .5536 vs .554, and FeatureBench directories ~ tool calls .7626 vs .763.
- **Package units:** the same null.
- **Outcome tests:** the same leads, none surviving correction.
- **Logit of final pass on log lines + package units:** no effect (LLR p .47). It is misspecified, because all failures sit at mid size.
- **Data points it raised:**
  - FeatureBench agents changed exactly the reference's files in 21/21 runs. Checked: the diffs differ from the reference byte for byte, and the line counts match the published `agentshape.csv`. These tasks strip code from specific files.
  - `files_read` can exceed the number of read calls, because one `cat` reads several files.
  - SWE-Pro has heavy ties: median 1 directory.

**Correction (2026-11-24).** The first version of this analysis read FeatureBench's *original* task statement, which lists
interface paths, instead of the goal-only prompt the agents received. Fixed in `xb_extract.py`. FeatureBench "reference file
named in the prompt" is now 0 % (was 33 %); those files move to "edited unseen" (7 % → 25 %) and "seen in search output"
(45 % → 55 %). The 6 FeatureBench traces in the blind sample were re-coded with the true prompt: 4 first moves recoded from
"prompt-named file" to recall/structure. No effort or outcome result changed; SWE-bench Pro and DeepSWE were read correctly.

**Prompt cues (`analysis/xbench/prompt_cues.csv`).** Tasks whose prompt names at least one reference production file:
DeepSWE 5/50, SWE-bench Pro 4/61, FeatureBench 0/21. Naming at least one new function/class the reference adds:
DeepSWE 29/50, SWE-bench Pro 31/61, FeatureBench 0/21 (whole-word match, names ≥ 4 characters).

## 3. Caveats

- **Design:** associational; one seed per task; few failures (7 DeepSWE, 4 FeatureBench, 0 SWE-Pro).
- **Thin cells:** few DeepSWE runs stay in one directory (4), so localized-vs-scattered comparisons rely on package units or on SWE-Pro.
- **Pilot runs** were not graded committed-only, and their git identity and skills were not held constant.
- **Confounds:** benchmarks differ in prompt style, language, repos and memorisation, so compare within a benchmark only.
- **Navigation-source measures** are heuristics over tool output and cover all reference files, unlike the published SWE-Pro/FB table.

## Files

- **`analysis/xbench/`:**
  - `xb_extract.py` builds the run table;
  - `xb_stats.py` runs the tests, with output in `xb_stats.txt` and `xb_stats.json`;
  - `xb_runs_merged.csv` is the run table;
  - `qual_codes.csv` holds the trace codes;
  - `verify/` holds the independent check.
- **`deepswe/harness/runs/`:** run folders, logs, `full_audit.*`, `full_regrade.tsv` and `checkpoint-*.txt`.
- **`deepswe/lists/full_spread.tsv`:** the agent's spread next to the task's spread.
