# Coder B strategy types (induced from the 20 narratives)

There are seven types. Each run gets one primary type and an optional secondary one. Apply the decision rules in order (R1 to R7); the primary type is the first rule that matches.

**R1. AP: Anchor-and-Patch**
- **Definition:** a single keyword search lands on the site. The agent edits it in place with one or two small edits in at most 2 files, then runs the nearest test.
- **Rule:** at most 3 exploration calls before the first edit, AND at most 2 files touched, AND no new definitions beyond a few lines.
- **Runs:** P4-L, P5-L.

**R2. GI: Gap-Inventory and Restore**
- **Definition:** the agent assumes code was removed. It builds an *inventory* of missing pieces mechanically: blank-line-run scans, undefined-name linters (pyflakes, ruff F821, flake8), import or mock-target scanners, or a script that tries every operation. It then fills each hole in place, usually from recall of the upstream code.
- **Rule:** the agent runs at least one repo-wide (not single-file) gap or undefined-name detector and uses its output as a work list.
- **Benchmark:** specific to FeatureBench ("parts of the code are missing").
- **Runs:** P1-S, P2-S, P3-L, P3-S.

**R3. RD: Recall-Direct Fill**
- **Definition:** after a short orientation in the named file or module, the agent writes most of the implementation in one or two large blocks that reproduce a known upstream design. It verifies afterwards.
- **Rule:** the first substantive write comes within the first 30% of calls, AND it is a whole function, class, file or more (more than 100 lines, or recognisably upstream code), AND there is no repo-wide gap inventory.
- **Runs:** P1-L, P2-L, P6-L.

**R4. ATP: Anchor-then-Propagate**
- **Definition:** the change starts at one named definition (component, prop, API). The agent then *propagates* along references (props up and down a component tree, or every call site of an old API found by grepping the old names) until all consumers are consistent.
- **Rule:** locating sites is mainly following references or a call-site grep of an existing symbol, AND most touched files are consumers of one changed definition.
- **Runs:** P4-S, P5-S, P6-S.

**R5. NM: New Module and Thin Registration**
- **Definition:** the agent studies a sibling or the host API, writes the feature as a new self-contained file, package or directory, and connects it to the codebase with a few small edits (a blank import, an export line, a delegating method, or a guard in a few call sites).
- **Rule:** at least 60% of added lines are in new files, AND there are at most ~5 hook edits in existing files.
- **Runs:** P9-L, P10-L, P10-S.

**R6. CF: Central-File Deep Extension**
- **Definition:** the feature lives in one large existing file or class. The agent reads that file (nearly) in full, then extends it in dependency or file order: helpers, then core class, then dependent class, then parser. At most small helper edits go elsewhere.
- **Rule:** at least 80% of changed lines are in one pre-existing file, AND that file was read wholesale before editing.
- **Runs:** P7-L, P8-L.

**R7. SLB: Survey-then-Layered Build**
- **Definition:** the prompt names several subsystems. The agent surveys *all* of them before the first edit, then builds layer by layer in an announced order (core or types, then integration points, then peripheral exporters such as CLI, lint, DTO, schema export, docs). It usually verifies after each layer.
- **Rule:** at least 8 read or search calls covering at least 3 subsystems before the first edit, AND edits proceed through at least 3 layers with explicit "now wiring X" transitions.
- **Runs:** P7-S, P8-S, P9-S.

## Notes on the typology
- GI only arises in FeatureBench. AP and ATP only arise in SWE-Pro. CF, NM and SLB only arise in DeepSWE. Strategy type is therefore strongly confounded with benchmark, because each benchmark's prompt style ("restore missing code" / PR description / spec paragraph) suggests a different approach. Read the within-pair contrasts in findings.md with that in mind.
- Two cross-cutting behaviours are coded as attributes, not types: *delegation to subagents* (P3-L, P10-S) and *probe-first experimentation* with throwaway scripts or type files before or while writing (P9-L, P10-S, P3-S).
