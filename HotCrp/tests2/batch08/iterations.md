# Batch 8 (N067–N072): iteration log

An LLM (Claude) wrote the tests in-session, after probing the running reference through its API. No HotCRP source was read. The sources used were:
- the public API description (`openapi.json`, `apidoc/subadmin.md`, `apidoc/assignments.md`);
- the setting descriptions (`review_visibility_lead`, `shepherd_visibility`, `conflict_visibility`, `submission_visibility_conflict`), `assigners.json`, `autoassigners.json`, `searchactions.json` (`get/lead`, `get/shepherd`);
- the keyword help (`help_keywords.txt`: leads, shepherds, conflicts; the keyword names themselves are missing from that file and were confirmed by probes);
- the reference's answers.

## Before the first run

- **Probes.** 14 short probe scripts through `runner2.call`, covering every feature. The surprises are in `NOTES.md`. Four shaped the tests most:
  - **Authors never see the shepherd through the API.** `GET /{p}/shepherd` answers 403 to the author, with `shepherd_visibility` on (its default here), even after the paper was accepted and the decision made visible. The `shepherd` display field and `shepherd:` searches are empty for the author too. So the catalogue's cross-cutting check ("the author's GET /1/shepherd shows the shepherd only when shepherd_visibility is true") could not be written. N068 tests the setting only through `GET /settings`, and the author's 403.
  - **`review_visibility_lead` is on by default.** The lead reads submitted reviews without having reviewed, by default. The "off" case is tested with a control (the lead is still the lead).
  - **Automatic lead/shepherd assignment chooses among the paper's reviewers with a complete review** (with `allow_incomplete=1`, also assigned reviewers whose review is unfinished), and balances load. `score` did not decide the choice: swapping the two reviewers' scores gave the same leads. So the tests use set-ups where only one reviewer is eligible (recorded), and invariant tests elsewhere.
  - **An N070 check on `GET /job` cannot be linked.** Without the autoassign step, the job id is missing, so the paired check is NA, which runner2 does not count as a link. N070 tests therefore read the result afterwards (`get/lead`, `get/shepherd`, `lead:` searches), or check the `POST /autoassign` answer itself (direct).
- **Construction check** (offline, before any reference run): 54 tests, no errors. Before that, controls whose answer would not change without the feature's set-up (for example "paper 2 has no lead") were removed, since runner2 runs the paired check on the control.

## Run 1 (final): 54 of 54 kept

- 52 recorded, 2 invariant.
- No construction errors and no set-up failures.
- Every kept test passed runner2's two runs from a reset with the same answer.
- **Hand check of every kept answer against its purpose:** no wrong purpose found.
- Every kept test is linked:

| Link mode | Kept tests |
|---|---|
| direct | 26 (N067 ×7, N068 ×8, N069 ×3, N070 ×2, N071 ×6) |
| keys (each with a key-paired difference) | 2 (N071-09, N072-09) |
| setup (each with a paired difference) | 26 (N067 ×2, N068 ×1, N069 ×6, N070 ×7, N071 ×2, N072 ×8) |

Direct tests that also have set-up steps of their own feature (for example a lead set before a lead search) had a paired difference too.

**Fixes after run 1:** none were needed.

## Pending set

None. No test needed one of the three proposed runner2 rules (nested keys, parameter values, body content types).

## Regression check

- `runner2.py pilot` after run 1: **68 of 68** reproduced.
- batch01–07 were not run.

## Totals

- Written: 54 in `tests.json`.
- Kept: 54 (52 recorded, 2 invariant). Dropped: 0.
