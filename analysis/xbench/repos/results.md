# Do the benchmark differences come from the repositories and task construction ("starting points")?

Data: 132 finished Claude Code (Opus 5.5) runs, one per task. FeatureBench (FB) has 21 runs in 6 Python repos. SWE-bench Pro (SWE-Pro) has 61 runs in 10 repos. DeepSWE (DS) has 50 runs in 46 repos. All effort measures are from round 0.
"Places" = distinct hunk-header contexts in the round-0 agent diff (`a0_units`), as in `../ana_dist`.
Everything is observational. Benchmarks are analysed separately; the only pooled models are the exploratory step-4 interaction models, which include benchmark fixed effects.

## Plain-language findings

**1. The three places → tool-calls correlations cannot be told apart statistically. This is the headline.**
- I reproduced the partial Spearman ρ (controlling log lines and mean directory distance) exactly from `runs_locdist.csv`. Bootstrap 95% CIs use 4,000 resamples of runs:
  - FB +0.59 [+0.06, +0.87]
  - SWE-Pro +0.46 [+0.24, +0.63]
  - DS +0.46 [+0.18, +0.68]
- Pairwise differences:
  - FB − SWE-Pro +0.13: bootstrap CI [−0.43, +0.50], Fisher-z p = .52
  - FB − DS +0.13: [−0.45, +0.53], p = .54
  - SWE-Pro − DS 0.00: [−0.32, +0.33], p = .99
- Three-group heterogeneity (Cochran Q on Fisher z) = 0.46, p = .80. The inverse-variance pooled ρ is 0.48.
- With FB at n = 21, the smallest difference this design could detect (80% power) is about 0.8 in Fisher-z units, roughly ρ = .46 vs .86. "FB +.59 vs .46" is therefore well inside noise.
- The defensible statement is: one effect of about ρ ≈ .45–.5 in all three benchmarks.

**2. The size of each ρ depends on how widely places vary (range restriction). The benchmarks barely overlap in task size.**
- Medians of round-0 places / lines: FB 19 / 562, SWE-Pro 3 / 49, DS 11 / 546.
- SD of log10 places: FB 0.40, SWE-Pro 0.38, DS 0.28. DS has the narrowest range.
- The benchmarks' 10th–90th-percentile windows on places *and* lines have no common region at all.
- Restricting all three benchmarks to a common window of places:
  - Places 3–30: FB +0.36 [−0.42, 0.94] (n = 13), SWE-Pro +0.31 [+0.01, 0.59] (n = 36), DS +0.33 [−0.04, 0.60] (n = 44).
  - Places 4–20: +0.27, +0.19, +0.18; all CIs include 0.
  - Within a common range the three are again alike and smaller.
- Correcting each ρ to a common SD of log places (Thorndike case 2; rough when applied to a partial ρ) gives FB .55, SWE-Pro .44, DS .55.

**3. Repo clustering matters for FB, not for SWE-Pro. DS cannot be tested within repos.**
- **SWE-Pro** keeps its ρ within repos:
  - repo-demeaned ranks +0.48 [+0.34, +0.67]
  - within-repo ranks +0.47 [+0.35, +0.67]
  - cluster bootstrap by repo [+0.32, +0.62]
  - leave-one-repo-out range .41–.49
- **FB:**
  - The within-repo point estimates survive: demeaned +0.74 [+0.13, +0.94]; within-repo ranks +0.60 [−0.24, +0.90].
  - The cluster bootstrap over its 6 repos gives [−0.08, +0.89].
  - About half of the rank variance of FB tool calls (51%), lines (44%) and distance (43%) lies between repos, versus 10–21% in SWE-Pro.
  - With 6 clusters, FB's ρ is not distinguishable from 0 once repo clustering is respected. Leave-one-repo-out range: .41 (without sphinx) to .67 (without xarray).
- **DS:** 46 repos for 50 runs. Only 8 runs share a repo, so a within-repo estimate is not possible. The cluster bootstrap is essentially the run bootstrap: [+0.17, +0.68].

