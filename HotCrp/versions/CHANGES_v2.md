# Spec and test version 2: changes from version 1

Version 1 = git tag `specs-v1` (freeze records in `versions/v1/`). Version 2 is version 1 plus the changes below, every one with its reason. All three designs run on version 2. The default condition, built on version 1, is rerun from the first feature whose spec or tests changed (the version-1 code snapshot after the step before it is the starting point).

Status: **frozen 2026-12-05** (freeze records in `versions/v2/`, git tag `specs-v2`). Version 2 passed both prediction passes: per-feature (`predict/v2/`) and final-specs (`predict/v2final/`). Each ended with one flagged test, and both are predictor notation issues, not spec gaps (see Round 3).

## Tests dropped

| Test | Reason |
|---|---|
| N101-05 | checks a reference quirk (two `new` trackers in one request leave none running), not a stated behaviour |
| N101-07 | checks a reference quirk (`stopall` stops nothing) |

## Spec changes from the version-1 default run's failures

Each was confirmed on the reference before writing (probes 2026-12-05). The fix goes where the rule belongs, not into a later "correction".

| Feature (k) | Change | Reason | Probe |
|---|---|---|---|
| N045 (54) | `review` without `review_type`: a PC member gets a PC review (type 2), **a user without a PC role gets an external review (type 1)**; 200, `ok: true` | N093's set-up relied on it and no spec stated it (9 invalid tests) | plain `review` row for van@ee.lbl.gov → 200, rtype 1; for estrin@usc.edu → rtype 2; `review_type: secondary` for van → 403 |
| N059 (68) | F13 correction scoped: **JSON bodies only**; a form-field body without `submitted` saves a draft; an offline form keeps N058's rule | N058-02 broke at feature 69: the unscoped wording was applied to `text/plain` forms | JSON without `submitted` → complete; JSON `submitted: false` → draft; form-field without `submitted` → **draft** (so the version-1 audit's "JSON/form" was itself wrong) |
| N081 (90) | the exception for an unassigned PC member's comment stated in N081 itself (read by every PC member who may see the paper), instead of "see N084" | F17-03 failed for features 91–93: the rule was split across N081 and N084 | rule as recorded in F17-03 and N084 |

No test changes are needed for these: with N045 fixed, the N093 tests rely only on stated behaviour.

## Changes from the prediction check (review: `predict/v1/REVIEW.md`)

| Feature (k) | Change | Reason | Evidence |
|---|---|---|---|
| SHARED.md (all) | An error table's "none (no field)" means **exactly one message without a `field`**, unless the spec says otherwise (several messages, an empty list, no list) | 9 tests flagged (N011, N013, N094, N100, N101, N102): the count was never stated | all 216 recorded failures: every "none" case has exactly one message without a field, except F06-04 (`[]`) and N093-10 (no list), whose specs already say so |
| F13 (6) | `submitted` **absent** in a JSON body submits like `true` (`complete` when every required field is set); a `complete` review edited without `submitted` stays `complete`. Only `false` saves a draft | N054-07, N055-03 flagged: F13 said "absent = draft", which is wrong; the version-1 correction came only in N059 (k=68) | probes: JSON without `submitted` → complete; with a required field missing → draft; recorded N054-07/N055-03 answers |
| N059 (68) | its correction becomes a reminder of F13, scoped to JSON (form fields: N050's draft rule; offline forms: N058's rule) | follows from the F13 fix; the scoping fixes N058-02 | as above; N050 already states the form rule |

## Round 2: from the version-2 check and the re-check of agent-classed failures (2026-12-05)

The version-2 check (round 1) flagged 14 tests. Each flag and each version-1 failure first classed as "agent" was checked against the specs and, where needed, the reference.

