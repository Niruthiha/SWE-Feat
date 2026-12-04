# CAFE(S) on the 132 runs: can we measure context quality?

**Question.** Can we measure the quality of the context the agent got, as an internal measure for the study? The framework is CAFE(S): clarity, actionability, fidelity, efficiency and security. Can we do it with the traces from the 132 runs?

**Short answer.** Partly. We can measure:
- **The context we gave the agent:** the prompt is saved for every run. We can rate it on CAFE(S).
- **Signs of weak context in the trace:** the trace shows how the agent coped. These signs can be counted. A first pass is in `cafe_signals.csv`.

Some things the traces cannot show. The agent's thinking is redacted, so we can't see how it read the task. And security can't vary, because the harness controlled it.

Source: Houck, Kanat-Alexander, Kalliamvakou, Storey and Forsgren, "CAFE(S): Your agent is only as good as its context", *ACM Queue* (DOI 10.1145/3847288). The PDF is in this folder.

## What CAFE(S) says, and the gap we could fill

CAFE(S) names five properties of good context. The question each one asks:
- **Clarity:** can the agent read the request only one way?
- **Actionability:** does it know the goal and constraints, and when it is done?
- **Fidelity:** is the context true and current?
- **Efficiency:** is the signal high and the noise low?
- **Security:** should the agent have this context at all?

The paper also lists recurring "context smells" (Table 2), each tied to a property. Examples: specification ambiguity, an impossible task, stale guidance, lost in the middle.

**The authors say it is a definition, not a measurement system.** They leave "reliable ways of assessing these properties empirically" to future work. So measuring CAFE(S) on real agent traces, and relating it to effort and outcomes, would be new.

## What "context" means in our runs

The paper's chain is Intent → Context → Harness → Model. In our runs:

| Layer | In our study | Fixed or varies? |
|---|---|---|
| Intent | What the hidden tests check | Varies by task; the agent never sees it |
| Context: given | The round-0 prompt (`rounds/r00/prompt.txt`) | Varies by task; saved for every run |
| Context: gathered | Code and tool output the agent pulls in (the `tool_result`s in the trace) | Varies by run |
| Harness | Claude Code, same settings, no AGENTS.md / CLAUDE.md | Fixed |
| Model | Opus 5.5 | Fixed |

The harness and model are fixed. So **differences between runs come from the task and its context**, which is the layer CAFE(S) is about.

The study's main result is already a statement about context. Of the 17 failed first attempts, 10 failed because the tests expected behaviour the prompt left unstated or ambiguous (`analysis/xbench/failure_audit/`). In CAFE(S) terms, that is mainly a failure of **actionability**: the definition of done was missing.

## Two kinds of measure: keep them apart

1. **Context properties:** ratings of the prompt, made without looking at the run. They answer "how good was the context?"
2. **Context symptoms:** counts from the trace that may signal weak context. They answer "did the agent behave as if the context was weak?"

**Outcomes** (first-attempt pass, rounds, cost) are never used to define either one. Otherwise the measure would be circular: "bad context" would mean "the run failed". Symptoms are also partly behaviour, so a symptom that predicts an outcome is weaker evidence than a property that does.

## The five properties: what we can measure

| Property | Context property (from the prompt) | Context symptom (from the trace) | What we already have | What's new |
|---|---|---|---|---|
| **Clarity** | Raters mark terms or rules in the prompt that allow more than one reading. Referential ambiguity: a name in the prompt that matches several symbols in the repo (checkable against the repo at its starting commit). | Phrases where the agent says it is assuming or interpreting (`assume_mentions`). | Failure audit: agent lens `m` (it misread the prompt), 1 of 17 failures. | Rating protocol. Repos at the starting commit are needed for the symbol check. |
| **Actionability** | Does the prompt state the goal, the constraints, and how to know it is done? Rough proxy: `prompt_done_phrases`. | Exploration before the first edit (`calls_before_first_edit`); `test_runs`; carrying on after saying it is done (`calls_after_done`); rounds needed. | Failure codes **S1/S2**: the tested behaviour could (S1, 6 failures) or could not (S2, 4 failures) be worked out from the prompt or code seen. Telling the agent what the tests expected fixed 9 of 9 failures, an upper bound on what actionable context can do. | A rating of every prompt, not only the 17 failures. |
| **Fidelity** | Does the prompt contradict the repo? For example, it names files or functions that don't exist at the starting commit. In FeatureBench, code is removed on purpose, so the prompt names interfaces that are missing by design. | Tool output saying something is missing (`mismatch_outputs`: "No such file", ImportError, "has no attribute", …); `tool_errors`. | Failure codes R and T, and the S-2b rule (signals conflict); convention coding. | Checking named paths and symbols against the repo at its starting commit. |
| **Efficiency** | Prompt length (`prompt_words`); share of prompt text about the code that changes (`analysis/xbench/prompt_cues.csv`); paths and symbols named. | Characters of tool output pulled into context (`tool_output_chars`); cache-read tokens; files read that are never used. | `prompt_cues.csv`, `cue_tests.csv`; tokens in `analysis/traces/rounds.csv`. | Read-precision: the share of files read that end up edited. |
| **Security** | Untrusted or overshared content in the prompt: none by design (benchmark prompts, no secrets). | Blocked network calls (`egress_refused`); edits to existing tests (`test_lines_changed`). | `ISOLATION.md`, the isolation audits. | Little: the harness fixed security, so it can't explain differences between runs. Report it as a control. |

