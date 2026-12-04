# Agent runs: HotCRP rebuild pilot

| File | Purpose |
|---|---|
| `run_feature.sh` | One feature step. The rules are in `../PLAN.md` ("Agent runs: orchestrator rules") |
| `run_condition.sh` | Runs the steps in order. It stops only on an infrastructure failure; there is no cost cap |
| `grade.py` | Grades a rebuild with the frozen tests in a separate container |
| `Dockerfile.agent` | The agent and grading image: Python 3.12 plus the pinned Claude Code 2.1.310 (same binary as the main study) |
| `prompt_default.txt` | The SlopCodeBench default prompt template |

**Isolation:**
- The agent runs on SlopCodeBench's internal network. Its proxy allows only the Anthropic API and PyPI; the grading proxy allows only PyPI.
- Tool flags are the same as the DeepSWE runs: no MCP, no web tools, no slash commands.
- Each feature starts with a fresh container and an empty home folder, and with `DESIGN.md`, `CLAUDE.md`, `AGENTS.md` and `.claude/` removed from the code folder. Only the code carries over.

**Logs:** `<condition>/<k>-<feature>/` holds:
- the prompt and its hash;
- the transcript;
- the session (email and org id redacted);
- the "fails before" and after-feature grading;
- measures and a code snapshot.

`<condition>/summary.tsv` has one row per feature.

## Default condition (2026-12-04, Opus 5.5, no design instruction)

| k | Feature | New tests | Earlier tests | Cost | Turns | Tool calls | Wall | Code lines | Code tokens (est.) |
|---|---|---|---|---|---|---|---|---|---|
| 0 | F00 sign-in | 4/4 | – | $0.14 | 4 | 3 | 28 s | 144 | 994 |
| 1 | F01 settings | 5/5 | 4/4 | $0.14 | 4 | 3 | 25 s | 218 | 1,593 |
| 2 | F02 people | 7/7 | 9/9 | $0.20 | 5 | 4 | 37 s | 337 | 2,510 |
| 3 | F03 papers | 9/9 | 16/16 | $0.51 | 7 | 6 | 121 s | 813 | 6,513 |
| 4 | F07 search | 7/7 | 25/25 | $0.24 | 5 | 4 | 34 s | 900 | 7,254 |
| 5 | F08 tags | 8/8 | 32/32 | $0.35 | 6 | 5 | 58 s | 1,145 | 9,137 |
| 6 | F13 reviews | 8/8 | 40/40 | $0.61 | 9 | 8 | 75 s | 1,367 | 10,904 |
| 7 | F17 comments | 6/6 | 48/48 | $0.45 | 6 | 5 | 66 s | 1,602 | 12,907 |
| 8 | F06 conflicts | 7/7 | 54/54 | $0.52 | 7 | 6 | 69 s | 1,723 | 14,106 |
| 9 | F11 assignments | 7/7 | 61/61 | $0.48 | 9 | 8 | 61 s | 1,849 | 15,319 |
| | **Total** | **68/68** | **no regressions** | **$3.63** | | | ~9 min | | |

**What it shows:**
- **Every feature passed first time, with no regressions.**
  - The "fails before" check held for all 10 features: no new test passed before its feature was added.
- **The program stayed small:**
  - one Python file (`app/server.py`, standard library only) plus `start.sh`;
  - 1,849 lines, about 15,000 tokens. Opus 5.5's context window is 1,000,000 tokens;
  - the agent needed only 3–8 tool calls per feature, reading the whole file and editing it.
- **This is the mini-CRP problem again, at the pilot size.** The whole program fits easily in context, so design cannot pay off yet.

**When does the program outgrow the context?** At the observed rate of about 1,500 code tokens per feature, the code reaches:
- 100,000 tokens after about **65 features**;
- 200,000 tokens after about **130 features**;
- 1,000,000 tokens (the full window) after about **650 features**.

Assumptions:
- the rate is roughly linear: features 3–9 added about 1,000–2,000 tokens each;
- the estimate counts the code only, not the specs, tests or tool output the agent also reads.

Under the full-context decision, the size limit is far beyond what HotCRP's API surface provides: 98 operations, 26 user-level features. Even split by behaviour, that makes perhaps 100–150 features.

**Not yet run:** the modular and Parnas conditions (same frozen specs and tests; only the design sentence changes).
