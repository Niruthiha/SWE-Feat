# Where the bill comes from, and when the context was compacted

Covers the first attempt (round 0) of the 132 benchmark runs and all 444 HotCRP steps. HotCRP is split into the **build phase** (features 0–100) and the **extension phase** (features 101–110, where every design got the same prompt).

There is one run per task and one run per design. These are descriptions of those runs, not tests of a difference between benchmarks or designs.

## Words used

- **Turn**: one request to the model. Every turn sends the whole conversation so far (the **context**) again.
- **Tokens produced**: tokens counted once, when they enter the context.
- **Carried context**: the same tokens counted once for every later turn in which they are still in the context. A 1,000-token search result followed by 20 more turns is 1,000 produced and 20,000 carried.
- **Cache read / cache write**: context the service has already stored is billed as a cheap cache read. Context that is new in a turn is billed as a cache write.
- **Compaction**: when the context fills up, it is replaced by a short summary and the agent carries on from that.
- **Fixed start**: the system prompt, tool definitions and task prompt that every run begins with.

## 1. Where the bill comes from

### Which activities fill the carried context

Each cell shows **share of tokens produced / share of carried context / share of dollars**, in percent. An activity includes what the agent wrote to do it and what came back.

| Activity | FeatureBench | SWE-bench Pro | DeepSWE |
|---|---|---|---|
| Fixed start | 18 / 23 / 11 | 57 / 64 / 29 | 21 / 23 / 10 |
| Search | 19 / 20 / 16 | 17 / 19 / 20 | 16 / 19 / 13 |
| List folders, find files | 1 / 1 / 1 | 0 / 0 / 0 | 0 / 0 / 0 |
| Read whole file | 3 / 3 / 2 | 1 / 2 / 2 | 8 / 8 / 6 |
| Read part of a file | 12 / 13 / 9 | 2 / 2 / 3 | 8 / 12 / 7 |
| Read docs or tests | 2 / 2 / 1 | 1 / 1 / 1 | 1 / 1 / 1 |
| Run tests | 4 / 1 / 3 | 2 / 1 / 3 | 3 / 1 / 2 |
| Run code | 8 / 8 / 10 | 1 / 0 / 2 | 4 / 6 / 5 |
| Edit | 16 / 15 / 22 | 12 / 7 / 28 | 22 / 13 / 30 |
| Thinking | 15 / 13 / 23 | 3 / 2 / 8 | 14 / 15 / 23 |
| Everything else | 4 / 2 / 4 | 3 / 1 / 6 | 3 / 1 / 3 |

HotCRP, extension phase:

| Activity | default | modular | information hiding | modular + reuse |
|---|---|---|---|---|
| Fixed start | 34 / 49 / 17 | 30 / 48 / 17 | 30 / 48 / 17 | 35 / 53 / 17 |
| Search | 20 / 16 / 19 | 20 / 15 / 17 | 19 / 17 / 18 | 20 / 18 / 20 |
| List folders, find files | 1 / 1 / 1 | 2 / 1 / 1 | 1 / 1 / 1 | 0 / 0 / 0 |
| Read whole file | 1 / 1 / 1 | 12 / 9 / 10 | 11 / 9 / 9 | 16 / 13 / 14 |
| Read part of a file | 19 / 12 / 15 | 8 / 5 / 6 | 12 / 7 / 9 | 3 / 2 / 2 |
| Run code | 9 / 6 / 14 | 10 / 4 / 12 | 8 / 4 / 11 | 7 / 2 / 11 |
| Edit | 6 / 3 / 13 | 7 / 5 / 14 | 7 / 5 / 14 | 7 / 4 / 15 |
| Thinking | 4 / 3 / 10 | 5 / 3 / 10 | 4 / 3 / 9 | 4 / 2 / 10 |
| Compaction summaries | 4 / 9 / 7 | 7 / 9 / 11 | 5 / 7 / 9 | 5 / 6 / 9 |
| Everything else | 2 / 0 / 3 | 2 / 0 / 2 | 1 / 0 / 2 | 2 / 0 / 3 |

The build phase and the unrounded numbers are in `activity_shares.csv`.

### What this shows