**4. The repositories differ a lot, but these differences do not line up with the effect sizes.**
- Medians per run, with each run counted at its repo's base commit (task-language production code, xb_extract `prod()` filter):
  - FB: 232 files, 87k LOC, mean directory depth 2.25, 7.3 files per directory.
  - SWE-Pro: 314 files, 56k LOC, depth 2.71. Its mean is 1,650 files, driven by protonmail/webclients (4,100 TS files, depth 4.9, 15 runs). It also has the most package units and manifest roots.
  - DS: 162 files, 24k LOC, depth 2.26. These are the smallest repos.
- Import-graph density is not comparable across languages. Go packages are complete cliques in this graph, so the median density is 0.20 for SWE-Pro Go vs 0.002 for SWE-Pro TS.
- Mean shortest path is similar everywhere: 2.6 / 2.65 / 2.4.
- The structure of the reference change is similar across benchmarks, KW p ≥ .24 for both measures below:
  - Reference-file pairs within 1 import hop: .45 / .46 / .56.
  - Mean import hops from the first edited file to the other reference files: 1.6 / 1.7 / 1.9.
- The one structural difference is directory distance from the first edited file to the other reference files. It is twice as large in SWE-Pro (3.05 vs 1.50 FB, 1.44 DS) because SWE-Pro's TS monorepos are deep. Import distance does not differ.

**5. The starting points differ sharply by task construction. The agent's first move does not.**
- **What the prompt names:**
  - FB prompts (the goal-only rewrite) are almost free of code: 0.2 backticked spans and 0.6 "specific" identifiers (defined in ≤3 production files) per prompt.
  - SWE-Pro: 31 spans and 4.4 specific identifiers. DS: 16 spans and 3.7.
  - Share of reference files the prompt points to, by path or by a specific identifier they define: FB 0.06 [0.01, 0.12], SWE-Pro 0.31 [0.22, 0.40], DS 0.23 [0.16, 0.30].
  - No benchmark names reference *paths*: 0–4% of reference files.
- **FB masking:** the benchmark deletes the feature code before the agent starts. At base + `mask.patch`, 69% [56, 81] of FB reference files carry a static "dangling" signal:
  - 57% have names that became undefined inside the file, or `__all__` entries that no longer exist;
  - 25% are imported by other files through a name that no longer exists.
- **Errors seen before the first edit:** import or name errors referring to a reference file appear in 24% of FB runs, 20% of DS runs and 2% of SWE-Pro runs.
- **First moves are the same in all three benchmarks:**
  - The first file the agent opens is a reference file in 86% / 80% / 86% of runs (KW p = .68), at about tool call 1.
  - That file is almost never named by the prompt (0–4%).
  - The agent goes straight to a change site in every benchmark, from repository knowledge or search, not from the prompt.
- **First edit:** the first edited file is a reference file in 95% of FB and 97% of SWE-Pro runs but only 60% of DS runs (p < .001). DS agents often start editing a file outside the reference solution.
- **How reference files are first found (`nav_*`, weighted by reference files):**
  - Search: FB 59%, SWE-Pro 28%, DS 19%.
  - Never touched: FB 7%, SWE-Pro 54%, DS 34%.
  - So FB agents find nearly every reference file, mostly by searching. This fits a construction in which the reference set is exactly what the hidden tests require and the masked names can be grepped. It is a property of the benchmark, not of the repos.

**6. Linking starting points to the places → effort slope (exploratory, pooled n = 132, benchmark fixed effects).**
- One moderator stands out: the more of the reference files the prompt points to, the flatter the places → tool-calls slope.
  - Interaction −0.13 per SD [−0.21, −0.05], BH q = .04 across 12 moderators, with benchmark-specific intercepts.
  - −0.11 [−0.19, −0.04], q = .11, when every benchmark also gets its own places slope.
  - Read: when the prompt already points at the change sites, each extra place costs fewer tool calls.
- Repo size and directory depth weaken the slope only in the weaker specification: files −0.11 [−0.21, −0.01], depth −0.10 [−0.19, −0.01], q = .12. With benchmark-specific slopes, all CIs include 0.
- No moderation by LOC, files per directory, import-graph density or shortest path, prompt length, or how the agent found the files.
- FB masking does not moderate the slope within FB: discoverable share × places = −0.01 [−0.18, +0.17], n = 21.

