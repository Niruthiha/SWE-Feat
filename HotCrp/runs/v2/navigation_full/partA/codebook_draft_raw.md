# Codebook of agent behaviours (20 notes)

**Basis**
- The codes come from the notes, not the transcripts. "Present" means the note reports the behaviour, so a missing note id may only mean the note didn't mention it.
- Line numbers are those cited in the notes.
- Where a quote is the note's wording and not transcript text, it is marked "(note's wording)".

## A. Finding and reading code

**1. `broad_listing_first`**
- **Present if:** the first command lists the project directory or file tree, often with the requirements file.
- **Does not count:** later listings of a subfolder, or keyword searches (code 2).
- **Notes:** all 20
- **Example:** N10, L182: `cd /work; ls -la; cat *.md 2>/dev/null | head -50; find . -type f ...`

**2. `feature_keyword_search`**
- **Present if:** before the first edit, the agent greps the codebase for the task's feature name or main noun.
- **Does not count:** greps for helpers, roles or definitions (code 3), or for fixtures (code 12).
- **Notes:** N03, N04, N05, N07, N08, N09, N10, N12, N13, N15, N16, N19, N20
- **Example:** N04, L198: `grep -n "formula" server.py | head -150`

**3. `definition_outline`**
- **Present if:** the agent greps for `def`, `class` or signature lines to get an outline of a file or module.
- **Does not count:** a grep for one specific known function, or reading function bodies (code 4).
- **Notes:** N01, N02, N06, N07, N11, N13, N14, N15, N16, N17, N18, N19
- **Example:** N07, L229: `grep -n "^def \|^class \|^    def " server.py`

**4. `partial_file_read`**
- **Present if:** the agent deliberately requests only part of a source file, by line range or `head`.
- **Does not count:** a full read that the log truncates, or grep-only views (codes 2 and 3).
- **Notes:** all 20
- **Example:** N08, L269: `sed -n 4255,4700p server.py`

**5. `existing_feature_as_model`**
- **Present if:** the agent opens a comparable existing feature, and either calls it an example or template, or writes new code that follows its structure or pattern.
- **Does not count:** reading code only because it must be modified, or calling an existing helper.
- **Notes:** N03, N04, N05, N08, N09, N10, N11, N12, N13, N15, N18, N19, N20
- **Example:** N05, L1752: "Let me look at named_searches settings as a template."

**6. `next_step_announcement`**
- **Present if:** a message before the final report says what the agent is about to read, write or test.
- **Does not count:** messages that only state a result or diagnosis, or the final report.
- **Notes:** all 20
- **Example:** N09, L799: "a storage service, a `/namedformula` endpoint, and name resolution in the formula parser, sort and display fields."

## B. Editing

**7. `guarded_replacement`**
- **Present if:** at least one scripted text replacement is preceded by a check that the target text exists or occurs once.
- **Does not count:** looking at the file after the edit (code 9). Can co-occur with code 8.
- **Notes:** N01, N03, N04, N07, N11, N19, N20
- **Example:** N19, L877: `assert s.count(a)==1,a`

**8. `unguarded_replacement`**
- **Present if:** at least one scripted text replacement has no check that its target text was found.
- **Does not count:** writing a new file, or scripts where every replacement is guarded (code 7).
- **Notes:** N01, N02, N03, N04, N06, N07, N09, N11, N12, N13, N14, N15, N16, N17, N19, N20
- **Example:** N16, L712: `s=s.replace('''@dataclass(frozen=True)`

**9. `post_edit_inspection`**
- **Present if:** after an edit, the agent greps or prints part of an edited file, showing the changed area or its imports.
- **Does not count:** looking up code the agent did not edit (code 10), or running the code.
- **Notes:** N01, N02, N03, N05, N06, N07, N08, N09, N10, N11, N14, N17, N18, N20
- **Example:** N01, L1443: `grep -n "sim_follow = {}"`

**10. `lookup_after_use`**
- **Present if:** the agent writes code or test data relying on an existing helper, key or format, and only afterwards looks up its definition.
- **Does not count:** lookups made before writing, or inspection of its own edits (code 9).
- **Notes:** N03, N06, N08, N13, N15, N17
- **Example:** N15, L595: `grep -n "def csv_cell\|def is_set\|def search_ids" server.py`

