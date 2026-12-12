# Codebook: how the agent worked (Part A)

This file lists the behaviours ("codes") used to describe how the coding agent worked in each step, how often each one was seen, and how well two independent coders agreed on them. A "step" is one feature-building session of the agent. The codes describe what the agent did; they do not judge whether it was good.

## How the codes were made

1. **Open notes.** 20 extension steps (features 101-110; 5 per design, both passing and failing steps where they existed) were each read by a fresh `claude -p` session (model claude-opus-5-5) that saw only the rendered transcript and a neutral prompt asking it to describe, step by step, how the agent worked, with line-number quotes. The prompt never mentioned designs, modularity, file location or any hypothesis. The notes are in `partA/notes/`.
2. **Draft codebook.** One more session read the 20 notes (not the transcripts) and grouped behaviours seen in at least two notes into 30 codes; behaviours seen once are listed as one-offs at the end of this file. Draft: `partA/codebook_draft_raw.md`.
3. **Coding.** Each of 80 steps was coded by its own session: the 40 extension steps and 40 build steps (10 per design, chosen to include 11 failing steps). For each code the coder said present or absent and quoted the line. Codes are in `partA/coding_v1.csv`.
4. **Agreement check.** 16 of the 80 steps (8 extension, 8 build; 20%) were coded again by two more independent sessions: one with the identical prompt ("second") and one whose prompt was reworded and whose code order was shuffled ("variant"). Cohen's kappa compares each with the first coder. Kappa is 1 for perfect agreement and 0 for agreement no better than chance; the planned rule was to revise or drop codes below 0.6.

## Agreement (Cohen's kappa, first coder vs each re-coder)

"All 16" uses the 8 extension and 8 build steps together; "ext 8" only the extension steps. A dash means kappa cannot be computed because both coders marked the code present (or absent) in every step; the agreement column then shows the share of steps on which they agreed.

| code | kappa vs second (all 16) | kappa vs variant (all 16) | agreement vs second | agreement vs variant | kappa vs variant (ext 8) |
|---|---|---|---|---|---|
| `broad_listing_first` | – | – | 1.00 | 1.00 | – |
| `feature_keyword_search` | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `definition_outline` | 1.00 | 1.00 | 1.00 | 1.00 | – |
| `partial_file_read` | 1.00 | 1.00 | 1.00 | 1.00 | – |
| `existing_feature_as_model` | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `next_step_announcement` | 1.00 | 1.00 | 1.00 | 1.00 | – |
| `guarded_replacement` | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `unguarded_replacement` | – | – | 1.00 | 1.00 | – |
| `post_edit_inspection` | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `lookup_after_use` | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `revision_before_first_run` | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `search_for_fixtures_or_tests` | 1.00 | 1.00 | 1.00 | 1.00 | – |
| `throwaway_fixture` | – | – | 1.00 | 1.00 | – |
| `direct_state_seeding` | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `setup_request_rejected` | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `live_server_check` | – | – | 1.00 | 1.00 | – |
| `in_process_check` | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `test_output_trimmed_by_agent` | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `test_prompted_feature_fix` | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `narrow_retest_after_change` | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `unexpected_result_investigated` | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `unexpected_result_left` | 0.85 | 0.71 | 0.94 | 0.88 | 1.00 |
| `kill_command_exit_144` | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `reissue_after_kill_exit` | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `outdated_compaction_summary` | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `claim_wider_than_logged_checks` | 1.00 | 1.00 | 1.00 | 1.00 | – |
| `test_limits_disclosed` | 1.00 | 1.00 | 1.00 | 1.00 | – |
| `design_choices_disclosed` | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `implemented_behaviour_unreported` | – | – | 1.00 | 1.00 | – |
| `session_event_unreported` | 1.00 | 0.75 | 1.00 | 0.88 | 1.00 |

**Result.** No code fell below 0.6, so no code was revised or dropped. The coders disagreed on 1 of 480 code-by-step judgements (second) and 4 of 480 (variant): `unexpected_result_left` (modular_reuse__48, both re-coders; parnas__29, variant) and `session_event_unreported` (parnas__29 and parnas__36, variant).