**7. The "distance matters only in FB" result is partly real and partly a matter of scale.**
- Per directory hop (unstandardised, controlling log lines and files), FB tool calls rise by about 23% per hop: slope 0.091 log10 [0.049, 0.142]. SWE-Pro: 0.005 [−0.022, 0.028]. DS: 0.026 [−0.022, 0.080].
- Differences in that slope: FB − SWE-Pro [+0.04, +0.14], p = .002. FB − DS [−0.003, +0.13], p = .06.
- In standardised β the differences are not significant:
  - FB +0.29 [0.14, 0.45] vs SWE-Pro +0.06 [−0.21, 0.31] vs DS +0.14 [−0.12, 0.44]
  - FB − SWE-Pro [−0.06, +0.55]; FB − DS [−0.18, +0.45]
  - SWE-Pro distance has a large SD (2.4 vs 1.0 in FB) and is 0 for the 52% of single-file diffs.
- Repo and starting-point covariates do not explain FB's extra distance slope:
  - Fully interacted pooled model, FB − others per hop: +0.079 [0.031, 0.134].
  - It stays between +0.064 and +0.080, with every CI excluding 0, after adding distance × (directory depth, LOC, graph shortest path, prompt pointing or seed import hops).
  - Within FB, adding depth and LOC leaves β = 0.27 [−0.06, 0.46], and seed import hops leave 0.29 [0.09, 0.49].
- With FB repo fixed effects (within-repo only), β = 0.22 [−0.36, 0.51]. Most of FB's distance information is between its 6 repos (43% of the rank variance), so a repo-level confound cannot be excluded. The covariates I measured do not account for it.

**8. The miss-odds contrast "×3.44 per import hop in FB vs ×1.29 per directory hop in SWE-Pro" compared two different metrics. On the same metric FB and SWE-Pro agree.**
- SWE-Pro import hops had not been computed before. With import graphs built from GitHub snapshots at each base commit (build_locdist code):
  - SWE-Pro: OR 3.28 [1.10, 9.77] per import hop, 15 informative runs, leave-one-run-out 2.75–4.85.
  - FB: OR 3.44 [1.50, 7.89].
- Per directory hop: FB 1.48 [0.91, 2.42], SWE-Pro 1.29 [1.07, 1.55].
- In a pooled within-run conditional logit:
  - FB vs SWE-Pro ratio of per-hop ORs: import 0.75 [0.21, 2.68], directory 0.90 [0.54, 1.49].
  - The joint test across the three benchmarks for directory hops gives p = .07.
- **Validation of the rebuilt graphs:** the GitHub snapshots reproduce the earlier DS graphs (built from the docker images) exactly: reference-pair hops 45/45 runs, per-file hops 341/341. They also reproduce the FB graphs exactly.

**9. DS's "reads far files early" pattern is fragile and is not explained by repo or prompt characteristics.**
- DS per import hop for "missed before the first edit": OR 0.63 [0.45, 0.88]. It differs from FB: ratio 0.20 [0.08, 0.47].
- That estimate rests on a few runs:
  - leave-one-run-out range 0.60 to 1.88
  - the 3 informative TypeScript runs alone: 0.51 [0.33, 0.77]
  - without TS/JS runs: 1.79 [0.69, 4.69] (Go 3.21, Python 1.00)
- Pooled moderation:
  - Per-hop miss odds are smaller in repos with longer mean shortest paths: ratio 0.66 per SD [0.51, 0.86].
  - They are smaller in deeper trees: 0.53 [0.31, 0.93] for import hops; 0.75 [0.56, 1.00] for directory hops.
  - They are larger in Go repos: 5.3 [1.3, 21].
  - With shortest path or depth in the model, the DS-vs-FB difference loses significance (0.59 [0.20, 1.79]; 0.44 [0.14, 1.32]). Language composition and graph shape are therefore confounded with "benchmark" here, and the data cannot separate them.
