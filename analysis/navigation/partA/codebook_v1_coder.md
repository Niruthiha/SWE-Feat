## A. Deciding where to look

**1. `task_name_search`**
- **Present:** an early search (first few calls) greps for an identifier or feature term taken from the task.
- **Not:** opening a known path without searching for a task term (`direct_path_start`).
- **Example:** `grep -rn "selectTranscodingOptions" --include=*.go | head;`

**2. `direct_path_start`**
- **Present:** the first tool call names a specific file or nested directory before any listing or search has shown it.
- **Not:** a first call that only searches or lists broad top-level directories.
- **Example:** `cd /app/internal/config && ls; cat authentication.go | head -400; ...`

**3. `wrong_path_guess`**
- **Present:** a command fails because a path the agent supplied does not exist.
- **Not:** searches that return no matches, or missing programs (`lint_tool_unavailable`).
- **Example:** "wc: src/environments/array.js: No such file or directory"

**4. `blank_run_scan`**
- **Present:** runs a command that lists runs of consecutive blank lines in order to find removed code.
- **Not:** noticing a blank stretch while reading a file.
- **Example:** `if(n>=4) print f`

**5. `undefined_name_scan`**
- **Present:** uses a linter or custom script to list names used but not defined, and uses the list to locate missing code.
- **Not:** lint run only as a check on finished edits.
- **Example:** `flake8 --select=F821,F401`

**6. `reference_copy_search`**
- **Present:** looks outside the repository's own source for another copy of the missing code, such as installed packages, archives or the wider filesystem.
- **Not:** reading similar code inside the repository (`precedent_lookup`).
- **Example:** `find / -name "header.py" -path "*io/fits*" -not -path "/testbed/*"`

## B. Reading

**7. `line_range_reading`**
- **Present:** displays a chosen line range of a file, and the note does not show the whole file being displayed.
- **Not:** grep output alone, or a full-file print.
- **Example:** "sed -n 3140,3180p IPython/core/interactiveshell.py; sed -n 3340,3365p IPython/core/interactiveshell.py"

**8. `usage_lookup`**
- **Present:** searches for callers or other uses of the function, type or member being changed or restored, at any point in the session.
- **Not:** searching only for its definition.
- **Example:** `grep -rn "OptimizedExpr::" --include=*.rs . | grep -v "meta/src/optimizer"`

**9. `tests_consulted_before_edit`**
- **Present:** reads or greps the contents of existing tests before writing the related production code.
- **Not:** listing test directories, running tests, or a lookup that finds no test file.
- **Example:** `sed -n 20,140p core/media_streamer_Internal_test.go`

**10. `tests_first_read_after_edit`**
- **Present:** the first reported reading of existing test contents comes after the main implementation is written.
- **Not:** sessions that also read tests beforehand (`tests_consulted_before_edit`).
- **Example:** `grep -n "func TestKubeResourceMatchesRegex" -A40 lib/utils/replace_test.go | head -60`

**11. `precedent_lookup`**
- **Present:** reads a comparable feature, sibling implementation or existing test in the repository as a pattern for new work.
- **Not:** reading the code being changed, its callers (`usage_lookup`), or outside copies (`reference_copy_search`).
- **Example:** "Let me check what ModalTwo components are available, then refactor."

## C. Editing and changing course

**12. `guarded_scripted_edit`**
- **Present:** at least one scripted edit includes an assertion that the target text or location is as expected.
- **Not:** scripted replacements without a guard, or a diff or grep run afterwards. A session can contain both guarded and unguarded edits.
- **Example:** `assert old_start in s`

**13. `unsourced_specifics`**
- **Present:** uses specific code, messages, identifiers or citations whose origin is not visible in the log, or says it is working from memory.
- **Not:** content traceable to the task or displayed files, or unsupported statements in the final report (`report_claim_not_matched_by_log`).
- **Example:** "Now I'll write `get_parser` (matching upstream Sphinx 8.x structure)"

**14. `unprompted_self_revision`**
- **Present:** changes code it has just written with no failing check or error shown as the trigger.
- **Not:** changes after a failed check (`code_fixed_after_failed_check`, `test_changed_after_failure`) or after inspecting output (`revision_from_inspected_output`).
- **Example:** "For deterministic errors across multiple invalid OIDC providers, I'll iterate in sorted order."

