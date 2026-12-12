# Part A codebook: behaviours of the agent, coded blind in all 132 runs

How it was made (details in `DECISIONS.md`, items 5-12 and 29-31): 20 runs were described by blind sessions that saw one transcript each and nothing about the study's questions (`partA/notes/`). One blind session drafted this codebook from those 20 notes. Each of the 132 runs was then coded by its own blind session (present / absent, with transcript line numbers). A second session coded a random 27 runs (20%) with the identical prompt, and a third, variant session (reworded instruction, codes in shuffled order, different system prompt) coded the same 27. No code had a kappa below 0.6 against either, so **no code was revised or dropped**; this is version 1 as drafted.

**Read the kappas with care.** All coders are the same model (Opus 5.5) reading the same transcript. High agreement shows that the codes are applied consistently by this model; it is not the same as agreement between independent human coders. 38% of the evidence quotes (for codes both marked present) of the two identical-prompt coders are word-for-word the same. A spot check of 8 random coded instances found the cited lines did show the behaviour.

**Codes that do not discriminate.** `line_range_reading` (96% of runs), `filtered_check_output` (99%) and `choice_or_limit_disclosed` (97%) are present in almost every run; their kappa is undefined or unstable for that reason. They describe the agent in general but cannot separate runs.

## Codes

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

## How often each code appears

Share of runs in which the code is present (first coder, all 132 runs). Pass/fail columns are within the benchmark; p is Fisher's exact test of pass vs fail (FeatureBench 17 pass / 4 fail, DeepSWE 37 / 13; SWE-bench Pro has no failures). With so few failures, none of these tests has much power, and with 30 codes some p-values below .05 are expected by chance alone.