- Prompt symbol cues explain the "edit near" half, not the "read far" half.
  - A reference file that defines a specific prompt identifier is far less likely to be left out of the round-0 diff:
    - DS: OR 0.14 [0.03, 0.73]; 6% vs 23% left out.
    - SWE-Pro: OR 0.06 [0.01, 0.56]; 22% vs 63%.
  - Adding the cue leaves the DS hop ORs essentially unchanged: missed 0.58, not-in-r0 1.75.
- FB masking signals do not predict which FB files are found before the first edit:
  - any signal: OR 0.91 [0.32, 2.61]
  - dangling import: 1.30 [0.49, 3.45]
  - self-undefined name: 0.58 [0.23, 1.50]
  - Adding them leaves the FB import-hop OR at 3.35–3.57.

## Tables

### T1. Places → round-0 tool calls, partial Spearman (controls: log lines, mean dir distance) — `s1_rho_boot.csv`, `s1_rho_contrasts.csv`, `s1_within_repo.csv`

| | FB | SWE-Pro | DS |
|---|---|---|---|
| n runs / repos | 21 / 6 | 61 / 10 | 50 / 46 |
| ρ [run bootstrap 95% CI, B=4000] | +0.59 [+0.06, +0.87] | +0.46 [+0.24, +0.63] | +0.46 [+0.18, +0.68] |
| cluster (repo) bootstrap CI | [−0.08, +0.89] | [+0.32, +0.62] | [+0.17, +0.68] |
| repo-demeaned ranks (within repo) | +0.74 [+0.13, +0.94] | +0.48 [+0.34, +0.67] | n/a (8 runs in 4 repos) |
| within-repo ranks | +0.60 [−0.24, +0.90] | +0.47 [+0.35, +0.67] | n/a |
| leave-one-repo-out range | .41–.67 | .41–.49 | .42–.53 (LOO run-level repos) |
| between-repo share of rank variance (places / tool calls / lines / distance) | .26 / .51 / .44 / .43 | .11 / .18 / .10 / .21 | ≈1 (one run per repo) |
| places: median, P10–P90, SD(log10) | 19, 4–46, 0.40 | 3, 1–9, 0.38 | 11, 5–31, 0.28 |
| common window places 3–30: n, ρ [CI] | 13, +0.36 [−0.42, 0.94] | 36, +0.31 [+0.01, 0.59] | 44, +0.33 [−0.04, 0.60] |
| corrected to common SD (Thorndike, rough) | .55 | .44 | .55 |

| contrast | Δρ | bootstrap 95% CI | Fisher z p |
|---|---|---|---|
| FB − SWE-Pro | +0.13 | [−0.43, +0.50] | .52 |
| FB − DS | +0.13 | [−0.45, +0.53] | .54 |
| SWE-Pro − DS | 0.00 | [−0.32, +0.33] | .99 |
| 3-group Q | 0.46 | | .80 |

### T2. Repositories at base commit (run-weighted mean [95% CI] and median; task-language production code) — `a2_repo_by_bench.csv`, `a2_per_repo.csv`, `a2_by_language.csv`, `repo_metrics.csv`

| measure | FB | SWE-Pro | DS | KW p |
|---|---|---|---|---|
| production source files | 371 (med 232) | 1651 (med 314) | 233 (med 162) | <.001 |
| production LOC | 119k (med 87k) | 183k (med 56k) | 35k (med 24k) | <.001 |
| dir depth mean / max (medians) | 2.25 / 3 | 2.71 / 5 | 2.26 / 4 | .004 / <.001 |
| files per directory | 7.8 | 5.7 | 6.4 | .005 |
| dirs holding source (package units), median | 31 | 71 | 20 | <.001 |
| manifest roots, median | 2 | 5 | 2 | .002 |
| import graph: median density | 0.05 | 0.06 | 0.09 | .06 (not comparable across languages) |
| import graph: mean shortest path | 2.61 | 2.65 | 2.43 | .04 |
| reference pairs within 1 import hop | .45 | .46 | .56 | .24 |
| reference files with another reference file within 1 hop | .95 | .75 | .92 | .02 |
| first-edited file → other reference files: dir distance | 1.50 | 3.05 | 1.44 | <.001 |
| ... import hops | 1.61 | 1.66 | 1.92 | .74 |