**15. `code_fixed_after_failed_check`**
- **Present:** a failed test, import or type check is followed by a change to production code.
- **Not:** changing only the test (`test_changed_after_failure`) or only the command.
- **Example:** `cannot import name '_version_predates' from 'seaborn.utils'`, followed by restoring that function

**16. `test_changed_after_failure`**
- **Present:** responds to a test failure by editing the test, its expectation or its marker rather than production code.
- **Not:** updating expectations before any failure appears.
- **Example:** "Test expectation was wrong (a.py yields 3 issues); comparing against the first run instead"

**17. `revision_from_inspected_output`**
- **Present:** reads printed or generated output, sees something unexpected, and revises code, docs or a test scenario although no check failed.
- **Not:** revisions with no visible trigger (`unprompted_self_revision`).
- **Example:** "The help description lost its paragraph breaks"

**18. `docs_or_changelog_update`**
- **Present:** adds or edits user documentation, a docstring, a changelog or a release note.
- **Not:** ordinary code comments, or viewing a changelog without editing it.
- **Example:** "Oops, the paragraph landed mid-table; moving it after the table."

## D. Checking

**19. `manual_behaviour_check`**
- **Present:** exercises the changed behaviour with an ad hoc script or command-line run outside the test framework.
- **Not:** temporary tests run by the framework (`throwaway_framework_test`).
- **Example:** `for cfg in "default_value: none" "trailing_separator: False" ""; do`

**20. `throwaway_framework_test`**
- **Present:** writes a temporary test, runs it with the project's test runner, and deletes it.
- **Not:** tests kept in the repository (`permanent_tests_added`).
- **Example:** "rather than the tests passing on the old path", the stated purpose of a temporary test that was then deleted

**21. `permanent_tests_added`**
- **Present:** adds new test cases that remain in the repository.
- **Not:** only editing existing expectations, or temporary tests.
- **Example:** "namespace rule grants access to resources in namespace"

**22. `widening_test_scope`**
- **Present:** runs a narrow set of tests, then a later run covering more files or packages.
- **Not:** repeating the same scope, or only narrowing it.
- **Example:** `go test ./core/... ./server/... 2>&1 | grep -v "^ok\|no test files" | tail; git diff`, after running only `./core/`

**23. `stash_baseline`**
- **Present:** stashes its changes, runs a check on the original state, and restores them.
- **Not:** running tests before any edit.
- **Example:** "git stash -q && python -m pytest tests -q"

**24. `lint_tool_unavailable`**
- **Present:** tries to run or install a linter, formatter or type checker and finds it missing or unusable.
- **Not:** a linter that runs and reports problems, or unavailable test dependencies.
- **Example:** "No matching distribution found for pyink"

**25. `filtered_check_output`**
- **Present:** limits test, build, lint or type-check output with `head`, `tail` or `grep`.
- **Not:** truncation by the log or tool, or limiting source-file reads.
- **Example:** `npx tsc --noEmit -p . 2>&1 | grep -i InAppPurchase | head`

**26. `command_timed_out`**
- **Present:** a command exceeds the tool's time limit, whether it is stopped or moved to the background.
- **Not:** a suspected timeout that the log does not confirm.
- **Example:** "did not complete within its 120s timeout and was moved to the background"

**27. `failure_attributed_elsewhere`**
- **Present:** states that a failing test or build comes from the environment, flakiness or a pre-existing condition, not its own change. Applies whether or not the claim was tested.
- **Not:** blaming its own test (`test_changed_after_failure`).
- **Example:** "That's an environment problem, not my change"

## E. Reporting

**28. `verification_gap_disclosed`**
- **Present:** a closing message says that some check was not run, something is untested, or no new tests were added.
- **Not:** disclosing design choices or behavioural limits (`choice_or_limit_disclosed`).
- **Example:** "I didn't add a test for the new override behaviour"

**29. `choice_or_limit_disclosed`**
- **Present:** the final message names a design choice, assumption, spec deviation, side effect or behavioural limit of the change.
- **Not:** gaps in checking (`verification_gap_disclosed`).
- **Example:** "Where I deviated from or went beyond the spec"

**30. `report_claim_not_matched_by_log`**
- **Present:** a statement in a closing report is broader than, inconsistent with, or not traceable to what the log shows.
- **Not:** a topic the report simply leaves out.
- **Example:** "I also checked every flag by hand".
