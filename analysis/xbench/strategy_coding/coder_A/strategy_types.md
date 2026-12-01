# Strategy types (coder A), induced from the 20 round-0 narratives

Seven types. Types A-F are mutually exclusive as a *primary* (the strategy that organises the whole run). Type G occurs only as a *secondary* in this sample (a move used inside another strategy), but is kept as a type because it recurs in 6 runs and is a distinct way of locating and shaping change sites.

Decision procedure: apply rules in order A -> F; the first that matches is primary. Then check G (and any other type that describes a substantial phase) for secondary.

## A. Pinpoint patch
The site is found by one keyword search whose hit already shows the line to change. The agent edits it without reading the surrounding module or callers.
- Rule: <=2 orientation calls before the first edit; edits touch <=2 files that the first search returned; there is no reading phase.
- Example: P04-L (grep "members" | grep ContactGroupDetails -> sed -> jest).

## B. Single-module deep dive
The agent maps the prompt to one module (or a pair of tightly coupled files) by recall or keyword. It reads that module largely whole, then rewrites or extends it in place. Change sites are located by reading, not by searching usages.
- Rule: >=50% of reading volume is in the 1-2 target files; edits go in place in existing files; no wiring pass across modules (supporting edits elsewhere are <=2 small helpers).
- Examples: P01-L, P02-L, P05-L, P07-L, P08-L.

## C. Contained construction
Design-first, but the design is put almost entirely in a NEW self-contained file or package, with at most one registration or hook point. Existing code is studied as an API to call, or a template to mirror, not as something to change.
- Rule: the first substantive edit creates a new file holding most of the feature; afterwards <=1-2 existing files get one-line hookups (registration, export, method binding).
- Examples: P06-L (KeyBindingsManager.ts, no hookup at all), P09-L (lexer/shorthand.js), P10-L (parsing/html/*, one blank-import registration).

## D. Hub-and-spoke (core first, then outward wiring)
The agent first surveys every subsystem the feature touches, then writes a core (new module, type or prop) and threads it outward layer by layer. The order is stated in its own reasoning, usually following the prompt's bullet order or the dependency direction (definition -> runtime -> public API -> peripheral exporters/serialisers -> CLI/docs). Each layer is an explicit wiring step.
- Rule: a stated multi-layer plan ("Now the engines... Now the async engine... Now SCXML"); >=3 distinct modules receive non-trivial edits that consume the core; connections are handled as explicit steps, not discovered through errors.
- Examples: P07-S, P08-S, P09-S, P10-S.

## E. Usage-driven sweep
The worklist is a set of usage sites: callers of an API being replaced, or the chain of components a prop must travel through. The list comes from a reference search near the start, and edits are applied across it, often by a generated script. The compiler or type-checker acts as the completeness check.
- Rule: an early grep for an existing identifier's usages determines most edit sites; edits are similar in form at each site; the type-checker/build is run over the affected packages.
- Examples: P06-S (migrate every Dropdown caller off noMaxSize etc.), P04-S (thread canEdit Row <- List <- ShareSection <- Subpage), P05-S (shared Sidebar prop -> MailSidebar; header de-wired).

## F. Inventory-driven restoration
Specific to removal-based tasks (FeatureBench). The agent builds an explicit inventory of what is missing using whole-package mechanical scans, not feature reasoning: an undefined-name linter (pyflakes/ruff/flake8 F821), blank-line gap scanners, custom AST import resolvers, and mock.patch-target scanners. The inventory then drives the edits. The order follows dependency (leaves first) or layers, and an import-repair pass is a separate step.
- Rule: at least one whole-package static scan is used to locate sites, and >=30% of the edit sites were found by scan output rather than by the prompt's nouns.
- Examples: P01-S, P02-S, P03-L, P03-S.

## G. Sibling replication (secondary only in this sample)
Change sites or code shapes come from an existing analogous feature: a mirror package (xml -> html), a parallel tree (v2/v3 lint rules, checked with `diff`), all members of a family (every schema type gets `requiredIf`), or a neighbouring method (`var` -> `std`, `lazy`/`fallback` -> `recursive`).
- Rule: the agent names or reads a sibling and then produces code at the corresponding sites or in the corresponding shape.
- Examples (secondary): P03-S, P04-S, P08-S, P09-S, P10-L, P10-S.

## Notes on modifiers coded separately (not types)
- Probe-first: empirical experiments with the existing API before design (P09-L match-tree probes; P10-S scratch type tests; P03-S "trying the operations"). Coded under orientation.
- Delegation: sub-agents for independent chunks (P03-L formats/Styler; P10-S docs). Coded in the `subagents` field.
- Scope decision: the agent consciously limits scope (P06-L no integration; P05-S Mail only; P04-S leaves event-defaults alone). Coded in `scope_decision`.
