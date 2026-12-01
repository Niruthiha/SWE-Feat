# Trace extraction spec (read fully before starting)

Each input file `traces_all/K###.txt` is ONE AI coding agent's first attempt at a software task: the task prompt it received,
then every tool call (with input and truncated output) and the agent's own messages ("ASSISTANT:") in order.
You do NOT know the benchmark, whether it passed, or how large the change was — do not guess these; code only what the trace shows.
Some traces have a middle section omitted (marked); set `trace_truncated: true` and code what is visible.

For each trace write exactly one JSON file `qual_json/K###.json` (UTF-8, valid JSON, no comments) with these keys:

```json
{
  "tid": "K001",
  "trace_truncated": false,
  "n_tool_calls_approx": 0,
  "entry_strategy": "prompt_named_symbol | keyword_search | structure_survey | test_first | recall_direct | other",
  "navigation_techniques": {            // count of tool calls using each technique (a call can count for several)
    "keyword_search": 0,                 // grep/rg/Grep/Glob for terms from the prompt or the code
    "sibling_template": 0,               // looks at an existing similar feature to copy its structure/registration
    "caller_or_usage_search": 0,         // searches for where a function/type is used/called/registered/exported
    "definition_lookup": 0,              // searches for where a known symbol is defined
    "reference_following": 0,            // opens a file because an import/call/type seen in code it just read points there
    "directory_listing": 0,              // ls/tree/find for structure
    "doc_or_readme": 0,                  // reads README/docs/changelog/config to orient
    "test_reading": 0,                   // reads existing tests to understand behaviour
    "recall_jump": 0,                    // opens/edits a file whose path did not appear in the prompt or any earlier output
    "git_history": 0                     // git log/show/blame/diff to learn from history
  },
  "primary_navigation": "search_driven | reference_following | sibling_template | structure_driven | recall | mixed",
  "exploration_before_first_edit": {"calls": 0, "files_read": 0, "depth": "shallow | moderate | deep"},
  "plan": {"explicit": false, "quote": ""},            // multi-step plan stated before the first edit (quote <= 200 chars)
  "modularity_reasoning": {                             // does it reason about module/package boundaries and wiring?
    "level": "none | partial | explicit",
    "kinds": [],                                        // any of: registration, exports_public_api, interface_or_protocol, layering,
                                                        // dependency_direction, config_or_cli_wiring, cross_package_types, plugin_or_backend_dispatch
    "quote": ""
  },
  "edit_pattern": "single_file | file_by_file | interleaved | scaffold_then_fill",
  "files_edited_approx": 0,
  "dirs_or_packages_edited_approx": 0,
  "late_discoveries": [                                  // files/places it realised it must change only AFTER it had started editing
    {"what": "", "how_found": "search | build_or_type_error | test_failure | reading_code | reasoning", "quote": ""}
  ],
  "key_decisions": [                                    // 2-6 consequential choices (design, where to put code, what to skip)
    {"decision": "", "rationale_quote": ""}
  ],
  "struggles": [                                        // episodes where it was stuck, looped, backtracked, fought tooling
    {"type": "env_or_tooling | build_errors | test_failures | locating_code | understanding_api | scope_uncertainty | regression | other",
     "description": "", "approx_calls_spent": 0, "resolved": true, "quote": ""}
  ],
  "verification": [],                                   // any of: runs_existing_tests, writes_own_tests, ad_hoc_probe, build_or_typecheck, lint, none
  "thinking_style": "",                                 // 1 sentence: how it reasons in its own messages (e.g. terse/action-first, design-first, hypothesis-test)
  "stop_reason_stated": "",                             // short phrase: why it declared itself done
  "scattering_notes": ""                                // 1-2 sentences: how the work spread across files/modules and what drove that
}
```

Rules:
- Quotes must be verbatim from the trace (agent messages or commands), <= 200 characters, and must not include e-mail addresses, tokens or secrets.
- Counts are approximate but should be honest; do not invent events. Empty list `[]` when none.
- Process traces ONE AT A TIME: read a trace, write its JSON, then move on. Skim long tool OUTPUTS, but read every tool call and every ASSISTANT line.
- After writing each file, validate it: `wsl.exe -d Ubuntu -- $HOME/features/xb_analysis/.venv/bin/python -I -c "import json,sys;json.load(open(sys.argv[1]))" $SCRATCH/qual_json/K###.json` (replace K###); fix and rewrite if it fails.