**11. `revision_before_first_run`**
- **Present if:** the agent changes feature code it has just written before any test has exercised it.
- **Does not count:** changes prompted by test output (code 19), or planned wiring into other files.
- **Notes:** N02, N05, N06, N08, N09, N10, N11, N13, N16, N18, N19
- **Example:** N18, L937: "Simplify the default requestreview body (no conditional syntax), then test."

## C. Setting up tests

**12. `search_for_fixtures_or_tests`**
- **Present if:** a command looks for existing fixture data or a test directory.
- **Does not count:** reading the loader code to learn the data format, or the opening directory listing (code 1).
- **Notes:** N01, N03, N04, N05, N06, N09, N10, N12, N13, N14, N15, N16, N17, N18, N19, N20
- **Example:** N04, L997: `find / -name users.json`

**13. `throwaway_fixture`**
- **Present if:** the agent writes its own temporary users, conference or state data for testing.
- **Does not count:** stub objects that exist only inside a script (code 17), or starting a server on an empty fixture (N11).
- **Notes:** N01, N02, N03, N04, N05, N06, N07, N08, N09, N10, N12, N13, N14, N15, N16, N17, N18, N19, N20
- **Example:** N19, L1245: "building a throwaway fixture to test end-to-end against a running server"

**14. `direct_state_seeding`**
- **Present if:** papers, reviews or their status are written straight into the state file or store, not created through the API.
- **Does not count:** writing only user or conference fixtures (code 13).
- **Notes:** N01, N03, N06, N07, N08, N15, N16, N17, N18, N19, N20
- **Example:** N20, L1693: "Putting papers into the data file directly is simpler."

**15. `setup_request_rejected`**
- **Present if:** an API request meant to create or prepare test data is refused or does not take effect.
- **Does not count:** refusals the agent was deliberately testing, or failures of the new feature (code 19).
- **Notes:** N01, N05, N10, N12, N13, N19, N20
- **Example:** N05, L2807: "The site is not open for submissions."

## D. Checking and changing course

**16. `live_server_check`**
- **Present if:** the agent starts the application and sends it at least one HTTP request.
- **Does not count:** calling handlers or functions directly (code 17).
- **Notes:** N01, N02, N03, N04, N05, N06, N07, N08, N09, N10, N11, N12, N13, N14, N15, N17, N18, N19, N20
- **Example:** N03, L1120: "Now testing against a running server."

**17. `in_process_check`**
- **Present if:** a script calls application functions, handlers or the app object without the network, with real or stubbed data.
- **Does not count:** syntax or import checks alone, or HTTP requests to a server run in a thread (code 16).
- **Notes:** N02, N06, N09, N11, N12, N16
- **Example:** N02, L1195: "No fixture data is available, so I'll test the pieces directly with stub objects."

**18. `test_output_trimmed_by_agent`**
- **Present if:** the agent's own command cuts, filters or suppresses the output of a test or setup request.
- **Does not count:** "TRUNCATED" markers added by the log, or `head` on source files (code 4).
- **Notes:** N01, N05, N06, N10, N12, N17, N18, N19
- **Example:** N18, L1138: `head -c 400`

**19. `test_prompted_feature_fix`**
- **Present if:** test output shows a mismatch or failure in the feature, and the agent then edits the feature code.
- **Does not count:** fixes to the test script or fixture (code 15), or revisions before any run (code 11).
- **Notes:** N01, N06, N07, N08, N12, N13
- **Example:** N08, L1160: "Inserted into the wrong dict (PAPER_ROUTES); fixing."