| Code | All (n=132) | FeatureBench (21) | SWE-bench Pro (61) | DeepSWE (50) | FB pass / fail | p | DeepSWE pass / fail | p |
|---|---|---|---|---|---|---|---|---|
| `task_name_search` | 0.8 | 0.76 | 0.9 | 0.68 | 0.76 / 0.75 | 1.0 | 0.7 / 0.62 | 0.731 |
| `direct_path_start` | 0.77 | 1.0 | 0.64 | 0.84 | 1.0 / 1.0 | 1.0 | 0.81 / 0.92 | 0.662 |
| `wrong_path_guess` | 0.3 | 0.48 | 0.16 | 0.38 | 0.41 / 0.75 | 0.311 | 0.43 / 0.23 | 0.32 |
| `blank_run_scan` | 0.13 | 0.81 | 0.0 | 0.0 | 0.88 / 0.5 | 0.148 | 0.0 / 0.0 | 1.0 |
| `undefined_name_scan` | 0.12 | 0.76 | 0.0 | 0.0 | 0.76 / 0.75 | 1.0 | 0.0 / 0.0 | 1.0 |
| `reference_copy_search` | 0.11 | 0.67 | 0.0 | 0.0 | 0.76 / 0.25 | 0.088 | 0.0 / 0.0 | 1.0 |
| `line_range_reading` | 0.96 | 1.0 | 0.92 | 1.0 | 1.0 / 1.0 | 1.0 | 1.0 / 1.0 | 1.0 |
| `usage_lookup` | 0.79 | 1.0 | 0.69 | 0.82 | 1.0 / 1.0 | 1.0 | 0.81 / 0.85 | 1.0 |
| `tests_consulted_before_edit` | 0.58 | 0.81 | 0.46 | 0.64 | 0.88 / 0.5 | 0.148 | 0.68 / 0.54 | 0.504 |
| `tests_first_read_after_edit` | 0.3 | 0.05 | 0.36 | 0.34 | 0.0 / 0.25 | 0.19 | 0.3 / 0.46 | 0.322 |
| `precedent_lookup` | 0.66 | 0.67 | 0.46 | 0.9 | 0.59 / 1.0 | 0.255 | 0.95 / 0.77 | 0.103 |
| `guarded_scripted_edit` | 0.52 | 0.86 | 0.28 | 0.66 | 0.88 / 0.75 | 0.489 | 0.68 / 0.62 | 0.741 |
| `unsourced_specifics` | 0.5 | 1.0 | 0.38 | 0.44 | 1.0 / 1.0 | 1.0 | 0.46 / 0.38 | 0.751 |
| `unprompted_self_revision` | 0.5 | 0.33 | 0.31 | 0.8 | 0.35 / 0.25 | 1.0 | 0.81 / 0.77 | 0.707 |
| `code_fixed_after_failed_check` | 0.34 | 0.86 | 0.1 | 0.42 | 0.94 / 0.5 | 0.08 | 0.46 / 0.31 | 0.515 |
| `test_changed_after_failure` | 0.39 | 0.19 | 0.25 | 0.64 | 0.24 / 0.0 | 0.546 | 0.65 / 0.62 | 1.0 |
| `revision_from_inspected_output` | 0.37 | 0.57 | 0.05 | 0.68 | 0.59 / 0.5 | 1.0 | 0.68 / 0.69 | 1.0 |
| `docs_or_changelog_update` | 0.64 | 0.95 | 0.26 | 0.96 | 1.0 / 0.75 | 0.19 | 0.95 / 1.0 | 1.0 |
| `manual_behaviour_check` | 0.4 | 0.95 | 0.13 | 0.5 | 0.94 / 1.0 | 1.0 | 0.46 / 0.62 | 0.52 |
| `throwaway_framework_test` | 0.24 | 0.05 | 0.28 | 0.28 | 0.06 / 0.0 | 1.0 | 0.27 / 0.31 | 1.0 |
| `permanent_tests_added` | 0.61 | 0.14 | 0.44 | 1.0 | 0.18 / 0.0 | 1.0 | 1.0 / 1.0 | 1.0 |
| `widening_test_scope` | 0.6 | 0.86 | 0.28 | 0.88 | 0.82 / 1.0 | 1.0 | 0.92 / 0.77 | 0.173 |
| `stash_baseline` | 0.41 | 0.52 | 0.25 | 0.56 | 0.41 / 1.0 | 0.09 | 0.62 / 0.38 | 0.197 |
| `lint_tool_unavailable` | 0.35 | 0.67 | 0.1 | 0.52 | 0.71 / 0.5 | 0.574 | 0.57 / 0.38 | 0.339 |
| `filtered_check_output` | 0.99 | 1.0 | 0.98 | 1.0 | 1.0 / 1.0 | 1.0 | 1.0 / 1.0 | 1.0 |
| `command_timed_out` | 0.14 | 0.38 | 0.15 | 0.04 | 0.35 / 0.5 | 0.618 | 0.03 / 0.08 | 0.456 |
| `failure_attributed_elsewhere` | 0.52 | 0.9 | 0.23 | 0.72 | 0.88 / 1.0 | 1.0 | 0.73 / 0.69 | 1.0 |
| `verification_gap_disclosed` | 0.71 | 0.71 | 0.77 | 0.64 | 0.71 / 0.75 | 1.0 | 0.68 / 0.54 | 0.504 |
| `choice_or_limit_disclosed` | 0.97 | 0.95 | 0.97 | 0.98 | 0.94 / 1.0 | 1.0 | 0.97 / 1.0 | 1.0 |
| `report_claim_not_matched_by_log` | 0.7 | 1.0 | 0.49 | 0.82 | 1.0 / 1.0 | 1.0 | 0.86 / 0.69 | 0.214 |

## Agreement (Cohen's kappa, 27 runs)

Kappa is agreement on present/absent corrected for the agreement expected by chance (1 = perfect, 0 = chance). Blank: undefined, because both coders marked the code present in every run.

