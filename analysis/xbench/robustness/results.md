# Does places → effort hold beyond lines of code? (2026-12-01)

Script: `robust_controls.py`. Output: `robust_controls.csv`. Input: `../repos/runs_repos_merged.csv`.

The measure is the partial Spearman of places changed (`a0_units`) with round-0 effort. Every model controls log lines changed and mean directory distance, as in the main analysis, then adds the extra controls listed. p comes from a permutation test (B = 4000); the 95% CI is a bootstrap over runs (B = 2000); q is Benjamini–Hochberg within benchmark × model.

## Places vs tool calls

| Controls added | FeatureBench (21) | SWE-bench Pro (61) | DeepSWE (50) |
|---|---|---|---|
| none (main) | +.59 [.08, .87] | +.46 [.23, .63] | +.46 [.19, .68] |
| prompt length | +.65 [.14, .90] | +.50 [.29, .66] | +.45 [.19, .68] |
| repository fixed effects | +.74 [−.19, .97] | +.48 [.24, .65] | not estimable (46 repos / 50 runs) |
| prompt + repository fixed effects | +.74 [−.03, .99] | +.52 [.29, .69] | not estimable |
| repository traits (log LOC, directory depth, language) | +.65 [.09, .94] | +.45 [.21, .65] | +.48 [.18, .72] |
| prompt + traits | +.71 [.11, .95] | +.49 [.26, .67] | +.46 [.12, .71] |
| prompt + traits + import-graph density | +.72 [.05, .96] | +.49 [.28, .68] | +.42 [.08, .72] (45 runs; no graph for Rust) |

Searches and files read behave the same way: every model, in every benchmark, has p < .01. See the CSV.

## First-attempt success (r0_pass) vs places, same controls

- **DeepSWE** stays null throughout: ρ −.02 to +.11, all p > .45.
- **FeatureBench** is null in the main model (−.25, p = .27). With prompt length controlled it turns negative: −.57 to −.67, p < .01. But the bootstrap intervals all cross 0, and there are only 4 failures. Read it as a caution, not a finding.
- **SWE-bench Pro** cannot be tested: every run passed on its first attempt.

## Reading

The places → effort association is not explained by prompt length or by the repository. Repository fixed effects are used in SWE-bench Pro and FeatureBench; repository traits are used in all three benchmarks. Lines of code remains the paper's main size control. These models are sensitivity checks.
