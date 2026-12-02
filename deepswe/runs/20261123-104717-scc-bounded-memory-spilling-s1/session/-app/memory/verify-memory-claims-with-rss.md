---
name: verify-memory-claims-with-rss
description: "For memory-bounding features, measure real peak RSS on a large input and leave the default path's existing behavior alone"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 0ccb2a14-0af2-4cc0-81bc-96001fce2395
  modified: 2026-11-23T16:11:06.667Z
---

When implementing a "bounded memory" feature, measure actual peak RSS on a large synthetic input (e.g. 200k files) and compare bounded and unbounded runs. An internal counter isn't enough. Also leave the default/unbounded path's existing behavior unchanged unless asked.

**Why:** In the scc bounded-memory task (2026-11-23), the user rejected the first version as "not done correctly". It counted retained records but still built the whole rendered output in memory, and the GC was off for the first 10k files, so RSS barely dropped (498MB to 322MB). It had also changed unbounded csv-stream behavior that the spec said must stay "current behavior".

It was rejected again after that: the spill-dir exclusion dropped every file when the scanned dir was *inside* the spill dir, and "byte-identical" comparisons only passed by luck. Output that varied between runs (csv-stream arrival order, PossibleLanguages built from map iteration) made results differ between separate processes.

Before treating two requirements as conflicting, check what the spec's terms mean in the code. "Combined output" in scc's --format-multi is the concatenated string of format results, and csv-stream is never part of it. So "honor csv-stream file destinations" means the file *instead of* stdout; teeing to both was a misreading. Also make library entry points self-contained (stats output, dir creation), not just the CLI path.

Tried and rejected: restoring arrival order for json --by-file and unsorted csv-stream to match "current behavior" literally. That made bounded vs unbounded json differ between CLI runs (the original order is random), which breaks the explicit byte-identical requirement. Deterministic ordering satisfies everything a test can observe. After 12+ detail-free rejections and two clean independent reviews, stop flipping interpretations and ask for the failing command.

The likely root cause, found only on round 13: the refactor deleted unexported helpers (getCSVFilesSortFunc, maxIn, meanIn) and edited an existing test to compile. Graders run the ORIGINAL test files, so the whole package failed to build. Never modify or delete existing tests or the functions they use. Check by running the base commit's *_test.go files against the new code, and diff every func, var, const and type signature against the base.

**How to apply:** Stream outputs to their destinations, check GC/runtime settings that delay freeing memory, and run an RSS check before calling it done. Read "identical to current behavior" literally. For "byte-identical" requirements, run each mode several times on mixed-language trees and remove any run-to-run nondeterminism. Test path-exclusion rules both ways (A inside B, B inside A), with A == B, and through symlinks. Rejections came with no details each time, so audit the spec line by line and probe unusual invocations before reporting done. After repeated vague rejections, an independent adversarial subagent review (given only the spec and code) found things self-review missed: files deleted before exit, memory still growing at max=1, an undercounted peak. Do this earlier rather than after several rounds.