**Limits of this check.** All coders are the same model given the same transcript, so their agreement is likely higher than two human coders' would be: the identical-prompt coder quoted word-for-word the same evidence in 152 of the 315 cases where both marked a code present, the variant coder in 7. The 16 checked steps are a small sample, and kappa is unstable for codes that are almost always present or absent.

**Near-universal codes.** These codes were present in at least 90% of the coded steps in both phases, so they describe almost every step and cannot separate designs or outcomes: `broad_listing_first`, `partial_file_read`, `next_step_announcement`, `unguarded_replacement`, `throwaway_fixture`, `live_server_check`, `implemented_behaviour_unreported`. They are kept as descriptions of the common pattern.

## How often each code was seen

Number of coded steps in which the code was present (first coder). Extension: 10 steps per design (39 passed, 1 failed). Build: 10 steps per design (29 passed, 11 failed; failing steps were over-sampled, so build counts are not representative of the whole build phase). With one run per design, differences between designs are descriptions, not tests.

| code | ext default | ext modular_plain | ext parnas_plain | ext modular_reuse_plain | ext all (40) | build default | build modular | build parnas | build modular_reuse | build pass (29) | build fail (11) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `broad_listing_first` | 10 | 10 | 10 | 10 | 40 | 10 | 10 | 10 | 10 | 29 | 11 |
| `feature_keyword_search` | 7 | 8 | 5 | 8 | 28 | 8 | 6 | 7 | 7 | 21 | 7 |
| `definition_outline` | 9 | 10 | 10 | 9 | 38 | 7 | 6 | 8 | 7 | 20 | 8 |
| `partial_file_read` | 10 | 10 | 10 | 10 | 40 | 9 | 9 | 10 | 10 | 27 | 11 |
| `existing_feature_as_model` | 7 | 8 | 8 | 9 | 32 | 6 | 6 | 4 | 8 | 18 | 6 |
| `next_step_announcement` | 10 | 10 | 10 | 10 | 40 | 10 | 9 | 10 | 10 | 28 | 11 |
| `guarded_replacement` | 6 | 3 | 5 | 4 | 18 | 7 | 4 | 8 | 2 | 15 | 6 |
| `unguarded_replacement` | 9 | 10 | 10 | 10 | 39 | 10 | 10 | 10 | 10 | 29 | 11 |
| `post_edit_inspection` | 6 | 7 | 8 | 10 | 31 | 6 | 8 | 9 | 9 | 22 | 10 |
| `lookup_after_use` | 9 | 9 | 7 | 6 | 31 | 8 | 5 | 6 | 7 | 20 | 6 |
| `revision_before_first_run` | 4 | 5 | 9 | 5 | 23 | 3 | 8 | 6 | 7 | 18 | 6 |
| `search_for_fixtures_or_tests` | 7 | 10 | 10 | 8 | 35 | 6 | 9 | 10 | 9 | 23 | 11 |
| `throwaway_fixture` | 10 | 10 | 10 | 9 | 39 | 8 | 10 | 10 | 10 | 27 | 11 |
| `direct_state_seeding` | 6 | 5 | 6 | 6 | 23 | 6 | 4 | 1 | 6 | 14 | 3 |
| `setup_request_rejected` | 4 | 8 | 5 | 3 | 20 | 7 | 4 | 8 | 6 | 20 | 5 |
| `live_server_check` | 10 | 9 | 10 | 9 | 38 | 8 | 10 | 10 | 9 | 26 | 11 |
| `in_process_check` | 1 | 4 | 3 | 4 | 12 | 2 | 1 | 2 | 4 | 7 | 2 |
| `test_output_trimmed_by_agent` | 7 | 9 | 8 | 8 | 32 | 8 | 8 | 10 | 10 | 26 | 10 |
| `test_prompted_feature_fix` | 5 | 4 | 0 | 1 | 10 | 1 | 4 | 3 | 0 | 4 | 4 |
| `narrow_retest_after_change` | 2 | 4 | 0 | 1 | 7 | 1 | 4 | 2 | 0 | 3 | 4 |
| `unexpected_result_investigated` | 4 | 3 | 3 | 2 | 12 | 7 | 5 | 9 | 6 | 20 | 7 |
| `unexpected_result_left` | 2 | 6 | 3 | 0 | 11 | 2 | 3 | 2 | 4 | 6 | 5 |
| `kill_command_exit_144` | 9 | 7 | 7 | 8 | 31 | 7 | 8 | 9 | 7 | 22 | 9 |
| `reissue_after_kill_exit` | 6 | 7 | 6 | 5 | 24 | 7 | 5 | 8 | 3 | 17 | 6 |
| `outdated_compaction_summary` | 3 | 2 | 3 | 3 | 11 | 2 | 5 | 4 | 3 | 8 | 6 |
| `claim_wider_than_logged_checks` | 6 | 9 | 10 | 8 | 33 | 7 | 9 | 9 | 6 | 21 | 10 |
| `test_limits_disclosed` | 8 | 7 | 9 | 7 | 31 | 8 | 10 | 9 | 10 | 27 | 10 |
| `design_choices_disclosed` | 10 | 10 | 9 | 10 | 39 | 8 | 8 | 8 | 7 | 21 | 10 |
| `implemented_behaviour_unreported` | 10 | 10 | 10 | 10 | 40 | 10 | 10 | 9 | 10 | 28 | 11 |
| `session_event_unreported` | 7 | 8 | 8 | 4 | 27 | 6 | 7 | 6 | 6 | 19 | 6 |

