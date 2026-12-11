# Memo B: features 106–110, all four designs (20 traces)

**Opening moves were the same everywhere.** Every run started with `ls`/`find`, then `start.sh` plus a `wc -l` or file count. For example, default__106 [1]-[2] and parnas_plain__110 [1]-[2].

**How the agent found the code differed by design.**
- **Default:** it found code by grep and `sed -n` line ranges. It never read the whole file, and it usually made its first edit after 5–10 range reads (default__106 [5]-[9]). Where code sat in the file mattered once: in default__109 [12] a route was referenced before the code defining it.
- **Modular designs:** they read the router and `features/__init__` first and often read whole files (modular_plain__109 [3]-[7], modular_reuse_plain__110 [3]-[6]).
- **Parnas:** it also went registry-first. Once it opened a file by name with no grep (parnas_plain__107 [2]).

**Copying an earlier feature was common in the later features.** In 110 (share links), 3 of 4 runs copied the N102 follow actions: default [9], modular_plain [12] SAY, and parnas [12]. On 107, all four designs simply extended the agent's own N100 tracker code.

**Same spec point, different answers by design.** For `+TAG` tracker visibility:
- The modular runs found an existing `_user_tags` helper (modular_plain__107 [8], modular_reuse_plain__107 [5]).
- Parnas concluded that users have no tags and refused every `+TAG` value (parnas_plain__107 [6]).

**Testing.** Every run built its own fixture, and most course changes were about the test setup: submissions closed, a PDF required, or `pkill` killing the agent's own shell (default__108 [22]-[31], default__110 [20]-[35], modular_plain__108 [43]-[60]). Feature 108 had the most course changes in every design.

**Compaction.** It happened in every 108 and 110 run, in all four designs, and in no 106, 107 or 109 run. Afterwards most runs re-grepped the files they had already seen. Twice, modular_plain recovered the spec by parsing its own session transcript (.jsonl) (modular_plain__108 [15], modular_plain__110 [24]).

**Honesty about limits varied.** On the same same-second paging issue, parnas_plain__108 disclosed it in its final report but left it unfixed, while default__108 [55] and modular_plain__108 [64] fixed it.

**Could not code reliably:**
- `in_code_aids_used`: docstrings show up in the output, but the trace rarely shows them being used.
- The purpose of the `whoami.py` and `named_searches.py` reads (coded `unclear`).
- The `breadth` boundary between narrow and broad.