Languages: FB 21 Python. SWE-Pro 24 Go, 20 TS, 14 Python, 1 JS, 2 flipt runs whose reference patch is non-code (repo language Go). DS 18 Python, 16 Go, 7 TS, 4 JS, 5 Rust; import metrics are not computed for Rust.

Per-repo medians, FB and SWE-Pro. Columns: files / LOC / mean depth / files per dir / density / mean shortest path.
- FB:
  - astropy 525 / 184k / 2.84 / 7.3 / .015 / 3.10
  - mlflow 1108 / 207k / 2.65 / 4.4 / .008 / 2.92
  - seaborn 105 / 25k / 1.32 / 13.1 / .033 / 2.59
  - pandas 314 / 204k / 2.66 / 5.8 / .049 / 2.29
  - xarray 122 / 87k / 1.92 / 6.8 / .100 / 2.19
  - sphinx 232 / 71k / 2.25 / 7.5 / .050 / 2.58
- SWE-Pro:
  - webclients (15 runs) 4113 / 294k / 4.87 / 5.5 / .002 / 3.26
  - flipt (9) 152 / 39k / 2.71 / 2.3 / .115 / 2.34
  - vuls (7) 140 / 45k / 1.49 / 3.4 / .318 / 2.12
  - navidrome (7) 272 / 25k / 1.72 / 5.2 / .202 / 2.19
  - ansible (6) 500 / 103k / 3.63 / 7.4 / .015 / 2.86
  - qutebrowser (5) 227 / 55k / 2.23 / 8.4 / .065 / 2.45
  - element-web (4) 1056 / 152k / 3.14 / 9.0 / .011 / 2.93
  - teleport (4) 688 / 215k / 2.49 / 4.7 / .169 / 2.09
  - openlibrary (3) 246 / 44k / 2.29 / 6.8 / .024 / 3.29
  - NodeBB (1) 680 / 68k / 2.70 / 6.7 / .009 / 2.62

### T3. Starting points (mean [95% CI]) — `a3_start_by_bench.csv`, `a3_nav_weighted.csv`, `start_points.csv`, `fb_masking_perfile.csv`

| measure | FB | SWE-Pro | DS | KW p |
|---|---|---|---|---|
| prompt words | 378 | 531 | 299 | <.001 |
| backticked code spans | 0.2 | 30.6 | 16.3 | <.001 |
| specific prompt identifiers (defined in ≤3 prod files) | 0.6 | 4.4 | 3.7 | <.001 |
| reference files named by path | 0.00 | 0.04 | 0.04 | .33 |
| reference files pointed to (path or specific symbol) | 0.06 [0.01, 0.12] | 0.31 [0.22, 0.40] | 0.23 [0.16, 0.30] | .003 |
| FB: reference files with a masking signal (any / dangling import / undefined in file) | .69 / .25 / .57 | — | — | |
| import/name error mentioning a reference file before first edit | .24 | .02 | .20 | .003 |
| first opened file is a reference file | .86 | .80 | .86 | .68 |
| first opened file named by the prompt | .00 | .02 | .04 | .56 |
| first edited file is a reference file | .95 | .97 | .60 | <.001 |
| nav (weighted by reference files): search / listing / unseen-touched / not found | .59 / .05 / .21 / .07 | .28 / .01 / .16 / .54 | .19 / .16 / .27 / .34 | |

### T4. Exploratory moderation of the places → log tool calls slope (pooled, n = 132; per 1 SD of Z; stratified bootstrap 2000) — `a4_slope_moderation.csv`

| Z | bench intercepts: places×Z [CI], q | + bench-specific places slopes: [CI], q |
|---|---|---|
| prompt points to share of reference files | −0.13 [−0.21, −0.05], .04 | −0.11 [−0.19, −0.04], .11 |
| log production source files | −0.11 [−0.21, −0.01], .12 | −0.06 [−0.18, +0.05], .47 |
| directory depth | −0.10 [−0.19, −0.01], .12 | −0.07 [−0.17, +0.03], .47 |
| log import-graph density | +0.09 [−0.01, +0.19], .20 | +0.07 [−0.02, +0.18], .47 |
| graph mean shortest path | −0.06 [−0.18, +0.01], .20 | −0.06 [−0.16, +0.02], .47 |
| log LOC, files/dir, ref pairs within 1 hop, prompt length, seed hops, nav search/following code | all CIs include 0 | all CIs include 0 |