**20. `narrow_retest_after_change`**
- **Present if:** after a feature edit made once testing had begun, the agent reruns or displays only some of its earlier checks.
- **Does not count:** repeating the full earlier set (as in N08), or sessions with no such edit.
- **Notes:** N06, N07, N12, N13
- **Example:** N06, L1287: "It re-ran the script but displayed only line 3 of the output" (note's wording)

**21. `unexpected_result_investigated`**
- **Present if:** the agent remarks on a surprising test result and explains it or runs a further check, with the cause lying in the test data or existing rules.
- **Does not count:** results that lead to a feature fix (code 19).
- **Notes:** N01, N19, N20
- **Example:** N20, L1844: "The earlier case did change something, because the link expired in 3600 s."

**22. `unexpected_result_left`**
- **Present if:** a check fails or returns something other than what was requested, and the agent neither comments on it nor reruns that case.
- **Does not count:** abnormal exits from kill commands (code 23), or results hidden by truncation.
- **Notes:** N02, N09, N10, N12
- **Example:** N09, L1287: "Give `format` with `f`."

**23. `kill_command_exit_144`**
- **Present if:** a command that includes a process kill returns exit code 144.
- **Does not count:** other non-zero exits, or kill commands that finish normally.
- **Notes:** N01, N02, N04, N05, N06, N08, N09, N12, N13, N14, N15, N19, N20
- **Example:** N08, L1233: "Exit code 144"

**24. `reissue_after_kill_exit`**
- **Present if:** after a code 23 event, the agent reruns some of the lost work or cleanup, or uses a different way to stop the process.
- **Does not count:** moving on or ending the session without redoing anything.
- **Notes:** N01, N05, N09, N12, N13, N14, N15, N19, N20
- **Example:** N05, L2862: "The earlier `pkill` killed my own shell before the script edit ran. Redoing it."

**25. `outdated_compaction_summary`**
- **Present if:** the context is replaced by a summary that lists as not done something the log shows was already done.
- **Does not count:** a compaction whose summary matches the log.
- **Notes:** N01, N05, N20
- **Example:** N01, L1545: "No edits have been made"

## E. Reporting

**26. `claim_wider_than_logged_checks`**
- **Present if:** an agent message says cases were tested or matched the spec, and at least one covered case has no matching check in the log.
- **Does not count:** describing behaviour without saying it was tested, or results hidden only by log truncation.
- **Notes:** N02, N03, N04, N05, N06, N09, N10, N11, N12, N13, N14, N15, N16, N17, N18, N19, N20
- **Example:** N14, L972: "every case in the spec behaved as required"

**27. `test_limits_disclosed`**
- **Present if:** the final report names something untested, or says the checking was only manual or limited. Can co-occur with code 26.
- **Does not count:** listing design choices (code 28).
- **Notes:** N01, N02, N03, N04, N07, N08, N09, N11, N12, N15, N16, N17, N19, N20
- **Example:** N04, L1055: "that setup had **no papers or reviews**, so I haven't checked any computed values"

**28. `design_choices_disclosed`**
- **Present if:** the final report identifies behaviour the agent chose where the spec was silent or open.
- **Does not count:** a plain feature description, or testing limits (code 27).
- **Notes:** N02, N03, N05, N06, N07, N08, N09, N10, N11, N12, N13, N14, N15, N16, N17, N18, N19, N20
- **Example:** N05, L3136: "Behaviour the spec doesn't define, so I chose it"

**29. `implemented_behaviour_unreported`**
- **Present if:** the code contains a specific behaviour, rule or extra input format that the note says the final report leaves out.
- **Does not count:** omitted events from the session, such as bugs or workarounds (code 30).
- **Notes:** N03, N09, N10, N11, N12, N13, N16, N17, N18
- **Example:** N18, L797-798: `if kw == "CONFNAME": return self.confname`

**30. `session_event_unreported`**
- **Present if:** the final report leaves out a bug, failed check or test-data workaround, or presents a fixed bug only as a design choice.
- **Does not count:** omitted code behaviours (code 29), or unmentioned exit codes (code 23).
- **Notes:** N02, N06, N07, N08, N12, N13, N19
- **Example:** N02, L1288: "TypeError: '_Title' object is not subscriptable". The note says the report doesn't mention this error.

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

## Coding notes

- **No contrast:** codes 1, 4 and 6 appear in all 20 notes, so they won't separate sessions.
- **Borderline calls:**
  - N14 is left out of code 14 because its note lists submitted papers in the fixture but doesn't say how they were written.
  - N11 is in code 26 for a mid-session claim (L1484) that its final report corrected.
- **Recurring but left out to stay within 30 codes:**
  - a delete command blocked by a permission guard (N14, N18)
  - a syntax or import check (N01, N05)
  - a full rerun after a fix (N01, N08)
  - disclosure of a change's wider side effect (N08, N14, N16)
  - running tests with a different interpreter from the one the start script prefers (N04, N15, N20)