- **The largest single item in the carried context is the fixed start**: about a quarter in FeatureBench and DeepSWE, about half in HotCRP, and 64% in SWE-bench Pro, where runs are short.
- **After that comes finding code** (searching, listing and reading): 39% of carried context in FeatureBench, 24% in SWE-bench Pro, 41% in DeepSWE, and 31–34% in the four HotCRP designs.
- **Carrying changes the ranking less than one might expect.** Edits shrink (DeepSWE: 22% of tokens produced, 13% of carried context) because they come late and few turns follow. Test output shrinks for the same reason. Partial reads grow in DeepSWE (8% to 12%) because they come early.
- **Carried context is not most of the bill.** Cache reads cost $0.20 per million tokens, cache writes $8 and output $20. So carrying makes up 35% of the dollars in FeatureBench, 18% in SWE-bench Pro, 33% in DeepSWE and 21–24% in HotCRP. The rest pays for putting tokens into the context once and for what the agent writes.
- **In dollars, edits and thinking matter more than the carried shares suggest**, because output is the most expensive kind of token. Finding code is 25–29% of the dollars in the three benchmarks and 34–37% in the HotCRP extension phase.

| Share of dollars spent on | FeatureBench | SWE-bench Pro | DeepSWE | HotCRP extension (range over designs) |
|---|---|---|---|---|
| Carrying context (cache reads) | 35% | 18% | 33% | 21–24% |
| Putting tokens into the context (cache writes) | 31% | 51% | 29% | 45–46% |
| What the agent writes, including thinking | 34% | 32% | 38% | 30–33% |

### Does it match the bill?

| Check | Result |
|---|---|
| Carried context / billed cache reads | 1.02 FeatureBench, 1.07 SWE-bench Pro, 1.03 DeepSWE, 1.02–1.03 in every HotCRP design and phase |
| The same, counting only tokens that were already cached | 1.00 in every run |
| Dollars attributed to activities / dollars billed | 1.00 in every group. One run is 3% off (csstree, which has no saved session) |

Carried context is slightly above the cache reads because a token's first turn is billed as a cache write, not a read. In HotCRP the dollar match is partly by construction: the calls that write compaction summaries are billed but not shown as turns, so the leftover cost is assigned to them.

**Estimating tokens as characters / 4 would have failed this check.** It gives 0.37, 0.19 and 0.36 of the billed cache reads for FeatureBench, SWE-bench Pro and DeepSWE, and 0.24–0.28 for HotCRP. Part of that gap is the fixed start and thinking, which have no visible text to count. The rest is the rate: here tool output had about 2.5 characters per token and the agent's own writing about 2.2. The token shares in `analysis/navigation/` and `HotCrp/runs/v2/navigation_full/` use characters / 4 for visible text next to the reported count for thinking, so they overstate thinking's share.

## 2. Compaction

### Benchmarks: none

None of the 132 runs was compacted, in round 0 or in any retry. The context window there was 1 million tokens, and the largest context in any run was 344k. So the question of re-reading after a compaction does not arise.

### HotCRP: 215 compactions in 173 of 444 steps

Here compaction started at about 67,000 tokens and left a context of about 6,000 tokens plus the fixed system part.

| | default | modular | information hiding | modular + reuse |
|---|---|---|---|---|
| **Build phase** (101 steps each) | | | | |
| Steps with a compaction | 28 | 48 | 48 | 36 |
| Compactions (most in one step) | 32 (2) | 59 (4) | 62 (3) | 44 (4) |
| Turn of the first one, median | 12 | 15 | 14 | 16.5 |
| Compacted steps that re-read a file | 25 | 34 | 38 | 24 |
| Reads after a compaction that were re-reads | 188 of 188 | 223 of 276 | 243 of 299 | 163 of 205 |
| **Extension phase** (10 steps each) | | | | |
| Steps with a compaction | 3 | 4 | 3 | 3 |
| Compactions (most in one step) | 3 (1) | 6 (2) | 5 (2) | 4 (2) |
| Turn of the first one, median | 11 | 14.5 | 13 | 13 |
| Compacted steps that re-read a file | 3 | 4 | 3 | 3 |
| Reads after a compaction that were re-reads | 27 of 27 | 28 of 40 | 37 of 43 | 20 of 21 |

