# Batch 7 (N059–N066): iteration log

An LLM (Claude) wrote the tests in-session, after probing the running reference through its API. No HotCRP source was read. The sources used were:
- the public API description (`openapi.json`, `apidoc/reviews.md`, `apidoc/search.md`);
- the setting descriptions, `assigners.json`, `searchactions.json`;
- the keyword help (its keyword column is missing from `help_keywords.txt`, so `ext:`, `meta:` and `rate:` were confirmed by probes);
- the reference's answers.

## Before the first run

- **Probes.** 13 short probe scripts through `runner2.call`, covering every feature. The surprises are in `NOTES.md`. Four shaped the tests most:
  - **A requestreview answer carries no review number**, and the lifecycle operations (`acceptreview`, `declinereview`) need one. Review numbers are created-object ids, so they cannot be written into a test. Probes showed:
    - an empty `POST /review` by the requested reviewer turns the review "acknowledged" (unusable before an accept test);
    - a list-valued `r` (`[2]`, which is what saving `reviews[].rid` would give) is refused;
    - **a chair's empty `POST /review?u=<reviewer>&create_users=0`** answers the existing review with `review.rid` and leaves its status "empty".

    The tests use the last one (`lookup` in `make_tests.py`).
  - **A PC member may request external reviews only for papers on which she has a review assignment** (403 otherwise). So every request by a PC member is preceded by an assignment.
  - **Subreview approval has no JSON form.** `approved`, `approve`, `status: "approved"`, `ready` and `submitted` sent by the requester had no effect. Only the web form's `approvesubreview=1` (form-encoded `POST /review`) approved. N062 registers `approvesubreview`.
  - **Text renderings of reviews** (`get/rev`, `get/revt`, `get/revdraft`, `get/revform`, `get/allrevform`) contain the conference name, score descriptions and the site URL. They are never compared; only the CSV downloads are compared whole.
- **Construction check** (offline, before any reference run): 71 tests, no errors. One N059 test (the paper's author cannot be asked, 400 field `email`) was removed beforehand to stay at 9 tests per feature.

## Run 1: 69 of 71 kept

- No construction errors and no set-up failures. Both drops were for the link (paired 0); both are direct tests with N065 set-up steps, so runner2 also needs a paired difference.
- **N065-07** (a PC member's `clearall` is refused; control: a chair's `clearall` gives "none"): paired 0. Without the earlier ratings, the refusal and the chair's "none" are the same.
- **N065-09** (with `review_rating: "all"`, an external reviewer may rate): paired 0. **The purpose was wrong:** under the default `"pc"` the external reviewer could rate as well. No difference between `"pc"` and `"all"` was found.
- **Hand check of every kept answer against its purpose:** one wrong purpose. **N066-08** (get/revdraft on paper 2 returns a text rendering, while get/rev has nothing) was kept, but both answers were text bodies (`ok` absent). It did not show what it claimed.

**Fixes after run 1:**
- N065-07 replaced by: a PC member's `clearall` is refused, and the chair still reads both ratings afterwards (a paired difference).
- N065-09 replaced by: an unknown rating flag is refused (400, field `user_rating`).
- N066-08 replaced by: a `POST` of `get/scores` answers 405 (the downloads are GET actions).

## Run 2 (final): 71 of 71 kept

- 71 recorded, no invariant tests.
- No construction errors and no set-up failures.
- Every kept test passed runner2's two runs from a reset with the same answer. The 68 answers that run 1 also kept were checked by eye against the run-1 listing, not compared mechanically.
- Every kept test is linked:

| Link mode | Kept tests |
|---|---|
| direct | 31 (N059 ×5, N060 ×4, N064 ×4, N065 ×9, N066 ×9) |
| keys (each with a key-paired difference) | 5 (N061-08, N062-03, N062-09, N063-08, N063-09) |
| setup (each with a paired difference) | 35 |

## Pending set

None. No test needed one of the three proposed runner2 rules (nested keys, parameter values, body content types).

## Regression check

- `runner2.py pilot` after run 2: **68 of 68** reproduced.
- batch01–06 were not run.

## Totals

- Written: 71 in `tests.json`.
- Kept: 71 (71 recorded, 0 invariant). Dropped in the final run: 0.
