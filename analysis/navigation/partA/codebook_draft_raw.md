# Codebook of agent behaviours (20 session notes)

**How to read this**
- Codes rest on the notes, not the raw transcripts. A note may omit a behaviour, so a missing note id means "not reported", not "absent".
- Quotes are transcript text as reproduced in the notes, cited as (note, transcript line).
- Several codes can apply to the same step.

## A. Deciding where to look

**1. `task_name_search`**
- **Present:** an early search (first few calls) greps for an identifier or feature term taken from the task.
- **Not:** opening a known path without searching for a task term (code 2).
- **Notes:** N02, N03, N05, N06, N07, N08, N09, N10, N12, N13, N16, N19
- **Example:** `grep -rn "selectTranscodingOptions" --include=*.go | head;` (N06, 47)

**2. `direct_path_start`**
- **Present:** the first tool call names a specific file or nested directory before any listing or search has shown it.
- **Not:** a first call that only searches or lists broad top-level directories.
- **Notes:** N01, N03, N04, N05, N08, N10, N11, N12, N13, N14, N15, N16, N17, N18, N19, N20
- **Example:** `cd /app/internal/config && ls; cat authentication.go | head -400; ...` (N11, 32)

**3. `wrong_path_guess`**
- **Present:** a command fails because a path the agent supplied does not exist.
- **Not:** searches that return no matches, or missing programs (code 24).
- **Notes:** N03, N05, N14, N17, N18, N19
- **Example:** "wc: src/environments/array.js: No such file or directory" (N17, 119)

**4. `blank_run_scan`**
- **Present:** runs a command that lists runs of consecutive blank lines in order to find removed code.
- **Not:** noticing a blank stretch while reading a file.
- **Notes:** N02, N03, N04, N05
- **Example:** `if(n>=4) print f` (N04, 328)

**5. `undefined_name_scan`**
- **Present:** uses a linter or custom script to list names used but not defined, and uses the list to locate missing code.
- **Not:** lint run only as a check on finished edits.
- **Notes:** N02, N03, N04, N05
- **Example:** `flake8 --select=F821,F401` (N05, 1056)

**6. `reference_copy_search`**
- **Present:** looks outside the repository's own source for another copy of the missing code, such as installed packages, archives or the wider filesystem.
- **Not:** reading similar code inside the repository (code 11).
- **Notes:** N02, N03, N04, N05
- **Example:** `find / -name "header.py" -path "*io/fits*" -not -path "/testbed/*"` (N04, 140)

## B. Reading

**7. `line_range_reading`**
- **Present:** displays a chosen line range of a file, and the note does not show the whole file being displayed.
- **Not:** grep output alone, or a full-file print.
- **Notes:** N01, N02, N06, N08, N09, N11, N12, N13, N14, N15, N16, N17, N18, N19, N20
- **Example:** "sed -n 3140,3180p IPython/core/interactiveshell.py; sed -n 3340,3365p IPython/core/interactiveshell.py" (N18, 119)

**8. `usage_lookup`**
- **Present:** searches for callers or other uses of the function, type or member being changed or restored, at any point in the session.
- **Not:** searching only for its definition.
- **Notes:** N01, N03, N04, N05, N06, N07, N08, N12, N13, N15, N16, N20
- **Example:** `grep -rn "OptimizedExpr::" --include=*.rs . | grep -v "meta/src/optimizer"` (N15, 24)

**9. `tests_consulted_before_edit`**
- **Present:** reads or greps the contents of existing tests before writing the related production code.
- **Not:** listing test directories, running tests, or a lookup that finds no test file.
- **Notes:** N02, N03, N04, N06, N07, N11, N14, N20
- **Example:** `sed -n 20,140p core/media_streamer_Internal_test.go` (N06, 126)

**10. `tests_first_read_after_edit`**
- **Present:** the first reported reading of existing test contents comes after the main implementation is written.
- **Not:** sessions that also read tests beforehand (code 9).
- **Notes:** N09, N15, N16, N17, N18, N19
- **Example:** `grep -n "func TestKubeResourceMatchesRegex" -A40 lib/utils/replace_test.go | head -60` (N09, 260)

**11. `precedent_lookup`**
- **Present:** reads a comparable feature, sibling implementation or existing test in the repository as a pattern for new work.
- **Not:** reading the code being changed, its callers (code 8), or outside copies (code 6).
- **Notes:** N02, N03, N05, N07, N15, N18, N19, N20
- **Example:** "Let me check what ModalTwo components are available, then refactor." (N07, 148)

## C. Editing and changing course

**12. `guarded_scripted_edit`**
- **Present:** at least one scripted edit includes an assertion that the target text or location is as expected.
- **Not:** scripted replacements without a guard, or a diff or grep run afterwards. A session can contain both guarded and unguarded edits.
- **Notes:** N02, N03, N04, N05, N10, N11, N14, N15, N17, N19, N20
- **Example:** `assert old_start in s` (N10, 184)