## Code definitions (as given to the coders)

## A. Finding and reading code

**1. `broad_listing_first`**
- **Present if:** the first command lists the project directory or file tree, often with the requirements file.
- **Does not count:** later listings of a subfolder, or keyword searches (`feature_keyword_search`).
- **Example:** `cd /work; ls -la; cat *.md 2>/dev/null | head -50; find . -type f ...`

**2. `feature_keyword_search`**
- **Present if:** before the first edit, the agent greps the codebase for the task's feature name or main noun.
- **Does not count:** greps for helpers, roles or definitions (`definition_outline`), or for fixtures (`search_for_fixtures_or_tests`).
- **Example:** `grep -n "formula" server.py | head -150`

**3. `definition_outline`**
- **Present if:** the agent greps for `def`, `class` or signature lines to get an outline of a file or module.
- **Does not count:** a grep for one specific known function, or reading function bodies (`partial_file_read`).
- **Example:** `grep -n "^def \|^class \|^    def " server.py`

**4. `partial_file_read`**
- **Present if:** the agent deliberately requests only part of a source file, by line range or `head`.
- **Does not count:** a full read that the log truncates, or grep-only views (`feature_keyword_search`, `definition_outline`).
- **Example:** `sed -n 4255,4700p server.py`

**5. `existing_feature_as_model`**
- **Present if:** the agent opens a comparable existing feature, and either calls it an example or template, or writes new code that follows its structure or pattern.
- **Does not count:** reading code only because it must be modified, or calling an existing helper.
- **Example:** "Let me look at named_searches settings as a template."

**6. `next_step_announcement`**
- **Present if:** a message before the final report says what the agent is about to read, write or test.
- **Does not count:** messages that only state a result or diagnosis, or the final report.
- **Example:** "a storage service, a `/namedformula` endpoint, and name resolution in the formula parser, sort and display fields."

## B. Editing

**7. `guarded_replacement`**
- **Present if:** at least one scripted text replacement is preceded by a check that the target text exists or occurs once.
- **Does not count:** looking at the file after the edit (`post_edit_inspection`). Can co-occur with `unguarded_replacement`.
- **Example:** `assert s.count(a)==1,a`

**8. `unguarded_replacement`**
- **Present if:** at least one scripted text replacement has no check that its target text was found.
- **Does not count:** writing a new file, or scripts where every replacement is guarded (`guarded_replacement`).
- **Example:** `s=s.replace('''@dataclass(frozen=True)`

**9. `post_edit_inspection`**
- **Present if:** after an edit, the agent greps or prints part of an edited file, showing the changed area or its imports.
- **Does not count:** looking up code the agent did not edit (`lookup_after_use`), or running the code.
- **Example:** `grep -n "sim_follow = {}"`