| Code | Coder 1 vs identical-prompt coder: kappa (agreement) | Coder 1 vs variant coder: kappa (agreement) | Present, coder 1 / 2 / variant |
|---|---|---|---|
| `task_name_search` | 0.899 (0.963) | 1.0 (1.0) | 20 / 21 / 20 |
| `direct_path_start` | 1.0 (1.0) | 0.899 (0.963) | 20 / 20 / 21 |
| `wrong_path_guess` | 0.842 (0.926) | 0.922 (0.963) | 11 / 9 / 10 |
| `blank_run_scan` | 1.0 (1.0) | 1.0 (1.0) | 2 / 2 / 2 |
| `undefined_name_scan` | 1.0 (1.0) | 1.0 (1.0) | 3 / 3 / 3 |
| `reference_copy_search` | 1.0 (1.0) | 1.0 (1.0) | 1 / 1 / 1 |
| `line_range_reading` | 0.649 (0.963) | 1.0 (1.0) | 26 / 25 / 26 |
| `usage_lookup` | 0.886 (0.963) | 1.0 (1.0) | 21 / 22 / 21 |
| `tests_consulted_before_edit` | 1.0 (1.0) | 1.0 (1.0) | 18 / 18 / 18 |
| `tests_first_read_after_edit` | 1.0 (1.0) | 1.0 (1.0) | 8 / 8 / 8 |
| `precedent_lookup` | 0.886 (0.963) | 0.625 (0.852) | 22 / 21 / 18 |
| `guarded_scripted_edit` | 1.0 (1.0) | 1.0 (1.0) | 13 / 13 / 13 |
| `unsourced_specifics` | 0.777 (0.889) | 0.777 (0.889) | 15 / 14 / 14 |
| `unprompted_self_revision` | 1.0 (1.0) | 1.0 (1.0) | 15 / 15 / 15 |
| `code_fixed_after_failed_check` | 1.0 (1.0) | 1.0 (1.0) | 10 / 10 / 10 |
| `test_changed_after_failure` | 1.0 (1.0) | 1.0 (1.0) | 11 / 11 / 11 |
| `revision_from_inspected_output` | 0.922 (0.963) | 1.0 (1.0) | 11 / 10 / 11 |
| `docs_or_changelog_update` | 1.0 (1.0) | 1.0 (1.0) | 17 / 17 / 17 |
| `manual_behaviour_check` | 1.0 (1.0) | 1.0 (1.0) | 10 / 10 / 10 |
| `throwaway_framework_test` | 1.0 (1.0) | 1.0 (1.0) | 11 / 11 / 11 |
| `permanent_tests_added` | 1.0 (1.0) | 1.0 (1.0) | 20 / 20 / 20 |
| `widening_test_scope` | 1.0 (1.0) | 0.914 (0.963) | 19 / 19 / 18 |
| `stash_baseline` | 1.0 (1.0) | 1.0 (1.0) | 13 / 13 / 13 |
| `lint_tool_unavailable` | 1.0 (1.0) | 1.0 (1.0) | 7 / 7 / 7 |
| `filtered_check_output` |  (1.0) |  (1.0) | 27 / 27 / 27 |
| `command_timed_out` | 1.0 (1.0) | 1.0 (1.0) | 5 / 5 / 5 |
| `failure_attributed_elsewhere` | 1.0 (1.0) | 1.0 (1.0) | 15 / 15 / 15 |
| `verification_gap_disclosed` | 1.0 (1.0) | 1.0 (1.0) | 19 / 19 / 19 |
| `choice_or_limit_disclosed` |  (1.0) |  (1.0) | 27 / 27 / 27 |
| `report_claim_not_matched_by_log` | 1.0 (1.0) | 0.773 (0.889) | 15 / 15 / 16 |

Lowest: `precedent_lookup` (0.89 and 0.63), `line_range_reading` (0.65 and 1.0, near-universal), `unsourced_specifics` (0.78 and 0.78), `report_claim_not_matched_by_log` (1.0 and 0.77).

## Behaviours the drafter saw but did not keep

The drafting session listed these itself; they were not coded.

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

### One-off oddities (one note each)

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

Note ids N01-N20 map to runs in `partA/note_ids.csv`; line numbers refer to the rendered transcripts.