### T5. Distance beyond places, per directory hop — `x_distance_unstd.csv`, `s1_distance_beta.csv`, `a4_distance_beta.csv`, `x_distance_FB_fullint.csv`

| | FB | SWE-Pro | DS |
|---|---|---|---|
| unstandardised slope (log10 tool calls per hop) | 0.091 [0.049, 0.142] | 0.005 [−0.022, 0.028] | 0.026 [−0.022, 0.080] |
| standardised β (lines + files + dist) | 0.29 [0.14, 0.45] | 0.06 [−0.21, 0.31] | 0.14 [−0.12, 0.44] |
| β, repo-cluster bootstrap CI | [0.07, 0.47] | [−0.20, 0.34] | [−0.12, 0.46] |
| β with repo fixed effects | 0.22 [−0.36, 0.51] | −0.02 [−0.33, 0.27] | n/a |
| β + repo depth and LOC | 0.27 [−0.06, 0.46] | 0.04 [−0.24, 0.31] | 0.09 [−0.22, 0.40] |

Differences:
- Unstandardised slope: FB − SWE-Pro [+0.04, +0.14], p = .002; FB − DS [−0.003, +0.13], p = .06.
- Standardised β: FB − SWE-Pro [−0.06, +0.55], p = .10.
- Fully interacted pooled model, FB − others: +0.079 [0.031, 0.134]. It stays +0.064 to +0.080 with distance × depth, LOC, shortest path, prompt pointing or seed hops added.

### T6. Per-hop odds that a reference file is missed before the first edit (existing files, within-run conditional logit, control log lines) — `a4_miss_models.csv`, `a4_miss_pooled_moderation.csv`, `x_miss_language.csv`, `x_imp_or_robust.csv`, `x_miss_symbol_cue.csv`

| | FB | SWE-Pro | DS |
|---|---|---|---|
| per directory hop | 1.48 [0.91, 2.42] | 1.29 [1.07, 1.55] | 0.87 [0.64, 1.19] |
| per import hop | 3.44 [1.50, 7.89] | **3.28 [1.10, 9.77] (new)** | 0.63 [0.45, 0.88] |
| import hop, leave-one-run-out range | 2.69–4.80 | 2.75–4.85 | 0.60–1.88 |
| import hop, by language | Python 3.44 | TS 2.58 [0.83, 8.04] | Go 3.21, Python 1.00, TS 0.51 [0.33, 0.77] (3 runs) |
| ratio of per-hop OR vs FB (pooled), import / directory | — | 0.75 [0.21, 2.68] / 0.90 [0.54, 1.49] | 0.20 [0.08, 0.47] / 0.62 [0.35, 1.10] |
| file defines a specific prompt identifier → not in round-0 diff | (2% of files) | 0.06 [0.01, 0.56] | 0.14 [0.03, 0.73] |

## Caveats

- **Small n.** FB has 21 runs. The detectable difference between two partial correlations at these sample sizes is about 0.4 in ρ. The miss models rest on 13–18 informative runs per benchmark, and some cells on 3–5 runs.
- **Only 6 FB repos.** About half of FB's variance in effort, lines and distance is between repos, and a cluster bootstrap over 6 clusters is itself unstable. FB-specific statements cannot be separated from those six codebases: astropy, mlflow, pandas, seaborn, sphinx and xarray, all large, well-known Python projects that the model has likely seen.
- **Clustering and confounding.** SWE-Pro is clustered (webclients has 15 runs). DS has almost one repo per run, so within-repo checks are impossible there. Benchmark, language, repo size and task construction are confounded: FB is all-Python and masked, SWE-Pro is a third TS monorepo.
- **The step-4 pooled models are exploratory.** There are 12 moderators and two specifications. Only one moderator (prompt pointing) passes BH in one specification. Repo-level covariates were added only there; lines of code remain the only size control in the main results.
- **Import graphs are approximate.**
  - They are static and regex/AST-based.
  - Go is modelled as package cliques, so density is not comparable across languages.
  - Rust is not computed.
  - 23 of about 116k blobs were larger than 1 MB and were not fetched (webclients, teleport).
  - Validation: the graphs reproduce the earlier FB and DS (docker-image) values exactly.