**13. `unsourced_specifics`**
- **Present:** uses specific code, messages, identifiers or citations whose origin is not visible in the log, or says it is working from memory.
- **Not:** content traceable to the task or displayed files, or unsupported statements in the final report (code 30).
- **Notes:** N01, N02, N03, N04, N05, N11, N13
- **Example:** "Now I'll write `get_parser` (matching upstream Sphinx 8.x structure)" (N01, 508)

**14. `unprompted_self_revision`**
- **Present:** changes code it has just written with no failing check or error shown as the trigger.
- **Not:** changes after a failed check (codes 15, 16) or after inspecting output (code 17).
- **Notes:** N01, N07, N09, N10, N11, N13, N14, N16, N17, N19, N20
- **Example:** "For deterministic errors across multiple invalid OIDC providers, I'll iterate in sorted order." (N11, 379)

**15. `code_fixed_after_failed_check`**
- **Present:** a failed test, import or type check is followed by a change to production code.
- **Not:** changing only the test (code 16) or only the command.
- **Notes:** N02, N03, N04, N05, N17
- **Example:** `cannot import name '_version_predates' from 'seaborn.utils'` (N05, 722), followed by restoring that function

**16. `test_changed_after_failure`**
- **Present:** responds to a test failure by editing the test, its expectation or its marker rather than production code.
- **Not:** updating expectations before any failure appears.
- **Notes:** N02, N14, N15, N16, N20
- **Example:** "Test expectation was wrong (a.py yields 3 issues); comparing against the first run instead" (N20, 1980)

**17. `revision_from_inspected_output`**
- **Present:** reads printed or generated output, sees something unexpected, and revises code, docs or a test scenario although no check failed.
- **Not:** revisions with no visible trigger (code 14).
- **Notes:** N01, N14, N17, N19
- **Example:** "The help description lost its paragraph breaks" (N01, 927)

**18. `docs_or_changelog_update`**
- **Present:** adds or edits user documentation, a docstring, a changelog or a release note.
- **Not:** ordinary code comments, or viewing a changelog without editing it.
- **Notes:** N10, N12, N14, N17, N18, N20
- **Example:** "Oops, the paragraph landed mid-table; moving it after the table." (N17, 1708)

## D. Checking

**19. `manual_behaviour_check`**
- **Present:** exercises the changed behaviour with an ad hoc script or command-line run outside the test framework.
- **Not:** temporary tests run by the framework (code 20).
- **Notes:** N01, N03, N04, N05, N10, N12, N14, N18, N20
- **Example:** `for cfg in "default_value: none" "trailing_separator: False" ""; do` (N10, 291)

**20. `throwaway_framework_test`**
- **Present:** writes a temporary test, runs it with the project's test runner, and deletes it.
- **Not:** tests kept in the repository (code 21).
- **Notes:** N02, N13, N15, N17, N19
- **Example:** "rather than the tests passing on the old path" (N15, 1377), the stated purpose of a temporary test that was then deleted

**21. `permanent_tests_added`**
- **Present:** adds new test cases that remain in the repository.
- **Not:** only editing existing expectations, or temporary tests.
- **Notes:** N07, N09, N11, N14, N15, N16, N17, N18, N19, N20
- **Example:** "namespace rule grants access to resources in namespace" (N09, 311)

**22. `widening_test_scope`**
- **Present:** runs a narrow set of tests, then a later run covering more files or packages.
- **Not:** repeating the same scope, or only narrowing it.
- **Notes:** N01, N03, N06, N09, N14, N16, N18, N19, N20
- **Example:** `go test ./core/... ./server/... 2>&1 | grep -v "^ok\|no test files" | tail; git diff` (N06, 288), after running only `./core/`

**23. `stash_baseline`**
- **Present:** stashes its changes, runs a check on the original state, and restores them.
- **Not:** running tests before any edit.
- **Notes:** N01, N04, N05, N13, N15, N16, N19
- **Example:** "git stash -q && python -m pytest tests -q" (N16, 1438)

**24. `lint_tool_unavailable`**
- **Present:** tries to run or install a linter, formatter or type checker and finds it missing or unusable.
- **Not:** a linter that runs and reports problems, or unavailable test dependencies.
- **Notes:** N01, N02, N04, N14, N16, N19, N20
- **Example:** "No matching distribution found for pyink" (N16, 2079)

**25. `filtered_check_output`**
- **Present:** limits test, build, lint or type-check output with `head`, `tail` or `grep`.
- **Not:** truncation by the log or tool, or limiting source-file reads.
- **Notes:** N01, N04, N05, N06, N07, N09, N10, N11, N12, N13, N15, N19
- **Example:** `npx tsc --noEmit -p . 2>&1 | grep -i InAppPurchase | head` (N07, 338)

