# Codebook: how the agent found its way in code larger than its context window (HotCrp, features 101–110)

Context. Each trace is one agent step: implement one new feature (spec given in the prompt; HTTP API of a
conference review system) on top of code the agent wrote earlier for features 0–100. The code is 1.5–2.2x the
100k-token window. Notes files and git history were deleted before every step, so the agent starts with only the code.
Four code designs:
- default: one ~15,000-line file (app/server or similar) + start script.
- modular_plain: ~220 files (package confapp/, features/ subpackage, services).
- parnas_plain (information hiding): ~110 files, modules whose docstrings say what they hide and how callers use them.
- modular_reuse_plain: ~200 files, modular with an emphasis on reusing existing services.
Features: 101 N095 formulas in search; 102 N096 named formulas; 103 N097 graph data; 104 N098 automatic tags
(cross-cutting); 105 N099 discussion order (autoassign); 106 N100 meeting tracker; 107 N101 tracker configuration;
108 N102 following and activity; 109 N103 mail template preview; 110 N104 share links.

Trace format: `[n] Tool: command` then `-> first 220 chars of the result`; `SAY:` is text the agent wrote;
`=== COMPACTION ===` marks the conversation being shortened. Thinking is not available.

Code every trace on the fields below. Code only what the trace shows; when unsure, write `unclear` and say why in
`notes`. Quote call numbers as evidence (e.g. `[3]`).

| field | values (pick one unless "list") |
|---|---|
| orientation | first 1–3 calls. list of: `ls/find tree`, `notes check` (cat *.md / README), `size check` (wc -l), `entry point` (start.sh, __main__, server), `registry` (features/__init__, router) |
| first_locator | how it first found the code to change: `domain keyword grep` (term from the spec, e.g. formula, tracker), `feature-id grep` (N0xx / F0x in comments), `file name guess` (cat a file whose name matches the concept without grepping), `registry/router read`, `follow imports`, `docstring read` |
| locators_used | list of the above used anywhere before the first edit |
| analogue_template | did it read an existing similar feature to copy its shape (e.g. named_searches for named_formulas)? `yes: <which>` / `no` |
| in_code_aids_used | list: `module docstring`, `feature-id comment`, `section comments`, `none`. Only if the trace shows it reading/using them |
| reading_style | `ranges` (sed -n / head / grep -n then targeted), `whole files` (cat entire files), `mixed` |
| breadth | `narrow` (read ≤ about 5 places, went straight to change), `widening` (started narrow, then widened after a surprise), `broad survey` (read many files before any edit) |
| edit_mechanism | list: `Edit/Write tool`, `heredoc new file`, `python string replace`, `sed -i` |
| new_module | `yes` (created a new file for the feature) / `no` (extended existing files only) |
| wiring_found_by | how it found where to hook the new code in: `registry read`, `grep of caller`, `analogue`, `already known`, `n/a` (single file) |
| verification | list: `live server + curl/fixture`, `direct python call`, `import/compile check`, `existing tests`, `none` |
| verification_data | `built own fixture` / `used existing data` / `none` |
| course_changes | count of moments where it changed plan after evidence (error, surprise in code, failed check) + trigger in notes |
| compaction | `none` / `yes: what it did after` (re-orient with ls? re-read same files? continue directly?) |
| post_compaction_reread | `none` / `same files` / `new files` / `both` |
| spec_ambiguity_handled | `none seen` / short description of how it resolved an unclear spec point (only if SAY or code shows it) |
| final_report_honesty | `states limits` (says what it did NOT check) / `claims only` / `no report` |
| subagent | `yes` / `no` |
| notes | 1–3 sentences: the most telling moment for how it navigated, with call numbers |

Also write, after the CSV, a short memo (≤ 300 words) of patterns you saw across the traces you coded, each with
trace names and call numbers as evidence, and any pattern that differs by design. Say "consistent with" rather than
causal language. Flag anything you could not code reliably.