- **FB masking signals are static approximations.** They cover module-level names, from-imports and alias attribute access. They do not cover removed methods reached through instances, so they likely under-count discoverability. The starting state is taken as base + `mask.patch`.
- **Prompt cues are lexical.**
  - "Specific identifier" means a code-like token defined in ≤3 production files at the starting state; names created by the task are not counted.
  - Path cues use the same rule as `nav_prompt`.
- **Observational, one run per task.** No variance across runs of the same task is available, and nothing here is causal.

## What is NOT supported

- **That the places → tool-calls association differs between benchmarks.** The three ρ are statistically indistinguishable (Q p = .80; all pairwise CIs span 0). Do not write "stronger in FB".
- **That repository size, depth, LOC or import-graph density explain differences in that association.** No such moderation survives benchmark-specific slopes or BH. Under the weaker specification, size and depth hints have q = .12.
- **That FB's masking (dangling imports or undefined names) drives FB's behaviour.** It moderates neither the places slope nor which files are missed, though 69% of FB reference files carry such signals.
- **That the miss odds per hop differ between FB and SWE-Pro.** The ×3.44 vs ×1.29 contrast compared import hops with directory hops. On the same metric they are 3.44 vs 3.28 and 1.48 vs 1.29.
- **That DS agents systematically "read far, edit near" because of DS repositories or prompts.**
  - The DS read-far estimate depends on a few TS runs; dropping one run flips it.
  - Its difference from FB disappears once graph shape or depth is allowed to moderate the per-hop OR. The data cannot tell whether DS, TypeScript or graph shape is responsible.
  - The "edit near" part is better explained by prompt symbol cues, which make a file much more likely to be in the round-0 diff.
- **That FB's distance effect has been explained by the starting points measured here.** It survives every repo and starting-point covariate tried. It is larger than SWE-Pro's per directory hop, but not clearly larger per SD. Within repos it is too imprecise to confirm (β 0.22 [−0.36, 0.51]).

What is supported, cautiously:
- The places effect is common to all three benchmarks, at roughly ρ ≈ .45–.5.
- The benchmarks differ mostly in **range** (task size) and in **task construction**:
  - FB prompts carry almost no code pointers, its reference files are masked and grep-able, and its agents find 93% of reference files.
  - SWE-Pro and DS prompts point to about a quarter to a third of the reference files through identifiers.
- Prompt pointing is the only starting-point measure with a (tentative) link to how steeply effort grows with places.

## Files and reproduction

All of the following are in this folder:
- `meta_runs.py` → `run_meta.csv`: repo and base commit per run.
- `stats1.py` and `stats1b.py` → `s1_*.csv` and `s1_log.txt`: step 1.
- `fetch_repos.sh`: depth-1, blob ≤ 1 MB fetches from public GitHub into `clones/` (about 430 MB, deleted after the run; rerun the script to recreate). `repo_commits.tsv` lists what is fetched.
- `repo_metrics.py` → `repo_metrics.csv`, `run_repo_metrics.csv`, `perfile_imphops.csv`: step 2.
- `start_points.py` → `start_points.csv`, `fb_masking_perfile.csv`, `prompt_ids.csv`: step 3.
- `analysis.py`, `extra.py`, `extra2.py` → `a2_*`, `a3_*`, `a4_*`, `x_*.csv`, `runs_repos_merged.csv`, `perfile_with_cues.csv`, `a_log.txt`, `x_log.txt`: steps 2–4.
- `common.py` reuses `../ana_dist/build_locdist.py` and the `prod()` filter of xb_extract.py by `exec`.
- Run any script with `run.ps1 <script>`.