- **The agent usually re-reads.** In all 13 compacted extension steps, and in 121 of the 160 compacted build steps, it read a file again that it had read before the compaction. In 33 of the other 39 build steps it read no code file at all afterwards.
- **In the one-file design every read after a compaction is a re-read**, as expected when nearly all the code is in one file.
- The turn of every single compaction is in `compactions.csv`.

## 3. Against the published price list

The published Opus 5.5 rates reproduce every bill to within $0.0001. `PRICING_FINDINGS.md` lists what-if costs and findings: no caching would cost 4–7 times as much, and 5-minute cache writes would cut 8–19%. A token of tool output costs $15–18 per million over its life, against $20 for a generated token, and thinking costs $29–34.

## 4. What the thinking and edit dollars are spent on

See `EFFORT_FINDINGS.md`. Most thinking comes right after searching or reading code and before another search, not after test runs. Only 7–10% of edit output is fixing after a run. At the same change size, a change spread over more files and folders costs more, mostly in finding code. Import hops matter least. On the same HotCRP steps, the modular designs cost 19–33% more than the single-file design, and thinking rises 39–42%.

## Method

- **Context size is measured, not estimated.** The transcript records the context of every request, and the saved session records the output and thinking tokens of every turn. The growth from one turn to the next, minus what the agent wrote, is what the tools returned. If a turn had several calls, tokens are divided by their number of characters.
- **Two runs have no saved session** (csstree, `protonmail-8be4f6cb`). Their thinking tokens per turn are estimated from context growth and scaled to the reported total.
- **Activity types** come from the published event logs (`type` in the two `events.csv` files), where each call has one main type. Most calls combine several commands, so a call that searches and then reads counts as a search. `share_carried_split` divides each call equally over all the activities in it. That moves weight from search to partial reads: in FeatureBench, search goes from 20% to 16% and partial reads from 13% to 21%.
- **Shares are pooled**: they add up all tokens in a group, so long runs count for more. `share_carried_median_run` gives the median run.
- **Scope is the whole round**, including calls after the agent's first "done" and the subagents of 2 runs, because the bill covers them.
- **Prices were recovered from the runs' reported costs**, not looked up. Each run's own average cache-write price is used, because subagents use a cheaper short-lived cache.
- **Re-read** means a later read of the same code file, possibly of different lines. My counts are 1–2% above `navigation_full/step_navigation.csv` in total (929 against 918 re-reads), because that table also drops scratch files. The extension phase matches exactly (112 re-reads in 131 reads).

## Files

| File | Content |
|---|---|
| `run_activity.csv` | One row per run and activity. `added`: tokens produced (`generated` by the agent, `returned` by tools). `carried`: carried context. `cache_read`, `written`: the part billed as cache read or cache write. `carried_mix`: carried, with mixed calls split equally. `est_carried`: carried at 4 characters per token. `usd_read`, `usd_write`, `usd_generate`: dollars. |
| `run_context.csv` | One row per run: turns, compactions and their turns, peak context, re-reads, billed tokens, and the checks against the bill. |
| `compactions.csv` | One row per compaction: after which turn and call, context before and after, reads and re-reads until the next one. |
| `pricing_whatif.csv`, `token_lifetime_price.csv` | Per group: the bill under other prices (no cache, 5-minute writes, 0.1× reads, Opus 5, fast mode). Per activity: dollars per million tokens added, over the whole run. Written by `pricing_whatif.py`. |
| `turns.csv` | One row per model request: thinking and visible output tokens, what the request did and what it had just received, and whether it was before the first edit. |
| `effort_*.csv`, `effort_tables.txt` | Written by `effort_drivers.py`: thinking by situation, per-run edit and rework counts, location correlations and models, and the paired HotCRP design comparisons. |
| `activity_shares.csv`, `reconciliation.csv`, `compactions_by_group.csv`, `tables.txt` | The tables behind this page. |

Rebuild (WSL, repo root; pandas needed for the second script):

```
python3 analysis/context_cost/build_context_cost.py
~/navenv/bin/python analysis/context_cost/tables.py
~/navenv/bin/python analysis/context_cost/pricing_whatif.py
~/navenv/bin/python analysis/context_cost/effort_drivers.py
```
