# What drives cost in the benchmark runs

Covers the first attempt (round 0) of the 132 benchmark runs: DeepSWE (50), FeatureBench (21) and SWE-bench Pro (61). There is one run per task. The results are associations in these runs, not causes. Tables: `bench_cost_tables.txt`, from `bench_cost_pattern.py`.

**Words used:**
- **Reference change**: the benchmark's own solution to the task. Its size (lines) and spread (files, folders) describe how big and how scattered the work is.
- **Rank correlation**: 0 means no link, and +1 means the two always rise together. These are computed within each benchmark and then pooled, so differences between benchmarks don't drive them.
- **Holding change size fixed**: the link that remains after removing what the reference change's line count explains.

## 1. The context window was never the limit, but the repository was still far bigger than what the agent held

| | DeepSWE | FeatureBench | SWE-bench Pro |
|---|---|---|---|
| Repository source code (median lines) | 24,082 | 87,078 | 55,674 |
| Repository source files (median) | 162 | 232 | 314 |
| Largest context in the run (median) | 86k | 85k | 33k |
| Largest context in any run | 344k | 251k | 73k |
| Compactions | 0 | 0 | 0 |

- The window was 1 million tokens, so no run was ever compacted.
- Even so, the agent held only a slice of the repository. At roughly 10 tokens per line, a median repository is a few hundred thousand tokens or more. The context grew only with what the agent searched, read and wrote.
- So the agent worked on slices, as in HotCRP. The difference is that here nothing capped the context: a longer run simply carried a bigger one.

## 2. Cost follows the number of turns, not how dear each turn is

| | DeepSWE | FeatureBench | SWE-bench Pro |
|---|---|---|---|
| Turns (median) | 29 | 40 | 9 |
| Cost per run (median) | $1.53 | $1.55 | $0.32 |
| Cost per turn (median) | $0.051 | $0.044 | $0.031 |
| Passed | 74% | 81% | 100% |

- Total cost rank-correlates **+0.85 with turns**.
- The context grows as a run goes on (largest context and turns correlate +0.81 to +0.87). Yet the cost per turn barely rises in longer runs: −0.05 in DeepSWE, +0.27 in FeatureBench, −0.08 in SWE-bench Pro. Carrying context is billed as cheap cache reads ($0.20 per million tokens), so a bigger context adds little per turn.
- The bill is driven by how many turns a run takes, and by what the agent writes in them (output tokens correlate +0.93 with cost, holding change size fixed).

## 3. What makes a run take more turns

Rank correlation with total cost, within benchmark:

| Measure | As is | Holding change size fixed |
|---|---|---|
| Files the agent read | +0.76 | +0.74 |
| Re-reads of a file already read | +0.59 | +0.56 |
| Files the agent edited | +0.58 | +0.54 |
| Size of the reference change (lines) | +0.43 | — |
| Existing files the change needed | +0.37 | +0.28 |
| Folders the change touches | +0.27 | +0.24 |
| Files in the reference change | +0.33 | +0.22 |
| Repository size (source lines) | +0.26 | +0.22 |
| Repository size (source files) | +0.19 | +0.14 (p = 0.12) |

- **The biggest links are with what the agent did**: how many files it read, re-read and edited. These are part of the run itself, so they describe how the cost arises rather than what causes it.
- **Of the task's own features, the size of the change matters most** (+0.43). At the same size, a change spread over more files and folders still costs more (+0.22 to +0.28).
- **Repository size matters little** (+0.22 for lines; file count not significant). A bigger repository mostly doesn't mean a dearer run, because the agent only looks at a slice.

## 4. Where the dollars go

| Share of dollars | DeepSWE | FeatureBench | SWE-bench Pro |
|---|---|---|---|
| Finding code (search, list, read) | 27% | 29% | 25% |
| Editing | 29% | 21% | 27% |
| Thinking | 23% | 23% | 8% |
| Running tests or code | 7% | 12% | 4% |
| Everything else (mostly the fixed start: system prompt, tools, task) | 14% | 14% | 36% |

SWE-bench Pro runs are short (9 turns), so the fixed start is a large share of their small bill.

## How this compares with HotCRP

- **Same pattern:**
  - Cost follows turns.
  - Turns follow how many files the work spreads over.
  - The agent works on slices found by searching.
- **One difference:**
  - HotCRP ran with a 100k window, so compaction capped the context at about 67k. After each compaction the agent re-read files, which added turns.
  - The benchmarks ran with 1 million tokens: no compaction, but the context of long runs grew to as much as 344k.
  - In both settings the extra context itself was cheap. The turns were what cost.

## Limits

- **One run per task.**
- **Correlations, not causes.** The agent's own counts (files read, edited) and its cost rise together because they are parts of the same run.
- **Tasks differ in many ways at once.** Holding change size fixed doesn't remove every difference between them.