## First pass: `cafe_signals.csv` (no API, no rating)

`python3 CAFE/cafe_signals.py`, run from the repo root, writes one row per run (132):
- it reads the round-0 prompt and trace;
- it uses the same cut as the published analysis: main agent, up to its first "done";
- it reuses the published call categories from `xb_extract.py`.

Check: tool calls and calls before the first edit match `xb_runs_merged.csv` in all 132 runs.

| Column group | Columns |
|---|---|
| Run | `bench`, `run`, `task`, `lang`, `r0_pass`, `n_rounds`, `a_lines`, `a_dirs` |
| Prompt (property proxies) | `prompt_chars`, `prompt_words`, `prompt_paths_named`, `prompt_code_blocks`, `prompt_done_phrases`, `prompt_negative_constraints`, `prompt_hedges_per_1k_words` |
| Clarity symptoms | `assume_mentions`, `agent_text_words` |
| Actionability symptoms | `calls_before_first_edit`, `share_before_first_edit`, `test_runs`, `test_runs_before_first_edit`, `calls_after_done` |
| Fidelity symptoms | `tool_errors`, `mismatch_outputs` |
| Efficiency | `tool_output_chars`, `reads`, `cache_read_tokens`, `output_tokens`, `cost_r0_usd` |
| Security / integrity | `test_lines_changed`, `egress_refused` (no egress log in FeatureBench runs, so blank there) |

What the first pass shows:

**Benchmarks give very different context, so analyse each one separately.**
- FeatureBench prompts name no file paths and no "should pass / expected" phrases. The goal-only rewrite (`goalrw`) removes them.
- Of SWE-bench Pro's 61 prompts, 47 contain such phrases; DeepSWE's 50 prompts, 14.

**Clarity is hard to read from the trace.**
- The agent writes a median of 310–590 visible words per run, but says it is assuming or interpreting in only 6 of 132 runs.
- Its thinking is redacted, so how it resolved an open reading isn't visible.
- Clarity has to be rated on the prompt, not inferred from the trace.

**Fidelity symptoms follow benchmark design.**
- FeatureBench runs see a median of 5 "missing" messages, because its code is removed on purpose; SWE-bench Pro sees 0.
- These count the benchmark's construction as much as poor context, so compare within a benchmark only.

**Security has no variance to explain.**
- No prompt carried secrets or untrusted instructions.
- Blocked network calls are package downloads the harness refused.

These are counts, not validated measures. None has yet been related to outcomes.

## Plan

1. **Rating guide (no API).** Write a CAFE(S) rating guide for the prompt only: clarity, actionability and fidelity, each 0–2, with rules and examples. Build it from the codebook style in `analysis/xbench/failure_audit/codebook_v2.md`.
2. **Blind rating.** Two raters (or an LLM judge plus a human check on a sample) rate all 132 prompts without seeing outcomes or traces. Report agreement (κ), as the failure audit did.
3. **Ground-truth check on the 17 failures.** The S2 failures (tests needed something the prompt didn't say) should get low actionability ratings. That checks the rating against independent evidence.
4. **Deterministic fidelity check.** Match the paths and symbols named in each prompt against the repo at its starting commit (repos are fetched by `analysis/xbench/repos/fetch_repos.sh`; not committed).
5. **Relate to effort and outcomes, per benchmark.** Fix the tests before looking:
   - ratings against effort (calls, cost, calls before the first edit), controlling for lines changed and prompt length, as `analysis/xbench/robustness/robust_controls.py` does;
   - ratings against first-attempt pass, described only, given 17 failures.
6. **Optional, paid:** vary one property on purpose. Example: add a "definition of done" sentence to FeatureBench `goalrw` prompts, written from the task text only, never from the tests. Then rerun with several seeds. `featurebench/RUN_NEW_PROMPT.md` shows how. This needs a go-ahead, because it costs API money.

## Limits

- **One harness, one model.** CAFE(S) here measures the task's context, not context engineering in general.
- **The benchmark prompts were written for benchmarks**, not by developers for an agent. The range of quality may be narrower than in practice.
- **No developer data.** Claims stay about the agent: its behaviour is "consistent with" weak context, never "like a developer".
- **The hidden tests define "intent".** Using them to judge clarity or actionability is fine for the analysis, but they must never reach the agent.

## Files

| File | What it is |
|---|---|
| `cafe-s-your-agent-is-only-as-good-as-its-context.pdf` | The paper |
| `cafe_signals.py` | Builds `cafe_signals.csv` from the prompts and traces (standard library only) |
| `cafe_signals.csv` | First-pass prompt and trace signals, one row per run |