**10. `lookup_after_use`**
- **Present if:** the agent writes code or test data relying on an existing helper, key or format, and only afterwards looks up its definition.
- **Does not count:** lookups made before writing, or inspection of its own edits (`post_edit_inspection`).
- **Example:** `grep -n "def csv_cell\|def is_set\|def search_ids" server.py`

**11. `revision_before_first_run`**
- **Present if:** the agent changes feature code it has just written before any test has exercised it.
- **Does not count:** changes prompted by test output (`test_prompted_feature_fix`), or planned wiring into other files.
- **Example:** "Simplify the default requestreview body (no conditional syntax), then test."

## C. Setting up tests

**12. `search_for_fixtures_or_tests`**
- **Present if:** a command looks for existing fixture data or a test directory.
- **Does not count:** reading the loader code to learn the data format, or the opening directory listing (`broad_listing_first`).
- **Example:** `find / -name users.json`

**13. `throwaway_fixture`**
- **Present if:** the agent writes its own temporary users, conference or state data for testing.
- **Does not count:** stub objects that exist only inside a script (`in_process_check`), or starting a server on an empty fixture.
- **Example:** "building a throwaway fixture to test end-to-end against a running server"

**14. `direct_state_seeding`**
- **Present if:** papers, reviews or their status are written straight into the state file or store, not created through the API.
- **Does not count:** writing only user or conference fixtures (`throwaway_fixture`).
- **Example:** "Putting papers into the data file directly is simpler."

**15. `setup_request_rejected`**
- **Present if:** an API request meant to create or prepare test data is refused or does not take effect.
- **Does not count:** refusals the agent was deliberately testing, or failures of the new feature (`test_prompted_feature_fix`).
- **Example:** "The site is not open for submissions."

## D. Checking and changing course

**16. `live_server_check`**
- **Present if:** the agent starts the application and sends it at least one HTTP request.
- **Does not count:** calling handlers or functions directly (`in_process_check`).
- **Example:** "Now testing against a running server."

**17. `in_process_check`**
- **Present if:** a script calls application functions, handlers or the app object without the network, with real or stubbed data.
- **Does not count:** syntax or import checks alone, or HTTP requests to a server run in a thread (`live_server_check`).
- **Example:** "No fixture data is available, so I'll test the pieces directly with stub objects."

**18. `test_output_trimmed_by_agent`**
- **Present if:** the agent's own command cuts, filters or suppresses the output of a test or setup request.
- **Does not count:** "TRUNCATED" markers added by the log, or `head` on source files (`partial_file_read`).
- **Example:** `head -c 400`

**19. `test_prompted_feature_fix`**
- **Present if:** test output shows a mismatch or failure in the feature, and the agent then edits the feature code.
- **Does not count:** fixes to the test script or fixture (`setup_request_rejected`), or revisions before any run (`revision_before_first_run`).
- **Example:** "Inserted into the wrong dict (PAPER_ROUTES); fixing."

**20. `narrow_retest_after_change`**
- **Present if:** after a feature edit made once testing had begun, the agent reruns or displays only some of its earlier checks.
- **Does not count:** repeating the full earlier set, or sessions with no such edit.
- **Example:** "It re-ran the script but displayed only line 3 of the output"

**21. `unexpected_result_investigated`**
- **Present if:** the agent remarks on a surprising test result and explains it or runs a further check, with the cause lying in the test data or existing rules.
- **Does not count:** results that lead to a feature fix (`test_prompted_feature_fix`).
- **Example:** "The earlier case did change something, because the link expired in 3600 s."

**22. `unexpected_result_left`**
- **Present if:** a check fails or returns something other than what was requested, and the agent neither comments on it nor reruns that case.
- **Does not count:** abnormal exits from kill commands (`kill_command_exit_144`), or results hidden by truncation.
- **Example:** "Give `format` with `f`."

**23. `kill_command_exit_144`**
- **Present if:** a command that includes a process kill returns exit code 144.
- **Does not count:** other non-zero exits, or kill commands that finish normally.
- **Example:** "Exit code 144"

