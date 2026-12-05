# Batch 11 (N093): iteration log

An LLM (Claude) wrote the tests in-session, after probing the running reference through its API. No HotCRP source was read. The sources used were:
- the public API description (`apidoc/account.md`, `POST /clickthrough`);
- the setting descriptions (`submission_terms`, `review_terms`);
- the reference's answers.

## Before the first run

- **Probes.** 4 short probe scripts through `runner2.call`. What they found is in `NOTES.md`. The findings that shaped the tests most:
  - **The identifier is the SHA-1 of the terms text.** `POST /clickthrough` answers `ok: true` for any 40-digit hex `clickthrough_id`, and `ok: false` for anything else (`x`, an MD5, `submission`, an empty string). Review submission is unlocked only by the SHA-1 (hex) of the current `review_terms` text. The tests compute it from the text they set.
  - **Submission terms are not enforced through the API.** With `submission_terms` set, `POST /paper` with `submitted: true` succeeded with no clickthrough, both for a new paper and for a draft submitted later. The catalogue's example cannot be recorded, so the tests cover the review terms.
  - Chairs are not asked. External reviewers are. Drafts are refused too.
  - Acceptance is recorded only from form parameters. A JSON body with the right identifier answered `ok: false`, and the review stayed refused.
- **Construction check** (offline, before any reference run): 12 tests, no errors. With this batch's `features_batch.json`, batch01–10 and the pilot still have 0 construction errors (offline check; no earlier test sends `accept`, `clickthrough_*` or `*_terms`).

## Run 1: 10 of 12 kept

- All recorded. No construction errors, no set-up failures, all deterministic.
- **Dropped by the filters (2):** N093-10 (malformed identifier) and N093-11 (no token) are direct tests, but their set-up also set `review_terms`. That step is credited to N093, so runner2 ran the paired check, and the answer did not change (paired 0). **Fix:** the terms setting was removed from both set-ups; the clickthrough answer does not depend on it.

## Run 2: 12 of 12 kept

- All kept, all linked. Three kept tests were then left out to keep at most 9 per feature (`DROPPED` in `make_tests.py`; the other IDs stay stable): N093-06 (external reviewer refused before accepting; covered by N093-07's control), N093-11 (401 without a token), N093-12 (`GET /settings` echoes both texts).

## Run 3 (final)

- 9 of 9 kept, all recorded (no invariant tests).
- No construction errors, no set-up failures, all deterministic.

| Link mode | Kept tests |
|---|---|
| direct | 1 (N093-10) |
| keys | 0 |
| setup (each with a paired difference) | 8 (N093-01 to -05, -07, -08, -09) |

**Fixes after run 1:** 2 tests reworked (N093-10, N093-11), then the trim to 9.

## Pending set

None.

## Totals

- Written: 12. In `tests.json` after the trim: 9. Kept: 9 (9 recorded, 0 invariant).

## Regression check

- `runner2.py pilot` after the final runs of batches 11 and 12: **68 of 68** reproduced. batch01–10 were not run.