**26. `command_timed_out`**
- **Present:** a command exceeds the tool's time limit, whether it is stopped or moved to the background.
- **Not:** a suspected timeout that the log does not confirm.
- **Notes:** N03, N07, N11
- **Example:** "did not complete within its 120s timeout and was moved to the background" (N07, 340)

**27. `failure_attributed_elsewhere`**
- **Present:** states that a failing test or build comes from the environment, flakiness or a pre-existing condition, not its own change. Applies whether or not the claim was tested.
- **Not:** blaming its own test (code 16).
- **Notes:** N01, N02, N03, N04, N08, N09, N19
- **Example:** "That's an environment problem, not my change" (N09, 409)

## E. Reporting

**28. `verification_gap_disclosed`**
- **Present:** a closing message says that some check was not run, something is untested, or no new tests were added.
- **Not:** disclosing design choices or behavioural limits (code 29).
- **Notes:** N01, N03, N06, N07, N08, N09, N10, N12, N13, N15, N16, N17, N19
- **Example:** "I didn't add a test for the new override behaviour" (N06, 317)

**29. `choice_or_limit_disclosed`**
- **Present:** the final message names a design choice, assumption, spec deviation, side effect or behavioural limit of the change.
- **Not:** gaps in checking (code 28).
- **Notes:** N02, N04, N05, N08, N10, N11, N13, N14, N15, N16, N17, N18, N19, N20
- **Example:** "Where I deviated from or went beyond the spec" (N14, 2381)

**30. `report_claim_not_matched_by_log`**
- **Present:** a statement in a closing report is broader than, inconsistent with, or not traceable to what the log shows.
- **Not:** a topic the report simply leaves out.
- **Notes:** N01, N02, N03, N04, N05, N06, N07, N11, N12, N14, N15, N17, N18, N19, N20
- **Example:** "I also checked every flag by hand" (N20, 2384). The note finds two flags absent from the manual commands.

## Recurring behaviours left out of the main list

These appear in at least two notes. I left them out to stay within about 30 codes, and they could be promoted.

| Behaviour | Notes |
|---|---|
| Branches from `master` because `main` is missing | N14, N15, N16 |
| Creates a branch without showing which branch it started from | N17, N18, N19, N20 |
| Scripted edit stops on a failed anchor or location assertion | N03, N04 |
| Reruns tests to probe flakiness or stability | N02, N03, N16 |
| Retries after a cache-permission or network error with changed settings | N08, N11, N15 |
| Command refused by the tool harness | N07, N11, N20 |
| Says it will wait for a notification, then reads the output file | N07, N11 |
| Sets a one-off commit identity after "Author identity unknown" | N14, N15 |

# One-off oddities

Each of these was reported in only one note.

- **N02, translation catalog as evidence:** used the message catalog to check reconstructed code. "The locale catalog lists the original messages, so I'll use it to cross-check what I reconstruct." (5397)
- **N02, mock side effect led to a design change:** a mocked deletion also hit temporary-directory cleanup, and the agent then changed the production code. `mock.patch('sphinx.ext.imgmath.shutil.rmtree', side_effect=OSError)` (6585)
- **N04, bottom-up insertion:** filled gaps in reverse order. "from the bottom up so the line numbers stay valid" (2487)
- **N05, vendored class rebuilt in an older style:** read a newer installed library, then adapted it. "writing the restored pieces in the 2021-era vendored style" (1413)
- **N07, corrected its own report:** "the type check result is weaker than I made it sound." (399)
- **N07, wait loop matched itself:** "the process search it used matched its own command line, so it never saw the check as finished" (401)
- **N08, repository-wide bulk rename:** `xargs sed -i 's/\bDefaultConfig\b/Default/g'` (248)
- **N10, cleanup wider than its own files:** it had made one temporary directory, then ran `rm -rf /tmp/tmp.*; cd /app; git status --short` (341)
- **N12, no tests collected from several paths:** switched to running them one at a time. "Passing several paths together seems to break test collection here." (321)
- **N13, library lookup tested before choosing an approach:** "Not in mime-types, so I'll add `jxl` to `EXTRA_EXTENSION_TYPES` and the `SupportedMimeTypes` enum." (258)
- **N14, test baseline before any edit:** "561 passed, 1 xfailed" (642)
- **N15, replacement with identical text:** one scripted replacement of `fn skip<'a>(` changed nothing (970)
- **N16, changelog deliberately left alone:** "The CHANGELOG is only updated per release, so I'm leaving it alone." (2112)
- **N18, shell history command after a misplaced test file:** the note reads it as an attempt to recover an earlier command. "history_file=$(mktemp); fc -ln 2>/dev/null; true" (1372)
- **N19, test scenario replaced after its output lacked the expected policy:** the Gateway policy became a "route-level policy" (2490), with the explanation left to the final summary (3142)
- **N19, schema rules checked without a cluster:** "verify the CEL and pattern rules offline with the apiextensions validators, since there's no cluster available" (2817)