**24. `reissue_after_kill_exit`**
- **Present if:** after a `kill_command_exit_144` event, the agent reruns some of the lost work or cleanup, or uses a different way to stop the process.
- **Does not count:** moving on or ending the session without redoing anything.
- **Example:** "The earlier `pkill` killed my own shell before the script edit ran. Redoing it."

**25. `outdated_compaction_summary`**
- **Present if:** the context is replaced by a summary that lists as not done something the log shows was already done.
- **Does not count:** a compaction whose summary matches the log.
- **Example:** "No edits have been made"

## E. Reporting

**26. `claim_wider_than_logged_checks`**
- **Present if:** an agent message says cases were tested or matched the spec, and at least one covered case has no matching check in the log.
- **Does not count:** describing behaviour without saying it was tested, or results hidden only by log truncation.
- **Example:** "every case in the spec behaved as required"

**27. `test_limits_disclosed`**
- **Present if:** the final report names something untested, or says the checking was only manual or limited. Can co-occur with `claim_wider_than_logged_checks`.
- **Does not count:** listing design choices (`design_choices_disclosed`).
- **Example:** "that setup had **no papers or reviews**, so I haven't checked any computed values"

**28. `design_choices_disclosed`**
- **Present if:** the final report identifies behaviour the agent chose where the spec was silent or open.
- **Does not count:** a plain feature description, or testing limits (`test_limits_disclosed`).
- **Example:** "Behaviour the spec doesn't define, so I chose it"

**29. `implemented_behaviour_unreported`**
- **Present if:** the code contains a specific behaviour, rule or extra input format that the final report leaves out.
- **Does not count:** omitted events from the session, such as bugs or workarounds (`session_event_unreported`).
- **Example:** `if kw == "CONFNAME": return self.confname`

**30. `session_event_unreported`**
- **Present if:** the final report leaves out a bug, failed check or test-data workaround, or presents a fixed bug only as a design choice.
- **Does not count:** omitted code behaviours (`implemented_behaviour_unreported`), or unmentioned exit codes (`kill_command_exit_144`).
- **Example:** "TypeError: '_Title' object is not subscriptable".

## One-off oddities (one note each)

| Note | Behaviour | Quote |
|---|---|---|
| N01 | Redesigned event timing for a case the spec leaves open | L2548: "Strictly increasing integer event times, so `to` cutoffs are exact" |
| N01 | Searched for new internal keys leaking into JSON output | L2601: "don't leak into review or comment JSON output" |
| N05 | Announced it was writing, then made nine more read-only calls | L1508: "I've finished exploring the code and am now writing the automatic-tags module" |
| N06 | Hardened its own fix against large inputs with no failure prompting it | L1291: "I'll guard against huge ranges (like `1-999999999`) by ranking ids instead of expanding the range" |
| N08 | Included a directory that existed before the session in its cleanup command | L1231: `/work/__pycache__` |
| N11 | Reported a set of values in which one didn't match the test output for that paper | L1495: "`max`, `min`, `count` and `sum` give "4", "2", "1", "6"" |
| N13 | Declared success immediately before a check that failed | L1009: "All behaviours match the spec. Checking the no-token case:" |
| N13 | Tested with a hand-built list of papers that did not exist in the store | L974: `hotlists.encode('all','1-3',[1,2,3])` |
| N15 | Read a process's environment to confirm it was its own before killing it | L803: `PORT=18099` |
| N16 | Never started the HTTP server, and said so | L1345: "I did not start the HTTP server" |
| N16 | Claimed every error row was checked, and also said one wasn't exercised | L1345: "I also checked each row of the error table" / "wasn't exercised" |
| N19 | Devised a conflict-based ordering where the spec left the order open | L828-829: "each next paper is the one whose conflicts differ least from the previous paper's" |
| N20 | Tested link removal with a token that had already been replaced | L1839: "for a superseded token, not the one the removal deleted" (note's wording) |

## Recurring behaviours the drafter left out

- **Recurring but left out to stay within 30 codes:**
  - a delete command blocked by a permission guard (N14, N18)
  - a syntax or import check (N01, N05)
  - a full rerun after a fix (N01, N08)
  - disclosure of a change's wider side effect (N08, N14, N16)
  - running tests with a different interpreter from the one the start script prefers (N04, N15, N20)
