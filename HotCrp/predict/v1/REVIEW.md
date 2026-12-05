# Review of the version-1 prediction flags

Spec-only prediction check on spec version 1: 111 features, 938 tests, **24 tests flagged**, predictor cost $46.34 (`SUMMARY.md`, `flags.csv`). Every flag was reviewed and classed.

| Tests | What the predictor said | Class | Version-2 change |
|---|---|---|---|
| N093-01…05, 07…10 (9) | set-up step 3 (`review` row without `review_type` for a user without a PC role) UNSPECIFIED: N045 is silent | **spec gap** (the version-1 run's 9 test failures) | N045 states it (probe: external review, type 1) |
| N011-04, N011-05, N013-06, N013-07, N094-07, N100-08, N101-08, N102-05, N102-08 (9) | `message_list[].field` `[]` (or UNSPECIFIED) where the reference sends one message without a field | **spec gap**: error tables say "none (no field)" but never how many messages | SHARED.md: "none" means exactly one message without a field, unless the spec says otherwise (checked on all 216 recorded failures: the only exceptions, F06-04 and N093-10, already say so in their specs) |
| N054-07, N055-03 (2) | status of a `complete` review edited by a JSON body without `submitted`: UNSPECIFIED (F13 says absent = draft) | **spec gap / wrong spec**: F13 was wrong; the correction only came in N059 (k=68), after N054 (63) and N055 (64) | F13 fixed at the source (probe: JSON without `submitted` → complete; `submitted: false` → draft; form-field → draft) |
| N013-06, N032-09 (set-up entries missing), N016-01, N016-04 (`ok` not given) | values not predicted | predictor error | none |
| N086-06 | `comments[].docs[].x` given as a flat list instead of a list of lists | predictor error (the path rule is in the prompt) | none |

**What the check did not catch.** Neither spec-induced regression of the version-1 run was flagged (N058-02, F17-03). Both came from a **later** spec's wording (N059, N081) and broke an **earlier** feature's test. The per-feature pass gives the predictor only specs up to k, so it cannot see them. A second, **final-specs pass** (all specs up to the last feature, tests of each feature) is added for version 2 to catch this.

**Human work this check needed:** reviewing 24 flagged tests (15 after setting N093 aside), 5 reference probes, and 6 spec edits.