| Feature (k) | Change | Reason | Evidence |
|---|---|---|---|
| SHARED.md (all) | a successful **download** (raw content: PDF, CSV, offline form, text) has no JSON and no `ok`; a refused download is an ordinary JSON failure | N070-01/02/05 and N080-08/09 (N016-01/04 in v1) flagged: SHARED said every answer is JSON with `ok`. First taken for predictor errors; they are a spec contradiction | all 37 recorded successful raw answers have no `ok`; the 3 refused ones are JSON with `ok: false` |
| F03 (3) | closed submissions: exactly two messages, in order: `submission`, then `status:submitted` | F03-08: the full list and its order were not stated | recorded F03-08 |
| F11 (9) | a refused `/assign` has no `assignments` | N045-09: not stated | all 5 recorded refusals with `assignments` compared; probe (403, non-PC): keys `ok`, `valid`, `message_list` only |
| N046 (55) | its "All refusals … no `field`" is scoped to the cases N046 adds; earlier refusals keep their messages (e.g. N035's `checktag` field) | **N035-06, a version-1 failure first blamed on the agent**: the unscoped sentence covers every `/assign` refusal | probe: a failing `checktag` keeps `field: "checktag"` with JSON, form (JSON or CSV) and CSV bodies |
| N050 (59) | without override: exactly two messages, in order (no field, then `override`); a dry run is refused the same way | N050-01/02/04/05: order and dry-run answer not stated | recorded N050-01…05 controls |
| N057 (66) | a review without an ordinal has the `ordinal` key **left out**, not `null` | N077-06 | recorded N077-06; probe on `GET /reviews` |

Classed as predictor errors, no change: N011-09 (one set-up entry left out; its reasoning covers all three steps), N086-06 (nested list flattened; the path rule belongs to the test machinery, not the specs).

## Round 3 (2026-12-05)

| Feature (k) | Change | Reason | Evidence |
|---|---|---|---|
| N082 (91) | a response round's `condition` is evaluated on the paper's actual state (as a chair sees it), not from the author's point of view | N082-05 flagged in the final-specs pass: whose view applies was not stated | recorded N082-05: the author, who cannot see tags, gets a response on the paper tagged `x` in a `#x` round |

**Checker change:** `predict/compare.py` reads a predicted download (`_raw`) that leaves out `ok` as "no `ok`" (`<absent>`). Every such prediction was checked by hand first: each omitted the key because SHARED.md (v2) says downloads have no `ok`.

**Final flags, not spec gaps:** N086-06 (the predictor flattened a list of lists; the path rule belongs to the test machinery) and N093-10 (a note on how a missing list is written; the prediction matches).

**Prediction-check cost for version 2:**
- round 1: $45.98;
- round 2 (11 features) and the final-specs pass: about $57;
- round 3 reruns: about $3.

## Freeze (spec version 2)

| Freeze | Combined SHA-256 (first 16) |
|---|---|
| pilot (`FROZEN.json`) | 3d86bdaf9f8b47c3 |
| batch01 | d3964bc6f18dd4ee (unchanged from v1) |
| batch02 | 1673ec73eb8d3280 (unchanged from v1) |
| batch03 | b1458523b8648342 (unchanged from v1) |
| batch04 | 147bf83096c42467 (unchanged from v1) |
| batch05 | 8bace5f033b9ac01 |
| batch06 | 45b529d954836b22 |
| batch07 | c02d9ef0f0ca08f3 |
| batch08 | fe4ece011756b139 (unchanged from v1) |
| batch09 | bb6b288393191041 (unchanged from v1) |
| batch10 | 4cce421a450665a6 |
| batch11 | d9c367ea50e29ba1 (unchanged from v1) |
| batch12 | 32d16b4fba98d109 (unchanged from v1) |
| batch13 | a4c5d1da1a9a2aeb |
| machinery | a45c90703f6b712d (adds `prompt_modular.txt`, `SPEC_VERSION`); re-frozen as **d01d3a45c103fce4** on 2026-12-05 after adding the sign-in guard to `run_condition.sh` (the driver only; nothing the agent sees or the grader uses changed). Default v2 steps 0–46 ran under a45c9070, steps 47–110 and every later run under d01d3a45 |

## Default condition on version 2 (2026-12-05/06)

111 steps, $89.17, 2281 tool calls, 35 compactions (version 1: $85.13, 2043, 32). Steps 47–54 of a first attempt ended with an expired sign-in and were set aside (`runs/v2/default/set_aside_auth_expired/`) and rerun from the step-46 snapshot. Only three tests failed at any step, all reviewed as **agent** (`runs/v2/default/CAUSES.csv`): N058-02 and N058-05 (unset `PapSum` given as `""`, k=67–86; borderline, since only N058's example shows `null` for text before N078 states the rule) and N067-05 (a refused conflicted lead carries field `lead`, k=76–110). Final grading: 1 failing test (agent 1, spec 0, test 0), against 13 for version 1 (agent 2, spec 2, test 9). The version-1 spec- and test-caused failures did not recur: N093 ×9, N035-06 and F17-03 passed at every step, and N058-02's version-1 fault (a form without "Ready" saved as `complete` from k=69) did not appear; on version 2 N058-02 failed only on `PapSum`, a different, agent-caused fault. The version-1 agent failures N014-07 and N071-07 also passed.

## First affected feature

SHARED.md changed, so **every feature from k=0** is affected: the default condition is rerun in full on version 2, alongside modular.
