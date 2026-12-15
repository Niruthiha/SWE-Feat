# What the published price list says about these bills

Source: the Claude API price list (platform.claude.com/docs/en/about-claude/pricing), read on 2026-12-15. Numbers come from `pricing_whatif.py`, which writes `pricing_whatif.csv` (per group) and `token_lifetime_price.csv` (per activity). It covers the 132 benchmark runs (first attempts) and the 444 HotCRP steps, 576 runs in all and $604 billed. Each task or design was run once, so these numbers describe these runs only.

**Opus 5.5 prices per million tokens:**

| Price item | Cost |
|---|---|
| Input | $4 |
| Writing to the cache, 5-minute | $5 |
| Writing to the cache, 1-hour | $8 |
| Reading from the cache | $0.20 |
| Output | $20 |

There is no extra charge for long contexts: the 1M window is billed at the same rate throughout.

**What the terms mean:** A *cache read* is the agent re-reading context it has already sent. A *cache write* is new context being stored for later turns. *Output* is everything the model writes, including thinking.

## Findings

1. **The price list explains every bill exactly.** Applying the published rates to each run's billed token counts reproduces all 576 bills to within $0.0001. Claude Code used the 1-hour cache for the main agent and the 5-minute cache for its subagents.

2. **95% of the tokens cost 24% of the money.** Re-read context is 94.5% of all billed tokens, but only 24% of the dollars ($148 of $604). Per group it is:

   | Group | Share of tokens | Share of dollars |
   |---|---|---|
   | SWE-bench Pro | 92% | 18% |
   | FeatureBench | 97% | 35% |
   | DeepSWE | 96% | 33% |
   | HotCRP | 93–94% | 21–23% |

   Opus 5.5 charges 0.05× the input price for a cache read. The page says most other models charge 0.1×. At 0.1×, these same runs would cost 18–35% more.

3. **Without caching, the runs would cost 4–7 times as much.** If every re-read were billed as fresh input at $4, the $604 would be $3,289:

   | Group | Times as much |
   |---|---|
   | FeatureBench | 7.4× |
   | DeepSWE | 7.1× |
   | HotCRP | 4.9–5.2× |
   | SWE-bench Pro | 4.1× |

   Caching saves the most on long runs, because each turn re-reads more.

4. **Writing to the cache costs as much as re-reading it, or more.** Cache writes are 29–50% of the dollars. That is about twice the cache reads in SWE-bench Pro and HotCRP, and close to them in DeepSWE and FeatureBench. Claude Code wrote at the 1-hour price ($8). At the 5-minute price ($5), the bills would be 8–19% lower: 11% lower in FeatureBench and 19% lower in SWE-bench Pro. That assumes no cache entry expired between turns, which these transcripts can't confirm.

5. **A token of tool output costs nearly as much as a token the model writes.** Search results and file reads are written to the cache once at $8, then re-read on about 40 later turns at $0.20 each. Over the whole run that comes to $15–18 per million tokens in FeatureBench and DeepSWE, against $20 for a token the model generates. In SWE-bench Pro, runs are short and outputs are re-read only about 10 times, so the same tokens cost $11.

6. **Thinking costs about 1.7 times its output price.** A thinking token is billed at $20 per million when it is generated. It then stays in the context, so it is written to the cache and re-read on later turns. Counting that, it costs $29–34 per million, the most of any activity. In DeepSWE, generating the thinking was 13% of the dollars, but thinking's full share including carrying it is 23%.

7. **SWE-bench Pro's cost is mostly the system prompt.** Its median run costs $0.32, against about $1.53 in the other two benchmarks. The system prompt, tool definitions and task text are the cheapest tokens per million ($5). They are still 29% of SWE-bench Pro's dollars, because its runs are short (median 9 turns) and the fixed start is most of what there is.

8. **A few runs make up much of the bill.** The costliest 10% of benchmark runs (13 of 132) are 39% of benchmark dollars. One DeepSWE run (scriggo method declarations) cost $14.12. That is 14% of all DeepSWE spending, over 196 turns, and its context reached 344k tokens. Because Opus 5.5 charges no long-context premium, that size cost nothing extra per token. The large contexts are common: 32% of DeepSWE runs and 48% of FeatureBench runs went past 100k tokens. Under Haiku 5.5's price list, every request over 100k tokens costs 5 times as much.

9. **The same tokens would cost about 1.5–1.7 times as much on Opus 5, and exactly 2 times in fast mode.** Opus 5 charges more per token, and its cache read is 0.1× rather than 0.05×. Fast mode doubles input and output, and the cache multipliers apply on top, so every price doubles. This assumes the same token counts, which a different model would not produce.

10. **HotCRP steps that compacted cost about 2–3 times as much as steps that didn't.** In the build phase the median compacted step cost 2.1 times the median other step, and in the extension phase 2.8 times. Compacted steps are also the longer ones, so this is consistent with length driving both, not compaction adding the cost. Writing and carrying the compaction summaries cost $6.50–13.60 per design in the build phase.
