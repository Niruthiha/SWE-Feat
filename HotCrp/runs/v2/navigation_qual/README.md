# How the agent navigated: qualitative coding of features 101–110 (four designs)

**What this is.** `NAVIGATION.md` counts how the agent read and searched code larger than its context window. This
folder adds what those counts don't show: what it looked for, how it chose where to look, and how it checked its work.
It codes the 40 extension steps (10 features × 4 designs: default, modular, information hiding, modular + reuse).

**How it was coded.**
- **Traces.** Each transcript was condensed into a trace with `runs/navigation_traces.py`. A trace keeps every tool
  call, the first 220 characters of each result, the agent's messages and the compaction markers. The agent's
  reasoning was redacted, so it is not in the traces.
- **Codebook.** `codebook.md` lists 19 fields: how the agent oriented itself, how it found the code to change, use
  of an earlier feature as a template, reading style, how it found where to connect new code, how it checked its work,
  compaction, and what its final report said.
- **Coders.** Two model coders each coded half (A: features 101–105, B: 106–110; all four designs each).

**Limits.**
- **One coder per trace.** No trace was double-coded, so there is no agreement check.
- **One run per design.** The 40 steps are four runs, not a test of a difference.
- **No reasoning.** The traces do not show the agent's reasoning, so "why" is inferred from actions and messages.
- **Weak fields.** The coders flagged `in_code_aids_used`, and the boundary between `narrow` and `broad survey`,
  as hard to code reliably.

## Patterns (counts are out of 10 steps per design)

| | default | modular | information hiding | modular + reuse |
|---|---|---|---|---|
| Reading style | line ranges 10 | mixed 9, whole files 1 | mixed 10 | mixed 7, whole files 3 |
| Breadth before first edit | narrow 7 | broad survey 9 | broad survey 9 | broad survey 9 |
| New module created for the feature | 0 | 9 | 9 | 9 |
| First locator: grep for a spec term / file opened by name / registry read | 7 / 0 / 2 | 7 / 1 / 2 | 1 / 5 / 4 | 6 / 2 / 2 |
| Used an earlier similar feature as template | 4 | 5 | 6 | 6 |
| Final report states what it did not check | 5 | 5 | 9 | 5 |
| Built its own test fixture | 10 | 10 | 10 | 10 |

1. **Same opening in all 40 steps.** Every step started with `ls`/`find`, then the start script and a size check
   (`wc -l`), then search, then a read. No step used a subagent.
2. **The design shapes reading.**
   - **Default (one file):** it grepped and read line ranges, and never read the whole file. It extended the file and
     never made a new one.
   - **Multi-file designs:** it surveyed many modules, often reading them whole, and almost always (27/30) added a new
     module. Where to connect it was found by reading the feature registry or router (17/30).
3. **Information hiding is the one design where it navigated by file name.** It opened a module whose name matched the
   concept without grepping first (5/10, against 0–2 elsewhere). The coders note that the "Callers ask…" docstrings
   are consistent with how it found where to connect new code. In parnas_plain__101 [3], parnas_plain__102 [3] and
   parnas_plain__105 [2] it read a docstring and then wired the new code in where that docstring said.
4. **It copies an earlier feature.**
   - For named formulas (N096), every design read named searches first.
   - For share links (N104), 3 of 4 runs copied the follow actions from N102.
   - Tracker configuration (N101) extended the agent's own N100 code in all four designs.
5. **Plan changes came from testing, not from finding code.** Most plan changes came while it built test data:
   submissions were closed, a PDF was required, papers stayed drafts, or `pkill` killed its own shell. Code-wiring
   mistakes were seen only in default: the wrong routes dict (default__103 [18]), and new code placed after `main()`
   so it never ran (default__104 [28]).
6. **Same spec point, different reading of the code.** For tracker `+TAG` visibility (N101):
   - The modular runs found an existing `_user_tags` helper.
   - Information hiding concluded that "no user tags exist" and refused every `+TAG` value (parnas_plain__107, SAY
     before the first edit).
   - The new tests did not cover this case (7/7 passed).
7. **Compaction follows the feature.** Features 104, 108 and 110 were compacted in every design. Afterwards the agent
   re-grepped files it had already seen. Twice, modular recovered the spec by parsing its own session transcript
   (modular_plain__108 [15], modular_plain__110 [24]).
8. **Reporting limits.** The information-hiding runs said what they had not checked in 9/10 final reports, against
   5/10 in each other design.

Files: `codebook.md`, `codes_A.csv`, `codes_B.csv` (one row per step), `memo_A.md`, `memo_B.md` (coder memos with call
numbers as evidence).
