# Spec and test version 2: changes from version 1

Version 1 = git tag `specs-v1` (freeze records in `versions/v1/`). Version 2 is version 1 plus the changes below, every one with its reason. All three designs run on version 2. The default condition, built on version 1, is rerun from the first feature whose spec or tests changed (the version-1 code snapshot after the step before it is the starting point).

Status: **in progress**. The spec-only prediction check (`predict/v1/`) is running on all 111 features. Its flags will be reviewed and added here before version 2 is frozen.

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

## First affected feature

SHARED.md changed, so **every feature from k=0** is affected: the default condition is rerun in full on version 2, alongside modular.
