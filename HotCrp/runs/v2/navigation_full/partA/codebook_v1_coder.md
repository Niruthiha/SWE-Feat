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
