# Memo A: features 101-105, all four designs (20 traces)

**Single file compared with multi-file designs.** All 5 default traces used grep, then `sed -n` line ranges, never whole files. None made a new file; 4 of 5 were narrow (default__105 [1]-[6]; default__102 [2]-[9]). In all 15 multi-file traces it read whole modules with `cat`, chosen by file name or by a grep. Every one of these was a broad survey and created a new module (modular_reuse__101 [3]-[6]; parnas__104 [3]-[6]). This is consistent with file layout shaping reading.

**Copying a similar feature.** For named formulas (N096), all four designs read named searches first (default__102 [7]; modular_plain__102 [2]-[3]; parnas__102 [2]; modular_reuse__102 [3]). For discussion order (N099), all four extended the existing autoassign methods.

**In-code aids.** Module docstrings were read in every multi-file trace. In parnas, the "Callers ask…" docstrings are consistent with how it found where to wire in (parnas__101 [3]; parnas__102 [3]; parnas__105 [2]). Only one trace grepped for a feature ID (default__103 [2], "N095").

**Plan changes.** Most plan changes came from building test data: submissions were closed, or papers stayed drafts and were then forced through the state file or `/assign` (modular_plain__104 [39]-[43]; parnas__104 [47]-[55]; modular_reuse__104 [39]-[40]). Wiring errors in the code itself were seen only in default (default__103 [18] used the wrong routes dict; default__104 [28] appended the new code after `main`).

**Compaction.** It happened in all four N098 traces and in modular_plain__101. Each time the agent re-read files it had already read (modular_plain__104 [14]-[17]; parnas__104 [14]-[18]).

**Final reports.** All 5 parnas reports stated limits. In the other designs, 6 of 15 did.

**Could not code reliably:** default__101 first_locator (a def/class index grep, not a codebook category); default wiring (coded n/a, though routes were searched); modular_plain__102 verification mode; modular_reuse__105 edit mechanism; truncated reports may hide limits.
