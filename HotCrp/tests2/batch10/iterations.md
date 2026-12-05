# Batch 10 (N081–N089): iteration log

An LLM (Claude) wrote the tests in-session, after probing the running reference through its API. No HotCRP source was read. The sources used were:
- the public API description (`openapi.json`: the `comment`, `comment_topic`, `comment_visibility`, `comment_update_status` schemas; `apidoc/comments.md`; `apidoc/documents.md` for `GET /document`);
- the setting descriptions (`response_active`, `response` with its components, `comment_author`, `comment_author_initiate`, `comment_allow_always`, `comment_visibility_reviewer`);
- the keyword help (`help_keywords.txt`, section Comments; the keyword names are missing there and were confirmed by probes: `cmt:`, `aucmt:`, `anycmt:`, `has:response`);
- the reference's answers.

## Before the first run

- **Probes.** 16 short probe scripts through `runner2.call`, covering every feature. The surprises are in `NOTES.md`. Those that shaped the tests most:
  - **No feature of this batch owns an operation:** every comment operation, `POST /comments` and `GET /mentioncompletion` belong to F17. The links therefore go through registered keys (`response_active`, `response`, `comment_author*`, `comment_allow_always`, `comment_visibility_reviewer`, `docs`, `content`), registered parameter values (`c=response`, `c=R2response`, `response=…`, `topic=…`, `if_unmodified_since`, `dry_run`, `tags`, `q` on `GET /comments`, `p` on `GET /mentioncompletion`, `dt=comment-…` on `GET /document`), and keywords. (A body-type credit for `POST /comments` was used at first and removed afterwards; see "Change after review".)
  - **The JSON key `topic` belongs to N018.** Thread tests send comments as form parameters, which the reference accepts (`text`, `visibility`, `topic`).
  - **A PC member who has not completed a review sees no review-thread comments** once a review exists. The PC reader in most tests is therefore Estrin, who has reviewed paper 1.
  - **A hard word limit truncates instead of refusing** (the catalogue expected `ok: false`). The test records the truncated save.
  - **`comment_visibility_reviewer` matters only when reviewer identities are hidden.** The N085 tests set `review_identity_visibility_pc`/`_external` to `never`.
  - **Comment attachments are fetched by the comment's ordinal** (`dt=comment-c1`, `comment-cA1`), not by cid.
  - **runner2 substitutes `${cid}` as a string**, and `POST /comments` refuses a string `cid`. Those tests use a raw JSON body.
- **Construction check** (offline, before any reference run): 84 tests, no errors. With this batch's `features_batch.json`, batch01–09 and the pilot still have 0 construction errors (offline re-check; no earlier test sends `docs`, `content`, `response*`, `comment_*`, or uses the new values or keywords).

## Run 1: 77 of 84 kept

- All recorded; no construction errors, no set-up failures, all deterministic.
- **Dropped by the filters (7) and what was done:**
  - N081-06, N081-07, N081-12 (round not yet open, past the deadline, `response_active` off): paired 0. Without the response settings the author is refused in the same way, and the chair's control response is accepted even with no round. **Fix:** the author first submits a response while the round is open; the round is then closed (start moved into the future, deadline in the past, `response_active` off) and her edit is refused. The control is the reviewer's `GET /comments`, which still shows the submitted response (empty in the paired run).
  - N082-11 (unknown round `R9response`, 404): paired 0. **Fix:** control added: the author's `R2response` is accepted.
  - N083-07 (author comment with reviews hidden): refused, and refused without `comment_author` too. **Dropped** (behaviour in NOTES).
  - N083-08 (author edits her comment): the comment ID is saved by a step that needs `comment_author`; paired NA. **Dropped.**
  - N085-06 (setting switched back to the default): paired 0. **Dropped**; replaced by a new N085 test (an external reviewer comments with reviewing closed and `comment_allow_always` on).
- **Hand check of every answer against its purpose:** one wrong purpose. N084-08 had Diot (unassigned) ask for the review thread; the answer was a refusal (an unassigned PC member who cannot see the reviews may not comment). **Fix:** the test now uses Varghese, assigned to paper 1 without a review. Run 2 showed his comment is saved on the review thread as asked, and the purpose was rewritten to say so.

## Run 2: 82 of 82 kept

- All kept, all linked. 7 kept tests were then left out to keep at most 9 per feature (`DROPPED` in `make_tests.py`, with reasons; the other IDs stay stable): N081-04, N081-06, N081-11, N082-04, N082-11, N084-07, N087-05. Their observed behaviour is recorded in `NOTES.md`.

## Run 3 (final)

- 75 of 75 kept, all recorded (no invariant tests).
- No construction errors, no set-up failures, all deterministic.
- Every kept test is linked:

| Link mode | Kept tests |
|---|---|
| direct | 43 (N081 ×6, N082 ×6, N084 ×4, N086 ×4, N087 ×8, N088 ×6, N089 ×9) |
| keys (each with a key-paired difference) | 6 (N082-10, N085-09, N086-01, N086-02, N086-07, N087-08) |
| setup (each with a paired difference) | 26 (N081 ×3, N082 ×2, N083 ×7, N084 ×5, N085 ×7, N086 ×2) |

**Fixes after run 1:** 5 tests reworked (N081-06, N081-07, N081-12, N082-11, N084-08), 3 dropped (N083-07, N083-08, N085-06), 1 added (N085-08), then the trim to 9 per feature.

## Change after review: no body-type credit for `POST /comments` (run 4)

- The coordinator asked to remove `content_types: ["POST /comments application/json"]` from N087: a JSON array is F17's normal body for `POST /comments`, so it does not show that N087 is used.
- Three kept tests had been linked only through it. They were reworked to link through an N087 parameter value (direct mode). The raw body is kept for the unquoted cid.
  - **N087-01:** the same batch (two valid comments, one empty) is now sent with `dry_run=if_error`. The answer is unchanged, and it carries no `dry_run` key.
  - **N087-02:** now a batch-wide `if_unmodified_since=1000`. The edit selected by cid is refused (`conflict: true`, and `comments[]` holds the current text). A second item carries its own current `if_unmodified_since` and is saved. `status_list[].conflict` was registered under N087, and so was the value `POST /comments if_unmodified_since=.`.
  - **N087-03:** the per-item refusal (someone else's comment) is now sent with `dry_run=if_warning`; the new item is still saved.
- N087-10 was already linked through `dry_run=1`. No test was dropped.
- Run 4 (batch10 only): **75 of 75 kept**, all linked, link modes unchanged (direct 43, keys 6, setup 26). Evidence regenerated. The pilot was not re-run after this change (the change touches only batch-10 tests; the offline construction check of the pilot and batch01–09 still gives 0 errors).

## Pending set

None. Every test could be linked with the current runner2 rules.

## Totals

- Written: 85 (84 + 1 added after run 1); in `tests.json` after the drops and the trim: 75.
- Kept: 75 (75 recorded, 0 invariant). Per feature: N081 9, N082 9, N083 7, N084 9, N085 8, N086 9, N087 9, N088 6, N089 9.

## Regression check

- `runner2.py pilot` after the final run: **68 of 68** reproduced. batch01–09 were not run.
